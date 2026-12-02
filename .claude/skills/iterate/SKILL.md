---
name: iterate
description: Run one improvement cycle - one scoped change with a stated hypothesis, implemented (optionally by the implementer agent in a worktree), evaluated, logged, then kept or reverted, with the skeptic agent attacking any claimed gain. Use when the user says iterate, improve, try X, or after error analysis picks a change.
---

# One change → measure → keep or revert (12:30–3:00)

1. **State the change and the hypothesis** in one line: which cases should flip and what must not
   move. If you can't name the cases, run `/error-analysis` first.
2. **Commit first** (`git add -A && git commit -m ...`). The implementer's worktree branches from
   the last commit, so uncommitted work is invisible to it.
3. **Implement it:**
   - Small changes (one prompt line, one parameter): do them directly.
   - Larger ones: delegate to the `implementer` agent with the exact change, files, constraints
     (never edit `evals/`), and the eval command. Run at most 2 in parallel, on different files.
     Review its diff before merging (`git merge refs/heads/<branch>`).
4. **Tests:** run `.venv/bin/python -m pytest -q`. Then `/paid-run full "<what changed>"`.
5. **Compare with the previous row, case by case:** `.venv/bin/python evals/failures.py --diff <before>.jsonl <after>.jsonl`. Which ids flipped in each direction? Do the
   flips match the hypothesis? Is cost or latency worse? Keep or revert, and say why in NOTES.md. Then `/slide-note`: a `decision` entry (chose/over/because/revisit) if kept, `reversal` if reverted, and a `result` entry with the new number.
6. **Before any number goes on a slide**, run the `skeptic` agent on the claim ("X raised the score
   from A to B because Y"). Then run `/paid-run confirm` if the gain is under ~10 points or rests on
   one trial. Put the skeptic's "what survives" sentence on the slide.

Cost/latency lever: once quality holds, `evals/sweep.py --dry-run`, then a sweep (via `/paid-run`)
answers "same score with a cheaper model or lower effort?". That's a strong tradeoffs slide.

Stop rule: after 2 changes that don't help, go back to error analysis. Don't keep tuning the prompt.
Budget about 3 changes before the code freeze.
