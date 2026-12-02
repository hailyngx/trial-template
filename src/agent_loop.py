"""A reusable, hardened tool-calling loop (Claude Messages API, manual loop).

Battle-tested in the rehearsal. It bakes in the fixes a skeptic review found:
  * the outcome is never inferred from free text: the model must call a terminal tool
    (one nudge, then error);
  * non-terminal tools in the same turn as a terminal one still run;
  * every call has a timeout, the whole run has a time budget, and spend is reported even on errors;
  * the assistant turn is appended unchanged (keeps thinking blocks), and all tool_results go back
    in ONE user message;
  * no `thinking`, no forced `tool_choice` (both 400 on Opus 5.5); effort goes in `output_config`;
  * each tool result sent to the model is capped (`max_result_chars`, 0 = off) with a note saying
    what was cut, so one big search result can't bloat the rest of the run. The trace records `truncated`.

    out = run_tool_loop(llm, system=SYSTEM, tools=TOOLS, first_message="...", dispatch=my_dispatch,
                        terminal=("submit", "ask_user"))
    out -> {"status": "done"|"error", "terminal": {"name", "input"} | None, "note", "turns", "trace", "usage"}
"""
from __future__ import annotations

import json
import time
from typing import Callable, Iterable, Optional

from src.llm import EFFORT, MODEL, LLM

NUDGE = "You must finish by calling one of these tools: {names}."


def _short(x, n=300) -> str:
    s = x if isinstance(x, str) else json.dumps(x, default=str)
    return s if len(s) <= n else s[:n] + f"…(+{len(s) - n} chars)"


def run_tool_loop(llm: LLM, *, system: str, tools: list, first_message, dispatch: Callable[[str, dict], object],
                  terminal: Iterable[str], model: str = MODEL, effort: str = EFFORT, max_tokens: int = 16000,
                  max_turns: int = 12, time_budget_s: float = 90, per_call_timeout: float = 60,
                  cache: bool = True, extra: Optional[dict] = None, max_result_chars: int = 6000) -> dict:
    terminal = tuple(terminal)
    messages = [{"role": "user", "content": first_message}]
    trace: list = []
    t0, turns, nudged = time.time(), 0, False

    def done(status: str, note: Optional[str] = None, term=None) -> dict:
        return {"status": status, "note": note, "terminal": term, "turns": turns, "trace": trace,
                "usage": {**llm.usage(), "turns": turns}, "messages": messages}

    try:
        while turns < max_turns:
            remaining = time_budget_s - (time.time() - t0)
            if remaining <= 0:
                return done("error", "time_budget")
            turns += 1
            params = dict(model=model, max_tokens=max_tokens, system=system, tools=tools, messages=messages,
                          output_config={"effort": effort}, **(extra or {}))
            if cache:
                params["cache_control"] = {"type": "ephemeral"}  # auto-cache the stable prefix
            resp = llm.create(timeout=min(per_call_timeout, max(5, remaining)), **params)
            stop = resp.stop_reason
            if stop == "refusal":
                return done("error", "refusal")
            if stop == "max_tokens":
                return done("error", "max_tokens")
            messages.append({"role": "assistant", "content": resp.content})  # unchanged
            uses = [b for b in resp.content if getattr(b, "type", None) == "tool_use"]
            if not uses:
                if stop == "pause_turn":
                    continue
                if nudged:
                    return done("error", "no_terminal_tool")
                nudged = True
                messages.append({"role": "user", "content": NUDGE.format(names=", ".join(terminal))})
                continue
            results = []
            for b in uses:
                if b.name in terminal:
                    continue
                ts = time.time()
                try:
                    out = dispatch(b.name, b.input if isinstance(b.input, dict) else {})
                    content, ok = json.dumps(out, default=str), True
                except Exception as e:  # bad args / unknown tool / tool crash: let the model recover
                    content, ok = f"{type(e).__name__}: {e}", False
                cut = len(content) - max_result_chars
                if max_result_chars and cut > 0:  # a huge result bloats every later turn's input cost
                    content = content[:max_result_chars] + (
                        f"\n…[truncated {cut} chars. Ask for fewer results or a narrower query.]")
                trace.append({"turn": turns, "tool": b.name, "args": _short(b.input), "ok": ok,
                              "result": _short(content), "ms": round(1000 * (time.time() - ts)),
                              **({"truncated": cut} if max_result_chars and cut > 0 else {})})
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": content,
                                **({} if ok else {"is_error": True})})
            term = next((b for b in uses if b.name in terminal), None)
            if term is not None:  # no further API call, so the unanswered terminal tool_use is fine
                trace.append({"turn": turns, "tool": term.name, "args": _short(term.input), "ok": True, "terminal": True})
                return done("done", None, {"name": term.name, "input": term.input if isinstance(term.input, dict) else {}})
            messages.append({"role": "user", "content": results})
        return done("error", "turn_limit")
    except Exception as e:  # spend stays visible even when a call fails (auth, 4xx, exhausted retries)
        return done("error", f"{type(e).__name__}: {e}"[:300])
