---
name: ccc-terminal
description: See and use this chat's terminal tabs in CCC (the terminal pane under the chat). Read what a tab shows, get the text the user selected there, and run commands in a tab. Use when the user mentions "my terminal", "the terminal tab", "what I selected" / "this selection" in the terminal, "look at the terminal", "the error in my terminal", or asks to run something in a terminal tab rather than in your own shell.
---

# ccc-terminal: this chat's terminal tabs in CCC

Only works inside a chat open in CCC (`~/.local/bin/ccc-app`). Each chat sees only its own tabs.

## Commands
- `ccc-term list`: the tabs, numbered from 1. `*` = the tab shown; `[has selection]` = text is selected there.
- `ccc-term read [--tab N] [--lines N]`: the last lines of a tab (default: the shown tab, 200 lines).
- `ccc-term selection [--tab N]`: the text the user selected (default: the shown tab, else any tab with a selection).
- `ccc-term run [--tab N | --new [--cwd DIR]] [--wait S] -- COMMAND`: types COMMAND + Enter into a tab (default: the shown tab; opens the terminal pane with a tab if none is open). `--wait S` prints the tab's last 60 lines after S seconds.

## Rules
1. "This", "the selected", "what I highlighted" about terminal text = `ccc-term selection` first. "My terminal" / "the error there" = `ccc-term read` (the shown tab unless the user names one).
2. Your own Bash tool stays the default for work you do yourself. Use `ccc-term run` only when the user asks to run something in their terminal tab, or the command must run in that tab's live shell (its environment, a running server, a REPL).
3. A tab is the user's live shell: something may be running in it. `ccc-term read` it before `run` and do not type into a tab that is busy (a running process, an editor, a password prompt) unless the user said so; use `--new` instead.
4. Never `run` destructive or outward-facing commands (rm -rf, git push, deploys, DB writes) without the user's explicit go for that command.
5. After `run`, check the result with `--wait` or `ccc-term read`, and report it.
6. `ccc-term: this chat is not open in CCC` = not in CCC: say so and use your own shell instead.
