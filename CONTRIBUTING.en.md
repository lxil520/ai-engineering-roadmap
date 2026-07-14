# Contribution and Learning-Log Guide

[简体中文](./CONTRIBUTING.md) | **English**

## Weekly workflow

1. Create `weeks/weekNN-topic/` and write bilingual goals and acceptance criteria first.
2. Implement code and tests; default tests must not access real external services.
3. Record concepts, decisions, and failures in `docs/notes.md` and `docs/notes.en.md`.
4. Reports must record environment, inputs, method, raw results, and conclusions. Never present simulated output as a real measurement.
5. Complete lint, type checks, unit tests, and required live integrations.
6. Mark the week complete only after the learner explains the code and passes the oral review.
7. Create one weekly completion commit; do not manufacture historical progress for presentation.

## Documentation convention

- Default Chinese files: `README.md`, `notes.md`, and `report.md`.
- Matching English files: `README.en.md`, `notes.en.md`, and `report.en.md`.
- Each pair links to the other at the top and keeps content and status synchronized.
- Commands, configuration names, and code identifiers remain unchanged rather than being awkwardly translated.

## Commit convention

Initialization:

```text
chore: initialize 16-week AI engineering roadmap
```

Weekly completion:

```text
feat(week-01): complete unified model client
feat(week-02): complete model API experiments
```

A weekly completion commit contains the final code, tests, bilingual documentation, and experiment evidence for that week. Intermediate work may remain local; if remote backup is necessary, use a branch and still merge one reviewable completion commit.

## Security boundary

Never commit API keys, `.env`, cookies, access tokens, internal URLs, customer data, sensitive prompts, model weights, or privacy-bearing logs. Before committing, run at least:

```bash
git diff --cached
git grep -nE '(api[_-]?key|token|secret|password)'
```

The second command produces false positives and requires human review; it is not a substitute for a dedicated secret scanner.
