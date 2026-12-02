"""LLM-as-judge with yes/no criteria, for qualities code can't check (helpfulness, faithfulness, tone).

Report the judge NEXT TO the headline metric, never inside it, and only after calibrating it:
label ~20 outputs yourself, then run `evals/calibrate_judge.py` to get agreement and Cohen's kappa.

    from src.judge import judge
    v = judge(llm, {"grounded": "Is every price in the answer present in the source text?",
                    "complete": "Does the answer cover every item the user asked about?"},
              context=f"SOURCE:\\n{src}\\n\\nANSWER:\\n{ans}")
    v -> {"grounded": True, "complete": False, "_rationale": {...}}

Rules that make judges usable: one yes/no question per criterion; give the judge only the evidence it
needs; use a different (cheaper) model than the system if possible; never let it see the label.
"""
from __future__ import annotations

import os

from src.llm import LLM, structured

JUDGE_MODEL = os.environ.get("TRIAL_JUDGE_MODEL", "claude-sonnet-5-5")
SYSTEM = ("You are a strict evaluator. For each criterion, answer true only if the evidence clearly "
          "supports it; when unsure, answer false. Keep each rationale to one sentence.")


def judge(llm: LLM, criteria: dict, context: str, model: str = JUDGE_MODEL, effort: str = "low") -> dict:
    props = {}
    for name in criteria:
        props[name] = {"type": "object", "additionalProperties": False, "required": ["rationale", "verdict"],
                       "properties": {"rationale": {"type": "string"}, "verdict": {"type": "boolean"}}}
    schema = {"type": "object", "additionalProperties": False, "required": list(criteria), "properties": props}
    questions = "\n".join(f"- {k}: {q}" for k, q in criteria.items())
    out = structured(llm, system=SYSTEM, model=model, effort=effort, schema=schema,
                     user=f"CRITERIA (answer each):\n{questions}\n\nEVIDENCE:\n{context}")
    return {**{k: bool(out[k]["verdict"]) for k in criteria}, "_rationale": {k: out[k]["rationale"] for k in criteria}}
