"""The ONE success metric lives here. REPLACE the checks for the trial's problem, then freeze it.

score(case, result) -> {"passed": bool, "score": float 0..1, "checks": {name: True|False|None}, "failed": [names]}

Rules that kept the rehearsal honest:
  * Deterministic checks first (exact values, schema, constraints, grounding). LLM judges come later,
    calibrated against your own labels, and are reported next to the metric, not inside it.
  * Every check has an eligibility step: return None when it doesn't apply to the case,
    so it can't pass vacuously and inflate the score.
  * Never edit this file to make a number go up. If a label is wrong, fix the label, say so in NOTES.md,
    and re-run every row you will compare.
"""
from __future__ import annotations

import re


def norm(x) -> str:
    if isinstance(x, dict):  # agent-style outputs: {"type": "answer", "answer": ...}
        x = x.get("answer", x.get("question", x))
    return re.sub(r"\s+", " ", str(x)).strip().lower()


def score(case: dict, result: dict) -> dict:
    out, exp = result.get("output"), case.get("expected")
    checks = {
        "produced_output": out is not None,
        # starter check: normalized exact match. Replace with the real definition of "correct".
        "matches_expected": (norm(out) == norm(exp)) if (exp is not None and out is not None) else (None if exp is None else False),
    }
    applicable = {k: v for k, v in checks.items() if v is not None}
    passed = bool(applicable) and all(applicable.values())
    return {"passed": passed, "score": float(passed), "checks": checks,
            "failed": [k for k, v in applicable.items() if not v]}
