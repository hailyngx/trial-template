"""The living deck's log: one entry per thing worth telling. `slides/deck.py` turns it into slides.

Log as you go (takes 10 seconds); by 4pm the deck is mostly written.

    python3 slides/story.py add design   "One call, schema-valid JSON" -b "structured() returns items" -b "no parsing hacks" \
                                         --flow "Menu text > Extractor*: one LLM call > Validator: schema + rules > Items"
    python3 slides/story.py add eval     "40 cases across 4 buckets" -b "oracle 100 · none 0 · floor 41"
    python3 slides/story.py add result   "Baseline: 81% strict F1" --metric "81%" -b "single run, n=40" --evidence results/1043_baseline.jsonl
    python3 slides/story.py add finding  "Sizes read as separate items" -b "7 of 9 failures" --example "S 4 / L 6 | two items | one item, two sizes"
    python3 slides/story.py add decision "Prompt rule over post-processing" --chose "prompt rule" --over "regex fix-up" \
                                         --because "fixes 6 cases, keeps one path" --revisit "if layouts multiply"
    python3 slides/story.py add reversal "Two passes → one pass" -b "second pass added cost, no gain"
    python3 slides/story.py add process  "Skeptic caught a leak" -b "scorer read the label; fixed before any run"
    python3 slides/story.py add next     "3-trial confirmation" -b "turns suggestive into a claim" --cost "~$2"
    python3 slides/story.py add question "Infer allergens from ingredients?" -b "safer for users; riskier labels"
    python3 slides/story.py list
    python3 slides/story.py drop 4        # remove entry 4 (mistake)

Every entry gets a timestamp; --notes adds speaker notes. Titles are claims: ≤ 8 words.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

STORY = Path(__file__).resolve().parent / "story.jsonl"
KINDS = ["design", "eval", "result", "finding", "decision", "reversal", "process", "next", "question"]


def load() -> list:
    return [json.loads(l) for l in STORY.read_text().splitlines() if l.strip()] if STORY.exists() else []


def save(entries: list) -> None:
    STORY.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("kind", choices=KINDS)
    a.add_argument("title")
    a.add_argument("-b", "--bullet", action="append", default=[])
    a.add_argument("--notes", default="")
    a.add_argument("--evidence", default="", help="results file, commit, or case ids backing the claim")
    a.add_argument("--metric", default="", help="headline number for result entries, e.g. '97.5%'")
    a.add_argument("--flow", default="", help="design diagram: 'A > B*: role > C' (* = focus)")
    a.add_argument("--example", action="append", default=[], help="'input | before | after' (finding)")
    for k in ("chose", "over", "because", "revisit", "cost"):
        a.add_argument(f"--{k}", default="")
    sub.add_parser("list")
    d = sub.add_parser("drop")
    d.add_argument("n", type=int)
    x = ap.parse_args()

    entries = load()
    if x.cmd == "add":
        if len(x.title.split()) > 10:
            print("warning: titles read best at ≤ 8 words")
        e = {k: v for k, v in vars(x).items() if k not in ("cmd",) and v not in ("", [], None)}
        e["t"] = time.strftime("%H:%M")
        entries.append(e)
        save(entries)
        print(f"#{len(entries)} [{e['kind']}] {e['title']}  ->  run: python3 slides/deck.py")
    elif x.cmd == "list":
        for i, e in enumerate(entries, 1):
            print(f"#{i:<3} {e.get('t', '')}  {e['kind']:<9} {e['title']}" + (f"   ({e['evidence']})" if e.get("evidence") else ""))
    else:
        removed = entries.pop(x.n - 1)
        save(entries)
        print(f"dropped #{x.n}: {removed['title']}")


if __name__ == "__main__":
    main()
