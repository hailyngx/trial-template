# Work-trial kit

The runbook is [How I Set Up an Agent Eval Before I Trust the Score](https://haily.yevklnekqt.blog/posts/how-i-run-an-agent/).

A starting point for a one-day "build, evaluate, present" trial, whatever the problem turns out to be.
It was rehearsed end to end on a mock trial: every guardrail here exists because something broke once.

## Trial morning (5 minutes)
```bash
cp -R trial-template ~/trial && cd ~/trial && bash setup.sh
```
`setup.sh` spends no money. It:
- creates the Python 3.13 venv and installs deps;
- runs the kit's tests;
- proves the harness (oracle 100%, broken systems 0%);
- makes the first git commit;
- checks that a key and the API are reachable, without printing the key.

Then open Claude Code **in `~/trial`** (so the skills and agents load), paste the problem into
`PROMPT.md`, and type `/trial-kickoff`.

## The day, as skills
`/trial-kickoff` → `/build-eval` → `/baseline` → `/error-analysis` → `/iterate` (×~3) → `/freeze` → `/present`.

`/paid-run` wraps every call that costs money. It only runs when you type it.

The timetable, the invariants, and the API gotchas are in `CLAUDE.md`, which every session reads.

## What's here
| Path | What |
|---|---|
| `src/llm.py` | The one SDK wrapper: per-call timeout, cost, cache and latency logging. Model and effort come from env. |
| `src/agent_loop.py` | Hardened tool loop: terminal tools, one nudge, time budget, spend kept on errors, trace. |
| `src/system.py` | System under test: a one-call starter. Replace it. |
| `examples/agent_example.py` | Wiring a tool-using agent into the same contract. |
| `evals/` | `cases.jsonl` (placeholder), `scorer.py` (the metric), `run_eval.py` (trials, workers, INVALID flag, all-trials consistency + flaky ids, RESULTS.md), `baselines.py`, `check_cases.py` |
| `smoke.py` | 3-case paid smoke test with full usage and a full-run cost projection |
| `tests/` | Fake-client tests for the kit (13), run by `setup.sh` |
| `slides/` | 19-layout deck builder (`build.py`), `check.js` (fit / fonts / arrow overlaps) |
| `.claude/agents/` | `implementer` (Sonnet, worktree) and `skeptic` (Opus, disproves claims) |
| `.claude/skills/` | The 8 phase skills above |
| `DESIGN.md`, `NOTES.md` | One-page design template; decision log |
| `allowlist.example.json` | Draft permission rules. **Not active**; apply them yourself if you want fewer prompts. |

## Fewer approval prompts (optional, you apply this)
Merge `allowlist.example.json` into `~/.claude/settings.json` or the trial repo's `.claude/settings.json`,
and pick **Accept edits** in the mode picker. Be aware that allowing `python3 *` effectively allows any
code to run: fine in a throwaway trial folder, not in your home directory.

## Accounts
Use the trial's account or a personal one, not an employer account. Start the day with a fresh usage window.
