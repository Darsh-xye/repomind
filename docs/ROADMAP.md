# RepoMind build roadmap

We build RepoMind in small steps. Each step ends with something you can run,
a test, and a short "what you learned" section. We don't start the next step
until the current one makes sense.

| # | Step | What you'll learn | Status |
|---|------|-------------------|--------|
| 0 | Project skeleton: package, config, Docker (Postgres+pgvector, Redis), `repomind doctor` | Python packaging, typed settings, local infra | ✅ |
| 1 | tree-sitter chunker: split Python files into functions/classes with content hashes | Parsing code into syntax trees; why hashes enable incremental work | ✅ |
| 2 | Call graph: who calls whom | Walking an AST; the limits of static analysis in Python | ⏳ |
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

## Step 1 — what you learned

Try it: `repomind chunk path/to/repo`. On FastAPI: 7,480 chunks from 1,023 files in about 1 second.

- **A syntax tree** is the code's structure, not its text. tree-sitter turns
  `@dec\ndef f(): ...` into nodes like `decorated_definition → function_definition → name, body`.
  `chunker._walk` visits those nodes and emits one `Chunk` per function, method and class,
  recursing into bodies so methods and nested functions are found too.
- **Decorators belong to the chunk.** `@app.get("/users")` is often the most important
  line of a FastAPI handler, so the chunk starts at the decorator.
- **Identity vs. content.** `Chunk.id` (`path::QualifiedName`) says *which* function it is.
  `content_hash` says *what it currently contains*. Same id + new hash = "this function
  was edited". This pair is the basis of incremental indexing (Step 8) and stale
  answers (Step 13).
- **Line numbers are not identity.** Adding lines above a function moves it but keeps
  its hash, so nothing needs re-embedding (see `test_moving_code_keeps_hash_but_editing_changes_it`).
- **Tolerant parsing.** A file with a syntax error still yields its valid functions.
- **Known trade-off:** a class chunk contains its whole body, so its methods appear
  twice (in the class chunk and in their own). Simple for now; we may switch class
  chunks to a "skeleton" (signature, docstring, attributes) when we tune retrieval in Step 5.
- **Observation:** identical code in different files has the same hash (FastAPI's docs
  repeat `class Item` many times). Later we can embed each unique hash only once.
