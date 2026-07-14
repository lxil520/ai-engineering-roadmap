from __future__ import annotations

import asyncio
import json

import httpx
import pytest
import respx

from ai_lab.errors import AuthenticationError, MalformedResponseError, ProviderTimeoutError
from ai_lab.models import ChatRequest
from ai_lab.providers.qwen_cloud import QwenCloudProvider

BASE_URL = "https://dashscope.test/v1"
CHAT_URL = f"{BASE_URL}/chat/completions"


def sse_response(events: list[dict[str, object]]) -> httpx.Response:
    body = "".join(f"data: {json.dumps(event)}\n\n" for event in events)
    body += "data: [DONE]\n\n"
    return httpx.Response(200, content=body, headers={"content-type": "text/event-stream"})


def normal_events() -> list[dict[str, object]]:
    return [
        {
            "id": "one",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": "qwen-plus",
            "choices": [
                {"index": 0, "delta": {"content": "hello"}, "finish_reason": None}
            ],
        },
        {
            "id": "one",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": "qwen-plus",
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3},
        },
    ]


def make_provider() -> QwenCloudProvider:
    return QwenCloudProvider(
        api_key="test-key",
        base_url=BASE_URL,
        model="qwen-plus",
        total_timeout=2,
        retry_attempts=2,
        retry_min_seconds=0,
        retry_max_seconds=0,
    )


@respx.mock
@pytest.mark.asyncio
async def test_normalizes_openai_compatible_stream_and_sends_request_id() -> None:
    route = respx.post(CHAT_URL).mock(return_value=sse_response(normal_events()))
    provider = make_provider()
    request = ChatRequest.from_prompt("hello")
    try:
        chunks = [chunk async for chunk in provider.stream(request)]
    finally:
        await provider.aclose()

    assert "".join(chunk.content_delta for chunk in chunks) == "hello"
    assert chunks[-1].usage is not None
    assert chunks[-1].usage.total_tokens == 3
    assert route.calls[0].request.headers["X-Request-ID"] == request.request_id


@respx.mock
@pytest.mark.asyncio
async def test_retries_429_before_first_chunk() -> None:
    route = respx.post(CHAT_URL).mock(
        side_effect=[
            httpx.Response(429, json={"error": {"message": "slow down", "type": "rate"}}),
            sse_response(normal_events()),
        ]
    )
    provider = make_provider()
    try:
        chunks = [chunk async for chunk in provider.stream(ChatRequest.from_prompt("hello"))]
    finally:
        await provider.aclose()

    assert route.call_count == 2
    assert chunks[0].content_delta == "hello"


@respx.mock
@pytest.mark.asyncio
async def test_retries_server_error_before_first_chunk() -> None:
    route = respx.post(CHAT_URL).mock(
        side_effect=[
            httpx.Response(
                500,
                json={"error": {"message": "temporary", "type": "server_error"}},
            ),
            sse_response(normal_events()),
        ]
    )
    provider = make_provider()
    try:
        chunks = [chunk async for chunk in provider.stream(ChatRequest.from_prompt("hello"))]
    finally:
        await provider.aclose()

    assert route.call_count == 2
    assert chunks[0].content_delta == "hello"


@respx.mock
@pytest.mark.asyncio
async def test_does_not_retry_authentication_failure() -> None:
    route = respx.post(CHAT_URL).mock(
        return_value=httpx.Response(
            401, json={"error": {"message": "bad key", "type": "authentication_error"}}
        )
    )
    provider = make_provider()
    try:
        with pytest.raises(AuthenticationError):
            async for _ in provider.stream(ChatRequest.from_prompt("hello")):
                pass
    finally:
        await provider.aclose()

    assert route.call_count == 1


@respx.mock
@pytest.mark.asyncio
async def test_non_text_delta_is_malformed_response() -> None:
    events = normal_events()
    choices = events[0]["choices"]
    assert isinstance(choices, list)
    choices[0] = {"index": 0, "delta": {"content": 42}, "finish_reason": None}
    respx.post(CHAT_URL).mock(return_value=sse_response(events))
    provider = make_provider()
    try:
        with pytest.raises(MalformedResponseError):
            async for _ in provider.stream(ChatRequest.from_prompt("hello")):
                pass
    finally:
        await provider.aclose()


@pytest.mark.asyncio
async def test_missing_api_key_is_standardized_authentication_error() -> None:
    provider = QwenCloudProvider(
        api_key=None,
        base_url=BASE_URL,
        model="qwen-plus",
    )

    with pytest.raises(AuthenticationError):
        async for _ in provider.stream(ChatRequest.from_prompt("hello")):
            pass

    health = await provider.health()
    assert health.available is False
    assert health.error_code == AuthenticationError.code


@respx.mock
@pytest.mark.asyncio
async def test_total_timeout_covers_wait_for_first_chunk() -> None:
    async def slow_response(_: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.05)
        return sse_response(normal_events())

    respx.post(CHAT_URL).mock(side_effect=slow_response)
    provider = QwenCloudProvider(
        api_key="test-key",
        base_url=BASE_URL,
        model="qwen-plus",
        total_timeout=0.01,
        retry_attempts=1,
    )
    try:
        with pytest.raises(ProviderTimeoutError):
            async for _ in provider.stream(ChatRequest.from_prompt("hello")):
                pass
    finally:
        await provider.aclose()


@respx.mock
@pytest.mark.asyncio
async def test_health_uses_minimal_completion() -> None:
    route = respx.post(CHAT_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "id": "health",
                "object": "chat.completion",
                "created": 1,
                "model": "qwen-plus",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "ok"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )
    )
    provider = make_provider()
    try:
        health = await provider.health()
    finally:
        await provider.aclose()

    assert health.available is True
    request_json = json.loads(route.calls[0].request.content)
    assert request_json["max_tokens"] == 1
