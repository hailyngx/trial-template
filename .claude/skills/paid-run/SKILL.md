---
name: paid-run
description: Run anything that calls the real model API (smoke test, full eval, 3-trial confirmation) with cost estimate, key handling, keep-awake and INVALID-run checks. Only when the user invokes /paid-run.
disable-model-invocation: true
argument-hint: smoke [ids] | full "label" | confirm "label"
---

# Paid run protocol. Every step, every time.

Mode and label: `$ARGUMENTS` (`smoke`, `full "label"`, or `confirm "label"`).

1. **State the cost before running.** Use $/case from the latest smoke test (`results/smoke.jsonl`)
   × cases × trials. If there's no smoke result yet, the mode must be `smoke`. If the estimate is over
   ~$5, or over 20% of the remaining budget, ask the user first.
2. **Credentials, never printed.** Use the env var if it's set. Otherwise prefix the command with
   `ANTHROPIC_API_KEY="$(security find-generic-password -s anthropic-api-key -w)"`.
   Never echo, log or paste a key, and never put one in a file.
3. **Keep the machine awake** for anything longer than a minute: call the keep-awake tool with
   `until: session_idle` before starting. An idle-sleep mid-run once produced 36 fake connection
   errors, and the timeouts never fired.
4. **Run it:**
   - smoke: `.venv/bin/python smoke.py [ids]`
   - full: `.venv/bin/python evals/run_eval.py --system src.system:run --workers 4 --label "<label>"`
   - confirm: the same with `--trials 3` (required for any number that goes on a slide).
   - Run in the foreground with a long timeout. If it goes to the background, don't start a second copy.
5. **Check before reporting:**
   - `INVALID` in the output means more than 10% infra errors: don't report the score; fix the cause
     and re-run.
   - Errors that aren't infra (refusal, turn_limit, no_terminal_tool) are real failures. Count them.
   - Cache-read share should be above 0 for multi-call systems.
   - Compare the logged $ with the estimate.
6. **Log it:** append to NOTES.md
   `HH:MM | change | score (per bucket), $/case, p95, errors | keep/revert | why`, then commit
   RESULTS.md and NOTES.md.
