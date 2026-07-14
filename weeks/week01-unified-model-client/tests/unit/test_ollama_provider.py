from __future__ import annotations

import httpx
import pytest
import respx

from ai_lab.errors import InvalidRequestError, MalformedResponseError, ProviderUnavailableError
from ai_lab.models import ChatRequest
from ai_lab.providers.ollama import OllamaProvider

BASE_URL = "http://ollama.test"


def make_provider() -> OllamaProvider:
    return OllamaProvider(base_url=BASE_URL, model="qwen3:14b", total_timeout=1)


@respx.mock
@pytest.mark.asyncio
async def test_normalizes_stream_and_usage() -> None:
    body = (
        b'{"model":"qwen3:14b","message":{"role":"assistant","content":"ni"},'
        b'"done":false}\n'
        b'{"model":"qwen3:14b","message":{"role":"assistant","content":"hao"},'
        b'"done":true,"done_reason":"stop","prompt_eval_count":3,"eval_count":2}\n'
    )
    respx.post(f"{BASE_URL}/api/chat").mock(return_value=httpx.Response(200, content=body))
    provider = make_provider()
    try:
        chunks = [chunk async for chunk in provider.stream(ChatRequest.from_prompt("hello"))]
    finally:
        await provider.aclose()

    assert "".join(chunk.content_delta for chunk in chunks) == "nihao"
    assert all(chunk.provider == "qwen-local" for chunk in chunks)
    assert chunks[-1].usage is not None
    assert chunks[-1].usage.total_tokens == 5


@respx.mock
@pytest.mark.asyncio
async def test_model_not_found_is_invalid_request() -> None:
    respx.post(f"{BASE_URL}/api/chat").mock(return_value=httpx.Response(404))
    provider = make_provider()
    try:
        with pytest.raises(InvalidRequestError):
            async for _ in provider.stream(ChatRequest.from_prompt("hello")):
                pass
    finally:
        await provider.aclose()


@respx.mock
@pytest.mark.asyncio
async def test_connection_error_is_unavailable() -> None:
    respx.post(f"{BASE_URL}/api/chat").mock(side_effect=httpx.ConnectError("offline"))
    provider = make_provider()
    try:
        with pytest.raises(ProviderUnavailableError):
            async for _ in provider.stream(ChatRequest.from_prompt("hello")):
                pass
    finally:
        await provider.aclose()


@respx.mock
@pytest.mark.asyncio
async def test_server_error_is_unavailable() -> None:
    respx.post(f"{BASE_URL}/api/chat").mock(return_value=httpx.Response(500))
    provider = make_provider()
    try:
        with pytest.raises(ProviderUnavailableError):
            async for _ in provider.stream(ChatRequest.from_prompt("hello")):
                pass
    finally:
        await provider.aclose()


@respx.mock
@pytest.mark.asyncio
async def test_invalid_json_is_malformed_response() -> None:
    respx.post(f"{BASE_URL}/api/chat").mock(
        return_value=httpx.Response(200, content=b"not-json\n")
    )
    provider = make_provider()
    try:
        with pytest.raises(MalformedResponseError):
            async for _ in provider.stream(ChatRequest.from_prompt("hello")):
                pass
    finally:
        await provider.aclose()


@respx.mock
@pytest.mark.asyncio
async def test_health_requires_configured_model() -> None:
    route = respx.get(f"{BASE_URL}/api/tags")
    route.mock(
        return_value=httpx.Response(
            200,
            json={"models": [{"name": "llama3:8b"}, {"name": "qwen3:14b"}]},
        )
    )
    provider = make_provider()
    try:
        health = await provider.health()
    finally:
        await provider.aclose()

    assert health.available is True
    assert health.error_code is None
