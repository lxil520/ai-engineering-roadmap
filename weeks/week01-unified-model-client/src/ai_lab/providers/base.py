from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol, runtime_checkable

from ai_lab.models import ChatChunk, ChatRequest, ProviderHealth


@runtime_checkable
class ChatProvider(Protocol):
    """Stable boundary between business code and model vendors."""

    provider_name: str
    model: str

    def stream(self, request: ChatRequest) -> AsyncIterator[ChatChunk]: ...

    async def health(self) -> ProviderHealth: ...


@runtime_checkable
class ClosableProvider(Protocol):
    async def aclose(self) -> None: ...


async def close_provider(provider: ChatProvider) -> None:
    if isinstance(provider, ClosableProvider):
        await provider.aclose()
