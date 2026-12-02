# Setting up Claude Code for the trial

`README.md` covers the kit and `CLAUDE.md` the day. This file covers the tools around them: the
desktop app, parallel sessions, seeing what each agent does, the API key and billing.

## 0. Night before (15 minutes)
- [ ] Update everything: the desktop app (Claude menu → Check for Updates) and the CLI (`claude update`).
- [ ] Sign in with the account you'll use: the trial's or a personal one, not an employer's. `/status`
      in any session shows which account is active.
- [ ] Save your API key to the Keychain (section 5), unless the trial hands you one.
- [ ] Dry run on a throwaway copy: `cp -R trial-template /tmp/t && cd /tmp/t && bash setup.sh`.
      Every line should be ✓ or an expected `!`.
- [ ] Optional: install the Agents pane (section 4).
- [ ] Go easy on Claude the evening before. Usage resets on a rolling 5-hour window plus a weekly one.
      Check `/usage` in the morning.

## 1. Trial morning
```bash
cp -R trial-template ~/trial && cd ~/trial && bash setup.sh --allowlist --hooks
```
- `--allowlist` writes `allowlist.example.json` into `.claude/settings.json`, so routine commands
  (python, pytest, git) stop asking. It allows `python3 *`, which means any code: fine in this folder only.
- `--hooks` adds a Stop hook that runs the unit tests before Claude ends a turn, plus a status line
  with model, context % and session cost (needs `jq`).
- Both are optional. Leave them off and nothing about permissions changes. They're committed with the
  first commit, so worktrees get them too.
- `bash setup.sh --help` lists the flags.

## 2. Open the main session
**Desktop app:** Code tab → **+ New** (`Cmd+N`) → **Local** → choose `~/trial`.
- Pick the folder. "No folder" sessions run in a scratch folder that is deleted with the session,
  and the kit's skills and agents won't load there.
- Leave **Worktree off** for the main session: it owns `main` and does the merging.
- Mode: **Accept edits**. Model: Opus for kickoff and eval design. `/model` switches any time.
- Check: type `/` and you should see `/trial-kickoff` … `/present` and `/slide-note`.

**Terminal:** `cd ~/trial && claude`.

## 3. Parallel lanes (2–3 at most; review is the bottleneck)
**Commit before you start a lane.** A worktree begins at the last commit.

| You want | Do this |
|---|---|
| A scoped change while you keep planning | In the main session: "use the implementer agent to <change>; eval command: <cmd>". It runs Sonnet in its own worktree and reports a diff, eval row and branch. |
| A side task you'll steer yourself | Desktop: `Cmd+N` → same folder → **Worktree on**. First message: "run `bash setup.sh --venv-only`, then <task>". Terminal: `claude -w <name>`, same first message. |
| A background lane you check later | Terminal: `claude --agent implementer --bg --name <lane> "<task + eval command>"` |
| Try something from the current conversation | `/subtask <task>`: a fork that inherits the whole context. It costs more, so use it sparingly. |
| A second opinion | `skeptic`, `triager` or `crosscheck` (see `CLAUDE.md`). They're read-only, so no worktree is needed. |

Merging back: review the diff, then `git merge <branch>` in the main session.
**Commit inside a worktree session before you archive it.** Archiving can discard uncommitted changes.

## 4. Seeing what each agent is doing
- **Agents pane:** `/agent-tracker` opens or reopens it. Every session shows its title, its current action
  (`↳ Bash: run the eval · 12s ago`) and your last message. Below that are this session's subagents.
  It's updated every 5 s, costs no tokens, and has a status-line summary.
  To install it on this Mac:
  ```bash
  claude plugin marketplace add ~/projects/claude-mods
  claude plugin install agent-tracker@local-mods --scope user
  ```
  Then start a new session, or run `/reload-plugins` in an open one.
- **Without the mod:**
  - Desktop sidebar: click a session; `Option`+click puts two side by side.
  - Terminal: `claude agents` (`Space` peeks at a session without attaching), or `claude logs <name>`.
  - `/tasks` lists a session's background subagents.

## 5. API key and billing
- **Save it once.** This prompts for the key and never shows it:
  `security add-generic-password -U -a "$USER" -s anthropic-api-key -w`
- **Use it per command.** `/paid-run` does this for you:
  `ANTHROPIC_API_KEY="$(security find-generic-password -s anthropic-api-key -w)" <command>`
- **Never `export ANTHROPIC_API_KEY` in `~/.zshrc` or `~/.zshenv`.** Claude Code then bills that key
  instead of your subscription, and `claude -p` does it without asking. `setup.sh` warns if it finds one.
- **If the trial gives you a key as an environment variable,** use it for paid commands. Start Claude
  Code from a shell without it, unless the trial wants Claude Code itself on that key.

## 6. Driving the app
- **Enter while Claude works sends a steer.** Claude reads it after the current step. The stop button
  and `Esc` interrupt immediately. To queue work, say "don't stop; when you're done, also …".
  For unrelated work, open another lane.
- **Spend:** check `/usage` at lunch. Lanes run on Sonnet (`implementer`, `triager`), and the main
  session can drop to Sonnet for routine phases. `/compact` at phase ends; `/clear` between phases.
- **Checkpoints are commits.** Commit before delegating, before `/clear`, and before archiving a session.

## 7. Troubleshooting
| Symptom | Fix |
|---|---|
| `/trial-kickoff` isn't in the `/` menu | The session isn't open in the trial folder, or `.claude/` was lost in the copy (use `cp -R`). |
| `.venv/bin/python: No such file` in a worktree | `bash setup.sh --venv-only` in that worktree |
| `git status` lists `.claude/worktrees/…` | Rerun `bash setup.sh`, which adds the ignore rule, and commit `.gitignore`. |
| Your message stopped Claude | You clicked the stop button; press Enter to send instead. |
| "Approaching usage limit" | `/usage`; fewer lanes; Sonnet for the main session; fewer `/subtask` forks. |
| Claude Code asks to use an API key, or bills the API | `ANTHROPIC_API_KEY` is set where Claude Code started: `unset` it and restart the session. |
| The Agents pane shows "claude agents failed" | The CLI isn't on the app's PATH. Check `which claude` in Terminal and tell the session. |
