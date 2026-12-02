"""Build the presentation from what you logged while building. Re-run any time; it's idempotent.

    python3 slides/deck.py            # -> slides/deck.html  (then serve: python3 -m http.server -d slides 8765)

Sources: DESIGN.md (title, problem, metric, assumptions, non-goals), results/RESULTS.md (results table),
slides/story.jsonl (everything logged with slides/story.py). Order follows the talk: title → problem →
design → eval → results → findings → decisions → reversals → how I worked → next → open questions.
Type is presentation size (body 24px, nothing under 16px). Verify with slides/check.js.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402  (helpers, CSS, JS; importing writes nothing)
from story import load  # noqa: E402

esc = B.esc
BIG_CSS = r'''
/* presentation-size layer: body 24 · secondary 20 · min 16 */
h1 { font-size:52px; } h2 { font-size:38px; margin-bottom:26px; } li { font-size:24px; margin-bottom:14px; }
.kicker { font-size:16px; } .aside { font-size:18px; } .fig .cap { font-size:16px; } .fig .chip { font-size:16px; top:-12px; }
table.nt td { font-size:20px; } table.nt th { font-size:16px; } table.nt td.no { font-size:26px; } .card .no { font-size:16px; }
.card b { font-size:21px; } .card p { font-size:19px; } .card { min-height:0; padding:20px; } .cards { grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); }
.dg .t { font-size:17px; } .dg .s { font-size:15px; } .dg .el { font-size:15px; } .dg .tabt { font-size:13px; }
.big { font:700 140px/1 -apple-system, BlinkMacSystemFont, Inter, Helvetica, sans-serif; letter-spacing:-.04em; color:var(--accent); }
.lead { font-size:24px; color:var(--muted); margin:16px 0 0; }
.cols2 { display:grid; grid-template-columns:1fr 1fr; gap:48px; } .cols2 h3 { font-size:22px; margin:0 0 12px; }
tr.invalid td { text-decoration:line-through; color:var(--muted); }
.sbody { flex:1; min-height:0; display:flex; flex-direction:column; justify-content:center; gap:22px; padding-bottom:24px; }
.sbody > ul { margin:0; }
'''


# ---------------------------------------------------------------- sources
def design() -> dict:
    p = ROOT / "DESIGN.md"
    txt = p.read_text() if p.exists() else ""
    title = next((l[2:].strip() for l in txt.splitlines() if l.startswith("# ")), "")
    title = re.sub(r"^DESIGN\s*[—-]\s*", "", title)
    secs, cur = {}, None
    for line in txt.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip().lower()
            secs[cur] = []
        elif cur is not None and line.strip():
            secs[cur].append(line.strip())

    def grab(*keys):
        for k, v in secs.items():
            if any(key in k for key in keys):
                return [re.sub(r"^[-*]\s+", "", l.replace("**", "")) for l in v if not l.startswith("|") and "<" not in l][:5]
        return []
    return {"title": title if "<" not in title else "", "problem": grab("problem"), "metric": grab("metric"),
            "assumptions": grab("assumption"), "nongoals": grab("non-goal", "nongoal")}


def results() -> list:
    p = ROOT / "results" / "RESULTS.md"
    if not p.exists():
        return []
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in p.read_text().splitlines()
            if l.startswith("|") and not l.startswith("|---")]
    head, body = rows[0], rows[1:]
    keep = [r for r in body if "harness" not in r[1].lower()]
    return [dict(zip(head, r)) for r in keep][-6:]


# ---------------------------------------------------------------- slide pieces
def section(kicker, title, body, notes=""):
    return (f'<section class="slide"><div class="kicker">{esc(kicker)}</div><h2>{esc(title)}</h2><div class="sbody">{body}</div>'
            f'<div class="notes">{esc(notes) or "&nbsp;"}</div></section>')


def ul(items):
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>" if items else ""


def flow_svg(spec: str, width=1136):
    parts = [p.strip() for p in spec.split(">") if p.strip()]
    n = len(parts)
    gap, w = 56, (width - 56 * (n - 1)) / n
    body = ""
    for i, p in enumerate(parts):
        focus = "*" in p
        name, _, sub = p.replace("*", "").partition(":")
        x = i * (w + gap)
        body += B.node(x, 20, w, 76, name.strip(), sub.strip() or None, "focus" if focus else ("ext" if i in (0, n - 1) else ""))
        if i < n - 1:
            body += B.edge([(x + w + 4, 58), (x + w + gap - 6, 58)])
    return B.svg(width, 116, body)


def entries_of(story, kind):
    return [e for e in story if e["kind"] == kind]


def build(story) -> list:
    d, res = design(), results()
    slides = []
    latest = next((e for e in reversed(story) if e["kind"] == "result" and e.get("metric")), None)
    title = d["title"] or "[Fill DESIGN.md title]"
    big = (f'<div class="big">{esc(latest["metric"])}</div><p class="lead" style="color:#cfd5db">{esc(latest["title"])}</p>'
           if latest else "")
    slides.append(f'<section class="slide dark"><div class="titleblock" style="margin-top:120px"><h1>{esc(title)}</h1>'
                  f'<div class="sub">Work trial readout</div>{big}</div>'
                  '<div class="notes">Lead with the number and its caveat in one breath.</div></section>')
    if any(d.values()):
        left = f'<h3>Problem</h3>{ul(d["problem"][:3])}<h3 style="margin-top:20px">The one metric</h3>{ul(d["metric"][:3])}'
        right = f'<h3>Assumptions</h3>{ul(d["assumptions"][:4])}<h3 style="margin-top:20px">Non-goals</h3>{ul(d["nongoals"][:3])}'
        slides.append(section("Problem & metric", "What good looks like", f'<div class="cols2"><div>{left}</div><div>{right}</div></div>',
                              "One metric, computed by code; everything else is a guardrail."))
    for e in entries_of(story, "design"):
        fig = B.figure(f"{e['t']} · design", flow_svg(e["flow"]), e.get("evidence", "")) if e.get("flow") else ""
        slides.append(section("What I built", e["title"], ul(e.get("bullet", [])) + fig, e.get("notes", "")))
    for e in entries_of(story, "eval"):
        slides.append(section("How I evaluated", e["title"], ul(e.get("bullet", [])), e.get("notes", "")))
    if res or entries_of(story, "result"):
        cols = [c for c in ("run", "n×trials", "pass %", "by bucket", "$/case", "p95 s") if not res or c in res[0]]
        clean = lambda v: esc(re.sub(r"[*]|\[.*?\]", "", v))  # noqa: E731  drop bold markers and [config]
        trs = "".join(f'<tr class="{"invalid" if "INVALID" in r.get("run", "") else ""}">' +
                      "".join(f"<td>{clean(r.get(c, ''))}</td>" for c in cols) + "</tr>" for r in res)
        table = f'<table class="nt"><tr>{"".join(f"<th>{esc(c)}</th>" for c in cols)}</tr>{trs}</table>' if res else ""
        rcards = B.cards([(e["title"], " · ".join(e.get("bullet", []))) for e in entries_of(story, "result")[-3:]])
        slides.append(section("Results", latest["title"] if latest else "Results", table + rcards,
                              "Say what you'd stand behind and what you wouldn't claim yet."))
    for e in entries_of(story, "finding"):
        ex = [x.split("|") for x in e.get("example", [])]
        extable = ("<table class='nt'><tr><th>Case</th><th>Before</th><th>After</th></tr>" +
                   "".join("<tr>" + "".join(f"<td>{esc(c.strip())}</td>" for c in (r + ['', '', ''])[:3]) + "</tr>" for r in ex) + "</table>") if ex else ""
        slides.append(section("Error analysis", e["title"], ul(e.get("bullet", [])) + extable, e.get("notes", "")))
    dec = entries_of(story, "decision")
    if dec:
        rows = "".join(f"<tr><td class='lead'>{esc(e.get('chose', e['title']))}</td><td>{esc(e.get('over', ''))}</td>"
                       f"<td>{esc(e.get('because', ''))}</td><td>{esc(e.get('revisit', ''))}</td></tr>" for e in dec[:6])
        slides.append(section("Decisions & tradeoffs", "Chose X over Y because…",
                              f"<table class='nt'><tr><th>Chose</th><th>Over</th><th>Because</th><th>Revisit if</th></tr>{rows}</table>",
                              " / ".join(e.get("notes", "") for e in dec if e.get("notes"))))
    rev = entries_of(story, "reversal")
    if rev:
        slides.append(section("Choices I reversed", "What I changed my mind on", B.cards([(e["title"], " · ".join(e.get("bullet", []))) for e in rev[:4]])))
    proc = entries_of(story, "process")
    if proc:
        slides.append(section("How I worked", "Guardrails that caught problems early",
                              ul([f"{e['title']}: {' · '.join(e.get('bullet', []))}".rstrip(": ") for e in proc[:5]])))
    nxt = entries_of(story, "next")
    if nxt:
        rows = "".join(f"<tr><td class='no'>{i:02d}</td><td class='lead'>{esc(e['title'])}</td><td>{esc(' · '.join(e.get('bullet', [])))}</td>"
                       f"<td>{esc(e.get('cost', ''))}</td></tr>" for i, e in enumerate(nxt[:5], 1))
        slides.append(section("Next, ranked by value per hour", "What I'd do with another day",
                              f"<table class='nt'><tr><th></th><th>Step</th><th>Why</th><th>Cost</th></tr>{rows}</table>"))
    q = entries_of(story, "question")
    if q:
        slides.append(section("Open design decisions", "Calls I'd like your judgment on",
                              B.cards([(e["title"], " · ".join(e.get("bullet", []))) for e in q[:3]]),
                              "Hand these over: it turns Q&A into a design conversation."))
    slides.append('<section class="slide dark"><div class="titleblock" style="margin-top:220px"><h1>Thank you</h1>'
                  '<div class="sub">Questions</div></div><div class="notes">Leave this up during Q&amp;A.</div></section>')
    return slides


if __name__ == "__main__":
    story = load()
    slides = build(story)
    out = HERE / "deck.html"
    out.write_text(B.page(slides, title="Work trial readout", extra_css=BIG_CSS))
    print(f"wrote {out} ({len(slides)} slides from {len(story)} story entries). Check it with slides/check.js.")
