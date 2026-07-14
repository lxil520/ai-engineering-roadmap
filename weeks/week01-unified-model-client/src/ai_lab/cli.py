from __future__ import annotations

import asyncio
from collections.abc import Callable

import typer
from rich.console import Console
from rich.table import Table

from ai_lab.config import Settings, get_settings
from ai_lab.metrics import StreamResult, consume_stream
from ai_lab.models import ChatRequest
from ai_lab.providers.base import ChatProvider, close_provider
from ai_lab.providers.fake import FakeProvider
from ai_lab.providers.ollama import OllamaProvider
from ai_lab.providers.qwen_cloud import QwenCloudProvider

app = typer.Typer(no_args_is_help=True, help="Provider-neutral streaming model client")
console = Console()


def _provider_factories(settings: Settings) -> dict[str, Callable[[], ChatProvider]]:
    return {
        "qwen-cloud": lambda: QwenCloudProvider(
            api_key=settings.api_key_value(),
            base_url=settings.qwen_base_url,
            model=settings.qwen_model,
            connect_timeout=settings.connect_timeout_seconds,
            read_timeout=settings.read_timeout_seconds,
            total_timeout=settings.total_timeout_seconds,
            retry_attempts=settings.retry_attempts,
            retry_min_seconds=settings.retry_min_seconds,
            retry_max_seconds=settings.retry_max_seconds,
        ),
        "qwen-local": lambda: OllamaProvider(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            connect_timeout=settings.connect_timeout_seconds,
            read_timeout=settings.read_timeout_seconds,
            total_timeout=settings.total_timeout_seconds,
        ),
        "fake": FakeProvider,
    }


def _create_provider(name: str, settings: Settings) -> ChatProvider:
    factory = _provider_factories(settings).get(name)
    if factory is None:
        valid = ", ".join(sorted(_provider_factories(settings)))
        raise typer.BadParameter(f"Unknown provider '{name}'. Choose one of: {valid}")
    return factory()


def _optional_number(value: int | float | None) -> str:
    if value is None:
        return "unknown"
    return f"{value:.1f}" if isinstance(value, float) else str(value)


def _results_table(results: list[StreamResult]) -> Table:
    table = Table(title="Model comparison")
    for column in (
        "Provider",
        "Model",
        "TTFT ms",
        "Total ms",
        "Chars",
        "Input tokens",
        "Output tokens",
        "Result",
    ):
        table.add_column(column)
    for result in results:
        table.add_row(
            result.provider,
            result.model,
            _optional_number(result.ttft_ms),
            _optional_number(result.total_latency_ms),
            str(result.output_chars),
            _optional_number(result.usage.prompt_tokens if result.usage else None),
            _optional_number(result.usage.completion_tokens if result.usage else None),
            "success" if result.success else (result.error_code or "failed"),
        )
    return table


async def _chat(provider_name: str, prompt: str, temperature: float, max_tokens: int) -> int:
    provider = _create_provider(provider_name, get_settings())
    request = ChatRequest.from_prompt(prompt, temperature=temperature, max_tokens=max_tokens)
    try:
        result = await consume_stream(
            provider,
            request,
            on_text=lambda text: console.print(text, end="", markup=False, highlight=False),
        )
        console.print()
        console.print(_results_table([result]))
        return 0 if result.success else 1
    finally:
        await close_provider(provider)


@app.command()
def chat(
    provider: str = typer.Option(..., help="qwen-cloud, qwen-local, or fake"),
    prompt: str = typer.Option(..., help="Prompt text; it is never logged"),
    temperature: float = typer.Option(0.2, min=0.0, max=2.0),
    max_tokens: int = typer.Option(1024, min=1),
) -> None:
    """Stream one answer and print normalized measurements."""

    raise typer.Exit(asyncio.run(_chat(provider, prompt, temperature, max_tokens)))


async def _compare(prompt: str, temperature: float, max_tokens: int) -> list[StreamResult]:
    settings = get_settings()
    request = ChatRequest.from_prompt(prompt, temperature=temperature, max_tokens=max_tokens)
    results: list[StreamResult] = []
    for name in ("qwen-cloud", "qwen-local"):
        provider = _create_provider(name, settings)
        try:
            results.append(await consume_stream(provider, request))
        finally:
            await close_provider(provider)
    return results


@app.command()
def compare(
    prompt: str = typer.Option(..., help="The same prompt is sent to both providers"),
    temperature: float = typer.Option(0.2, min=0.0, max=2.0),
    max_tokens: int = typer.Option(1024, min=1),
) -> None:
    """Compare cloud and local providers sequentially under the same request settings."""

    console.print(_results_table(asyncio.run(_compare(prompt, temperature, max_tokens))))


async def _health() -> list[tuple[str, str, bool, float, str | None]]:
    settings = get_settings()
    providers = [_create_provider(name, settings) for name in ("qwen-cloud", "qwen-local")]
    try:
        health_results = await asyncio.gather(*(provider.health() for provider in providers))
        return [
            (
                provider.provider_name,
                provider.model,
                health.available,
                health.latency_ms,
                health.error_code,
            )
            for provider, health in zip(providers, health_results, strict=True)
        ]
    finally:
        await asyncio.gather(*(close_provider(provider) for provider in providers))


@app.command()
def health() -> None:
    """Check credentials/service reachability and local model availability."""

    table = Table(title="Provider health")
    for column in ("Provider", "Model", "Available", "Latency ms", "Error"):
        table.add_column(column)
    for provider, model, available, latency_ms, error_code in asyncio.run(_health()):
        table.add_row(
            provider,
            model,
            "yes" if available else "no",
            f"{latency_ms:.1f}",
            error_code or "-",
        )
    console.print(table)


if __name__ == "__main__":
    app()
