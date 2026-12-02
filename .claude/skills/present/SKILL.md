---
name: present
description: Build the end-of-day presentation (about 11 slides, design and tradeoffs) as an HTML deck from DESIGN.md, NOTES.md and results/RESULTS.md, using the layouts and diagram helpers in slides/build.py, then verify fit, font sizes and arrow overlaps in the browser. Use after the code freeze, or when the user asks for slides, a deck or the presentation.
---

# Presentation (4:00–4:45). 25 min of talk, plus Q&A.

**Sources:** DESIGN.md (problem, metric), NOTES.md (decisions, error analysis, skeptic verdicts),
results/RESULTS.md (numbers), `git log` (story). Don't invent numbers: every figure must trace to a
results row.

**Outline** (one claim per slide; the title IS the claim, at most ~8 words, one line):
1. Title: the result in one number, with its caveat.
2. Problem and the one metric, plus assumptions and non-goals.
3. What I built: text + figure, with the architecture diagram.
4. How I evaluated: case mix by bucket, and the harness self-tests (oracle 100 / none 0 / floor).
5. Results table: floor → baseline → each iteration, with score, per-bucket scores, $/case, p95.
6. Error analysis: the root cause, with baseline vs. after examples side by side.
7. Decisions and tradeoffs: "Chose X over Y because…; revisit if…" (4–5 rows).
8. How I worked: the review that caught bugs before money was spent, guardrails, total spend.
9. Production system design: diagram plus 3–4 numbered tradeoffs.
10. Next steps ranked by value per hour, with cost.
11. Open design decisions for the interviewers (2–3 cards).

**Build:**
- The deck is already mostly written: `python3 slides/deck.py` turns DESIGN.md, results/RESULTS.md and
  every `/slide-note` entry (`slides/story.jsonl`) into `slides/deck.html`. Fill gaps by adding story
  entries, not by hand-editing HTML.
- For a custom slide (like the production system design), add it in `slides/deck.py` using the
  helpers from `slides/build.py` (`node`, `group`, `edge`, `lab`, `figure`, `cards`).
- Type floor: at least 24px body and at least 16px anywhere on a 1280×720 slide (18pt / 12pt).
  Don't shrink fonts to fit: cut words, or split the slide.
- Every diagram uses `node / group / edge / lab`: blue only for the focus, a red edge for the failure
  path, and verbs on the arrows.
- Speaker notes on every slide: what to say, and which caveat to raise before you're asked.

**Verify:**
- Serve the folder (`python3 -m http.server -d slides`), open it in the browser tool, and run
  `slides/check.js`. Fix everything it reports, then look at every slide by eye.
- Record a backup demo (screen capture) and check it plays.
- Commit the deck.
