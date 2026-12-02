# Work trial: build + evaluate + present in one day

## Trial specifics ← `/trial-kickoff` fills this in; keep it current
- **Problem:** <one line>. Full text: `PROMPT.md`. Design, metric, plan: `DESIGN.md`.
- **The one metric:** <name> = <definition>, computed by `evals/scorer.py`.
- **System entry point:** `src/system.py:run` (or <other module:function>).
- **Budget:** $<N> API spend · code freeze **<3:30>** · presentation **<5:00>**.
- **Answers from the interviewer:** <Q1 → A1>, <Q2 → A2>, <Q3 → A3>.

## The day (each phase has a skill; type `/name`)
| Time | Phase | Skill | Done when |
|---|---|---|---|
| 9:00 | Read, design, ask 3 questions | `/trial-kickoff` | DESIGN.md shown to the user |
| 9:30 | Cases + scorer + harness self-tests | `/build-eval` | oracle 100 · always_none 0 · floor recorded |
| 10:15 | Simplest end-to-end system | `/baseline` | **real baseline row before lunch** |
| 12:30 | Read failures, pick ONE change | `/error-analysis` | taxonomy + hypothesis in NOTES.md |
| 12:45 | Change → measure → keep/revert (×~3) | `/iterate` | each change has its row + verdict |
| any | Anything that calls the real API | `/paid-run` (you invoke it) | cost stated, INVALID checked, logged |
| 3:30 | Freeze, confirm, README, demo | `/freeze` | tests pass, claim survived the skeptic |
| 4:00 | Slides (11, design + tradeoffs) | `/present` | `slides/check.js` clean, notes on every slide |

If more than 20 minutes go by without progress, cut scope, don't push harder. Narrate what you're
doing and why. The interviewer reads the transcript as well as the code.

## Commands
```bash
bash setup.sh                                                        # once: venv, deps, tests, git, key check (free)
.venv/bin/python -m pytest -q                                        # kit + system tests (fake client, free)
.venv/bin/python evals/check_cases.py                                # case file sanity (free)
.venv/bin/python evals/run_eval.py --system evals.baselines:oracle --no-record   # harness proof (free)
.venv/bin/python smoke.py [ids]                                      # PAID: 3 cases, full usage
.venv/bin/python evals/run_eval.py --system src.system:run --workers 4 --label "<what changed>"   # PAID
.venv/bin/python evals/run_eval.py --system src.system:run --trials 3 --workers 4 --label "<claim>"  # PAID, for slides
.venv/bin/python evals/run_eval.py --system src.system:run --ids c01 c02 --no-record              # PAID, debug, writes nothing
python3 slides/deck.py && python3 -m http.server -d slides 8765      # build + serve the deck
```
**Paid commands** need the key, passed per command and never printed:
`ANTHROPIC_API_KEY="$(security find-generic-password -s anthropic-api-key -w)" <command>`. If the
trial provides a key in the env, use that instead. Model and effort come from `TRIAL_MODEL` /
`TRIAL_EFFORT` (defaults: `claude-opus-5-5`, `medium`).

## Layout
- `src/llm.py`: **the only place the SDK is called.** Logs tokens, cache hits, $ and latency per call.
- `src/agent_loop.py`: a hardened tool loop: terminal tools, one nudge, time budget, spend kept on errors, trace.
- `src/system.py`: the system under test. Contract: `run(inp, ctx) -> {"output", "usage", "note"?, "trace"?}`.
- `examples/agent_example.py`: how to wire tools into the contract.
- `evals/`: `cases.jsonl`, `scorer.py` (**the metric**), `run_eval.py`, `baselines.py` (harness tests + floor), `check_cases.py`.
- `results/RESULTS.md`: one row per run (the ablation table). `results/*.jsonl`: per-case rows with traces.
- `NOTES.md`: decision log, append-only. `DESIGN.md`: the one-pager. `slides/`: deck builder + `check.js`.

## Invariants (break one and the result is worthless)
1. **Never edit `evals/cases.jsonl` or `evals/scorer.py` to make a number go up.** A genuinely wrong
   label gets fixed openly: say so in NOTES.md, and re-run every row you'll compare.
2. **The system never sees labels**: no `expected` or `bucket`, and no reading `evals/` from `src/`.
   No eval-specific rules in prompts.
3. **One change per run.** Label it by what changed. After every run, append to NOTES.md:
   `HH:MM | change | score (by bucket), $/case, p95, errors | keep/revert | why`.
4. **Every paid run goes through `/paid-run`:** state the cost first, keep the machine awake, check
   INVALID. Runs with more than 10% infra errors are never reported.
5. **Numbers on slides need `--trials 3`,** or are labelled "single run". With n≈40, under ~5 points
   is noise. Always show the score per bucket: a system that always refuses can score well on the total.
   With 3 trials, also quote the "passes all 3" rate (the runner prints it, with the flaky ids):
   that's the reliability number. The mean alone hides cases that pass 2 times out of 3.
6. **Simplest thing first.** Every added component (router, sub-agents, RAG, memory, judge) needs an
   error-analysis finding that justifies it.
7. **No secrets** in code, logs, NOTES or chat. Keys come from the environment only.

## Claude API (when the system uses Claude)
- Use `src/llm.py`. Never call `anthropic` directly elsewhere. Consult the `claude-api` skill before
  using any feature you haven't used today.
- Opus 5.5: **no `thinking` param** (always on; `disabled` returns 400), **no forced `tool_choice`**
  (400), effort goes in `output_config`, no `temperature`.
- Static system prompt plus `cache_control={"type": "ephemeral"}` gives caching. Per-request values go
  in the user message.
- Append the assistant `content` unchanged. Return ALL tool_results in ONE user message. Handle
  `refusal`, `max_tokens` and `pause_turn`.

## Subagents
- `implementer` (Sonnet, own git worktree): one scoped change plus the eval command, and it returns a
  diff, the eval row and a branch. **Commit before delegating**: its worktree starts from the last
  commit. Run at most 2 at once, on different files. Review the diff, then `git merge refs/heads/<branch>`.
- `skeptic` (Opus; reads and re-measures, changes no files): give it a claim and it tries to disprove
  it. Run it before every number goes on a slide, and at the freeze.

## Gotchas we already paid for
- An idle Mac sleep mid-run produced 36 connection "errors", and the timeouts never fired. Keep the
  machine awake (`/paid-run` does this).
- Plain `pytest` once ran a paid `*_test.py` script. `pytest.ini` limits collection to `tests/`, and
  scripts run only under `__main__`.
- Inferring the outcome from free text let cases pass vacuously. Make the model call a terminal tool
  (`agent_loop` does).
- Tools in the same turn as `submit` were dropped. `agent_loop` runs them first.
- Calls kept running and spending after a harness timeout. The per-call timeout, the time budget, and
  the runner timeout at 300s fix that.
- A clarifying question that passed still contained a wrong price. The scorer doesn't read free text,
  so say that on a slide, or check facts in text.
- System Python is 3.9 and the SDK needs 3.10 or later, so always use `.venv/bin/python`.
