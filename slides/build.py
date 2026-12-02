"""Build template.html: a generic technical deep-dive slide template.

    python3 slide-template/build.py      (no dependencies; Python 3.9+)

Every diagram is drawn from the same helpers below, so boxes, colours and arrows stay
consistent. Edit the SLIDES list (or the generated HTML directly) to make your own talk.
"""
from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parent / "template.html"

# ----------------------------------------------------------------------------- diagram helpers
def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def node(x, y, w, h, title, sub=None, kind="", rx=8):
    """A box: bold name + small role line. kind: '' | focus | ext | ok | warn | bad"""
    cy = y + h / 2
    t_y = cy - 3 if sub else cy + 5
    out = f'<g class="nd {kind}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/>'
    out += f'<text x="{x + w / 2}" y="{t_y}" class="t">{esc(title)}</text>'
    if sub:
        out += f'<text x="{x + w / 2}" y="{cy + 13}" class="s">{esc(sub)}</text>'
    return out + "</g>"


def pill(x, y, w, h, title, kind=""):
    return node(x, y, w, h, title, None, kind, rx=h / 2)


def group(x, y, w, h, label, kind=""):
    """A tinted container with a tab label, e.g. 'In the cloud' / 'On the device'."""
    tw = 12 + 6.6 * len(label)
    return (f'<g class="grp {kind}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>'
            f'<rect class="tab" x="{x + 10}" y="{y - 9}" width="{tw}" height="18" rx="4"/>'
            f'<text x="{x + 16}" y="{y + 4}" class="tabt">{esc(label)}</text></g>')


def cyl(x, y, w, h, title):
    e = 9
    return (f'<g class="nd ext"><path d="M{x},{y + e} a{w / 2},{e} 0 0,0 {w},0 v{h - 2 * e} '
            f'a{w / 2},{e} 0 0,1 {-w},0 z"/><ellipse cx="{x + w / 2}" cy="{y + e}" rx="{w / 2}" ry="{e}"/>'
            f'<text x="{x + w / 2}" y="{y + h / 2 + 9}" class="t">{esc(title)}</text></g>')


def diamond(cx, cy, w, h, text):
    return (f'<g class="nd"><path d="M{cx},{cy - h / 2} L{cx + w / 2},{cy} L{cx},{cy + h / 2} L{cx - w / 2},{cy} z"/>'
            f'<text x="{cx}" y="{cy + 5}" class="t sm">{esc(text)}</text></g>')


def edge(pts, dashed=False, kind="", both=False):
    """Polyline arrow. dashed = async / optional / polling. kind 'bad' = failure path."""
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    m = "ahb" if kind == "bad" else "ah"
    start = f' marker-start="url(#{m})"' if both else ""
    return f'<path d="{d}" class="e {kind}{" dash" if dashed else ""}" marker-end="url(#{m})"{start}/>'


def lab(x, y, text, anchor="middle", kind=""):
    """Arrow label. Keep it ≥ 8px away from the line (checked by the overlap test)."""
    return f'<text x="{x}" y="{y}" class="el {kind}" style="text-anchor:{anchor}">{esc(text)}</text>'


def svg(w, h, body):
    defs = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#6b7280"/></marker>'
            '<marker id="ahb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#dc2626"/></marker></defs>')
    return f'<svg class="dg" viewBox="0 0 {w} {h}">{defs}{body}</svg>'


def figure(chip, body, caption):
    """Right-hand figure panel: label chip + diagram + one-sentence caption."""
    return (f'<div class="fig"><div class="chip">{esc(chip)}</div>{body}'
            f'<div class="cap">{esc(caption)}</div></div>')


# ----------------------------------------------------------------------------- diagrams
ARCH = svg(700, 360, "".join([
    group(10, 26, 160, 300, "Clients", "ext"),
    node(25, 56, 130, 52, "Web app", "end users", "ext"),
    node(25, 140, 130, 52, "Mobile app", "end users", "ext"),
    node(25, 224, 130, 52, "Admin tool", "operators", "ext"),
    group(220, 26, 240, 300, "Our service", "focus"),
    node(245, 56, 190, 52, "API layer", "auth · validation"),
    node(245, 140, 190, 52, "Orchestrator", "decides what runs, when", "focus"),
    node(245, 224, 190, 52, "Worker", "does one job each"),
    node(520, 50, 170, 52, "Partner API", "outside our control", "ext"),
    node(520, 140, 170, 52, "Job queue", "async work", "warn"),
    cyl(540, 236, 130, 64, "Database"),
    edge([(155, 82), (239, 82)]), edge([(155, 166), (200, 166), (200, 92), (239, 92)]),
    edge([(155, 250), (210, 250), (210, 100), (239, 100)]),
    edge([(340, 108), (340, 134)]), edge([(340, 192), (340, 218)]),
    edge([(435, 152), (480, 152), (480, 76), (514, 76)]),
    edge([(435, 240), (480, 240), (480, 166), (514, 166)], dashed=True),
    edge([(435, 262), (534, 262)]),
]))

BEFORE_AFTER = svg(700, 330, "".join([
    group(10, 26, 280, 290, "Before", "ext"),
    node(30, 52, 240, 236, "", None, "ext"),
    lab(150, 72, "[Old shape]", kind="mut"),
    node(46, 88, 100, 40, "Job A", None), node(164, 88, 90, 40, "Job B", None),
    node(46, 142, 100, 40, "Job C", None), node(164, 142, 90, 40, "Job D", None),
    node(46, 196, 208, 40, "Job E (this talk)", None, "focus"),
    lab(150, 268, "[why it hurt]", kind="mut"),
    edge([(300, 170), (370, 170)]),
    group(390, 26, 300, 290, "After", "focus"),
    node(410, 56, 260, 44, "Service 1", "jobs A + B"),
    node(410, 112, 260, 44, "Service 2", "job C"),
    node(410, 168, 260, 44, "Service 3", "job D"),
    node(410, 224, 260, 52, "Service 4", "job E", "focus"),
]))

PIPELINE = svg(1136, 120, "".join([
    node(0, 30, 150, 60, "Requester", "starts it", "ext"),
    node(240, 30, 200, 60, "System A", "[its role]", "ext"),
    node(560, 30, 200, 60, "Our service", "[its role]", "focus"),
    node(880, 30, 200, 60, "System B", "[its role]"),
    edge([(234, 60), (156, 60)]), lab(195, 50, "request"),
    edge([(446, 60), (554, 60)]), lab(500, 50, "[verb]"),
    edge([(766, 60), (874, 60)]), lab(820, 50, "[verb]"),
    edge([(874, 76), (766, 76)], dashed=True), lab(820, 98, "[status]"),
]))

SEQ_X = [70, 250, 430, 610]
SEQ = svg(700, 380, "".join(
    [node(x - 60, 10, 120, 40, n, None, k) for x, n, k in zip(SEQ_X, ["Client", "Service", "Worker", "Partner"], ["ext", "focus", "", "ext"])]
    + [f'<line x1="{x}" y1="50" x2="{x}" y2="360" class="life"/>' for x in SEQ_X]
    + [edge([(70, 80), (244, 80)]), lab(160, 72, "1 · request"),
       edge([(250, 112), (424, 112)], dashed=True), lab(340, 104, "2 · enqueue job"),
       node(186, 128, 128, 30, "[local step]", None, "focus"),
       edge([(430, 180), (604, 180)]), lab(520, 172, "3 · call partner"),
       edge([(610, 210), (436, 210)], dashed=True), lab(520, 230, "4 · accepted"),
       edge([(430, 262), (256, 262)], dashed=True), lab(340, 254, "5 · status update"),
       edge([(250, 314), (76, 314)]), lab(160, 306, "6 · done"),
       ]))

STATES = svg(700, 330, "".join([
    pill(40, 40, 150, 46, "Off", "ext"),
    pill(280, 40, 150, 46, "Ready", "ok"),
    pill(520, 40, 150, 46, "Running", "focus"),
    pill(280, 170, 150, 46, "Paused", "warn"),
    pill(250, 270, 210, 46, "Safe default", "bad"),
    edge([(190, 63), (274, 63)]), lab(232, 53, "enable"),
    edge([(430, 63), (514, 63)]), lab(472, 53, "start"),
    edge([(330, 86), (330, 164)]), lab(322, 130, "pause", "end"),
    edge([(380, 164), (380, 86)]), lab(388, 130, "resume", "start"),
    edge([(595, 86), (595, 293), (466, 293)], kind="bad"), lab(603, 200, "any failure", "start", "bad"),
    edge([(250, 293), (115, 293), (115, 92)], dashed=True), lab(107, 200, "manual reset", "end"),
]))

FLOW = svg(700, 360, "".join([
    pill(250, 10, 200, 40, "Trigger", "ext"),
    node(240, 80, 220, 52, "Do the step", "idempotent"),
    diamond(350, 200, 200, 80, "Check passes?"),
    pill(540, 178, 150, 44, "Done", "ok"),
    node(240, 280, 220, 52, "Fall back", "safe default", "bad"),
    edge([(350, 50), (350, 74)]), edge([(350, 132), (350, 156)]),
    edge([(450, 200), (534, 200)]), lab(492, 190, "yes"),
    edge([(350, 240), (350, 274)], kind="bad"), lab(358, 262, "no", "start", "bad"),
    edge([(240, 306), (120, 306), (120, 106), (234, 106)], dashed=True), lab(112, 210, "retry ≤ 2", "end"),
]))

LOOP = svg(700, 300, "".join([
    node(10, 40, 150, 56, "Detect", "alerts · logs"),
    node(275, 40, 150, 56, "Triage", "owner + severity"),
    node(540, 40, 150, 56, "Fix", "smallest change"),
    node(540, 190, 150, 56, "Verify", "replay the case"),
    pill(275, 196, 150, 44, "Closed", "ok"),
    edge([(160, 68), (269, 68)]), edge([(425, 68), (534, 68)]), edge([(615, 96), (615, 184)]),
    edge([(540, 218), (431, 218)]), lab(486, 208, "passes"),
    edge([(690, 218), (700, 218), (700, 20), (615, 20), (615, 34)], kind="bad"),
    lab(682, 150, "still failing", "end", "bad"),
    edge([(275, 218), (85, 218), (85, 102)], dashed=True), lab(180, 240, "add a regression test"),
]))

def blocks(y, items):
    out, x = "", 150
    for label, kind, w in items:
        out += node(x, y, w, 38, label, None, kind, rx=4)
        x += w + 6
    return out

TIMELINE = svg(700, 300, "".join([
    lab(10, 64, "Without", "start", "strong"), blocks(40, [("A1", "ok", 70), ("B1", "warn", 70), ("A2", "ok", 70), ("B2", "warn", 70), ("A3", "ok", 70), ("B3", "warn", 70)]),
    f'<line x1="150" y1="92" x2="596" y2="92" class="e bad"/>', lab(373, 112, "[cost: the whole time]", kind="bad"),
    lab(10, 184, "With", "start", "strong"), blocks(160, [("A1", "ok", 70), ("A2", "ok", 70), ("A3", "ok", 70)]),
    node(420, 160, 70, 38, "B1", None, "warn", 4), node(496, 160, 70, 38, "B2", None, "warn", 4), node(572, 160, 70, 38, "B3", None, "warn", 4),
    lab(256, 222, "[moved earlier]"),
    f'<line x1="420" y1="212" x2="642" y2="212" class="e bad"/>', lab(531, 232, "[cost: shorter]", kind="bad"),
    node(150, 262, 18, 18, "", None, "ok", 3), lab(176, 276, "phase A (low risk)", "start"),
    node(300, 262, 18, 18, "", None, "warn", 3), lab(326, 276, "phase B (disruptive)", "start"),
]))

LEGEND = svg(1136, 250, "".join([
    node(0, 20, 170, 56, "In focus", "the system this talk is about", "focus"),
    node(190, 20, 170, 56, "Our component", "owned by us"),
    node(380, 20, 170, 56, "External", "someone else owns it", "ext"),
    node(570, 20, 170, 56, "Success / end", "good terminal state", "ok"),
    node(760, 20, 170, 56, "In progress", "waiting · partial", "warn"),
    node(950, 20, 170, 56, "Failure", "fallback · error path", "bad"),
    edge([(0, 140), (150, 140)]), lab(170, 145, "call / data flow", "start"),
    edge([(380, 140), (530, 140)], dashed=True), lab(550, 145, "async · optional · polling", "start"),
    edge([(800, 140), (950, 140)], kind="bad"), lab(970, 145, "failure path", "start", "bad"),
    group(0, 196, 300, 50, "Group = where it runs", "focus"), pill(400, 196, 160, 44, "State", "ok"),
    lab(580, 223, "rounded = state", "start"), diamond(820, 220, 150, 52, "Decision?"), cyl(990, 190, 120, 58, "Store"),
]))

# ----------------------------------------------------------------------------- slide builders
def bullets(items):
    return "<ul>" + "".join(f"<li><b>{esc(a)}</b> {esc(b)}</li>" for a, b in items) + "</ul>"


def text_figure(kicker, title, items, fig, notes, extra=""):
    return f'''<section class="slide">
  <div class="tf"><div class="left"><div class="kicker">{esc(kicker)}</div><h2>{title}</h2>{bullets(items)}{extra}</div>
  <div class="right">{fig}</div></div>
  <div class="notes">{notes}</div></section>'''


def numbered_rows(rows, head):
    th = "".join(f"<th>{esc(h)}</th>" for h in head)
    body = "".join(f'<tr><td class="no">{i:02d}</td><td class="lead">{esc(a)}</td>' + "".join(f"<td>{esc(c)}</td>" for c in rest) + "</tr>"
                   for i, (a, *rest) in enumerate(rows, 1))
    return f'<table class="nt"><tr><th></th>{th}</tr>{body}</table>'


def cards(items):
    return '<div class="cards">' + "".join(
        f'<div class="card"><span class="no">{i:02d}</span><b>{esc(t)}</b><p>{esc(d)}</p></div>' for i, (t, d) in enumerate(items, 1)) + "</div>"


B4 = [("[Lead-in]:", "one short line"), ("[Lead-in]:", "one short line"), ("[Lead-in]:", "one short line"), ("[Tradeoff]:", "what it costs")]
C4 = [("[Name, 3–5 words]", "[One sentence: what and why.]")] * 4

SLIDES = [
# 1 title
'''<section class="slide dark">
  <div class="date">[Month YYYY]</div>
  <div class="titleblock"><h1>[System name]: [what this talk covers]</h1><div class="sub">[Team] · [Series] · [Presenter]</div></div>
  <div class="notes">TITLE. Name the system and the angle ("how it works and why"). Subtitle: team, series, presenter. Nothing else on the slide.</div></section>''',
# 2 contents
'''<section class="slide light">
  <div class="contents"><h2>Content</h2><ol>
  <li><span>01</span>[Background]</li><li><span>02</span>[How it works]</li><li><span>03</span>[One request, end to end]</li>
  <li><span>04</span>[Design decisions]</li><li><span>05</span>[What's next]</li></ol></div>
  <div class="notes">CONTENTS. 4–5 sections, each a plain phrase. The numbers reappear on the section dividers, so the audience always knows where they are.</div></section>''',
# 3 divider
'''<section class="slide divider"><h2>[Section name]</h2><div class="big">01</div>
  <div class="notes">SECTION DIVIDER. Full-bleed accent colour, section name, giant number. One before every section; it resets attention.</div></section>''',
# 4 architecture
text_figure("[Section] · [Topic]", "[Claim title,<br>≤ 6 words]", B4,
    figure("01 · [Figure name]", ARCH, "[One sentence: the one thing to notice.]"),
    "TEXT + FIGURE (the workhorse). Left third: mono kicker, 2-line claim title, 3–5 bullets with a bold lead-in. Right two-thirds: framed figure with a numbered label chip and a one-line caption. Colour only the box you're talking about (blue); everything else stays neutral."),
# 5 before / after
text_figure("[Before] · [After]", "[What changed,<br>in one line]", B4,
    figure("02 · [Where each piece went]", BEFORE_AFTER, "[The highlighted piece is the one this talk follows.]"),
    "BEFORE → AFTER. Same pieces on both sides so the audience can map one to the other. Highlight the piece the rest of the talk is about, in the same colour on both sides."),
# 6 pipeline
f'''<section class="slide">
  <div class="split"><div><div class="kicker">[Overview]</div><h2>[Who decides what,<br>who decides when]</h2></div>
  {bullets([("[Party A]", "owns [these decisions]"), ("[Party B]", "owns [these decisions]")])}</div>
  {figure("03 · [Who owns which step]", PIPELINE, "[Requests flow right; status flows back (dashed).]")}
  <div class="notes">OWNERSHIP SPLIT. Title states the division of responsibility. One left-to-right chain with verbs on the arrows. Use it early; it frames every later slide.</div></section>''',
# 7 numbered table
f'''<section class="slide">
  <div class="split"><div><div class="kicker">[Topic]</div><h2>[Inventory title]</h2></div><p class="aside">[One-line context, e.g. how it grew.]</p></div>
  {numbered_rows([("[Item]", "[What it is / what it's for, one sentence]")] * 5, ["[Column]", "[Column]"])}
  <div class="notes">NUMBERED TABLE. For inventories: callers, phases, what changed over time. Big accent numbers, bold first column, one plain sentence per row. 4–6 rows.</div></section>''',
# 8 divider
'''<section class="slide divider"><h2>[Section name]</h2><div class="big">02</div>
  <div class="notes">SECTION DIVIDER.</div></section>''',
# 9 sequence
text_figure("[End to end]", "[One request,<br>end to end]", B4,
    figure("04 · [Flow name]", SEQ, "Solid = synchronous call; dashed = async or polling."),
    "SEQUENCE. Lifelines left to right in the order they act; the system in focus is blue. Number the messages so you can refer to them out loud. 6–8 messages max; split longer flows."),
# 10 states
text_figure("[Design] · [Modes]", "[States title]", B4,
    figure("05 · [States and transitions]", STATES, "[Every state has a way out; failure lands somewhere safe.]"),
    "STATE MACHINE. Rounded pills for states, verbs on transitions. Green = good steady state, yellow = paused/partial, red = fallback. Draw the failure edge explicitly; it's usually the point of the slide."),
# 11 flow
text_figure("[Design] · [Safety]", "[Guarded step title]", B4,
    figure("06 · [Step with a guard]", FLOW, "[The red path is the one reviewers will ask about.]"),
    "FLOWCHART. Trigger pill → steps → decision diamond → green end or red fallback. Keep retries visible and bounded."),
# 12 timeline
text_figure("[Performance]", "[Scheduling title]", B4,
    figure("07 · [Where the time goes]", TIMELINE, "[Same work, scheduled differently.]"),
    "TIMELINE / PHASES. Two rows, same work, different scheduling. Colour by kind of work; a red bar marks the cost you're removing. Include a mini legend."),
# 13 cards
f'''<section class="slide">
  <div class="split"><div><div class="kicker">[Design]</div><h2>[Design decisions]</h2></div><p class="aside">[N choices that shaped it.]</p></div>
  {cards(C4)}
  <div class="notes">NUMBERED CARDS. 3–4 parallel ideas: decisions, sources of problems, takeaways. Bold 3–5 word name, one sentence underneath. Follow with one slide per card if needed.</div></section>''',
# 14 comparison table
f'''<section class="slide">
  <div class="split"><div><div class="kicker">[Before] · [After]</div><h2>[Old way vs new way]</h2></div><p class="aside">[One-line summary of the difference.]</p></div>
  <table class="nt cmp"><tr><th></th><th>[Step]</th><th>[Old]</th><th>[New]</th></tr>
  {"".join(f'<tr><td class="no">{i:02d}</td><td class="lead">[Step]</td><td>[How it works today]</td><td>[How it works after]</td></tr>' for i in range(1, 5))}</table>
  <div class="notes">COMPARISON TABLE. Rows are steps; columns are the two worlds. Cells are phrases, not sentences.</div></section>''',
# 15 loop
text_figure("[Reliability]", "[Process loop title]", B4,
    figure("08 · [Loop name]", LOOP, "[Every closed issue leaves a test behind.]"),
    "FEEDBACK LOOP. Boxes around a cycle; the red edge is the 'not fixed yet' path; the dashed edge feeds the lesson back. For incident handling, eval loops, release trains."),
# 16 reversed
f'''<section class="slide">
  <div class="split"><div><div class="kicker">[Alternatives we tried]</div><h2>[Design choices we reversed]</h2></div><p class="aside">[Each started reasonable.]</p></div>
  {cards([("[Old approach] → [new approach]", "[What broke, and what we do now.]")] * 4)}
  <div class="notes">REVERSALS. "X → Y" titles. Shows judgment and honesty; reviewers and interviewers value this slide.</div></section>''',
# 17 takeaways
f'''<section class="slide">
  <div class="split"><div><div class="kicker">[Recap]</div><h2>[Takeaways]</h2></div><p class="aside">[The whole talk in one line.]</p></div>
  {cards(C4)}
  <div class="notes">TAKEAWAYS. Same card layout as decisions, so it reads as a recap. 3–4, each short enough to repeat.</div></section>''',
# 18 thanks
'''<section class="slide dark"><div class="titleblock" style="margin-top:220px"><h1>Thank you</h1><div class="sub">Questions</div></div>
  <div class="notes">CLOSING. Leave up during Q&amp;A, or replace with your open questions for the audience.</div></section>''',
# 19 legend
f'''<section class="slide">
  <div class="split"><div><div class="kicker">Appendix · Style guide</div><h2>Diagram legend &amp; rules</h2></div>
  {bullets([("One colour per meaning,", "never decoration."), ("Blue", "only for what you're talking about now."), ("Box =", "bold name + 2–4 word role."), ("Every figure:", "numbered chip + one-line caption."), ("Labels", "never touch arrows.")])}</div>
  {figure("A · Legend", LEGEND, "Copy shapes from this slide so every diagram in the deck matches.")}
  <div class="notes">STYLE GUIDE. Keep at the end (skip when presenting) so anyone editing the deck draws diagrams the same way.</div></section>''',
]

CSS = r'''
:root { --ink:#16181d; --muted:#5f6670; --line:#e3e5e8; --paper:#ffffff; --page:#eef0f2; --soft:#f2f3f1;
  --accent:#0f766e; --accent-ink:#ffffff; --dark:#1f2226; --mono: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  --focus:#dcebff; --focus-s:#3b82f6; --ok:#dcfce7; --ok-s:#16a34a; --warn:#fef3c7; --warn-s:#d97706; --bad:#fee2e2; --bad-s:#dc2626; }
* { box-sizing: border-box; }
html, body { margin:0; height:100%; background:var(--page); color:var(--ink); font:16px/1.45 -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Helvetica, Arial, sans-serif; }
.deck { height:100%; display:flex; align-items:center; justify-content:center; }
.slide { display:none; flex:none; width:1280px; height:720px; background:var(--paper); padding:48px 56px 44px; position:relative; overflow:hidden; box-shadow:0 2px 24px rgba(0,0,0,.08); }
.slide.active { display:flex; flex-direction:column; }
.slide::after { counter-increment: none; }
.pg { position:absolute; right:56px; bottom:16px; font:11px var(--mono); color:var(--muted); }
.slide.dark .pg, .slide.divider .pg { color: rgba(255,255,255,.6); }
h1 { font-size:46px; font-weight:500; margin:0; letter-spacing:-.01em; }
h2 { font-size:34px; font-weight:500; line-height:1.15; margin:0 0 22px; letter-spacing:-.01em; }
.kicker { font:11px var(--mono); text-transform:uppercase; letter-spacing:.08em; color:var(--muted); margin-bottom:10px; }
ul { margin:0; padding-left:20px; } li { font-size:17px; margin:0 0 10px; } li::marker { color:var(--accent); }
.aside { font-size:14px; color:var(--muted); margin:6px 0 0; }
/* title + dark */
.slide.dark { background:var(--dark); color:#fff; }
.slide.dark .date { font:12px var(--mono); position:absolute; right:56px; top:40px; opacity:.7; }
.titleblock { margin-top:200px; border-top:1px solid rgba(255,255,255,.25); padding-top:22px; }
.titleblock .sub { font-size:22px; color:#7dd3c8; margin-top:8px; }
/* contents */
.slide.light { background:var(--soft); }
.contents { display:grid; grid-template-columns: 1fr 1.1fr; gap:40px; }
.contents ol { list-style:none; margin:0; padding:0; }
.contents li { display:flex; gap:44px; border-top:1px solid #cfd2cc; padding:12px 0; font-size:18px; margin:0; }
.contents li:last-child { border-bottom:1px solid #cfd2cc; }
.contents li span { font-family:var(--mono); color:var(--accent); width:24px; }
/* divider */
.slide.divider { background:var(--accent); color:var(--accent-ink); }
.slide.divider h2 { font-size:44px; margin-top:40px; border-top:1px solid rgba(255,255,255,.35); padding-top:22px; }
.slide.divider .big { position:absolute; right:56px; top:70px; font:140px/1 var(--mono); color:rgba(255,255,255,.4); }
/* text + figure */
.tf { display:grid; grid-template-columns: 34% 1fr; gap:36px; flex:1; min-height:0; }
.tf .left h2 { margin-bottom:26px; }
.fig { border:1px solid var(--line); border-radius:8px; padding:26px 18px 12px; position:relative; background:#fff; display:flex; flex-direction:column; }
.tf .fig { height:100%; } .tf .fig svg.dg { margin:auto 0; max-height:92%; }
.fig .chip { position:absolute; top:-10px; left:14px; background:#eceff1; border:1px solid var(--line); border-radius:4px; font:11px var(--mono); padding:2px 8px; color:var(--muted); }
.fig .cap { font-size:12.5px; color:var(--muted); margin-top:8px; }
.split { display:grid; grid-template-columns: 34% 1fr; gap:36px; margin-bottom:22px; }
/* numbered table */
table.nt { width:100%; border-collapse:collapse; }
table.nt th { font:11px var(--mono); text-transform:uppercase; letter-spacing:.06em; color:var(--muted); text-align:left; padding:6px 10px; border-bottom:1px solid var(--ink); }
table.nt td { padding:12px 10px; border-bottom:1px solid var(--line); font-size:15px; vertical-align:top; }
table.nt td.no { font:24px var(--mono); color:var(--accent); width:70px; padding-top:6px; }
table.nt td.lead { font-weight:700; width:26%; }
/* cards */
.cards { display:grid; grid-template-columns: repeat(4, 1fr); gap:14px; margin-top:auto; margin-bottom:auto; }
.card { background:var(--soft); border-radius:6px; padding:16px 16px 22px; min-height:200px; }
.card .no { display:inline-block; font:11px var(--mono); border:1px solid #9aa0a6; border-radius:999px; padding:1px 8px; margin-bottom:22px; }
.card b { display:block; font-size:15px; margin-bottom:4px; } .card p { margin:0; font-size:14px; }
/* diagrams */
svg.dg { width:100%; height:auto; display:block; font-family: -apple-system, BlinkMacSystemFont, "Inter", Helvetica, Arial, sans-serif; }
.dg .nd rect, .dg .nd path, .dg .nd ellipse { fill:#fff; stroke:#2b2f36; stroke-width:1.4; }
.dg .nd.focus rect, .dg .nd.focus path { fill:var(--focus); stroke:var(--focus-s); }
.dg .nd.ext rect, .dg .nd.ext path, .dg .nd.ext ellipse { fill:#f4f5f6; stroke:#a3a8ae; }
.dg .nd.ok rect { fill:var(--ok); stroke:var(--ok-s); } .dg .nd.warn rect { fill:var(--warn); stroke:var(--warn-s); }
.dg .nd.bad rect { fill:var(--bad); stroke:var(--bad-s); }
.dg .t { font-size:13px; font-weight:700; fill:var(--ink); text-anchor:middle; } .dg .t.sm { font-size:12px; }
.dg .s { font-size:11px; fill:var(--muted); text-anchor:middle; }
.dg .grp rect { fill:#f7f8f9; stroke:#cfd3d8; stroke-width:1.2; } .dg .grp.focus > rect:first-child { fill:#f1f6ff; stroke:#b9d2fb; }
.dg .grp .tab { fill:#e4e7ea; stroke:none; } .dg .grp.focus .tab { fill:#cfe0fc; }
.dg .tabt { font:10.5px var(--mono); fill:#3d434a; }
.dg .e { stroke:#6b7280; stroke-width:1.5; fill:none; } .dg .e.dash { stroke-dasharray:5 4; } .dg .e.bad { stroke:var(--bad-s); }
.dg .el { font-size:11px; fill:#4b5159; } .dg .el.bad { fill:var(--bad-s); } .dg .el.mut { fill:var(--muted); } .dg .el.strong { font-weight:700; fill:var(--ink); font-size:13px; }
.dg .life { stroke:#c4c8cd; stroke-width:1.2; stroke-dasharray:4 4; }
/* chrome */
.notes { display:none; position:fixed; left:0; right:0; bottom:0; max-height:34vh; overflow:auto; background:#111; color:#eee; padding:14px 22px; font-size:15px; z-index:10; }
body.show-notes .notes.current { display:block; }
.hint { position:fixed; bottom:8px; right:14px; font-size:12px; color:var(--muted); }
@media (max-height: 820px), (max-width: 1340px) { .hint { display:none; } }
@media print { @page { size:1280px 720px; margin:0; } html, body { background:#fff; } .hint, .notes { display:none !important; }
  .deck { display:block; height:auto; } .slide { display:flex !important; flex-direction:column; box-shadow:none; transform:none !important; page-break-after:always; } }
'''

JS = r'''
const slides=[...document.querySelectorAll('.slide')]; const notes=slides.map(s=>s.querySelector('.notes'));
slides.forEach((s,k)=>{ const p=document.createElement('div'); p.className='pg'; p.textContent=(k+1); s.appendChild(p); });
let i=Math.max(0,Math.min(slides.length-1,(parseInt(location.hash.slice(1))||1)-1));
function fit(){ const s=Math.min(innerWidth/1320, innerHeight/760); slides.forEach(el=>el.style.transform=`scale(${Math.min(s,1.4)})`); }
function show(n){ i=Math.max(0,Math.min(slides.length-1,n)); slides.forEach((s,k)=>s.classList.toggle('active',k===i)); notes.forEach((nt,k)=>nt&&nt.classList.toggle('current',k===i)); history.replaceState(null,'','#'+(i+1)); }
addEventListener('keydown',e=>{ if(['ArrowRight','PageDown',' '].includes(e.key)) show(i+1); else if(['ArrowLeft','PageUp'].includes(e.key)) show(i-1);
  else if(e.key==='Home') show(0); else if(e.key==='End') show(slides.length-1); else if(e.key.toLowerCase()==='n') document.body.classList.toggle('show-notes'); else if(e.key.toLowerCase()==='p') print(); });
document.getElementById('deck').addEventListener('click',e=>show(e.clientX>innerWidth/2?i+1:i-1));
addEventListener('resize',fit); addEventListener('hashchange',()=>show((parseInt(location.hash.slice(1))||1)-1)); fit(); show(i);
'''

def page(slides, title="Deep-dive slide template", extra_css=""):
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{esc(title)}</title>'
            f'<style>{CSS}{extra_css}</style></head><body><div class="hint">← → move · N notes · P print/PDF</div>'
            f'<div class="deck" id="deck">{"".join(slides)}</div><script>{JS}</script></body></html>')


if __name__ == "__main__":  # importable: slides/deck.py reuses the helpers, CSS and JS
    OUT.write_text(page(SLIDES))
    print(f"wrote {OUT} ({len(SLIDES)} slides)")
