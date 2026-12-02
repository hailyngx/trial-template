"""CLAUDE.md's invariants as checks, so breaking one fails loudly instead of quietly. Free, no network.

  2. The system never sees labels: nothing outside evals/ (and the runners) imports evals or reads cases.
  -  Only src/llm.py talks to the SDK, so every call is logged, costed and timed.
  7. No secrets in any file in the folder, logs and NOTES included.
  4. Scripts that spend money only run under __main__, so importing them (pytest, a worker) is free.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".venv", ".git", "__pycache__", "node_modules", ".pytest_cache", ".ruff_cache", "worktrees"}
# Code allowed to read the eval set: the eval package, the tests, and the runners that drive the system.
EVAL_SIDE = {"evals", "tests", "slides"}
RUNNERS = {"smoke.py"}
SDK_OWNER = Path("src/llm.py")
PAID_SCRIPTS = ["smoke.py", "evals/run_eval.py", "evals/sweep.py"]


def walk(suffixes=None):
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if p.is_file() and not SKIP_DIRS & set(rel.parts) and (suffixes is None or p.suffix in suffixes):
            yield p, rel


def py_files():
    return [(p, rel) for p, rel in walk({".py"})]


def system_side():
    """Everything that could be (part of) the system under test."""
    return [(p, rel) for p, rel in py_files() if rel.parts[0] not in EVAL_SIDE and str(rel) not in RUNNERS]


def strings_outside_docstrings(tree):
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                docs.add(id(first.value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            yield node


def imported_modules(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from ((a.name, node.lineno) for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            yield node.module, node.lineno


# ---------------------------------------------------------------- invariant 2: no labels
LABEL_PATHS = re.compile(r"(^|/)evals(/|$)|cases\.jsonl|(^|/)gold(/|\.|$)")
LABEL_KEYS = {"expected", "bucket", "gold"}  # case fields: reading inp["expected"] is a leak


@pytest.mark.parametrize("path,rel", system_side(), ids=[str(r) for _, r in system_side()])
def test_system_never_sees_labels(path, rel):
    tree = ast.parse(path.read_text(), str(rel))
    bad = [f"{rel}:{ln}: imports {m}" for m, ln in imported_modules(tree) if m == "evals" or m.startswith("evals.")]
    bad += [f"{rel}:{n.lineno}: string {n.value[:60]!r}" for n in strings_outside_docstrings(tree)
            if LABEL_PATHS.search(n.value) or n.value in LABEL_KEYS]
    assert not bad, ("the system must never see labels (CLAUDE.md invariant 2). If this is a false alarm, "
                     "rename the string, don't weaken the test:\n" + "\n".join(bad))


# ---------------------------------------------------------------- one place calls the SDK
def test_only_llm_py_imports_the_sdk():
    bad = []
    for path, rel in py_files():
        if rel == SDK_OWNER or rel.parts[0] == "tests":
            continue
        tree = ast.parse(path.read_text(), str(rel))
        bad += [f"{rel}:{ln}: imports {m}" for m, ln in imported_modules(tree) if m == "anthropic" or m.startswith("anthropic.")]
    assert not bad, "call the API through src/llm.py so every call is logged, costed and timed:\n" + "\n".join(bad)


# ---------------------------------------------------------------- invariant 7: no secrets
SECRET = re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}|sk-proj-[A-Za-z0-9_-]{20,}|ANTHROPIC_API_KEY\s*=\s*['\"]?sk-")
TEXT = {".py", ".md", ".json", ".jsonl", ".txt", ".toml", ".ini", ".sh", ".js", ".html", ".yaml", ".yml", ".csv", ".log", ".diff", ""}


def test_no_secrets_anywhere():
    """Scans every text file, including gitignored logs and results/*.jsonl (traces can echo env vars).
    .env is skipped: it's gitignored and the one place a key may legitimately sit."""
    hits = []
    for path, rel in walk():
        if path.suffix not in TEXT or path.name == ".env" or path.stat().st_size > 20_000_000:
            continue
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        hits += [f"{rel}:{text.count(chr(10), 0, m.start()) + 1}" for m in SECRET.finditer(text)]
    assert not hits, "an API key is written to disk (revoke it, then delete it):\n" + "\n".join(hits)


# ---------------------------------------------------------------- paid scripts are import-safe
@pytest.mark.parametrize("rel", PAID_SCRIPTS)
def test_paid_scripts_only_run_under_main(rel):
    path = ROOT / rel
    if not path.exists():
        pytest.skip(f"{rel} not present")
    tree = ast.parse(path.read_text(), rel)
    allowed = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign,
               ast.AnnAssign, ast.If, ast.Expr, ast.Try)
    for node in tree.body:
        assert isinstance(node, allowed), f"{rel}:{node.lineno}: top-level {type(node).__name__} runs on import"
        if isinstance(node, ast.Expr):
            assert isinstance(node.value, ast.Constant) or (
                isinstance(node.value, ast.Call) and ast.unparse(node.value.func) in {"sys.path.insert", "sys.path.append"}
            ), f"{rel}:{node.lineno}: top-level call runs on import; move it under if __name__ == '__main__':"
    assert any(isinstance(n, ast.If) and "__main__" in ast.unparse(n.test) for n in tree.body), f"{rel}: no __main__ guard"
