"""How much should we trust the judge? Agreement with YOUR labels, per criterion.

    .venv/bin/python evals/calibrate_judge.py labels.jsonl
labels.jsonl rows: {"id": "...", "criterion": "grounded", "human": true, "judge": false}

Reports agreement, Cohen's kappa (agreement beyond chance), and the confusion counts.
Rule of thumb: kappa ≥ 0.6 is usable for comparing versions; below that, fix the criterion wording
(or the evidence the judge sees), not the labels.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict


def kappa(pairs) -> tuple:
    n = len(pairs)
    if not n:
        return 0.0, 0.0
    agree = sum(h == j for h, j in pairs) / n
    ph, pj = sum(h for h, _ in pairs) / n, sum(j for _, j in pairs) / n
    pe = ph * pj + (1 - ph) * (1 - pj)
    return agree, (agree - pe) / (1 - pe) if pe < 1 else 1.0


def main(path: str) -> None:
    by = defaultdict(list)
    for line in open(path):
        if line.strip():
            r = json.loads(line)
            by[r["criterion"]].append((bool(r["human"]), bool(r["judge"])))
    print(f"{'criterion':<20} {'n':>4} {'agree':>7} {'kappa':>7}   TP FP FN TN")
    for c, pairs in sorted(by.items()):
        a, k = kappa(pairs)
        tp = sum(h and j for h, j in pairs); fp = sum((not h) and j for h, j in pairs)
        fn = sum(h and not j for h, j in pairs); tn = sum((not h) and (not j) for h, j in pairs)
        flag = "" if k >= 0.6 else "   ← not trustworthy yet"
        print(f"{c:<20} {len(pairs):>4} {100 * a:>6.0f}% {k:>7.2f}   {tp:>2} {fp:>2} {fn:>2} {tn:>2}{flag}")


if __name__ == "__main__":
    main(sys.argv[1])
