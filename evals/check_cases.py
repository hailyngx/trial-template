"""Sanity-check evals/cases.jsonl before trusting any score. Exits non-zero on problems.

    .venv/bin/python evals/check_cases.py
Checks: valid JSON, required fields, unique ids, input is an object, bucket mix, and duplicate inputs.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "cases.jsonl"
problems, cases = [], []
for n, line in enumerate(path.read_text().splitlines(), 1):
    if not line.strip():
        continue
    try:
        c = json.loads(line)
    except json.JSONDecodeError as e:
        problems.append(f"line {n}: bad JSON ({e})")
        continue
    for k in ("id", "input"):
        if k not in c:
            problems.append(f"line {n}: missing '{k}'")
    if not isinstance(c.get("input"), dict):
        problems.append(f"line {n}: 'input' must be an object")
    cases.append(c)
ids = Counter(c.get("id") for c in cases)
problems += [f"duplicate id {i}" for i, k in ids.items() if k > 1]
inputs = Counter(json.dumps(c.get("input"), sort_keys=True) for c in cases)
problems += [f"duplicate input in {k} cases: {i[:80]}" for i, k in inputs.items() if k > 1]
buckets = Counter(c.get("bucket", "-") for c in cases)
no_label = sum(1 for c in cases if c.get("expected") is None)
print(f"{len(cases)} cases · buckets {dict(buckets)} · {no_label} without 'expected'")
if len(buckets) < 2:
    print("warning: one bucket only. Add hard / edge / should-refuse cases, not just typical ones.")
for p in problems:
    print("PROBLEM:", p)
sys.exit(1 if problems else 0)
