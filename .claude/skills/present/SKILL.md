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
9. Production system design: diagram plus 3–4 numbered tradeoffs, including the guardrails from
   DESIGN.md's "Risks and guardrails" (what's untrusted, what needs a person to confirm).
10. Next steps ranked by value per hour, with cost.
    Pull 2–3 from the production list below, each with the trigger that would justify it.
11. Open design decisions for the interviewers (2–3 cards).

**Build:**
- Copy layouts from `slides/build.py` into `slides/deck.py` (keep the CSS, helpers and JS), fill the
  content, and run `python3 slides/deck.py`. Set the output name to `slides/deck.html`.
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

## Production considerations (skipped today on purpose)
Use these for slides 9–10 and in Q&A. Say each as "not built, because <today's evidence>; I'd add
it when <trigger>, and measure it by <metric>". Never claim one is needed without a trigger: that's
the same rule as invariant 6.

| Not built today | When it becomes worth it | How you'd know it works |
|---|---|---|
| **Memory across sessions** (user preferences, past orders), with scopes, decay and conflict rules | Users repeat themselves across sessions; personalization is a stated goal | Repeat-request rate drops; no data leaks across users (test for it) |
| **Context compaction** (summarize old turns, keep recent ones verbatim; put big outputs in files and load slices) | Conversations or tool loops get long enough that cost or quality degrades with length | Quality and $/task stay flat as turn count grows |
| **Tool search / deferred tool loading** | Tool count grows past ~15–20, or tool definitions dominate input tokens | Input tokens per call drop with no loss in tool-choice accuracy |
| **Decision traces** (log *why* the agent chose, not just what) for audit and precedent | Decisions need review, appeal or audit, or a team wants to learn from past cases | Reviewers can answer "why did it do X?" from the log alone |
| **Online eval** (sample live traffic, judge it, feed failures back into the case set) | Real users, and drift between the eval set and live requests | Live score tracks the offline score; new failure types appear in the cases |

Today's trace in `results/*.jsonl` is the starting point for the last two: say so.
