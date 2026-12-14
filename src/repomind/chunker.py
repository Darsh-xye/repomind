"""Split Python source code into chunks: one per function, method and class.

Why chunks? Search, embeddings and the call graph all work on "units of meaning".
A whole file is too big (one embedding can't describe 40 functions), a single line
is too small. Functions and classes are the units developers think in.

Why tree-sitter? It parses code into a syntax tree, so we know exactly where each
function starts and ends, even with decorators, nesting or odd formatting. It is
fast and error-tolerant: a file with a syntax error still yields most of its chunks.

Why a content hash? Each chunk gets a SHA-256 of its exact text. Later (Step 8),
when a file changes, we re-parse it and only re-embed chunks whose hash is new.
Moving a function down the file changes its line numbers but not its hash, so it
costs nothing.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import tree_sitter_python as tspython
from tree_sitter import Language, Node, Parser

PY_LANGUAGE = Language(tspython.language())

# Directories that never contain code we want to index.
SKIP_DIRS = {".git", ".venv", "venv", "env", "node_modules", "__pycache__", "build", "dist",
             ".tox", ".mypy_cache", ".pytest_cache", ".ruff_cache", "site-packages"}


@dataclass(frozen=True)
class Chunk:
    path: str            # file path relative to the repo root, e.g. "fastapi/routing.py"
    kind: str            # "function", "method" or "class"
    name: str            # short name, e.g. "get"
    qualified_name: str  # dotted name within the file, e.g. "APIRouter.get"
    start_line: int      # 1-based, inclusive (includes decorators)
    end_line: int        # 1-based, inclusive
    code: str            # exact source text of the chunk
    content_hash: str    # sha256 of `code`

    @property
    def id(self) -> str:
        """Stable identity: the same function in the same file keeps the same id."""
        return f"{self.path}::{self.qualified_name}"


def content_hash(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _parser() -> Parser:
    return Parser(PY_LANGUAGE)


def chunk_source(source: str, path: str) -> list[Chunk]:
    """Parse one file's source text and return its chunks in file order."""
    data = source.encode("utf-8")
    tree = _parser().parse(data)
    return list(_walk(tree.root_node, data, path, scope=[], in_class=False))


def _walk(node: Node, data: bytes, path: str, scope: list[str], in_class: bool) -> Iterator[Chunk]:
    for child in node.children:
        # `@decorator\ndef f(): ...` is wrapped in a decorated_definition node.
        # We take the outer node's span (so decorators are part of the chunk)
        # and the inner node for the name and body.
        outer, inner = child, child
        if child.type == "decorated_definition":
            inner = child.child_by_field_name("definition")
            if inner is None:
                continue

        if inner.type not in ("function_definition", "class_definition"):
            # Look inside blocks like `if TYPE_CHECKING:` or `try:` for definitions.
            if child.type in ("if_statement", "try_statement", "block", "else_clause",
                              "elif_clause", "except_clause", "finally_clause", "with_statement"):
                yield from _walk(child, data, path, scope, in_class)
            continue

        name_node = inner.child_by_field_name("name")
        name = data[name_node.start_byte:name_node.end_byte].decode("utf-8")
        qualified = ".".join([*scope, name])
        code = data[outer.start_byte:outer.end_byte].decode("utf-8")

        if inner.type == "class_definition":
            kind = "class"
        else:
            kind = "method" if in_class else "function"

        yield Chunk(
            path=path,
            kind=kind,
            name=name,
            qualified_name=qualified,
            start_line=outer.start_point[0] + 1,
            end_line=outer.end_point[0] + 1,
            code=code,
            content_hash=content_hash(code),
        )

        # Recurse into the body: methods inside classes, nested functions, inner classes.
        body = inner.child_by_field_name("body")
        if body is not None:
            yield from _walk(body, data, path, [*scope, name],
                             in_class=inner.type == "class_definition")


def iter_python_files(root: Path) -> Iterator[Path]:
    """Yield every .py file under root, skipping virtualenvs, caches and .git."""
    for p in sorted(root.rglob("*.py")):
        if not any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            yield p


def chunk_repo(root: Path) -> list[Chunk]:
    """Chunk every Python file in a repository."""
    chunks: list[Chunk] = []
    for file in iter_python_files(root):
        source = file.read_text(encoding="utf-8", errors="replace")
        chunks.extend(chunk_source(source, file.relative_to(root).as_posix()))
    return chunks
