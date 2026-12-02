"""Lint for the Claude Code setup and the docs: skills, agents, CLAUDE.md, example configs. Free, no network.

These catch the quiet breakages: a renamed script that CLAUDE.md still points at, a skill Claude can't
match because its name and folder differ, /paid-run becoming model-invocable, a read-only reviewer
gaining Edit. Plus ruff (bug rules only) when it's installed.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILLS = sorted((ROOT / ".claude" / "skills").glob("*/SKILL.md"))
AGENTS = sorted((ROOT / ".claude" / "agents").glob("*.md"))
DOCS = [ROOT / n for n in ("CLAUDE.md", "README.md", "SETUP.md") if (ROOT / n).exists()] + SKILLS + AGENTS

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MODELS = {"sonnet", "opus", "haiku", "fable", "inherit"}
KNOWN_TOOLS = {"Read", "Write", "Edit", "MultiEdit", "Glob", "Grep", "Bash", "WebFetch", "WebSearch",
               "NotebookEdit", "Agent", "Task", "TodoWrite"}
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
READ_ONLY_AGENTS = {"skeptic", "triager", "crosscheck"}  # reviewers: they report, never edit
MUST_BE_USER_ONLY = {"paid-run"}  # spends money: Claude must not start it on its own
# Paths the docs mention that are created during the day, not shipped in the kit.
# Anything under results/ is a run output and is skipped too.
CREATED_LATER = {"results/RESULTS.md", "slides/deck.html", "slides/story.jsonl", "labels.jsonl",
                 "evals/check_labels.py", "PROMPT.md", ".claude/settings.json"}
CREATED_LATER_NAMES = {c.rsplit("/", 1)[-1] for c in CREATED_LATER}


def frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    assert m, f"{path.relative_to(ROOT)}: missing --- frontmatter --- block"
    meta = {}
    for line in m.group(1).splitlines():
        if line.strip() and not line.startswith((" ", "#")):
            key, sep, value = line.partition(":")
            assert sep, f"{path.relative_to(ROOT)}: bad frontmatter line {line!r}"
            meta[key.strip()] = value.strip()
    return meta, m.group(2)


def ids(paths):
    return [str(p.relative_to(ROOT)) for p in paths]


# ---------------------------------------------------------------- skills
def test_kit_has_skills_and_agents():
    assert len(SKILLS) >= 9 and len(AGENTS) >= 4, "skills or agents went missing (README says 9 and 4)"


@pytest.mark.parametrize("path", SKILLS, ids=ids(SKILLS))
def test_skill_frontmatter(path):
    meta, body = frontmatter(path)
    name = meta.get("name", "")
    assert name == path.parent.name, f"name {name!r} must match its folder {path.parent.name!r}"
    assert NAME_RE.match(name) and len(name) <= 64, f"name {name!r}: lowercase letters, digits, hyphens"
    desc = meta.get("description", "")
    assert 40 <= len(desc) <= 1024, f"description is {len(desc)} chars; it needs what it does AND when to use it"
    assert "use" in desc.lower() or "only when" in desc.lower(), "description should say when to use it"
    assert len(body.strip()) > 100, "skill body is (nearly) empty"
    for key in ("disable-model-invocation", "user-invocable"):
        if key in meta:
            assert meta[key] in ("true", "false"), f"{key} must be true or false"


@pytest.mark.parametrize("name", sorted(MUST_BE_USER_ONLY))
def test_paid_skills_are_user_only(name):
    meta, _ = frontmatter(ROOT / ".claude" / "skills" / name / "SKILL.md")
    assert meta.get("disable-model-invocation") == "true", f"/{name} spends money: keep disable-model-invocation: true"


# ---------------------------------------------------------------- agents
@pytest.mark.parametrize("path", AGENTS, ids=ids(AGENTS))
def test_agent_frontmatter(path):
    meta, body = frontmatter(path)
    assert meta.get("name") == path.stem, f"name {meta.get('name')!r} must match the file name {path.stem!r}"
    assert len(meta.get("description", "")) >= 40, "description must say what it does and when to use it"
    model = meta.get("model", "inherit")
    assert model in MODELS or model.startswith("claude-"), f"unknown model {model!r}"
    tools = {t.strip() for t in meta.get("tools", "").split(",") if t.strip()}
    unknown = {t for t in tools if t not in KNOWN_TOOLS and not t.startswith("mcp__")}
    assert not unknown, f"unknown tools {sorted(unknown)}"
    if "isolation" in meta:
        assert meta["isolation"] == "worktree", "isolation must be 'worktree'"
    if "maxTurns" in meta:
        assert meta["maxTurns"].isdigit() and int(meta["maxTurns"]) > 0
    assert len(body.strip()) > 100, "agent prompt is (nearly) empty"


@pytest.mark.parametrize("name", sorted(READ_ONLY_AGENTS))
def test_reviewers_cannot_edit(name):
    meta, _ = frontmatter(ROOT / ".claude" / "agents" / f"{name}.md")
    tools = {t.strip() for t in meta.get("tools", "").split(",") if t.strip()}
    assert tools, f"{name} has no tools list, so it inherits every tool, Edit and Write included"
    assert not tools & WRITE_TOOLS, f"{name} is a reviewer: drop {sorted(tools & WRITE_TOOLS)}"


def test_implementer_runs_in_a_worktree():
    meta, _ = frontmatter(ROOT / ".claude" / "agents" / "implementer.md")
    assert meta.get("isolation") == "worktree", "implementer edits code: it must run in its own worktree"


# ---------------------------------------------------------------- CLAUDE.md and docs
def test_claude_md_lists_every_skill_and_agent():
    text = (ROOT / "CLAUDE.md").read_text()
    for p in SKILLS:
        assert f"`/{p.parent.name}`" in text, f"/{p.parent.name} is missing from CLAUDE.md's day table"
    for p in AGENTS:
        assert f"`{p.stem}`" in text, f"agent {p.stem} is missing from CLAUDE.md's Subagents section"


def test_slash_commands_in_docs_exist():
    skills = {p.parent.name for p in SKILLS}
    builtin = {"clear", "compact", "context", "effort", "rewind", "usage", "model", "agents", "config", "cost",
               "permissions", "hooks", "init", "memory", "resume", "review", "plugin", "mcp", "help", "status",
               "agent-tracker", "fast", "loop", "skills", "statusline", "doctor", "login", "logout", "plan",
               "tasks", "reload-plugins", "subtask",
               "name"}  # "/name" is the placeholder in "type `/name`"
    bad = []
    for doc in DOCS:
        for name in re.findall(r"`/([a-z][a-z0-9-]*)[ `]", doc.read_text()):
            if name not in skills | builtin:
                bad.append(f"{doc.relative_to(ROOT)}: /{name}")
    assert not bad, "slash commands that are neither a kit skill nor a known built-in:\n" + "\n".join(bad)


PATH_RE = re.compile(r"(?<![\w/.~-])((?:src|evals|slides|tests|examples|results|\.claude)/[\w./-]*\w"
                     r"|[A-Za-z][\w-]{2,}\.(?:py|sh|md|json|jsonl|js|ini|txt|toml))(?![\w/-])")  # bare names: stem >= 3 chars


def test_paths_in_docs_exist():
    """Every file a doc or skill tells Claude to run or read must exist. Catches renames mid-trial."""
    missing = []
    for doc in DOCS:
        for ref in sorted(set(PATH_RE.findall(doc.read_text()))):
            ref = ref.rstrip(".")
            if ref in CREATED_LATER or ref in CREATED_LATER_NAMES or ref.startswith("results/"):
                continue
            # a bare file name ("deck.py") may live in any folder of the kit
            found = (ROOT / ref).exists() if "/" in ref else any(
                p for p in ROOT.glob(f"**/{ref}") if ".venv" not in p.parts)
            if not found:
                missing.append(f"{doc.relative_to(ROOT)}: {ref}")
    assert not missing, "docs point at files that don't exist (rename the reference, or add to CREATED_LATER):\n" + "\n".join(missing)


@pytest.mark.parametrize("name", ["hooks.example.json", "allowlist.example.json", ".claude/settings.json"])
def test_settings_files_are_valid_json(name):
    p = ROOT / name
    if not p.exists():
        pytest.skip(f"{name} not present")
    data = json.loads(p.read_text())
    for event, groups in data.get("hooks", {}).items():
        for g in groups:
            assert all(h.get("type") == "command" and h.get("command") for h in g["hooks"]), f"{name}: bad {event} hook"


def test_pytest_only_collects_tests_dir():
    ini = (ROOT / "pytest.ini").read_text()
    assert re.search(r"^testpaths\s*=\s*tests\s*$", ini, re.M), "pytest.ini must keep testpaths = tests (a paid *_test.py once ran)"


# ---------------------------------------------------------------- python lint
def test_ruff_bug_rules():
    """ruff with pyflakes + syntax rules only (ruff.toml): undefined names, unused imports, syntax that
    the target Python can't run. slides/ targets 3.9 because it runs on the system python3."""
    ruff = shutil.which("ruff", path=str(ROOT / ".venv" / "bin")) or shutil.which("ruff")
    if not ruff:
        pytest.skip("ruff not installed (bash setup.sh installs it)")
    r = subprocess.run([ruff, "check", "--quiet", "--output-format", "concise", str(ROOT)],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, "ruff found bugs (fix them, or run: .venv/bin/ruff check . --fix):\n" + r.stdout + r.stderr
