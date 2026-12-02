#!/usr/bin/env bash
# Morning setup: copy the kit somewhere, then run this inside the copy.
#   cp -R trial-template ~/trial && cd ~/trial && bash setup.sh
# Creates the venv, installs deps, runs the kit's tests, makes the first git commit (the implementer
# agent's worktree needs one), and checks credentials WITHOUT printing them. Spends no money.
set -euo pipefail
cd "$(dirname "$0")"
ok() { printf '  \033[32m✓\033[0m %s\n' "$1"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$1"; }

echo "1/5 python env"
command -v uv >/dev/null || { echo "uv not found: brew install uv"; exit 1; }
[ -d .venv ] || uv venv -q --python 3.13 .venv
uv pip install -q --python .venv/bin/python -r requirements.txt
ok "$(.venv/bin/python -c 'import sys, anthropic; print("python", sys.version.split()[0], "· anthropic", anthropic.__version__)')"

echo "2/5 kit tests (fake client, no network)"
.venv/bin/python -m pytest -q 2>&1 | tail -1

echo "3/5 harness self-test"
.venv/bin/python evals/check_cases.py >/dev/null && ok "cases.jsonl is well formed"
for s in oracle always_none crasher; do
  .venv/bin/python evals/run_eval.py --system "evals.baselines:$s" --no-record | grep -E "^PASS RATE" | sed "s/^/  $s: /"
done

echo "4/5 git"
if [ ! -d .git ]; then
  git init -q && git add -A && git -c user.name=trial -c user.email=trial@localhost commit -qm "Trial kit" && ok "repo created, first commit made"
else
  ok "already a repo ($(git log --oneline | wc -l | tr -d ' ') commits)"
fi

echo "5/5 credentials (never printed)"
if [ -n "${ANTHROPIC_API_KEY:-}" ]; then ok "ANTHROPIC_API_KEY is set in this shell"
elif security find-generic-password -s anthropic-api-key >/dev/null 2>&1; then
  ok "Keychain item 'anthropic-api-key' found: prefix paid commands with"
  echo '     ANTHROPIC_API_KEY="$(security find-generic-password -s anthropic-api-key -w)" '
else warn "no key found. Use the one the trial provides (env var), or ask your host."; fi
code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 https://api.anthropic.com/v1/models || echo 000)
[ "$code" = "401" ] || [ "$code" = "200" ] && ok "api.anthropic.com reachable" || warn "API not reachable (HTTP $code): check network / proxy"

echo
echo "Next: paste the problem into PROMPT.md, then run /trial-kickoff in Claude Code."
