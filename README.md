# RepoMind

**A live codebase agent with memory.** Code search sees code, not history. RepoMind remembers.

RepoMind keeps a live, incrementally updated graph of a repository (code, commit
history, and the decisions behind it) and answers *where*, *why* and *what broke it*
questions with cited evidence: `file:line`, commit hashes and PR links.

> Status: early development. See [docs/ROADMAP.md](docs/ROADMAP.md) for the step-by-step plan.

## Quick start

```bash
docker compose up -d
uv venv && uv pip install -e '.[dev]'
cp .env.example .env
.venv/bin/repomind doctor
```

## Development

```bash
.venv/bin/pytest
.venv/bin/ruff check .
```
