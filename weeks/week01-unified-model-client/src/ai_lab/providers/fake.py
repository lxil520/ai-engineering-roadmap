from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Sequence
from enum import StrEnum
from time import perf_counter

from ai_lab.errors import (
    AuthenticationError,
    InvalidRequestError,
    MalformedResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    RateLimitError,
)
from ai_lab.models import ChatChunk, ChatRequest, ProviderHealth, TokenUsage


class FakeScenario(StrEnum):
    NORMAL = "normal"
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    UNAVAILABLE = "unavailable"
    MALFORMED = "malformed"
    MID_STREAM_DISCONNECT = "mid_stream_disconnect"
    AUTHENTICATION = "authentication"
    INVALID_REQUEST = "invalid_request"


class FakeProvider:
    """Deterministic provider for tests, failure injection, and offline development."""

    provider_name = "fake"
    model = "fake-model"

    def __init__(
        self,
        *,
        scenario: FakeScenario = FakeScenario.NORMAL,
        chunks: Sequence[str] = ("Hello", ", ", "world!"),
        first_token_delay: float = 0.0,
        chunk_delay: float = 0.0,
    ) -> None:
        self.scenario = scenario
        self.chunks = tuple(chunks)
        self.first_token_delay = first_token_delay
        self.chunk_delay = chunk_delay
        self.active_streams = 0
        self.closed_streams = 0

    async def stream(self, request: ChatRequest) -> AsyncIterator[ChatChunk]:
        self.active_streams += 1
        try:
            if self.first_token_delay:
                await asyncio.sleep(self.first_token_delay)

            self._raise_pre_stream_failure()

            for index, content in enumerate(self.chunks):
                if index and self.chunk_delay:
                    await asyncio.sleep(self.chunk_delay)
                yield ChatChunk(
                    request_id=request.request_id,
                    content_delta=content,
                    provider=self.provider_name,
                    model=self.model,
                )
                if self.scenario is FakeScenario.MID_STREAM_DISCONNECT and index == 0:
                    raise ProviderUnavailableError("Fake stream disconnected")

            yield ChatChunk(
                request_id=request.request_id,
                finish_reason="stop",
                usage=TokenUsage(prompt_tokens=3, completion_tokens=4, total_tokens=7),
                provider=self.provider_name,
                model=self.model,
            )
        finally:
            self.active_streams -= 1
            self.closed_streams += 1

    def _raise_pre_stream_failure(self) -> None:
        failures = {
            FakeScenario.TIMEOUT: ProviderTimeoutError("Fake provider timed out"),
            FakeScenario.RATE_LIMIT: RateLimitError("Fake provider rate limited the request"),
            FakeScenario.UNAVAILABLE: ProviderUnavailableError("Fake provider is unavailable"),
            FakeScenario.MALFORMED: MalformedResponseError("Fake response was malformed"),
            FakeScenario.AUTHENTICATION: AuthenticationError("Fake credentials were rejected"),
            FakeScenario.INVALID_REQUEST: InvalidRequestError("Fake request was invalid"),
        }
        failure = failures.get(self.scenario)
        if failure is not None:
            raise failure

    async def health(self) -> ProviderHealth:
        started = perf_counter()
        available = self.scenario not in {
            FakeScenario.TIMEOUT,
            FakeScenario.UNAVAILABLE,
            FakeScenario.AUTHENTICATION,
        }
        return ProviderHealth(
            available=available,
            latency_ms=(perf_counter() - started) * 1000,
            error_code=None if available else self.scenario.value,
        )
