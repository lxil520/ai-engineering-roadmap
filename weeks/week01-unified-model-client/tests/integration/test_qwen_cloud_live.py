from __future__ import annotations

import os

import pytest

from ai_lab.config import Settings
from ai_lab.models import ChatRequest
from ai_lab.providers.qwen_cloud import QwenCloudProvider

live_settings = Settings()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_LIVE_TESTS") != "1" or live_settings.api_key_value() is None,
        reason="set RUN_LIVE_TESTS=1 and DASHSCOPE_API_KEY to run real Qwen tests",
    ),
]


@pytest.mark.asyncio
async def test_real_qwen_stream() -> None:
    settings = Settings()
    provider = QwenCloudProvider(
        api_key=settings.api_key_value(),
        base_url=settings.qwen_base_url,
        model=settings.qwen_model,
        connect_timeout=settings.connect_timeout_seconds,
        read_timeout=settings.read_timeout_seconds,
        total_timeout=settings.total_timeout_seconds,
        retry_attempts=settings.retry_attempts,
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
    assert all(chunk.provider == "qwen-cloud" for chunk in chunks)
