---
name: baseline
description: Build the simplest end-to-end system in src/system.py (one LLM call, or the minimal tool loop from src/agent_loop.py), test it with the fake client, smoke-test 3 cases, then get the first real score into results/RESULTS.md. Use after the eval exists, when the user says build the baseline/first version/MVP, or whenever there's no real number yet.
---

# Baseline: a real number before lunch (10:15–12:00)

1. **Pick the simplest shape that could work:**
   - single LLM call → structured output → done; or
   - if tools are essential: copy `examples/agent_example.py` into `src/system.py` and swap in the
     trial's tools. Keep exactly two terminal tools ("done" and "ask"). `run_tool_loop` already
     handles nudges, timeouts, budgets and spend on errors.
   - No routers, sub-agents, memory, RAG or fine-tuning yet. Each one needs an error analysis to justify it.
2. **Prompt hygiene:**
   - the system prompt is static, so it caches;
   - per-request values (time, ids, user text) go in the user message;
   - state policy, not eval answers: never mention specific eval cases;
   - use the model and effort from env (`TRIAL_MODEL`, `TRIAL_EFFORT`);
   - for Opus 5.5, never send `thinking` or forced `tool_choice` (both return 400). Check the
     `claude-api` skill before using any API feature you're unsure of.
   **Tool design** (if the system has tools; `examples/agent_example.py` follows this):
   - as few tools as the task needs; wrap the trial's API rather than exposing every endpoint;
   - each description says when to use it, gives 1–2 example calls, and states what it returns
     (fields, units, empty case). Examples fix wrong parameters better than more prose;
   - results are short: ids and the fields the model needs, not whole records. `run_tool_loop`
     caps each result at 6000 chars (`max_result_chars`); if the trace shows `truncated`, make the
     tool return less rather than raising the cap;
   - bad input comes back as an error result the model can read and fix (the loop does this).
3. **Tests with the fake client** (`tests/fakes.py`): the request shape, one happy path, one failure
   path. Run `.venv/bin/python -m pytest -q`, then commit.
4. **Smoke test:** run `/paid-run smoke`, which covers 3 cases with full usage. Read every output by
   hand. Check that the cost per case is sane and that cache reads are above 0 after the first call
   (agents only).
5. **Full baseline:** run `/paid-run full "baseline: <model> <effort>"`.
6. Append the result to NOTES.md, then go straight to `/error-analysis` on the failures.

If the baseline is broken (most cases error out), fix the plumbing, not the prompt. Errors are infra
until proven otherwise.
