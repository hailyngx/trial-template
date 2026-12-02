"""PAID. Same eval, several model/effort configs: "same score for less money?" in one command.

    .venv/bin/python evals/sweep.py --dry-run                     # print the plan + cost estimate, spend nothing
    ANTHROPIC_API_KEY=... .venv/bin/python evals/sweep.py --configs claude-opus-5-5:medium claude-sonnet-5-5:medium claude-haiku-5-5:low

Each config is a separate subprocess (model/effort are read from env at import), so every run gets
its own RESULTS.md row labelled with its config. Estimate = smoke $/case × price ratio × cases.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.llm import PRICES  # noqa: E402

DEFAULT = ["claude-opus-5-5:medium", "claude-sonnet-5-5:medium", "claude-haiku-5-5:low"]


def estimate(model: str, n_cases: int):
    smoke = ROOT / "results" / "smoke.jsonl"
    if not smoke.exists():
        return None
    rows = [json.loads(l) for l in smoke.read_text().splitlines() if l.strip()]
    per = sum(r.get("cost_usd", 0) for r in rows) / max(len(rows), 1)
    base = (rows[0].get("config") or {}).get("TRIAL_MODEL") or "claude-opus-5-5"
    ratio = PRICES.get(model, {}).get("input", 1) / PRICES.get(base, {}).get("input", 1)
    return per * ratio * n_cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="*", default=DEFAULT, help="model:effort pairs")
    ap.add_argument("--system", default="src.system:run")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    n = sum(1 for l in (ROOT / "evals" / "cases.jsonl").read_text().splitlines() if l.strip()) * a.trials
    total = 0.0
    for c in a.configs:
        model, effort = c.split(":")
        est = estimate(model, n)
        total += est or 0
        print(f"{model:<20} effort={effort:<7} ≈ {'$%.2f' % est if est is not None else 'unknown (run smoke.py first)'}")
    print(f"total ≈ ${total:.2f} for {n} case-runs per config")
    if a.dry_run:
        return
    for c in a.configs:
        model, effort = c.split(":")
        env = {**os.environ, "TRIAL_MODEL": model, "TRIAL_EFFORT": effort}
        subprocess.run([sys.executable, str(ROOT / "evals" / "run_eval.py"), "--system", a.system, "--workers",
                        str(a.workers), "--trials", str(a.trials), "--label", f"sweep {model} {effort}"], env=env, check=False)


if __name__ == "__main__":
    main()
