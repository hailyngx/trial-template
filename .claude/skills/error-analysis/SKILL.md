---
name: error-analysis
description: Read the failing cases from the latest eval run, group them into a failure taxonomy with counts and concrete examples, find root causes, and pick the ONE change most likely to fix the biggest group. Use after any eval run with failures, when the user asks why it fails, what to fix next, or before choosing an iteration.
---

# Error analysis: read failures, don't guess

1. Run `.venv/bin/python evals/failures.py` (newest run; add `--bucket X` or a file path). It groups
   failures by failed check, with expected vs output and the tool trace. Skip runs that RESULTS.md
   marks INVALID.
2. Read **every** failure if there are 20 or fewer; otherwise read 20, spread across buckets.
   Paste the real output each time, not a paraphrase.
3. Group them into 2–5 categories by **root cause**, not symptom. "Treats ingredients as a meal" is a
   cause; "servings check failed" is a symptom. Give counts, and 1–2 case ids per category as examples.
4. For each category, decide whether it's:
   - a system bug (plumbing, parsing, timeouts);
   - a missing policy (the prompt never says X);
   - a capability gap (the model can't do it); or
   - **a label or metric problem**. Flag these to the user; never silently "fix" the eval.
5. Pick ONE change for the biggest fixable category, with a hypothesis that names the cases it
   should flip ("t05, t09 should pass; nothing else should move"). Prefer product policy that's
   written in DESIGN.md over anything that copies the scorer's rules into the prompt: copying the
   scorer is teaching to the test.
6. Write the taxonomy table and the chosen change into NOTES.md (this becomes the error-analysis slide),
   then hand off to `/iterate`. Log the top category with `/slide-note finding` (with 1–2 `--example` rows).

Watch for: passes that look wrong (right outcome, wrong reason or a wrong fact in the text), clusters
of infra errors, and buckets at 100% that may be too easy.
