"""Problem-agnostic eval runner. Works for agents, RAG, extraction, classification, simulators.

    .venv/bin/python evals/run_eval.py --system evals.baselines:oracle --label "harness check"
    .venv/bin/python evals/run_eval.py --system src.system:run --label "baseline" --workers 4
    .venv/bin/python evals/run_eval.py --system src.system:run --trials 3 --workers 4 --label "claim: v2"
    .venv/bin/python evals/run_eval.py --system src.system:run --ids c01 c02 --no-record   # debug, writes nothing

Case file (evals/cases.jsonl), one JSON object per line:
    {"id": "c01", "bucket": "typical", "input": {...}, "expected": ...}
The system gets ONLY case["input"]. The scorer (evals/scorer.py) sees the case and the result.

Writes results/<HHMMSS>_<label>.jsonl (rows incl. usage + trace) and appends one row to results/RESULTS.md.
A run with >10% infrastructure errors (network/timeout/overload) is labelled INVALID: never report it.
With --trials > 1 it also reports consistency: the share of cases passing in ALL trials (pass^k),
in at least one (pass@k), and the flaky case ids.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import statistics
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutTimeout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from evals.scorer import score  # noqa: E402

CASES = ROOT / "evals" / "cases.jsonl"
RESULTS = ROOT / "results"
INFRA = ("Connection", "Timeout", "timeout", "Overloaded", "RateLimit", "InternalServer", "APIStatusError 5")
CONFIG_KEYS = ("TRIAL_MODEL", "TRIAL_EFFORT")


def load_cases(path=CASES, ids=None, buckets=None) -> list:
    cases = [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    if ids:
        cases = [c for c in cases if c["id"] in ids]
    if buckets:
        cases = [c for c in cases if c.get("bucket") in buckets]
    return cases


def load_system(spec: str):
    mod, fn = spec.split(":")
    return getattr(importlib.import_module(mod), fn)


def run_one(system, case: dict, trial: int, timeout: float, client=None) -> dict:
    ctx = {"client": client}
    t0, error = time.time(), None
    ex = ThreadPoolExecutor(max_workers=1)
    fut = ex.submit(system, dict(case["input"]), ctx)  # a copy: the system can't mutate the case
    try:
        result = fut.result(timeout=timeout) or {}
    except FutTimeout:
        result, error = {"output": None, "note": "timeout"}, "timeout"
    except Exception as e:  # a system crash is a failed case, not a harness crash
        result, error = {"output": None, "note": f"{type(e).__name__}: {e}"[:300]}, f"{type(e).__name__}: {e}"[:300]
    finally:
        ex.shutdown(wait=False)
    if error is None and result.get("output") is None and result.get("note"):
        error = result["note"]  # system-reported failure (refusal, turn_limit, auth, ...)
    v = score(case, result)
    usage = result.get("usage") or {}
    return {"id": case["id"], "bucket": case.get("bucket", "all"), "trial": trial,
            "passed": bool(v["passed"]), "score": float(v.get("score", float(v["passed"]))),
            "failed": v.get("failed", []), "checks": v.get("checks", {}),
            "output": result.get("output"), "expected": case.get("expected"), "note": result.get("note"),
            "error": error, "latency_s": round(time.time() - t0, 3), "usage": usage,
            "llm_calls": usage.get("llm_calls", 0), "cost_usd": usage.get("cost_usd", 0.0),
            "trace": result.get("trace"), "config": {k: os.environ.get(k) for k in CONFIG_KEYS}}


def pct(xs, p):
    if not xs:
        return 0.0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


def summarize(rows: list, trials: int) -> dict:
    per_trial = defaultdict(list)
    for r in rows:
        per_trial[r["trial"]].append(r["passed"])
    rates = [100 * sum(v) / len(v) for v in per_trial.values()]
    buckets = defaultdict(list)
    for r in rows:
        buckets[r["bucket"]].append(r["passed"])
    u = lambda k: sum((r.get("usage") or {}).get(k, 0) for r in rows)  # noqa: E731
    denom = u("input_tokens") + u("cache_read_input_tokens") + u("cache_creation_input_tokens")
    infra = sum(1 for r in rows if r["error"] and any(k in r["error"] for k in INFRA))
    # Consistency across trials: a case that passes 2 of 3 times is a coin flip, and the mean hides it.
    by_case = defaultdict(list)
    for r in rows:
        by_case[r.get("id")].append(r["passed"])
    n = len(by_case) or 1
    all_k = 100 * sum(all(v) for v in by_case.values()) / n   # pass^k: reliable every time
    any_k = 100 * sum(any(v) for v in by_case.values()) / n   # pass@k: capable at least once
    flaky = sorted(i for i, v in by_case.items() if any(v) and not all(v))
    return {"n_cases": len(rows) // max(trials, 1), "trials": trials,
            "pass_all_trials": all_k, "pass_any_trial": any_k, "flaky": flaky,
            "rate": statistics.mean(rates), "std": statistics.pstdev(rates) if len(rates) > 1 else 0.0,
            "mean_score": statistics.mean(r["score"] for r in rows),
            "by_bucket": {b: 100 * sum(v) / len(v) for b, v in sorted(buckets.items())},
            "fail_counts": dict(Counter(f for r in rows for f in r["failed"]).most_common()),
            "cost_per_case": statistics.mean(r["cost_usd"] for r in rows), "total_cost": sum(r["cost_usd"] for r in rows),
            "llm_calls": statistics.mean(r["llm_calls"] for r in rows),
            "cache_read_share": 100 * u("cache_read_input_tokens") / denom if denom else 0.0,
            "p50_s": pct([r["latency_s"] for r in rows], 50), "p95_s": pct([r["latency_s"] for r in rows], 95),
            "errors": sum(1 for r in rows if r["error"]), "infra_errors": infra,
            "invalid": infra > 0.1 * len(rows)}


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", required=True, help="module:function, e.g. src.system:run")
    ap.add_argument("--label", default=None)
    ap.add_argument("--cases", default=str(CASES))
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--timeout", type=float, default=300, help="per case; keep above the system's own time budget")
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--buckets", nargs="*")
    ap.add_argument("--no-record", action="store_true", help="write nothing (debugging, skeptic re-measures)")
    a = ap.parse_args(argv)

    system = load_system(a.system)
    cases = load_cases(a.cases, a.ids, a.buckets)
    if not cases:
        sys.exit("no cases selected")
    jobs = [(c, t) for t in range(a.trials) for c in cases]
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        rows = list(ex.map(lambda j: run_one(system, j[0], j[1], a.timeout), jobs))
    s = summarize(rows, a.trials)

    cfg = ", ".join(f"{k.split('_', 1)[1].lower()}={os.environ.get(k, 'default')}" for k in CONFIG_KEYS)
    label = f"{a.label or a.system} [{cfg}, workers={a.workers}]"
    if s["invalid"]:
        label = f"INVALID ({s['infra_errors']} infra errors): {label}"

    print(f"\n== {label}  ({s['n_cases']} cases x {s['trials']} trials)")
    print(f"PASS RATE: {s['rate']:.1f}%" + (f"  (±{s['std']:.1f} across trials)" if a.trials > 1 else "")
          + f"   mean score {s['mean_score']:.3f}")
    if a.trials > 1:
        print(f"consistency: passes all {a.trials} trials {s['pass_all_trials']:.1f}%   at least one "
              f"{s['pass_any_trial']:.1f}%   flaky: " + (" ".join(s["flaky"]) or "none"))
    print("by bucket:   " + "  ".join(f"{b} {v:.0f}%" for b, v in s["by_bucket"].items()))
    print(f"$ {s['total_cost']:.4f} total, {s['cost_per_case']:.4f}/case   LLM calls/case {s['llm_calls']:.1f}   "
          f"cache-read {s['cache_read_share']:.0f}%   latency p50 {s['p50_s']:.2f}s p95 {s['p95_s']:.2f}s   "
          f"errors {s['errors']} (infra {s['infra_errors']})")
    print("failed checks: " + (", ".join(f"{k}×{v}" for k, v in s["fail_counts"].items()) or "none"))
    print("failing cases: " + (" ".join(sorted({r['id'] for r in rows if not r['passed']})) or "none"))
    if s["invalid"]:
        print(f"\n!! INVALID RUN: {s['infra_errors']}/{len(rows)} infrastructure errors. Fix the cause, re-run, don't report this.")

    if not a.no_record:
        RESULTS.mkdir(exist_ok=True)
        slug = "".join(ch if ch.isalnum() else "_" for ch in (a.label or a.system))[:40]
        (RESULTS / f"{time.strftime('%H%M%S')}_{slug}.jsonl").write_text("".join(json.dumps(r, default=str) + "\n" for r in rows))
        table = RESULTS / "RESULTS.md"
        if not table.exists():
            table.write_text("| time | run | n×trials | pass % | by bucket | $/case | calls | cache-read | p50 s | p95 s | errors | top failures |\n"
                             "|---|---|---|---|---|---|---|---|---|---|---|---|\n")
        # same column count as before, so a table started earlier in the day stays aligned
        std = f" ±{s['std']:.1f} · all-{a.trials} {s['pass_all_trials']:.1f}" if a.trials > 1 else ""
        buckets = " · ".join(f"{b} {v:.0f}" for b, v in s["by_bucket"].items())
        top = ", ".join(f"{k}×{v}" for k, v in list(s["fail_counts"].items())[:3]) or "-"
        with table.open("a") as f:
            f.write(f"| {time.strftime('%H:%M')} | {label} | {s['n_cases']}×{s['trials']} | **{s['rate']:.1f}**{std} | {buckets} | "
                    f"{s['cost_per_case']:.4f} | {s['llm_calls']:.1f} | {s['cache_read_share']:.0f}% | {s['p50_s']:.2f} | "
                    f"{s['p95_s']:.2f} | {s['errors']} | {top} |\n")
    return s


if __name__ == "__main__":
    main()
