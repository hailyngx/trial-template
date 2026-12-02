# Deep-dive slide template (HTML)

A generic template for technical deep-dive talks: 19 slide layouts with placeholder text in `[brackets]`, plus diagrams that all follow one visual language. There's no company branding; to rebrand, change `--accent` in `build.py`.

## Use it
- Open `template.html` in a browser. Use **← →** to move, **N** for speaker notes (each note explains when to use that layout and its rules), and **P** to print or save as PDF.
- Edit `build.py`, then run `python3 slides/build.py`. Diagrams are made from a few helpers:
  - `node`: a box with a bold name and a role line.
  - `pill`: a state.
  - `group`: a container with a tab label.
  - `diamond`: a decision.
  - `cyl`: a data store.
  - `edge`: an arrow; set `dashed=True` for async, `kind="bad"` for a failure path.
  - `lab`: an arrow label.
- To get it into Google Slides: print to PDF, then insert the PDF pages as images. Or ask for a `.pptx` export.

## Layouts
| # | Layout | Use it for |
|---|---|---|
| 1 | Title (dark) | System name + angle; team · series · presenter |
| 2 | Contents | 4–5 numbered sections |
| 3, 8 | Section divider | Accent background, giant section number |
| 4 | Text + figure | The workhorse: claim title, 3–5 bullets, framed diagram with chip + caption |
| 5 | Before → after | Same pieces on both sides; highlight the one the talk follows |
| 6 | Ownership split | "Who decides what, who decides when" as one left-to-right chain |
| 7 | Numbered table | Inventories: callers, phases, growth over time |
| 9 | Sequence | One request end to end, numbered messages |
| 10 | State machine | Modes, transitions, explicit failure edge |
| 11 | Flowchart | Guarded step: decision diamond, red fallback, bounded retry |
| 12 | Timeline | Same work, scheduled differently; red bar = the cost removed |
| 13 | Numbered cards | 3–4 parallel ideas (decisions, sources of problems) |
| 14 | Comparison table | Old way vs new way, step by step |
| 15 | Feedback loop | Incident / eval / release loops |
| 16 | Reversals | "X → Y" design choices you changed your mind on |
| 17 | Takeaways | Same card layout as decisions, so it reads as a recap |
| 18 | Thank you | Leave up for Q&A |
| 19 | Legend (appendix) | Colours, line styles, shapes: copy from here |

## Rules the layouts encode
- **Titles state a claim** in 6 words or fewer, over two lines; a small mono kicker sits above (`Section · Topic`).
- **Text left, figure right.** Bullets start with a bold lead-in and fit on one line.
- **Every figure** gets a numbered label chip (`04 · One request`) and a one-sentence caption saying what to notice.
- **Colour = meaning, never decoration:**
  - blue = the thing you're talking about;
  - grey = external;
  - green = success or end state;
  - yellow = in progress or partial;
  - red = failure or fallback.
- **Solid arrow** = call or data flow. **Dashed** = async, optional or polling. **Red** = failure path. Verbs go on the arrows.
- **Groups** (tinted containers with a tab) show where things run.
- **Labels never touch arrows.** Check in the browser console if a diagram changes.
