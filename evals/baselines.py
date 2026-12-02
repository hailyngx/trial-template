"""Fake systems that test the HARNESS before any real number is trusted. Run all of them first:

    for s in oracle always_none crasher; do .venv/bin/python evals/run_eval.py --system evals.baselines:$s --label "harness: $s" --no-record; done

oracle       returns the label             -> must score 100%   (labels and scorer agree)
always_none  returns nothing               -> must score 0%     (no vacuous passes)
crasher      raises                        -> 0%, every case an error, harness survives
Add a trial-specific "dumb floor" (rules/regex/majority answer) as the honest number to beat.
"""
from __future__ import annotations

import json
from pathlib import Path

_CASES = Path(__file__).resolve().parent / "cases.jsonl"
_BY_INPUT = {json.dumps(c["input"], sort_keys=True): c for c in map(json.loads, filter(str.strip, _CASES.read_text().splitlines()))}
ZERO = {"llm_calls": 0, "cost_usd": 0.0}


def oracle(inp: dict, ctx: dict) -> dict:
    case = _BY_INPUT[json.dumps(inp, sort_keys=True)]  # cheats on purpose
    return {"output": case.get("expected"), "usage": ZERO}


def always_none(inp: dict, ctx: dict) -> dict:
    return {"output": None, "usage": ZERO}


def crasher(inp: dict, ctx: dict) -> dict:
    raise RuntimeError("simulated crash")
