from __future__ import annotations

import asyncio

import pytest

from ai_lab.errors import (
    AuthenticationError,
    InvalidRequestError,
    MalformedResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    RateLimitError,
)
from ai_lab.metrics import consume_stream
from ai_lab.models import ChatRequest
from ai_lab.providers.fake import FakeProvider, FakeScenario


@pytest.mark.asyncio
async def test_normal_stream_and_metrics() -> None:
    provider = FakeProvider(chunks=("a", "b"))

    result = await consume_stream(provider, ChatRequest.from_prompt("hello"))

    assert result.success is True
    assert result.output == "ab"
    assert result.output_chars == 2
    assert result.ttft_ms is not None
    assert result.usage is not None
    assert result.usage.total_tokens == 7
    assert provider.closed_streams == 1


@pytest.mark.parametrize(
    ("scenario", "error_type"),
    [
        (FakeScenario.TIMEOUT, ProviderTimeoutError),
        (FakeScenario.RATE_LIMIT, RateLimitError),
        (FakeScenario.UNAVAILABLE, ProviderUnavailableError),
        (FakeScenario.MALFORMED, MalformedResponseError),
        (FakeScenario.AUTHENTICATION, AuthenticationError),
        (FakeScenario.INVALID_REQUEST, InvalidRequestError),
    ],
)
@pytest.mark.asyncio
async def test_controlled_pre_stream_failures(
    scenario: FakeScenario, error_type: type[Exception]
) -> None:
    provider = FakeProvider(scenario=scenario)

    with pytest.raises(error_type):
        async for _ in provider.stream(ChatRequest.from_prompt("hello")):
            pass


@pytest.mark.asyncio
async def test_mid_stream_disconnect_preserves_emitted_text_and_standardizes_error() -> None:
    provider = FakeProvider(
        scenario=FakeScenario.MID_STREAM_DISCONNECT,
        chunks=("already-emitted", "never-emitted"),
    )

    result = await consume_stream(provider, ChatRequest.from_prompt("hello"))

    assert result.success is False
    assert result.error_code == ProviderUnavailableError.code
    assert result.output == "already-emitted"


@pytest.mark.asyncio
async def test_cancellation_closes_async_generator() -> None:
    provider = FakeProvider(first_token_delay=10)
    request = ChatRequest.from_prompt("hello")
    task = asyncio.create_task(consume_stream(provider, request))
    await asyncio.sleep(0)

    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert provider.active_streams == 0
    assert provider.closed_streams == 1


@pytest.mark.asyncio
async def test_ten_concurrent_requests_are_independent() -> None:
    provider = FakeProvider(chunks=("ok",), chunk_delay=0.001)

    results = await asyncio.gather(
        *(consume_stream(provider, ChatRequest.from_prompt(str(index))) for index in range(10))
    )

    assert all(result.success and result.output == "ok" for result in results)
    assert provider.active_streams == 0
    assert provider.closed_streams == 10
