"""Tests for THE metric. Free, no network. /build-eval fills KNOWN in when it writes the trial's scorer.

The contract tests below hold for any scorer. KNOWN pins the scorer's meaning with outputs YOU wrote:
when you replace evals/scorer.py, these fail until you replace the examples too. That's on purpose.
Write them by hand (not the model that wrote the scorer), including near-misses that must FAIL:
  * 3+ clearly correct outputs                       -> pass
  * 3+ near-misses (right shape, one fact wrong;      -> fail, and name the check that should catch it
    a constraint just over the limit; an ask when
    it should have answered, and the reverse)
  * 1 case where a check doesn't apply                -> that check is None, never True
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from evals import baselines, run_eval  # noqa: E402
from evals.scorer import score  # noqa: E402

# (why, case, output, should_pass, check that must fail or be None, or None)
# REPLACE these starter examples with the trial's own at /build-eval.
KNOWN = [
    ("exact answer", {"expected": "Paris"}, "Paris", True, None),
    ("case and spacing don't matter", {"expected": "Paris"}, "  paris ", True, None),
    ("agent-style answer dict", {"expected": "5"}, {"type": "answer", "answer": "5"}, True, None),
    ("wrong answer", {"expected": "Paris"}, "Lyon", False, "matches_expected"),
    ("near-miss: extra words", {"expected": "5"}, "The answer is 5", False, "matches_expected"),
    ("no output never passes", {"expected": "5"}, None, False, "produced_output"),
    ("no label: the check doesn't apply", {"expected": None}, "anything", True, "matches_expected"),
]


@pytest.mark.parametrize("why,case,output,should_pass,check", KNOWN, ids=[k[0] for k in KNOWN])
def test_known_outputs(why, case, output, should_pass, check):
    s = score(case, {"output": output})
    assert s["passed"] is should_pass, f"{why}: expected passed={should_pass}, got {s}"
    if check and should_pass:
        assert s["checks"][check] is None, f"{why}: {check} should not apply (None), got {s['checks'][check]}"
    elif check:
        assert check in s["failed"], f"{why}: {check} should be the failing check, got {s['failed']}"


def contract(s):
    assert set(s) >= {"passed", "score", "checks", "failed"}, f"missing keys in {s}"
    assert isinstance(s["passed"], bool) and 0.0 <= s["score"] <= 1.0
    assert all(v in (True, False, None) for v in s["checks"].values()), "checks must be True / False / None"
    assert set(s["failed"]) == {k for k, v in s["checks"].items() if v is False}, "failed must list exactly the False checks"
    assert s["passed"] == (not s["failed"] and any(v is not None for v in s["checks"].values())), \
        "passed must mean: at least one check applied, and none failed"


CASES = run_eval.load_cases()


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_contract_on_every_case(case):
    """On every real case: the oracle passes, nothing passes vacuously, and scoring is deterministic."""
    good = score(case, baselines.oracle(case["input"], {}))
    contract(good)
    assert good["passed"], f"{case['id']}: its own label fails the scorer: the label or the scorer is wrong"
    empty = score(case, {"output": None})
    contract(empty)
    assert not empty["passed"], f"{case['id']}: an empty output passes, so the metric is vacuous here"
    assert score(case, baselines.oracle(case["input"], {})) == good, "the scorer must be deterministic"
    json.dumps(good)  # results rows are JSON


def test_scorer_does_not_mutate_inputs():
    case, result = {"id": "x", "expected": "Paris", "input": {"text": "q"}}, {"output": "Paris", "usage": {}}
    before = json.dumps([case, result], sort_keys=True)
    score(case, result)
    assert json.dumps([case, result], sort_keys=True) == before
