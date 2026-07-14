from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from time import perf_counter
from typing import cast

import httpx
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    BadRequestError,
    NotFoundError,
    PermissionDeniedError,
    UnprocessableEntityError,
)
from openai import (
    AuthenticationError as OpenAIAuthenticationError,
)
from openai import (
    RateLimitError as OpenAIRateLimitError,
)
from openai.types.chat import ChatCompletionMessageParam
from tenacity import (
    AsyncRetrying,
    retry_if_exception,
    stop_after_attempt,
    wait_random_exponential,
)

from ai_lab.errors import (
    AiLabError,
    AuthenticationError,
    InvalidRequestError,
    MalformedResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    RateLimitError,
)
from ai_lab.models import ChatChunk, ChatRequest, ProviderHealth, TokenUsage


class QwenCloudProvider:
    """Qwen through Alibaba Model Studio's OpenAI-compatible endpoint."""

    provider_name = "qwen-cloud"

    def __init__(
        self,
        *,
        api_key: str | None,
        base_url: str,
        model: str,
        connect_timeout: float = 5.0,
        read_timeout: float = 60.0,
        total_timeout: float = 120.0,
        retry_attempts: int = 3,
        retry_min_seconds: float = 0.25,
        retry_max_seconds: float = 4.0,
        client: AsyncOpenAI | None = None,
    ) -> None:
        self.model = model
        self._total_timeout = total_timeout
        self._retry_attempts = retry_attempts
        self._retry_min_seconds = retry_min_seconds
        self._retry_max_seconds = retry_max_seconds
        self._owns_client = client is None
        self._client = client

        if self._client is None and api_key:
            timeout = httpx.Timeout(
                connect=connect_timeout,
                read=read_timeout,
                write=read_timeout,
                pool=connect_timeout,
            )
            self._client = AsyncOpenAI(
                api_key=api_key,
                base_url=base_url,
                timeout=timeout,
                max_retries=0,
            )

    async def stream(self, request: ChatRequest) -> AsyncIterator[ChatChunk]:
        client = self._require_client()
        emitted = False
        retrying = AsyncRetrying(
            stop=stop_after_attempt(self._retry_attempts),
            wait=wait_random_exponential(
                multiplier=max(self._retry_min_seconds, 0.001),
                max=max(self._retry_max_seconds, self._retry_min_seconds, 0.001),
            ),
            retry=retry_if_exception(
                lambda exc: isinstance(exc, AiLabError) and exc.retryable and not emitted
            ),
            reraise=True,
        )

        try:
            async with asyncio.timeout(self._total_timeout):
                async for attempt in retrying:
                    with attempt:
                        try:
                            sdk_stream = await client.chat.completions.create(
                                model=self.model,
                                messages=self._to_sdk_messages(request),
                                temperature=request.temperature,
                                max_tokens=request.max_tokens,
                                stream=True,
                                stream_options={"include_usage": True},
                                extra_headers={"X-Request-ID": request.request_id},
                            )
                            async for sdk_chunk in sdk_stream:
                                chunk = self._normalize_chunk(request, sdk_chunk)
                                if chunk is None:
                                    continue
                                emitted = True
                                yield chunk
                            return
                        except asyncio.CancelledError:
                            raise
                        except Exception as exc:
                            raise self._map_exception(exc) from exc
        except TimeoutError as exc:
            raise ProviderTimeoutError("Qwen request exceeded its total timeout") from exc

    @staticmethod
    def _to_sdk_messages(request: ChatRequest) -> list[ChatCompletionMessageParam]:
        raw = [{"role": message.role, "content": message.content} for message in request.messages]
        return cast(list[ChatCompletionMessageParam], raw)

    def _normalize_chunk(self, request: ChatRequest, sdk_chunk: object) -> ChatChunk | None:
        choices = getattr(sdk_chunk, "choices", None)
        choice = choices[0] if choices else None
        delta = getattr(choice, "delta", None)
        content = getattr(delta, "content", "") if delta is not None else ""
        if content is None:
            content = ""
        if not isinstance(content, str):
            raise MalformedResponseError("Qwen returned a non-text content delta")

        raw_finish_reason = getattr(choice, "finish_reason", None)
        finish_reason = str(raw_finish_reason) if raw_finish_reason is not None else None
        usage = self._normalize_usage(getattr(sdk_chunk, "usage", None))
        if not content and finish_reason is None and usage is None:
            return None

        raw_model = getattr(sdk_chunk, "model", None)
        model = raw_model if isinstance(raw_model, str) and raw_model else self.model
        return ChatChunk(
            request_id=request.request_id,
            content_delta=content,
            finish_reason=finish_reason,
            usage=usage,
            provider=self.provider_name,
            model=model,
        )

    @staticmethod
    def _normalize_usage(raw_usage: object | None) -> TokenUsage | None:
        if raw_usage is None:
            return None
        return TokenUsage(
            prompt_tokens=getattr(raw_usage, "prompt_tokens", None),
            completion_tokens=getattr(raw_usage, "completion_tokens", None),
            total_tokens=getattr(raw_usage, "total_tokens", None),
        )

    @staticmethod
    def _map_exception(exc: Exception) -> AiLabError:
        if isinstance(exc, AiLabError):
            return exc
        if isinstance(exc, (OpenAIAuthenticationError, PermissionDeniedError)):
            return AuthenticationError("Qwen rejected the configured credentials")
        if isinstance(exc, OpenAIRateLimitError):
            return RateLimitError("Qwen rate limited the request")
        if isinstance(exc, APITimeoutError):
            return ProviderTimeoutError("Qwen timed out while waiting for data")
        if isinstance(exc, APIConnectionError):
            return ProviderUnavailableError("Qwen could not be reached")
        if isinstance(exc, (BadRequestError, NotFoundError, UnprocessableEntityError)):
            return InvalidRequestError("Qwen rejected the request parameters")
        if isinstance(exc, APIStatusError):
            if exc.status_code == 429:
                return RateLimitError("Qwen rate limited the request")
            if exc.status_code == 408:
                return ProviderTimeoutError("Qwen timed out while processing the request")
            if 500 <= exc.status_code < 600:
                return ProviderUnavailableError("Qwen returned a server error")
            if 400 <= exc.status_code < 500:
                return InvalidRequestError("Qwen rejected the request")
        return MalformedResponseError("Qwen returned an unexpected response")

    async def health(self) -> ProviderHealth:
        started = perf_counter()
        try:
            client = self._require_client()
            await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "."}],
                temperature=0,
                max_tokens=1,
                stream=False,
                extra_headers={"X-Request-ID": "health-check"},
            )
            return ProviderHealth(available=True, latency_ms=(perf_counter() - started) * 1000)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            error = self._map_exception(exc)
            return ProviderHealth(
                available=False,
                latency_ms=(perf_counter() - started) * 1000,
                error_code=error.code,
            )

    def _require_client(self) -> AsyncOpenAI:
        if self._client is None:
            raise AuthenticationError("DASHSCOPE_API_KEY is not configured")
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and self._owns_client:
            await self._client.close()
