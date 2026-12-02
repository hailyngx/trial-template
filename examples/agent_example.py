"""Worked example: wire a tool-using agent into the system contract with run_tool_loop.

Copy this into src/system.py when the problem needs tools. Replace TOOLS/dispatch with the
trial's real tools. Keep exactly two terminal tools: one for "done", one for "ask the user".
"""
from __future__ import annotations

from src.agent_loop import run_tool_loop
from src.llm import LLM

SYSTEM = """You help users by calling tools. Policy:
- Use only facts returned by tools in this session; never invent ids or numbers.
- When you are done, call finish with the answer. If essential information is missing,
  contradictory or impossible, call ask_user with one concise question that says why."""

TOOLS = [
    {"name": "lookup", "description": (
        "Look up one record by its exact key. Use it before stating any value to the user. "
        'Example: {"key": "a"}. Returns {"key", "value"} or {"error": "not found"}.'),
     "input_schema": {"type": "object", "properties": {"key": {"type": "string"}}, "required": ["key"]}},
    {"name": "finish", "description": "Terminal. Final answer for the user.",
     "input_schema": {"type": "object", "properties": {"answer": {"type": "string"}}, "required": ["answer"]}},
    {"name": "ask_user", "description": "Terminal. Ask ONE clarifying question instead of answering.",
     "input_schema": {"type": "object", "properties": {"question": {"type": "string"}, "reason": {"type": "string"}},
                      "required": ["question", "reason"]}},
]

DATA = {"a": {"key": "a", "value": 1}}  # stand-in for the trial's API / database


def dispatch(name: str, args: dict):
    if name == "lookup":
        if "key" not in args:
            raise ValueError("missing 'key'")
        return DATA.get(args["key"], {"error": "not found"})
    raise ValueError(f"unknown tool {name}")


def run(inp: dict, ctx: dict) -> dict:
    llm = LLM(ctx.get("client"))
    out = run_tool_loop(llm, system=SYSTEM, tools=TOOLS, first_message=inp["text"], dispatch=dispatch,
                        terminal=("finish", "ask_user"))
    t = out["terminal"]
    if out["status"] != "done" or t is None:
        return {"output": None, "usage": out["usage"], "note": out["note"], "trace": out["trace"]}
    if t["name"] == "ask_user":
        return {"output": {"type": "ask", "question": t["input"].get("question")}, "usage": out["usage"], "trace": out["trace"]}
    return {"output": {"type": "answer", "answer": t["input"].get("answer")}, "usage": out["usage"], "trace": out["trace"]}
