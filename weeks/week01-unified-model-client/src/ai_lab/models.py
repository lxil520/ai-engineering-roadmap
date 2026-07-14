from __future__ import annotations

from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ChatRole = Literal["system", "user", "assistant", "tool"]


class ChatMessage(BaseModel):
    """A provider-neutral chat message."""

    model_config = ConfigDict(frozen=True)

    role: ChatRole
    content: str = Field(min_length=1)


class TokenUsage(BaseModel):
    """Token counts. None means that the provider did not report the value."""

    model_config = ConfigDict(frozen=True)

    prompt_tokens: int | None = Field(default=None, ge=0)
    completion_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def totals_are_consistent(self) -> TokenUsage:
        if (
            self.prompt_tokens is not None
            and self.completion_tokens is not None
            and self.total_tokens is not None
            and self.prompt_tokens + self.completion_tokens != self.total_tokens
        ):
            raise ValueError("total_tokens must equal prompt_tokens + completion_tokens")
        return self


class ChatRequest(BaseModel):
    """The request boundary accepted by every provider."""

    model_config = ConfigDict(frozen=True)

    messages: tuple[ChatMessage, ...]
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, gt=0)
    request_id: str = Field(default_factory=lambda: uuid4().hex, min_length=1)

    @field_validator("messages")
    @classmethod
    def messages_must_not_be_empty(
        cls, messages: tuple[ChatMessage, ...]
    ) -> tuple[ChatMessage, ...]:
        if not messages:
            raise ValueError("messages must not be empty")
        return messages

    @classmethod
    def from_prompt(
        cls,
        prompt: str,
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> ChatRequest:
        return cls(
            messages=(ChatMessage(role="user", content=prompt),),
            temperature=temperature,
            max_tokens=max_tokens,
        )


class ChatChunk(BaseModel):
    """One normalized event emitted by a streaming provider."""

    model_config = ConfigDict(frozen=True)

    request_id: str
    content_delta: str = ""
    finish_reason: str | None = None
    usage: TokenUsage | None = None
    provider: str
    model: str


class ProviderHealth(BaseModel):
    """A cheap, normalized provider health result."""

    model_config = ConfigDict(frozen=True)

    available: bool
    latency_ms: float = Field(ge=0)
    error_code: str | None = None
