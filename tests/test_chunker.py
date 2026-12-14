from pathlib import Path

from repomind.chunker import chunk_repo, chunk_source

SAMPLE = '''\
import os


def helper(x):
    return x + 1


@app.get("/users")
async def list_users():
    return []


class UserService:
    """Handles users."""

    def __init__(self, db):
        self.db = db

    @staticmethod
    def validate(name):
        def inner():
            return name
        return inner()


if os.environ.get("DEBUG"):
    def debug_only():
        pass
'''


def by_name(chunks):
    return {c.qualified_name: c for c in chunks}


def test_finds_functions_classes_methods_and_nested():
    chunks = by_name(chunk_source(SAMPLE, "svc.py"))
    assert set(chunks) == {
        "helper", "list_users", "UserService", "UserService.__init__",
        "UserService.validate", "UserService.validate.inner", "debug_only",
    }
    assert chunks["helper"].kind == "function"
    assert chunks["UserService"].kind == "class"
    assert chunks["UserService.__init__"].kind == "method"
    assert chunks["UserService.validate.inner"].kind == "function"


def test_decorators_are_part_of_the_chunk():
    c = by_name(chunk_source(SAMPLE, "svc.py"))["list_users"]
    assert c.code.startswith('@app.get("/users")')
    assert (c.start_line, c.end_line) == (8, 10)


def test_moving_code_keeps_hash_but_editing_changes_it():
    original = by_name(chunk_source(SAMPLE, "svc.py"))["helper"]
    moved = by_name(chunk_source("\n\n\n" + SAMPLE, "svc.py"))["helper"]
    edited = by_name(chunk_source(SAMPLE.replace("x + 1", "x + 2"), "svc.py"))["helper"]

    assert moved.start_line == original.start_line + 3
    assert moved.content_hash == original.content_hash
    assert edited.content_hash != original.content_hash
    assert edited.id == original.id  # same function, new content


def test_broken_file_still_yields_chunks():
    chunks = chunk_source("def ok():\n    return 1\n\ndef broken(:\n", "bad.py")
    assert "ok" in by_name(chunks)


def test_chunk_repo_skips_virtualenvs(tmp_path: Path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.py").write_text("def a():\n    pass\n")
    (tmp_path / ".venv" / "lib").mkdir(parents=True)
    (tmp_path / ".venv" / "lib" / "b.py").write_text("def b():\n    pass\n")

    chunks = chunk_repo(tmp_path)
    assert [(c.path, c.name) for c in chunks] == [("pkg/a.py", "a")]
