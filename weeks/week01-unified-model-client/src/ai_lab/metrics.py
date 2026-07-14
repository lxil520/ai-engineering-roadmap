from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from time import perf_counter

from ai_lab.errors import AiLabError
from ai_lab.models import ChatRequest, TokenUsage
from ai_lab.providers.base import ChatProvider


@dataclass(frozen=True, slots=True)
class StreamResult:
    provider: str
    model: str
    output: str
    ttft_ms: float | None
    total_latency_ms: float
    output_chars: int
    usage: TokenUsage | None
    success: bool
    error_code: str | None = None


async def consume_stream(
    provider: ChatProvider,
    request: ChatRequest,
    *,
    on_text: Callable[[str], None] | None = None,
) -> StreamResult:
    """Consume one provider stream while collecting provider-neutral measurements."""

    started = perf_counter()
    first_token_at: float | None = None
    output_parts: list[str] = []
    usage: TokenUsage | None = None
    model = provider.model

    try:
        async for chunk in provider.stream(request):
            model = chunk.model
            if chunk.content_delta:
                if first_token_at is None:
                    first_token_at = perf_counter()
                output_parts.append(chunk.content_delta)
                if on_text is not None:
                    on_text(chunk.content_delta)
            if chunk.usage is not None:
                usage = chunk.usage
        success = True
        error_code = None
    except AiLabError as exc:
        success = False
        error_code = exc.code

    finished = perf_counter()
    output = "".join(output_parts)
    return StreamResult(
        provider=provider.provider_name,
        model=model,
        output=output,
        ttft_ms=(first_token_at - started) * 1000 if first_token_at is not None else None,
        total_latency_ms=(finished - started) * 1000,
        output_chars=len(output),
        usage=usage,
        success=success,
        error_code=error_code,
    )
