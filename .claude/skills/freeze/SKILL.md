---
name: freeze
description: Code-freeze checklist (default 3:30pm) - stop features, confirm the headline number, run the skeptic, clean up the repo and README, and leave a demo that works. Use at the freeze time, when the user says freeze/wrap up/stop building, or when less than ~90 minutes remain before the presentation.
---

# Code freeze. From here on: bug fixes, README, slides only.

1. **Stop feature work.** Revert anything half-done (`git status`; commit or `git checkout` it).
2. **Headline number:**
   - If the best row isn't 3-trial yet and the budget allows, run `/paid-run confirm "<best>"`.
   - Otherwise label it "single run" everywhere.
   - Run the `skeptic` agent on the final claim and keep its "what survives" sentence.
3. **Tests and harness:** run `.venv/bin/python -m pytest -q`, then `git diff <first-eval-commit> -- evals/`
   to show the scorer and cases are unchanged (or that each change is explained in NOTES.md).
4. **README.md:** what it does, how to run it (setup, eval, demo), the results table, and known
   limitations. Anyone in the room should be able to rerun it.
5. **Demo:** one happy path and one interesting failure, with exact commands written down.
   Record a backup screen capture.
6. **NOTES.md:** make sure every run has its row, and add a "what I'd do next" list ranked by value per hour. Log the top 3–5 with `/slide-note next`, and 2–3 `question` entries for the interviewers.
7. Commit (`git commit -am "Freeze"`). Then run `/present`.
