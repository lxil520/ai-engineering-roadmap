from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from time import perf_counter
from typing import Any

import httpx

from ai_lab.errors import (
    AiLabError,
    InvalidRequestError,
    MalformedResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from ai_lab.models import ChatChunk, ChatRequest, ProviderHealth, TokenUsage


class OllamaProvider:
    """Ollama /api/chat adapter with no Ollama types outside this module."""

    provider_name = "qwen-local"

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        connect_timeout: float = 5.0,
        read_timeout: float = 60.0,
        total_timeout: float = 120.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.model = model
        self._base_url = base_url.rstrip("/")
        self._total_timeout = total_timeout
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(
                connect=connect_timeout,
                read=read_timeout,
                write=read_timeout,
                pool=connect_timeout,
            ),
            # Local prompts must not be routed through HTTP(S)_PROXY from the shell.
            trust_env=False,
        )

    async def stream(self, request: ChatRequest) -> AsyncIterator[ChatChunk]:
        payload = {
            "model": self.model,
            "messages": [message.model_dump() for message in request.messages],
            "stream": True,
            "think": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_tokens,
            },
        }
        try:
            async with asyncio.timeout(self._total_timeout):
                async with self._client.stream(
                    "POST",
                    f"{self._base_url}/api/chat",
                    json=payload,
                    headers={"X-Request-ID": request.request_id},
                ) as response:
                    self._raise_for_status(response)
                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        yield self._normalize_line(request, line)
        except asyncio.CancelledError:
            raise
        except TimeoutError as exc:
            raise ProviderTimeoutError("Ollama request exceeded its total timeout") from exc
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("Ollama timed out while waiting for data") from exc
        except httpx.NetworkError as exc:
            raise ProviderUnavailableError("Ollama could not be reached") from exc
        except AiLabError:
            raise
        except Exception as exc:
            raise MalformedResponseError("Ollama returned an unexpected response") from exc

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        if response.status_code == 408:
            raise ProviderTimeoutError("Ollama timed out while processing the request")
        if 400 <= response.status_code < 500:
            raise InvalidRequestError("Ollama rejected the request or model name")
        raise ProviderUnavailableError("Ollama returned a server error")

    def _normalize_line(self, request: ChatRequest, line: str) -> ChatChunk:
        try:
            payload: Any = json.loads(line)
        except json.JSONDecodeError as exc:
            raise MalformedResponseError("Ollama returned invalid JSON") from exc
        if not isinstance(payload, dict):
            raise MalformedResponseError("Ollama returned a non-object JSON event")

        error = payload.get("error")
        if error is not None:
            if isinstance(error, str) and "not found" in error.lower():
                raise InvalidRequestError("The configured Ollama model was not found")
            raise ProviderUnavailableError("Ollama reported a generation error")

        message = payload.get("message")
        done = payload.get("done")
        if not isinstance(message, dict) or not isinstance(done, bool):
            raise MalformedResponseError("Ollama event is missing message or done")
        content = message.get("content", "")
        if not isinstance(content, str):
            raise MalformedResponseError("Ollama returned a non-text content delta")

        usage = None
        if done:
            prompt_tokens = self._optional_int(payload.get("prompt_eval_count"))
            completion_tokens = self._optional_int(payload.get("eval_count"))
            total_tokens = (
                prompt_tokens + completion_tokens
                if prompt_tokens is not None and completion_tokens is not None
                else None
            )
            usage = TokenUsage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
            )

        raw_model = payload.get("model")
        model = raw_model if isinstance(raw_model, str) and raw_model else self.model
        raw_reason = payload.get("done_reason") if done else None
        finish_reason = str(raw_reason) if raw_reason is not None else ("stop" if done else None)
        return ChatChunk(
            request_id=request.request_id,
            content_delta=content,
            finish_reason=finish_reason,
            usage=usage,
            provider=self.provider_name,
            model=model,
        )

    @staticmethod
    def _optional_int(value: object) -> int | None:
        return value if isinstance(value, int) and value >= 0 else None

    async def health(self) -> ProviderHealth:
        started = perf_counter()
        try:
            response = await self._client.get(f"{self._base_url}/api/tags")
            self._raise_for_status(response)
            payload = response.json()
            models = payload.get("models") if isinstance(payload, dict) else None
            if not isinstance(models, list):
                raise MalformedResponseError("Ollama tags response is malformed")
            model_names = {
                item.get("name")
                for item in models
                if isinstance(item, dict) and isinstance(item.get("name"), str)
            }
            available = self.model in model_names
            return ProviderHealth(
                available=available,
                latency_ms=(perf_counter() - started) * 1000,
                error_code=None if available else "model_not_found",
            )
        except asyncio.CancelledError:
            raise
        except httpx.TimeoutException:
            code = ProviderTimeoutError.code
        except httpx.NetworkError:
            code = ProviderUnavailableError.code
        except AiLabError as exc:
            code = exc.code
        except (ValueError, TypeError):
            code = MalformedResponseError.code
        return ProviderHealth(
            available=False,
            latency_ms=(perf_counter() - started) * 1000,
            error_code=code,
        )

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()
