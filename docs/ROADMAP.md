# RepoMind build roadmap

We build RepoMind in small steps. Each step ends with something you can run,
a test, and a short "what you learned" section. We don't start the next step
until the current one makes sense.

| # | Step | What you'll learn | Status |
|---|------|-------------------|--------|
| 0 | Project skeleton: package, config, Docker (Postgres+pgvector, Redis), `repomind doctor` | Python packaging, typed settings, local infra | ✅ |
| 1 | tree-sitter chunker: split Python files into functions/classes with content hashes | Parsing code into syntax trees; why hashes enable incremental work | ⏳ |
| 2 | Call graph: who calls whom | Walking an AST; the limits of static analysis in Python | |
| 3 | Database schema + migrations; store a repo's chunks | Modelling code in SQL | |
| 4 | Keyword index (Postgres full-text) and vector index (pgvector + embeddings) | Lexical vs. semantic search | |
| 5 | Hybrid retrieval (reciprocal rank fusion) + recall@5 eval on FastAPI | Rank fusion; how to measure retrieval honestly | |
| 6 | Git history: commits, diffs, blame | Using git as a data source | |
| 7 | GitHub App + webhook receiver + Redis queue | Webhooks, signature checks, queues | |
| 8 | Incremental indexer: changed files only, last-indexed-commit catch-up, one transaction | Idempotent, self-healing pipelines; freshness eval | |
| 9 | LangGraph router agent | Agent graphs, classifying questions | |
| 10 | Investigator agent (ReAct over graph, diffs, blame, PRs) | Tool-using agents; grounding and citations | |
| 11 | "What broke it" | Ranking suspect commits | |
| 12 | Decision memory from merged PRs | LLM extraction, linking decisions to code, superseding | |
| 13 | Q&A memory with stale flags | Content-hash invalidation | |
| 14 | Conversation memory (LangGraph checkpoints) | Stateful agents | |
| 15 | CLI chat + web chat with live sync indicator | Streaming answers to a UI | |
| 16 | Evals, charts, README numbers, demo | Presenting results | |

## Decisions still open

- **Embeddings model.** Claude does not produce embeddings, so we need a separate
  model: a hosted API (for example Voyage) or a local open model
  (sentence-transformers). Decided in Step 4.
- **"BM25".** Postgres full-text ranking (`ts_rank`) is not true BM25. Options:
  accept `ts_rank`, use the ParadeDB `pg_search` extension, or compute BM25
  ourselves. Decided in Step 4; the README must say which one we used.

## Step 0 — what you learned

- `pyproject.toml` declares the package, its dependencies and the `repomind` command.
  Code lives in `src/repomind/` (the "src layout"), which stops tests from
  accidentally importing files that aren't installed.
- `config.py` reads every setting from `REPOMIND_*` environment variables or `.env`,
  validated by pydantic. Nothing else touches `os.environ`.
- `docker-compose.yml` runs Postgres with the pgvector extension and Redis.
- `repomind doctor` connects to both and reports what is wrong.
