"""First paid run: a few cases, one at a time, with full usage per case. Run BEFORE every full eval.

    ANTHROPIC_API_KEY="$(security find-generic-password -s anthropic-api-key -w)" .venv/bin/python smoke.py [ids...]

Checks: cache reads > 0 after the first call, no notes/timeouts, slowest case well under the time budget,
and $/case to project the full run (printed). Writes results/smoke.jsonl, not RESULTS.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from evals.run_eval import load_cases, load_system, run_one  # noqa: E402


def main() -> None:
    args = sys.argv[1:]
    spec = args.pop(0) if args and ":" in args[0] else "src.system:run"
    all_cases = load_cases()
    cases = load_cases(ids=args) if args else all_cases[:3]
    system = load_system(spec)
    rows = []
    for c in cases:
        r = run_one(system, c, 0, 300)
        rows.append(r)
        u = r["usage"]
        print(f"\n[{r['id']}] passed={r['passed']} failed={r['failed'] or '-'} note={r['note'] or '-'} error={r['error'] or '-'}")
        print(f"  calls={u.get('llm_calls')} ${u.get('cost_usd', 0):.4f} {r['latency_s']:.1f}s  "
              f"in={u.get('input_tokens')} out={u.get('output_tokens')} cache_read={u.get('cache_read_input_tokens')} "
              f"cache_write={u.get('cache_creation_input_tokens')}")
        print(f"  output: {json.dumps(r['output'], default=str)[:300]}")
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "smoke.jsonl").write_text("".join(json.dumps(r, default=str) + "\n" for r in rows))
    per = sum(r["cost_usd"] for r in rows) / max(len(rows), 1)
    print(f"\nSMOKE: {sum(r['passed'] for r in rows)}/{len(rows)} passed · ${per:.4f}/case → full run of "
          f"{len(all_cases)} ≈ ${per * len(all_cases):.2f} (×3 trials ≈ ${3 * per * len(all_cases):.2f}) · "
          f"max latency {max(r['latency_s'] for r in rows):.1f}s · notes {[r['note'] for r in rows if r['note']]}")


if __name__ == "__main__":  # never runs on import, so pytest can't trigger a paid call
    main()
