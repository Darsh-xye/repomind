"""Command-line entry point: `repomind <command>`."""

import psycopg
import redis
import typer

from repomind import __version__
from repomind.config import get_settings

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


if __name__ == "__main__":
    app()
