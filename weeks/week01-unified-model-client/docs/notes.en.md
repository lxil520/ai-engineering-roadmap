# Week 01 knowledge notes

[简体中文](./notes.md) | **English**

## Python concepts mapped to Java

| Python | Familiar Java analogy | Important difference |
|---|---|---|
| Pydantic `BaseModel` | validated immutable DTO/record | validation happens at the runtime boundary and produces structured errors |
| `Protocol` | structural interface | a class conforms by shape; it need not declare `implements` |
| `async def` | a method returning `CompletionStage` | calling it creates a coroutine; work proceeds only when awaited/scheduled |
| `AsyncIterator` + `yield` | a cold-ish asynchronous stream | it provides pull-based iteration, but no Reactive Streams demand count |
| `async with` | `try-with-resources` | enter/exit can await network cleanup |
| `raise X(...) from exc` | exception with a cause | preserves the diagnostic chain while exposing a stable outer error |

### Async generators versus Java Reactive Streams

Both model incremental asynchronous values and allow cancellation to propagate. An async generator
is consumed with `async for`; each next item is requested by awaiting `__anext__`, so it naturally
avoids an unbounded synchronous push. It does not implement the Reactive Streams protocol: there is
no `Subscription.request(n)`, standardized multi-subscriber behavior, operator graph, or built-in
scheduler model. Treat it as a simple single-consumer stream boundary, not as a Python spelling of
`Flux`.

## Timeouts

- Connection timeout bounds DNS/TCP/TLS establishment. It catches a service that cannot be reached.
- Read timeout bounds inactivity while waiting for the next bytes. It catches a stalled stream.
- Total timeout bounds the whole logical request, including retries and a stream that keeps sending
  occasional bytes forever.

They are separate because a five-second connection budget and a two-minute generation budget solve
different failure modes. Increasing one should not silently weaken the others.

## Retry policy

- `401/403`: credentials or authorization are wrong. Repeating the same request cannot repair them
  and can worsen lockout/noise.
- `400/404/422`: request or model configuration is wrong. Repair configuration; do not retry.
- `429`: capacity/quota is temporarily unavailable. Bounded exponential backoff with jitter may
  succeed and prevents synchronized retry storms.
- Network failures and selected `5xx`: usually transient, so bounded retry is reasonable.
- Mid-stream failure: do not retry automatically after any chunk reached the caller, because the
  caller would receive a duplicated prefix. Resume requires an explicit application protocol.

## Why the boundaries matter

`FakeProvider` makes latency, 429, 500, malformed data, mid-stream failure, and cancellation
deterministic. That keeps unit tests fast, free of API cost, independent of credentials, and able to
exercise failures that are hard to trigger safely against production services.

Vendor SDK types stop in adapter modules because allowing them into business code turns a provider
swap into a cross-cutting rewrite. It also makes errors, metrics, tests, and security behavior vary
by vendor. The normalized boundary is deliberately smaller than either provider API.

## Cloud versus local

| Dimension | Cloud Qwen | Local Qwen via Ollama |
|---|---|---|
| Quality | usually stronger/current hosted model choices | constrained by downloaded model and quantization |
| Latency | network plus shared service; high throughput can scale | no WAN; TTFT and throughput depend on local memory/compute |
| Cost | metered tokens and possible rate limits | hardware, electricity, operations, and capacity are the costs |
| Privacy | data crosses the machine and follows the cloud contract | prompts can remain on the machine if the surrounding system is local |
| Operations | provider runs inference infrastructure | you own model files, upgrades, capacity, monitoring, and failures |

## Review checklist

- DTO defaults contain no mutable list/dict shared across requests.
- `None` means “provider did not report it”; it is not silently rewritten to zero.
- Ollama uses `httpx.AsyncClient`; no blocking HTTP call runs on the event loop.
- The local Ollama client ignores shell proxy variables so localhost prompts cannot be routed to a
  proxy accidentally.
- `CancelledError` is re-raised, not standardized or swallowed.
- errors shown to callers contain neither API keys nor full prompts.
- provider-specific SDK objects do not appear in `metrics.py` or CLI command logic.

## Oral review questions

Answer without opening the sections above:

1. Why is `AsyncIterator` not equivalent to Reactor `Flux` even though both stream values?
2. Why must 401 not be retried while 429 sometimes should be?
3. Give one concrete incident detected by each of connection, read, and total timeout.
4. What does Fake Provider test that an HTTP mock alone does not express as clearly?
5. What change cost appears if an OpenAI SDK chunk type enters the business layer?
6. For a confidential, bursty workload, which cloud/local trade-offs need measurement before a
   decision?

## Hands-on task owned by the learner

Add `FakeScenario.EMPTY_STREAM`. It should emit a final chunk with usage but no content. Add a test
showing `success=True`, `output=""`, `output_chars=0`, and `ttft_ms is None`. This deliberately small
change checks Enum use, async generators, normalized chunks, and metrics without copying a provider.
