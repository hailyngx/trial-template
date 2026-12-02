---
name: slide-note
description: Log something worth telling on the end-of-day slides (a design choice, eval result, finding, decision, reversal, process catch, next step or open question) with slides/story.py, then rebuild the living deck. Use right after building something new, finishing an eval run, completing an error analysis, keeping or reverting a change, or when the user says "add this to the slides".
---

# Keep the deck current: one entry per thing worth telling

1. Pick the kind, and write the title as a **claim** of at most ~8 words ("Sizes read as separate items",
   not "Error analysis"):

   | When | Kind | Useful flags |
   |---|---|---|
   | built or changed a component | `design` | `--flow "Input > Part*: role > Output"` (* = focus) |
   | eval set / harness proven | `eval` | `-b "oracle 100 · none 0 · floor N"` |
   | an eval run finished | `result` | `--metric "81%" --evidence results/<file>.jsonl -b "single run, n=40"` |
   | error analysis done | `finding` | `--example "input | before | after"` (repeatable) |
   | kept a change / chose an approach | `decision` | `--chose X --over Y --because Z --revisit W` |
   | reverted or changed your mind | `reversal` | `-b "what broke, what now"` |
   | review caught a bug, a guardrail worked | `process` | `-b "what was caught, when"` |
   | idea for later | `next` | `-b "why" --cost "~$N"` |
   | needs the interviewer's judgment | `question` | `-b "option A vs B tradeoff"` |

2. Run it, e.g.
   `python3 slides/story.py add result "Baseline reaches 81% strict F1" --metric "81%" --evidence results/1043_baseline.jsonl -b "single run, n=40"`
   - Every number must trace to a results file or a command output. Put it in `--evidence`.
   - Add `--notes "..."` for what to *say* (the caveat to raise before being asked).
3. Rebuild: `python3 slides/deck.py`. Once in a while, open `slides/deck.html` and run `slides/check.js`.
4. Fix mistakes with `python3 slides/story.py list` and `drop <n>`. Never edit numbers by hand.

Keep it cheap: one entry takes about 10 seconds. Don't add a slide per tiny step; one per decision
or result the audience should remember.
