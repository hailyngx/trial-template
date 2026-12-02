#!/usr/bin/env bash
# Morning setup: copy the kit somewhere, then run this inside the copy.
#   cp -R trial-template ~/trial && cd ~/trial && bash setup.sh [--allowlist] [--hooks]
# Creates the venv, installs deps, runs the kit's tests, makes the first git commit (the implementer
# agent's worktree needs one), and checks credentials WITHOUT printing them. Spends no money.
#   --allowlist   also apply allowlist.example.json to .claude/settings.json (fewer approval prompts)
#   --hooks       also apply hooks.example.json (Stop hook runs unit tests; cost/context status line)
#   --venv-only   only create .venv; run this first in a new git worktree, which starts without one
# Claude Code setup (desktop app, parallel sessions, tracking agents, key and billing): SETUP.md
set -euo pipefail
cd "$(dirname "$0")"
ok() { printf '  \033[32m✓\033[0m %s\n' "$1"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$1"; }

APPLY_ALLOWLIST=0 APPLY_HOOKS=0 VENV_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --allowlist) APPLY_ALLOWLIST=1 ;;
    --hooks) APPLY_HOOKS=1 ;;
    --venv-only) VENV_ONLY=1 ;;
    -h|--help) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $arg (see bash setup.sh --help)"; exit 2 ;;
  esac
done

make_venv() {
  command -v uv >/dev/null || { echo "uv not found: brew install uv"; exit 1; }
  [ -d .venv ] || uv venv -q --python 3.13 .venv
  uv pip install -q --python .venv/bin/python -r requirements.txt
  ok "$(.venv/bin/python -c 'import sys, anthropic; print("python", sys.version.split()[0], "· anthropic", anthropic.__version__)')"
}

# Merge an example settings file into .claude/settings.json: rules and hooks are added, never removed.
merge_settings() {
  /usr/bin/python3 -I - "$1" <<'PY'
import json, pathlib, sys
src = json.loads(pathlib.Path(sys.argv[1]).read_text())
src.pop("_comment", None)
path = pathlib.Path(".claude/settings.json")
cur = json.loads(path.read_text()) if path.exists() else {}
for key, value in src.items():
    if key in ("permissions", "hooks"):
        section = cur.setdefault(key, {})
        for name, items in value.items():
            have = section.setdefault(name, [])
            have.extend(item for item in items if item not in have)
    else:
        cur[key] = value
path.parent.mkdir(exist_ok=True)
path.write_text(json.dumps(cur, indent=2) + "\n")
PY
}

if [ "$VENV_ONLY" = 1 ]; then
  echo "python env (worktree)"
  make_venv
  exit 0
fi

echo "1/6 python env"
make_venv

echo "2/6 tests + lint (kit, scorer, invariants, skills/agents/docs, ruff; no network)"
if out=$(.venv/bin/python -m pytest -q 2>&1); then ok "$(echo "$out" | tail -1)"
else echo "$out" | grep -E "^(FAILED|ERROR|E  )" | head -30; echo "  tests failed: fix them before you start"; exit 1; fi

echo "3/6 harness self-test"
.venv/bin/python evals/check_cases.py >/dev/null && ok "cases.jsonl is well formed"
for s in oracle always_none crasher; do
  .venv/bin/python evals/run_eval.py --system "evals.baselines:$s" --no-record | grep -E "^PASS RATE" | sed "s/^/  $s: /"
done

echo "4/6 Claude Code project settings"
# Worktree sessions (desktop Worktree toggle, `claude -w`, the implementer agent) live under
# .claude/worktrees/; git must ignore them or `git add -A` picks them up.
grep -qxF '.claude/worktrees/' .gitignore 2>/dev/null || { echo '.claude/worktrees/' >> .gitignore; ok "added .claude/worktrees/ to .gitignore"; }
settings_changed=0
if [ "$APPLY_ALLOWLIST" = 1 ]; then
  merge_settings allowlist.example.json && settings_changed=1
  ok "allowlist applied to .claude/settings.json (python3 * is allowed: any code can run in this folder)"
fi
if [ "$APPLY_HOOKS" = 1 ]; then
  merge_settings hooks.example.json && settings_changed=1
  ok "Stop hook + status line applied to .claude/settings.json"
  command -v jq >/dev/null || warn "the status line needs jq: brew install jq"
fi
[ "$APPLY_ALLOWLIST$APPLY_HOOKS" = "00" ] && ok "permissions unchanged (pass --allowlist and/or --hooks to apply the examples)"

echo "5/6 git"
if [ ! -d .git ]; then
  git init -q && git add -A && git -c user.name=trial -c user.email=trial@localhost commit -qm "Trial kit" && ok "repo created, first commit made"
else
  ok "already a repo ($(git log --oneline | wc -l | tr -d ' ') commits)"
  if [ "$settings_changed" = 1 ] || ! git diff --quiet -- .gitignore 2>/dev/null; then
    warn "commit .gitignore and .claude/settings.json so new worktrees get them"
  fi
fi

echo "6/6 key, billing, Claude Code (the key is never printed)"
if [ -n "${ANTHROPIC_API_KEY:-}" ]; then
  ok "ANTHROPIC_API_KEY is set in this shell"
  warn "Claude Code started from this shell bills this key, not your subscription ('unset ANTHROPIC_API_KEY' first if that's not what you want)"
elif security find-generic-password -s anthropic-api-key >/dev/null 2>&1; then
  ok "Keychain item 'anthropic-api-key' found: prefix paid commands with"
  echo '     ANTHROPIC_API_KEY="$(security find-generic-password -s anthropic-api-key -w)" '
else warn "no key found. Use the one the trial provides, or save yours: SETUP.md, section 5"; fi
exported=$(grep -lE '^[^#]*export[[:space:]]+ANTHROPIC_API_KEY=' ~/.zshenv ~/.zshrc ~/.zprofile ~/.bash_profile ~/.bashrc 2>/dev/null || true)
[ -n "$exported" ] && warn "ANTHROPIC_API_KEY is exported in $(echo $exported | tr '\n' ' '): every Claude Code session, claude -p included, bills that key instead of your subscription"
code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 https://api.anthropic.com/v1/models || echo 000)
[ "$code" = "401" ] || [ "$code" = "200" ] && ok "api.anthropic.com reachable" || warn "API not reachable (HTTP $code): check network / proxy"
if command -v claude >/dev/null; then
  ok "Claude Code $(claude --version 2>/dev/null | head -1)"
  if claude plugin list 2>/dev/null | grep -q 'agent-tracker'; then ok "Agents pane installed: /agent-tracker"
  else warn "Agents pane not installed (optional): SETUP.md, section 4"; fi
else
  warn "claude CLI not on PATH (the desktop app works without it)"
fi
[ -d /Applications/Claude.app ] && ok "Claude desktop app installed" || warn "Claude desktop app not in /Applications (optional)"

echo
echo "Next:"
echo "  1. Paste the problem into PROMPT.md."
echo "  2. Open Claude Code IN THIS FOLDER: desktop app → Code → + New → Local → $(pwd)"
echo "     (or: cd $(pwd) && claude). Type / and check that /trial-kickoff is listed."
echo "  3. Run /trial-kickoff. Parallel sessions, tracking and the key: SETUP.md"
