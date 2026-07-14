<div align="center">

# AI Engineering Roadmap

**A 16-week, production-oriented AI engineering journey for experienced backend developers**

[简体中文](./README.md) | **English**

</div>

## Purpose

This is not a programming-basics course, nor is it primarily about training foundation models or reproducing papers. It is designed for developers who already understand Java, SQL, high concurrency, and large business systems but are new to AI engineering. The goal is to transfer that engineering experience to model APIs, retrieval-augmented generation (RAG), agents, evaluation, observability, deployment, and operations.

The learning process is recorded publicly: one self-contained directory per week, with runnable code, tests, experiment reports, and a retrospective. AI may help scaffold, review, and inject failures, but a week only counts as complete when the learner can explain the implementation and its trade-offs.

## Progress

| Week | Topic | Status | Deliverable |
|---|---|---|---|
| 01 | Unified model client | In progress | [Open Week 01](./weeks/week01-unified-model-client/README.en.md) |
| 02–16 | See the full roadmap | Not started | [View the 16-week roadmap](./ROADMAP.en.md) |

> “Code generated” does not mean “week complete.” Completion requires code checks, automated tests, experiment evidence, and an oral review.

## Repository layout

```text
ai-engineering-roadmap/
├── README.md / README.en.md
├── ROADMAP.md / ROADMAP.en.md
├── CONTRIBUTING.md / CONTRIBUTING.en.md
└── weeks/
    └── week01-unified-model-client/
        ├── README.md / README.en.md
        ├── src/
        ├── tests/
        └── docs/
```

A week directory is created only when that week actually starts, so empty folders do not imply false progress.

## Learning and commit rules

1. Define goals, acceptance criteria, and a time budget before each week.
2. Code must run independently; default tests must not require real credentials or network access.
3. Every reader-facing Markdown document has both Simplified Chinese and English versions.
4. Make one completion commit at the end of each week, for example: `feat(week-02): complete embeddings and semantic retrieval`.
5. Run that week's lint, type, and test checks before committing.
6. Never commit `.env`, API keys, model weights, sensitive prompts, or private business data.

See the [contribution and learning-log guide](./CONTRIBUTING.en.md) for details.

## Start with Week 01

```bash
cd weeks/week01-unified-model-client
uv sync
uv run ruff check .
uv run mypy src
uv run pytest
```

See the [Week 01 guide](./weeks/week01-unified-model-client/README.en.md) for environment setup and cloud Qwen/local Ollama usage.

## Technology-selection principles

- Understand model APIs, streaming protocols, timeouts, retries, and error boundaries before introducing LangChain, LangGraph, or Spring AI.
- PostgreSQL + pgvector is a hybrid-retrieval learning baseline, not a presumed universal “best vector database.” It will be benchmarked against a specialized option such as Qdrant using real retrieval, latency, filtering, operations, and cost requirements.
- A framework is not an outcome. The outcome is the ability to measure quality, diagnose failures, and explain production trade-offs.

## License

[MIT](./LICENSE) — you may learn from, reuse, and share the work while retaining the copyright and license notice.
