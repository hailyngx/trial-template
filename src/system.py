"""The system under test. REPLACE the body of `run` with the real thing on trial day.

Contract (the eval runner relies on it):
    run(inp: dict, ctx: dict) -> {"output": <anything the scorer understands>,
                                  "usage": {"llm_calls", "cost_usd", ...},   # from LLM.usage()
                                  "note": optional str, "trace": optional list}
    inp = the case's "input" only (never "expected" or labels)
    ctx = {"client": optional injected Anthropic client (tests use a fake)}

The starter below is the simplest possible baseline: one LLM call, text answer. Make it work
end to end and score it BEFORE adding tools, agents or anything clever.
For a tool-using agent, see `src/agent_loop.py` and `examples/agent_example.py`.
"""
from __future__ import annotations

from src.llm import EFFORT, MODEL, LLM, text_of

SYSTEM = "You are a precise assistant. Answer with only the final answer, no preamble."  # static => cacheable


def run(inp: dict, ctx: dict) -> dict:
    llm = LLM(ctx.get("client"))
    try:
        resp = llm.create(timeout=60, model=MODEL, max_tokens=4000, system=SYSTEM,
                          output_config={"effort": EFFORT},
                          messages=[{"role": "user", "content": inp["text"]}])
        if resp.stop_reason == "refusal":
            return {"output": None, "usage": llm.usage(), "note": "refusal"}
        return {"output": text_of(resp), "usage": llm.usage()}
    except Exception as e:  # keep spend visible on failure
        return {"output": None, "usage": llm.usage(), "note": f"{type(e).__name__}: {e}"[:300]}
