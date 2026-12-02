# DESIGN — <project>

## Problem
<Who has the problem, what they do today, and what a good outcome looks like. 3–4 sentences.>

## The one success metric
**<name>:** <exact definition, and how it's computed (deterministic check? judge? human labels?)>
Also tracked, but not the target: $/task, p50/p95 latency, <quality judge>, <other guardrails>.

## Assumptions
- <...>

## Non-goals (today)
- <...>

## Risks and guardrails
- **Untrusted input:** <which text the model reads that a third party could write: user text, item names, reviews, web pages>
- **Actions:** <what the system can change or send, and which of those a person must confirm>
- **Private data:** <what it can see>. If untrusted input, actions and private data all apply, say how they're kept apart.
- **Worst plausible failure:** <e.g. a confident wrong answer, overspend> → <the check that catches it>

## Clarifying questions for the interviewer
1. <Which error costs more: X or Y?>
2. <What counts as success on ambiguous inputs?>
3. <Is the provided data representative of the held-out set? What's the budget for tool and LLM calls?>

## Timeboxed plan → <freeze time> code freeze
| Time | Work | Exit criterion |
|---|---|---|
| 9:00–9:30 | This doc and the questions | Interviewer has seen it |
| 9:30–10:15 | Eval set first, plus the scorer | Scorer runs on a dummy system |
| 10:15–11:30 | Simplest end-to-end baseline | Runs on 5 cases |
| 11:30–12:00 | Full eval | **Baseline row before lunch** |
| 12:00–12:30 | Lunch + check-in | — |
| 12:30–2:30 | 2 improvements, one variable each | One row per change |
| 2:30–3:00 | Error analysis: taxonomy + top fix | Counts per failure type |
| 3:00–3:30 | Reruns for variance, README | **Freeze** |
| 3:30–5:00 | Slides, demo script, backup recording, dry run | — |
