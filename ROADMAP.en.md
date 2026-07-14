# 16-Week AI Engineering Roadmap

[简体中文](./ROADMAP.md) | **English**

## Success criteria

By the end of Week 16, the learner should be able to independently design, implement, and explain a production-grade AI application with replaceable models, hybrid-retrieval RAG, tool use, evaluation and observability, concurrency controls, security boundaries, and a deployable runtime—not merely run framework demos.

The suggested investment is 10–12 hours per week. Every week must leave runnable code, automated tests, experiment data, knowledge notes, and a retrospective. AI-generated code that the learner cannot explain does not count as a deliverable.

## Weekly plan

| Week | Topic | Core question | Main deliverable |
|---|---|---|---|
| 01 | Unified model client | How can cloud/local differences be isolated while streaming, timeouts, retries, and cancellation remain correct? | Async Python client, Fake/Qwen/Ollama providers, tests, comparison report |
| 02 | Model APIs and structured output | How do tokens, context windows, sampling, roles, and JSON output affect reliability? | Prompt experiments, schema validation, failure corpus, cost log |
| 03 | Embeddings and semantic retrieval | How do similarity, dimensions, normalization, and chunking affect recall? | Embedding pipeline, exact-search baseline, labeled query set |
| 04 | Hybrid retrieval and vector storage | How should full text, vectors, filters, and fusion be combined, and how should storage be selected? | PostgreSQL FTS + pgvector baseline and a small benchmark against a specialized option such as Qdrant |
| 05 | RAG ingestion | How should parsing, chunking, metadata, deduplication, versioning, and incremental updates work? | Replayable ingestion pipeline, data-quality report, failure recovery |
| 06 | RAG retrieval, reranking, and evaluation | How can retrieval and answer improvements be proven? | Multi-path retrieval, reranker, offline evaluation set and metrics |
| 07 | Production RAG service | How should citations, sessions, streaming, idempotency, and degradation be handled? | Deployable RAG API, contract tests, load and failure experiments |
| 08 | Java and Spring AI integration | How can AI capabilities enter a Java production system without leaking framework boundaries? | Spring Boot/Spring AI adapter, cross-language contract and integration tests |
| 09 | Tool calling and MCP | How can a model call external systems with validated arguments, permissions, and results? | Tool-calling service, MCP experiment, audit and authorization boundaries |
| 10 | Agent workflows | When is an agent justified, and how are state, loops, retries, and human approval controlled? | LangGraph state machine, recovery, budgets, stop conditions |
| 11 | Model gateway and routing | How are multi-model protocols, routing, quotas, accounting, and failover governed? | new-api-style gateway experiment, routing policy, usage/cost dashboard |
| 12 | Evaluation and observability | How are prompts, retrieval, generation, latency, tokens, and feedback correlated? | Traces, metrics, structured logs, regression evaluation pipeline |
| 13 | Concurrency and cost controls | How should backpressure, caching, batching, isolation, limits, and capacity be designed? | Load report, cache policy, circuit breaking, cost model |
| 14 | Local inference and operations | How are model services containerized, monitored, scaled, and upgraded? | Ollama/vLLM comparison, container deployment, SLO and runbook |
| 15 | Security, privacy, and guardrails | How are prompt injection, data leakage, tool abuse, and supply-chain risks mitigated? | Threat model, red-team cases, input/output and permission guardrails |
| 16 | Capstone and interview narrative | How is the work turned into a verifiable, demonstrable, explainable engineering portfolio? | End-to-end system, architecture docs, demo, retrospective, interview bank |

## Phase gates

- Weeks 1–4: explain and implement model/retrieval boundaries without orchestration frameworks hiding the protocols.
- Weeks 5–8: deliver a RAG service with data quality, evaluation evidence, and a clear Java integration boundary.
- Weeks 9–12: control tool/agent risks and close the gateway, evaluation, and observability loop.
- Weeks 13–16: deliver and present the system using concurrency, cost, security, and operational standards.

The roadmap may change in response to weekly evidence, but every change must document its reason, evidence, and impact.
