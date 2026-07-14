from __future__ import annotations

import asyncio
import os

import pytest

from ai_lab.config import Settings
from ai_lab.metrics import consume_stream
from ai_lab.models import ChatRequest
from ai_lab.providers.ollama import OllamaProvider

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_LIVE_TESTS") != "1",
        reason="set RUN_LIVE_TESTS=1 to run real Ollama tests",
    ),
]


@pytest.mark.asyncio
async def test_real_ollama_stream() -> None:
    settings = Settings()
    provider = OllamaProvider(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        connect_timeout=settings.connect_timeout_seconds,
        read_timeout=settings.read_timeout_seconds,
        total_timeout=settings.total_timeout_seconds,
    )
    try:
        chunks = [
            chunk
            async for chunk in provider.stream(
                ChatRequest.from_prompt("只回答 OK", max_tokens=16)
            )
        ]
    finally:
        await provider.aclose()

    assert any(chunk.content_delta for chunk in chunks)
    assert all(chunk.provider == "qwen-local" for chunk in chunks)


@pytest.mark.asyncio
async def test_ten_real_ollama_requests_concurrently() -> None:
    settings = Settings()
    provider = OllamaProvider(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        connect_timeout=settings.connect_timeout_seconds,
        read_timeout=settings.read_timeout_seconds,
        total_timeout=settings.total_timeout_seconds,
    )
    try:
        results = await asyncio.gather(
            *(
                consume_stream(
                    provider,
                    ChatRequest.from_prompt(f"只回答数字 {index}", max_tokens=8),
                )
                for index in range(10)
            )
        )
    finally:
        await provider.aclose()

    assert all(result.success for result in results)
    assert all(result.output for result in results)
