# Work-trial kit

The runbook is [How I Set Up an Agent Eval Before I Trust the Score](https://haily.yevklnekqt.blog/posts/how-i-run-an-agent/).

A starting point for a one-day "build, evaluate, present" trial, whatever the problem turns out to be.
It was rehearsed end to end on a mock trial: every guardrail here exists because something broke once.

## Trial morning (5 minutes)
```bash
cp -R trial-template ~/trial && cd ~/trial && bash setup.sh
```
**Copy with `cp -R`** (or `git clone`). Anything that skips hidden folders silently drops `.claude/` and with it all skills and agents; `ls .claude/skills` should list 9, and `ls .claude/agents` should list 4.

`setup.sh` spends no money. It:
- creates the Python 3.13 venv and installs deps;
- runs the kit's tests;
- proves the harness (oracle 100%, broken systems 0%);
- makes the first git commit;
- checks that a key and the API are reachable, without printing the key.

Optional flags: `--allowlist` (fewer approval prompts), `--hooks` (test-on-stop hook + status line),
`--venv-only` (run first in a new worktree). `bash setup.sh --help` lists them.

Then open Claude Code **in `~/trial`** (so the skills and agents load), paste the problem into
`PROMPT.md`, and type `/trial-kickoff`.

**Claude Code setup:** **`SETUP.md`** covers the night-before checklist, opening the session in the desktop app,
parallel lanes in worktrees, seeing what each agent does, and the API key without surprise billing.

## The day, as skills
`/trial-kickoff` → `/build-eval` → `/baseline` → `/error-analysis` → `/iterate` (×~3) → `/freeze` → `/present`.

`/paid-run` wraps every call that costs money. It only runs when you type it.
`/slide-note` logs anything worth telling as you go, so by 4pm `python3 slides/deck.py` has written most of the deck.

The timetable, the invariants, and the API gotchas are in `CLAUDE.md`, which every session reads.

## What's here
| Path | What |
|---|---|
| `src/llm.py` | The one SDK wrapper: per-call timeout, cost, cache and latency logging. Model and effort come from env. |
| `src/llm.py: structured()` | Schema-valid JSON in one call: the extraction/classification workhorse |
| `src/judge.py`, `evals/calibrate_judge.py` | Yes/no LLM-judge criteria; agreement + kappa against your labels |
| `evals/failures.py`, `evals/sweep.py` | Failures grouped with traces, plus before/after diff; model/effort sweep with cost estimate |
| `src/agent_loop.py` | Hardened tool loop: terminal tools, one nudge, time budget, spend kept on errors, trace. |
| `src/system.py` | System under test: a one-call starter. Replace it. |
| `examples/agent_example.py` | Wiring a tool-using agent into the same contract. |
| `evals/` | `cases.jsonl` (placeholder), `scorer.py` (the metric), `run_eval.py` (trials, workers, INVALID flag, RESULTS.md), `baselines.py`, `check_cases.py` |
| `smoke.py` | 3-case paid smoke test with full usage and a full-run cost projection |
| `tests/` | All free, run by `setup.sh` and `pytest -q`: `test_kit.py` (fake-client tests of the loop, runner, judge, deck), `test_scorer.py` (pins the metric: fill in `KNOWN` at `/build-eval`), `test_invariants.py` (no labels in the system, SDK only in `src/llm.py`, no keys on disk, paid scripts import-safe), `test_project.py` (lints skills, agents and docs, plus ruff) |
| `ruff.toml` | Bug-only lint (pyflakes + syntax errors, no style). `slides/` must parse as Python 3.9 |
| `slides/` | **Living deck**: `story.py` (log), `deck.py` (builds the talk from DESIGN + RESULTS + log, presentation-size type); `build.py` (19 layouts + diagram helpers); `check.js` (fit / fonts / arrow overlaps) |
| `.claude/agents/` | `implementer` (Sonnet, worktree), `skeptic` (Opus, disproves claims), `triager` (Sonnet, failure root causes), `crosscheck` (Codex CLI second opinion, falls back to fresh-context review) |
| `.claude/skills/` | The 8 phase skills above + `/slide-note` |
| `SETUP.md` | Claude Code setup: night before, desktop app, parallel lanes, Agents pane, key and billing, troubleshooting |
| `hooks.example.json` | Optional, **not active** until `setup.sh --hooks`: a Stop hook that runs the unit tests before each turn ends, plus a cost/context status line (needs `jq`) |
| `DESIGN.md`, `NOTES.md` | One-page design template; decision log |
| `allowlist.example.json` | Draft permission rules. **Not active**; apply them yourself if you want fewer prompts. |

## Fewer approval prompts (optional, you apply this)
Run `bash setup.sh --allowlist` (it merges `allowlist.example.json` into the trial repo's `.claude/settings.json`),
or merge it by hand, and pick **Accept edits** in the mode picker. Be aware that allowing `python3 *` effectively allows any
code to run: fine in a throwaway trial folder, not in your home directory.

## Accounts
Use the trial's account or a personal one, not an employer account. Start the day with a fresh usage window.
