from typer.testing import CliRunner

from repomind import __version__
from repomind.cli import app
from repomind.config import Settings


def test_version_command():
    result = CliRunner().invoke(app, ["version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout


def test_settings_read_env(monkeypatch):
    monkeypatch.setenv("REPOMIND_REDIS_URL", "redis://example:1234/2")
    assert Settings().redis_url == "redis://example:1234/2"
