"""Print the failures of an eval run, grouped by failed check, with output vs expected and the trace.
The raw material for /error-analysis. Free (reads files only).

    .venv/bin/python evals/failures.py                 # newest results/*.jsonl
    .venv/bin/python evals/failures.py results/1432_baseline.jsonl --limit 5 --bucket hard
    .venv/bin/python evals/failures.py --diff results/A.jsonl results/B.jsonl     # which cases flipped
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"


def load(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def newest():
    files = sorted((p for p in RESULTS.glob("*.jsonl") if p.name != "smoke.jsonl"), key=lambda p: p.stat().st_mtime)
    if not files:
        raise SystemExit("no results/*.jsonl yet")
    return files[-1]


def short(x, n=400):
    s = x if isinstance(x, str) else json.dumps(x, default=str)
    return s if len(s) <= n else s[:n] + f" …(+{len(s) - n})"


def show(rows, limit, bucket):
    fails = [r for r in rows if not r["passed"] and (not bucket or r.get("bucket") == bucket)]
    print(f"{len(fails)} failing of {len(rows)} rows\n")
    groups = defaultdict(list)
    for r in fails:
        groups[", ".join(r.get("failed") or []) or (r.get("error") or "unknown")].append(r)
    for key, rs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        print(f"=== {key}  ×{len(rs)}  ({' '.join(sorted({r['id'] for r in rs}))})")
        for r in rs[:limit]:
            print(f"--- {r['id']} [{r.get('bucket')}] note={r.get('note') or '-'} error={r.get('error') or '-'} "
                  f"${r.get('cost_usd', 0):.4f} {r.get('latency_s', 0):.1f}s")
            print(f"  expected: {short(r.get('expected'))}")
            print(f"  output:   {short(r.get('output'))}")
            for t in (r.get("trace") or [])[:8]:
                print(f"    · t{t.get('turn')} {t.get('tool')}({short(t.get('args'), 120)}) "
                      f"{'ok' if t.get('ok') else 'ERR'} {short(t.get('result', ''), 120)}")
        print()


def diff(a, b):
    A = {(r["id"], r["trial"]): r["passed"] for r in load(a)}
    B = {(r["id"], r["trial"]): r["passed"] for r in load(b)}
    keys = sorted(set(A) & set(B))
    up = sorted({k[0] for k in keys if not A[k] and B[k]})
    down = sorted({k[0] for k in keys if A[k] and not B[k]})
    print(f"fixed  ({len(up)}): {' '.join(up) or '-'}\nbroken ({len(down)}): {' '.join(down) or '-'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--bucket")
    ap.add_argument("--diff", nargs=2, metavar=("BEFORE", "AFTER"))
    a = ap.parse_args()
    if a.diff:
        diff(*a.diff)
    else:
        show(load(a.file or newest()), a.limit, a.bucket)
