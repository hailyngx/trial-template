"""Tests for the reusable kit: LLM wrapper, agent loop, eval runner. No network, no cost."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fakes import FakeClient, resp, text, tu  # noqa: E402

from evals import run_eval  # noqa: E402
from src import agent_loop, system  # noqa: E402
from src.llm import LLM  # noqa: E402

TOOLS = [{"name": n, "description": n, "input_schema": {"type": "object", "properties": {}}}
         for n in ("lookup", "finish", "ask_user")]
seen = []


def dispatch(name, args):
    seen.append(name)
    if name == "lookup":
        return {"ok": True, **args}
    raise ValueError("unknown tool " + name)


def loop(script, **kw):
    seen.clear()
    c = FakeClient(script)
    out = agent_loop.run_tool_loop(LLM(c), system="S", tools=TOOLS, first_message="hi", dispatch=dispatch,
                                   terminal=("finish", "ask_user"), **kw)
    return out, c


def test_request_shape_is_valid_for_opus_5_5():
    out, c = loop([resp(tu("lookup", key="a")), resp(tu("finish", answer="x"))])
    assert out["status"] == "done" and out["terminal"]["input"] == {"answer": "x"}
    for kw in c.kwargs:
        assert "thinking" not in kw and "tool_choice" not in kw and "temperature" not in kw
        assert kw["output_config"]["effort"] and kw["cache_control"] == {"type": "ephemeral"}
    assert len({kw["system"] for kw in c.kwargs}) == 1  # static => cacheable
    assert out["usage"]["llm_calls"] == 2 and out["usage"]["cost_usd"] > 0


def test_tools_in_same_turn_as_terminal_still_run():
    out, _ = loop([resp(tu("lookup", key="a"), tu("finish", answer="x"))])
    assert seen == ["lookup"] and out["status"] == "done"


def test_parallel_results_go_back_in_one_message():
    out, c = loop([resp(tu("lookup", key="a"), tu("lookup", key="b")), resp(tu("finish", answer="x"))])
    last_user = c.kwargs[1]["messages"][-1]
    assert last_user["role"] == "user" and len(last_user["content"]) == 2


def test_tool_error_is_returned_not_raised():
    out, c = loop([resp(tu("nope")), resp(tu("finish", answer="x"))])
    r = c.kwargs[1]["messages"][-1]["content"][0]
    assert r["is_error"] is True and out["status"] == "done" and out["trace"][0]["ok"] is False


def test_text_only_end_gets_one_nudge_then_error():
    out, c = loop([resp(text("done!"), stop="end_turn"), resp(text("really"), stop="end_turn")])
    assert out == {**out, "status": "error", "note": "no_terminal_tool"}
    assert "finish" in c.kwargs[1]["messages"][-1]["content"]


def test_nudge_then_terminal_succeeds():
    out, _ = loop([resp(text("done!"), stop="end_turn"), resp(tu("ask_user", question="q?", reason="r"))])
    assert out["status"] == "done" and out["terminal"]["name"] == "ask_user"


def test_turn_limit_time_budget_refusal_and_crash():
    assert loop([resp(tu("lookup"))] * 3, max_turns=3)[0]["note"] == "turn_limit"
    out, c = loop([resp(tu("lookup"))], time_budget_s=-1)
    assert out["note"] == "time_budget" and not c.kwargs
    assert loop([resp(stop="refusal")])[0]["note"] == "refusal"
    out, _ = loop([resp(tu("lookup")), RuntimeError("503 after retries")])
    assert "RuntimeError" in out["note"] and out["usage"]["llm_calls"] == 1  # spend kept


def test_per_call_timeout_uses_with_options():
    class WO(FakeClient):
        def with_options(self, **o):
            self.opts = o
            return self
    c = WO([resp(tu("finish", answer="x"))])
    LLM(c).create(timeout=7, model="claude-opus-5-5", messages=[])
    assert c.opts == {"timeout": 7, "max_retries": 1}


def test_system_contract_and_runner_end_to_end(tmp_path):
    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps({"id": "x1", "bucket": "b", "input": {"text": "hi"}, "expected": "hello"}) + "\n")
    c = FakeClient([resp(text("Hello"), stop="end_turn")])
    row = run_eval.run_one(system.run, run_eval.load_cases(cases)[0], 0, 30, client=c)
    assert row["passed"] and row["cost_usd"] > 0 and row["error"] is None


def test_runner_counts_crashes_and_flags_infra_errors():
    rows = [{"trial": 0, "passed": False, "bucket": "b", "failed": ["x"], "score": 0.0, "cost_usd": 0, "llm_calls": 0,
             "latency_s": 1, "usage": {}, "error": "APIConnectionError: Connection error."} for _ in range(5)]
    s = run_eval.summarize(rows, 1)
    assert s["invalid"] and s["infra_errors"] == 5


def test_harness_baselines():
    cases = run_eval.load_cases()
    from evals import baselines
    for fn, expect in ((baselines.oracle, True), (baselines.always_none, False), (baselines.crasher, False)):
        rows = [run_eval.run_one(fn, c, 0, 10) for c in cases]
        assert all(r["passed"] is expect for r in rows), fn.__name__


def test_structured_sends_schema_and_parses():
    from src.llm import structured
    c = FakeClient([resp(text('{"a": 1}'), stop="end_turn")])
    out = structured(LLM(c), system="S", user="u", schema={"type": "object", "properties": {"a": {"type": "integer"}},
                                                             "required": ["a"], "additionalProperties": False})
    kw = c.kwargs[0]
    assert out == {"a": 1} and kw["output_config"]["format"]["type"] == "json_schema" and "effort" in kw["output_config"]
    import pytest
    with pytest.raises(ValueError):
        structured(LLM(FakeClient([resp(stop="refusal")])), system="S", user="u", schema={})


def test_judge_returns_booleans_and_rationales():
    from src.judge import judge
    c = FakeClient([resp(text('{"grounded": {"rationale": "ok", "verdict": true}, "complete": {"rationale": "no", "verdict": false}}'), stop="end_turn")])
    v = judge(LLM(c), {"grounded": "q1?", "complete": "q2?"}, "ctx")
    assert v["grounded"] is True and v["complete"] is False and v["_rationale"]["complete"] == "no"
    assert set(c.kwargs[0]["output_config"]["format"]["schema"]["required"]) == {"grounded", "complete"}


def test_kappa_math():
    from evals.calibrate_judge import kappa
    assert kappa([(True, True), (False, False)] * 5) == (1.0, 1.0)
    a, k = kappa([(True, True), (True, False), (False, False), (False, True)])
    assert a == 0.5 and abs(k) < 1e-9


def test_failures_viewer_and_diff(tmp_path, capsys):
    from evals import failures
    rows = [{"id": "a", "trial": 0, "passed": False, "bucket": "b", "failed": ["x"], "expected": 1, "output": 2},
            {"id": "b", "trial": 0, "passed": True, "bucket": "b", "failed": []}]
    p = tmp_path / "r.jsonl"; p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    q = tmp_path / "s.jsonl"; q.write_text("".join(json.dumps({**r, "passed": not r["passed"]}) + "\n" for r in rows))
    failures.show(failures.load(p), 3, None); failures.diff(p, q)
    out = capsys.readouterr().out
    assert "=== x" in out and "fixed  (1): a" in out and "broken (1): b" in out


def test_living_deck_builds_from_story(tmp_path, monkeypatch):
    import importlib
    import subprocess
    root = tmp_path / "kit"
    (root / "slides").mkdir(parents=True)
    for f in ("build.py", "story.py", "deck.py"):
        (root / "slides" / f).write_text((ROOT / "slides" / f).read_text())
    (root / "DESIGN.md").write_text("# DESIGN — X\n\n## Problem\nP\n\n## The one success metric\n**M**\n")
    run = lambda *a: subprocess.run([sys.executable, str(root / "slides" / "story.py"), *a], check=True, capture_output=True)  # noqa: E731
    run("add", "design", "One call does it", "--flow", "In > Core*: role > Out")
    run("add", "result", "Baseline hits 80%", "--metric", "80%")
    run("add", "decision", "Rule over regex", "--chose", "rule", "--over", "regex", "--because", "simpler", "--revisit", "later")
    out = subprocess.run([sys.executable, str(root / "slides" / "deck.py")], check=True, capture_output=True, text=True).stdout
    html = (root / "slides" / "deck.html").read_text()
    assert "6 slides from 3 story entries" in out and "80%" in html and "Rule over regex" not in html and "regex" in html
