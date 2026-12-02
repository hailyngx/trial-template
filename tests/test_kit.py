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


def test_runner_reports_consistency_across_trials():
    def row(i, t, ok):
        return {"id": i, "trial": t, "passed": ok, "bucket": "b", "failed": [], "score": float(ok),
                "cost_usd": 0, "llm_calls": 0, "latency_s": 1, "usage": {}, "error": None}
    pattern = {"a": (1, 1, 1), "b": (1, 0, 1), "c": (0, 0, 0), "d": (0, 0, 1)}
    rows = [row(i, t, bool(v[t])) for i, v in pattern.items() for t in range(3)]
    s = run_eval.summarize(rows, 3)
    assert s["pass_all_trials"] == 25.0 and s["pass_any_trial"] == 75.0 and s["flaky"] == ["b", "d"]


def test_big_tool_results_are_capped_for_the_model_not_the_tool():
    def big(name, args):
        return {"rows": "x" * 10000}
    c = FakeClient([resp(tu("lookup")), resp(tu("finish", answer="x"))])
    out = agent_loop.run_tool_loop(LLM(c), system="S", tools=TOOLS, first_message="hi", dispatch=big,
                                   terminal=("finish", "ask_user"), max_result_chars=500)
    sent = c.kwargs[1]["messages"][-1]["content"][0]["content"]
    assert len(sent) < 600 and "truncated" in sent and out["trace"][0]["truncated"] > 9000
    c = FakeClient([resp(tu("lookup")), resp(tu("finish", answer="x"))])
    agent_loop.run_tool_loop(LLM(c), system="S", tools=TOOLS, first_message="hi", dispatch=big,
                             terminal=("finish", "ask_user"), max_result_chars=0)
    assert len(c.kwargs[1]["messages"][-1]["content"][0]["content"]) > 10000
