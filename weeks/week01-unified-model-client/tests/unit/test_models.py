from __future__ import annotations

import pytest
from pydantic import ValidationError

from ai_lab.models import ChatMessage, ChatRequest, TokenUsage


def test_request_is_immutable_and_has_unique_request_id() -> None:
    first = ChatRequest.from_prompt("hello")
    second = ChatRequest.from_prompt("hello")

    assert first.request_id != second.request_id
    with pytest.raises(ValidationError):
        first.max_tokens = 2  # type: ignore[misc]


def test_request_rejects_empty_messages_and_invalid_limits() -> None:
    with pytest.raises(ValidationError):
        ChatRequest(messages=())
    with pytest.raises(ValidationError):
        ChatRequest(messages=(ChatMessage(role="user", content="x"),), max_tokens=0)
    with pytest.raises(ValidationError):
        ChatRequest(messages=(ChatMessage(role="user", content="x"),), temperature=3)


def test_usage_rejects_inconsistent_total() -> None:
    with pytest.raises(ValidationError):
        TokenUsage(prompt_tokens=2, completion_tokens=3, total_tokens=6)
