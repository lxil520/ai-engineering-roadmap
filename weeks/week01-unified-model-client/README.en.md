# AI Engineering Roadmap — Week 1

[简体中文](./README.md) | **English**

This project is a provider-neutral, asynchronous streaming chat client. It keeps OpenAI SDK and
Ollama response types inside adapters so that application code only sees `ChatRequest`,
`ChatChunk`, `ProviderHealth`, and standardized exceptions.

## 1. Bootstrap

The project requires Python 3.12 and uses `uv` for dependency and virtual-environment management.

```bash
cd weeks/week01-unified-model-client
uv sync
cp .env.example .env
```

Edit `.env` locally and set `DASHSCOPE_API_KEY`. Never paste the key into chat, source files,
shell history, reports, or Git. `.env` is ignored; `.env.example` intentionally contains no key.

The default Qwen endpoint is Alibaba Model Studio's region-wide compatibility endpoint. Alibaba
currently recommends a workspace-specific URL for new workspaces, so override `QWEN_BASE_URL`
when your console provides one. `QWEN_MODEL` is also configuration rather than business code.

Install the local model separately:

```bash
ollama pull qwen3:14b
```

## 2. Run

```bash
uv run ai-lab chat --provider fake --prompt "hello"
uv run ai-lab chat --provider qwen-cloud --prompt "用一句话解释幂等性"
uv run ai-lab chat --provider qwen-local --prompt "用一句话解释幂等性"
uv run ai-lab compare --prompt "用一句话解释幂等性"
uv run ai-lab health
```

Cloud health performs a one-token completion so it verifies the configured key, endpoint, and
model rather than merely checking DNS. It therefore has a tiny billable cost; do not use this CLI
command as a high-frequency production liveness probe.

`compare` executes providers sequentially so that two models do not contend for local compute. It
reports provider/model, time to first token (TTFT), total latency, output characters, token counts,
and standardized result. A missing provider token count is displayed as `unknown`, never guessed.

## 3. Verify

Default tests make no real provider request. OpenAI-compatible HTTP and Ollama HTTP are intercepted
with `respx`; deterministic behavior and failure injection use `FakeProvider`.

```bash
uv run ruff check .
uv run mypy src
uv run pytest
```

Real integrations are opt-in:

```bash
RUN_LIVE_TESTS=1 uv run pytest -m integration
```

The cloud test additionally requires `DASHSCOPE_API_KEY`. The local test requires Ollama to be
running and `OLLAMA_MODEL` to exist.

## 4. Design boundaries

- `models.py` owns immutable provider-neutral DTOs.
- `providers/base.py` is the stable application port.
- `qwen_cloud.py` and `ollama.py` are vendor adapters.
- `fake.py` is deterministic failure injection, not a toy replacement for tests.
- `metrics.py` consumes any `ChatProvider` without vendor-specific branches.
- `cli.py` maps configuration names to providers only at the composition root.

Qwen retries only retryable failures occurring before the first emitted chunk. Retrying after
partial output would duplicate text and corrupt the logical response. Cancellation is never
converted into a provider failure; it propagates while the stream context closes its connection.

## 5. Week 1 learning checkpoint

Before counting the week complete, implement one small change yourself (for example a
`FakeScenario.EMPTY_STREAM` case), add its test, and explain the six review questions in
`docs/notes.en.md` without reading the answer key first.
