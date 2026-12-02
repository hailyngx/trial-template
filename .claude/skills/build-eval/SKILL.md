---
name: build-eval
description: Build the eval set and scorer BEFORE the system - 30-50 labeled cases in evals/cases.jsonl across buckets (typical, hard/edge, should-refuse or impossible), a deterministic scorer with per-check eligibility in evals/scorer.py, and harness self-tests proving the scorer works. Use right after kickoff, or whenever the user asks for an eval, test set, benchmark or metric.
---

# Build the eval first (9:30–10:15)

The number is only as good as the harness. Prove the harness before trusting any number.

## 1. Cases: `evals/cases.jsonl`, one per line
`{"id", "bucket", "input": {...}, "expected": ..., "why": "what this case tests"}`
- Start from every example the trial gave you, then write more until you have 30–50.
- Buckets, so the score can be split:
  - `typical`;
  - `hard` / `edge`: tight constraints, boundary values, traps where something looks valid but isn't;
  - `should_refuse` / `impossible`: the right answer is to ask or decline;
  - `ambiguous`: missing or contradictory info.
- **Negatives matter.** If 40% of cases expect "ask/decline", an always-decline system scores 40%,
  so always report the score per bucket.
- If labels can be *computed* (a solver, a lookup, constraint checking), write a checker that proves
  every label, like `check_labels.py` in the rehearsal. Hand labels go wrong.
- `.venv/bin/python evals/check_cases.py` must pass.

## 2. Scorer: `evals/scorer.py`
- Deterministic checks first: correctness, schema, constraints, grounding. For grounding, every
  fact or id shown to the user must come from a tool or data source in that run.
- Each check returns True / False / **None when it doesn't apply**, so it can't pass vacuously.
- Return `{"passed", "score", "checks", "failed"}`. One headline metric.
- **Pin its meaning in `tests/test_scorer.py`:** replace the starter `KNOWN` examples with ones you
  (the user, not the model that wrote the scorer) write for this problem: 3+ correct outputs, 3+
  near-misses that must fail (one fact wrong, a constraint just over the limit, asks when it should
  answer and the reverse), each naming the check that catches it, and 1 where a check is None.
  `.venv/bin/python -m pytest -q tests/test_scorer.py` must pass. The contract tests in that file also
  prove, on every case, that the oracle passes and an empty output fails.
- If quality needs judgment (tone, helpfulness, facts in free text), use `src/judge.py` (yes/no criteria)
  as a *separate* reported number. Label about 20 outputs yourself, then run
  `evals/calibrate_judge.py labels.jsonl`. Trust it only at kappa ≥ 0.6. It is never part of the headline metric.

## 3. Prove the harness (no API cost)
```bash
for s in oracle always_none crasher; do .venv/bin/python evals/run_eval.py --system evals.baselines:$s --no-record; done
```
Expect oracle 100%, always_none 0%, crasher 0% with every case an error. Then add a **dumb floor**
to `evals/baselines.py` (rules, regex or the majority answer, no LLM) and record it:
`--system evals.baselines:floor --label "floor"`. That's the number the real system must beat.

## 4. Freeze it
Run `.venv/bin/python -m pytest -q` (all green), then commit: `git commit -am "Eval set + scorer"`. Then `/slide-note eval` (case mix + harness self-test numbers). From now on, never edit cases or the scorer to move a
number. A genuinely wrong label gets fixed openly: say so in NOTES.md and re-run every row you'll compare.
