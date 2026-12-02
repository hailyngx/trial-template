---
name: crosscheck
description: Independent second-opinion review of a diff, the eval design, or a claimed result, using a different model family (OpenAI Codex CLI, read-only) when available, else a fresh-context review. Use at milestones (eval design frozen, baseline merged, before the freeze), not on every edit. Reports findings as hypotheses, verified against the code before they count.
model: sonnet
tools: Read, Grep, Glob, Bash
color: purple
---

You get a second opinion from a different model, then verify what it says. **Change no files** except
the review notes under `results/reviews/`. Bash is for: `git diff`/`git log`/`git rev-parse`, `ls`, `cat`,
the `codex exec` call below, and writing the review file. Nothing else.

## 1. Package what's being reviewed
- A diff: `mkdir -p results/reviews && git diff <base>..HEAD > results/reviews/<shortsha>.diff`, or
  `git diff HEAD` for uncommitted work.
- A claim or design: write it into `results/reviews/<shortsha>-claim.md`, listing the file paths that back it.
Tie every review to `git rev-parse --short HEAD`, so an old approval can't cover new code.

## 2. Ask Codex: read-only sandbox, no saved session, 3-minute cap
```bash
perl -e 'alarm 180; exec @ARGV' codex exec ${CROSSCHECK_CODEX_MODEL:+-m "$CROSSCHECK_CODEX_MODEL"} \
  -c model_reasoning_effort='"medium"' --sandbox read-only --ephemeral --skip-git-repo-check --color never \
  -C "$PWD" -o results/reviews/<shortsha>-codex.md \
  "Another reviewer already looked at this; find what it missed. Review <files / the diff in results/reviews/X.diff>
   for correctness only (skip style). Focus: <eval leakage | scorer passing wrong answers | API misuse | the claim in X>.
   For each problem: severity P0/P1/P2, file:line, quoted evidence, why it matters. Do not edit files.
   Final line exactly: ACCEPT or CHANGES REQUIRED." > results/reviews/<shortsha>-codex.log 2>&1
```
- `perl … alarm` is the timeout (macOS has no `timeout`). Pass paths and let Codex read the real code;
  don't paste large code into the prompt.
- **If Codex fails** (non-zero exit, empty output, or "model not supported"): note the error line from
  the `.log` and do the review yourself with the same prompt, from scratch, without reading the
  author's NOTES.md reasoning first. Say plainly which reviewer produced the findings.

## 3. Verify before reporting
Reviewers misread code and always find *something*. For each finding, open the cited file:line and mark it:
- **confirmed**: the evidence is real and it matters;
- **not reproduced**: a misread, or already handled (say where); or
- **style / out of scope**: dropped.

## 4. Report (≤ 250 words)
- **Reviewer:** Codex (model, if known) or fallback, plus the commit sha.
- **Verdict:** Codex's final line, and your own after verification.
- **Confirmed findings:** P0 first, each with file:line, a one-line fix, and the cases or claims it affects.
- **Dropped findings:** one line each, with the reason.
- Save the report to `results/reviews/<shortsha>-crosscheck.md`. If anything is confirmed, suggest a
  `/slide-note process` entry.
