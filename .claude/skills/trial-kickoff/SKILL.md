---
name: trial-kickoff
description: Turn the trial problem in PROMPT.md into a one-page DESIGN.md (problem, ONE success metric, assumptions, non-goals, 3 clarifying questions, timeboxed plan) and fill the Trial specifics block in CLAUDE.md. Use at the very start of the work trial, before any code, or when the user pastes a new problem statement.
---

# Trial kickoff (9:00–9:30). No code in this step.

1. Read `PROMPT.md` twice, plus anything it points to (data files, APIs, starter repo). List every
   input you were given, with its shape: fields, sizes, and what's missing.
2. Write `DESIGN.md` from its template. Keep it to one page:
   - **Problem:** who has it, what good looks like. 3–4 sentences.
   - **ONE success metric**, computable by code where possible: exact definition, the cases it
     applies to, and what counts as a pass. Put guardrail metrics next to it (cost, p95 latency,
     an LLM-judged quality score) but don't optimize them.
   - **Assumptions** (each one testable) and **non-goals** (things you're explicitly not doing today).
   - **Risks and guardrails**, 3–4 lines: untrusted input the model reads, actions it can take
     (and which need a person to confirm), private data it sees, and the worst plausible failure
     with the check that catches it. Untrusted input + actions + private data together is the
     dangerous combination: say how the design keeps them apart.
   - **3 clarifying questions** for the interviewer, the ones whose answers change the design.
     Always consider:
     1. Which error costs more?
     2. What's success on an ambiguous or impossible input?
     3. Is the provided data representative of the held-out set? What's the spend or compute budget?
   - **Timeboxed plan** to the code freeze (default 3:30), with an exit criterion per block.
     A baseline number before lunch is non-negotiable.
3. Fill the **Trial specifics** block at the top of `CLAUDE.md`: problem in one line, the metric,
   the real run/eval commands, the freeze time, and the budget.
4. Commit: `git add -A && git commit -m "Kickoff: design + metric"`.
5. **Stop and show the user** DESIGN.md and the 3 questions. Don't start building until they say go;
   they may need to ask the interviewer first.

Red flags to call out: a metric that needs an LLM to compute, no negative or edge cases in the given
data, no budget stated, or an ambiguous success criterion.
