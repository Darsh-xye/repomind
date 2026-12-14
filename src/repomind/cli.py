"""Command-line entry point: `repomind <command>`."""

from collections import Counter
from pathlib import Path
from typing import Annotated

import psycopg
import redis
import typer

from repomind import __version__
from repomind.chunker import chunk_repo
from repomind.config import get_settings

PLURAL = {"function": "functions", "method": "methods", "class": "classes"}

app = typer.Typer(help="RepoMind: ask where, why and what broke it.", no_args_is_help=True)


@app.command()
def version() -> None:
    """Print the RepoMind version."""
    typer.echo(__version__)


@app.command()
def doctor() -> None:
    """Check that Postgres (with pgvector) and Redis are reachable."""
    settings = get_settings()
    ok = True

    try:
        with psycopg.connect(settings.database_url, connect_timeout=3) as conn:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            (ver,) = conn.execute(
                "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
            ).fetchone()
        typer.secho(f"[ok]   postgres reachable, pgvector {ver}", fg="green")
    except Exception as exc:  # noqa: BLE001 - doctor reports every failure
        ok = False
        typer.secho(f"[fail] postgres: {exc}", fg="red")

    try:
        redis.Redis.from_url(settings.redis_url, socket_connect_timeout=3).ping()
        typer.secho("[ok]   redis reachable", fg="green")
    except Exception as exc:  # noqa: BLE001
        ok = False
        typer.secho(f"[fail] redis: {exc}", fg="red")

    raise typer.Exit(code=0 if ok else 1)


@app.command()
def chunk(
    path: Annotated[Path, typer.Argument(exists=True, file_okay=False, help="Repository folder")],
    show: Annotated[int, typer.Option(help="How many chunks to list")] = 10,
) -> None:
    """Split a repo's Python files into function/class chunks and print a summary."""
    chunks = chunk_repo(path)
    files = {c.path for c in chunks}
    kinds = Counter(c.kind for c in chunks)
    typer.echo(f"{len(chunks)} chunks in {len(files)} files: "
               + ", ".join(f"{n} {PLURAL[k]}" for k, n in kinds.most_common()))
    for c in chunks[:show]:
        typer.echo(f"  {c.path}:{c.start_line}-{c.end_line}  {c.kind:<8} "
                   f"{c.qualified_name}  {c.content_hash[:10]}")


if __name__ == "__main__":
    app()
