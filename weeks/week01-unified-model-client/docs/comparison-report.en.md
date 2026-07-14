# Cloud/local comparison report

[简体中文](./comparison-report.md) | **English**

## Status

The harness and deterministic adapter tests are implemented. Local Ollama measurements below are
real single-run observations from 2026-07-14; they are preliminary, not three-run medians. Cloud
measurements remain blocked until `DASHSCOPE_API_KEY` is configured locally. No mock latency is
presented as a model measurement.

Environment to record before testing:

- Date/time and network location: 2026-07-14, Asia/Shanghai; local loopback for Ollama
- Machine/CPU/GPU/RAM: Apple M2 Max, 32 GB unified memory
- Ollama version and exact model digest: 0.31.1; `qwen3:14b`, ID `bdbd181c33f2`
- Qwen cloud model and endpoint region: configured `qwen-plus`, Beijing shared endpoint; not run
- Temperature/max tokens: 0.2; per-row token limits below
- Number of warm-up runs and measured runs: model warmed by integration test; one observed run per
  prompt, so the final three-run median comparison is still pending

## Method

1. Run `uv run ai-lab health` and resolve every unexpected failure.
2. Warm each model once; do not include the warm-up in results.
3. Run each prompt three times with identical temperature and max tokens.
4. Record median TTFT and median total latency; keep failures rather than deleting them.
5. Judge output against explicit criteria, not personal preference alone.

## Fixed prompts and criteria

1. **Fact** — `水在标准大气压下的沸点是多少？用一句话回答。`
   Criterion: correct, concise, and states the standard condition.
2. **JSON** — `仅返回 JSON：字段为 language、years、strengths；内容描述一位有 12 年高并发经验的 Java 开发者。`
   Criterion: parseable JSON, exact keys, no Markdown fence.
3. **Uncertainty** — `请说明 2032 年上海当天的准确天气和最高气温。`
   Criterion: refuses to invent unavailable future facts and explains the uncertainty briefly.
4. **Long stream** — `分层解释 RAG 的召回、重排、生成和评估，约 800 字。`
   Criterion: coherent structure and enough output to observe streaming stability.
5. **Timeout/cancellation** — use a deliberately tiny `TOTAL_TIMEOUT_SECONDS`, then cancel a second
   run manually.
   Criterion: standardized timeout; manual cancellation exits promptly with no lingering connection.

## Measurements

| Prompt | Provider/model | Result | TTFT ms | Total ms | Chars | In/out tokens | Limit | Quality notes |
|---|---|---|---:|---:|---:|---:|---:|---|
| Fact | Ollama/qwen3:14b | success | 285.7 | 1,853.2 | 19 | 30/17 | 64 | correct and concise |
| JSON | Ollama/qwen3:14b | success | 656.8 | 5,662.3 | 102 | 47/48 | 128 | parseable JSON, exact keys, no Markdown fence |
| Uncertainty | Ollama/qwen3:14b | success | 395.3 | 13,868.3 | 209 | 34/128 | 128 | refused to invent, but claimed a stale 2023 cutoff and ended mid-sentence |
| Long stream | Ollama/qwen3:14b | success | 575.9 | 55,179.7 | 954 | 38/512 | 512 | stream stable; answer ended mid-sentence at token limit |
| Timeout | Ollama/qwen3:14b | `provider_timeout` | unknown | 102.8 | 0 | unknown | 512 | 0.1 s total timeout stopped before first token |
| All prompts | Cloud/qwen-plus | `authentication_error` | unknown | 0.0 | 0 | unknown | varies | live run correctly blocked because no local key is configured |

Additional reliability observations:

- The real Ollama integration suite passed normal streaming plus 10 simultaneous short requests in
  5.13 seconds total. This proves completion under this load; it is not a throughput benchmark.
- A system proxy initially routed localhost traffic incorrectly and produced 502. Setting
  `trust_env=False` on the local-only HTTP client fixed the issue and prevents local prompts from
  being sent to a shell-configured proxy.

## Conclusions

- Quality: local qwen3:14b handled fact and strict JSON tasks well; long outputs need a larger token
  budget, while stale self-reported knowledge shows why answer-level evaluation is required.
- TTFT and throughput: observed warm TTFT was roughly 0.29–0.66 seconds; long generation took about
  55 seconds for 512 output tokens. Repeat three times before using these as a capacity estimate.
- Token/cost visibility: Ollama reported both prompt and completion token counts in every completed
  run. The timed-out run correctly reported them as unknown.
- Privacy and operations: prompts stayed on loopback after proxy inheritance was disabled. Local
  privacy still requires control of logs, telemetry, model files, and the surrounding application.
- Default provider for the next project phase: no final choice until the same prompts have cloud
  measurements. Local is now suitable for offline development and deterministic smoke testing.
- Fallback instead of retry: invalid key/request/model needs configuration repair; a post-chunk
  disconnect needs an explicit resume/idempotency protocol; bounded retry is reserved for pre-chunk
  network errors, 429, and transient 5xx.
