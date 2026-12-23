# CCC

A desktop app (GTK 4 / libadwaita) for running several Claude Code chats side by side:
projects on the left, the chat (with terminal tabs under it) in the middle, the chat's
changes and teammates on the right. A board shows all chats at once.

Every chat runs in its own tmux session (`ccc-app-*`), so closing the window leaves the
chats running and the next launch shows them again.
CCC starts at login. After a reboot (tmux gone), it resumes each chat with `claude --resume`
in its folder, with its terminal tabs.

![CCC: Projects with the chats that need you on top, a chat with a terminal under it, and its changes with a note on a line](images/main.png)

## Install

Ubuntu 24.04+, with [Claude Code](https://claude.com/claude-code) on `PATH`.

```bash
git clone https://github.com/Daniel-Saggir/ccc.git ~/Documents/ccc
bash ~/Documents/ccc/install.sh
```

The script installs any missing packages (with sudo), then links `ccc-app`,
`ccc-term` and the skills to this checkout. Updating is `git pull`, then reopen CCC.
`gh` is optional: without it CCC can't show a worktree's PR and CI status.

Open CCC from the app grid, or run `ccc-app`.

## What it does

- **Projects:** the chats that need you on top, then every other chat, under its repo and its
  worktree (or **master**, the repo's main folder, whatever branch it is on), with the branch. Click a repo or worktree to fold it. Every git worktree of the repo is
  listed; the dim ones have no chat: click one to start a chat in it. Search, or filter with All / Needs you / Working / Idle; sort from
  the menu at the top of the pane.
- **Rows:** a chat's name and how long ago its status changed, then its status, its PR's CI result (`CI ✓`,
  `CI ✗`, `merged`), the number of changed files (`±3`) and its stage. Hover for all of it, with the folder,
  branch and PR.
- **⋮** on a row (or a right-click): rename the chat, start another one there, open its pull request, set its
  stage, close it, or delete its worktree.
- **Status:** an amber dot marks a chat that needs you, a thick blue ring one that is working, a solid blue
  dot one that finished and that you haven't opened since, and a thin gray ring an idle one (dashed: a
  background chat; with a center dot: a chat running outside CCC).
- **New chat:** pick the repo and where the chat works (the current folder, master or a new
  worktree), a name (empty = none) and, if you like, a first message. Alt+R or ⋮ renames a chat.
- **Go to… (Alt+K):** type part of a chat's name, its repo or an action, then Enter.
- **N need you**, in the header, or Alt+W: the next chat that waits for you. The chip next to the chat's name
  opens its pull request.
- **Board (Alt+0):** every chat as a card, in the columns Needs you, Working and Idle, with the last lines of its
  output. Click a card (or press Enter on it) to open the chat; ⋮ works as in Projects. The keys for the open chat
  do nothing while the board covers it. A waiting chat that asks one question with a few answers can be answered
  on its card. For any other question, and for answers that allow more than this once, open the chat.
- **Stages:** ⋮ on a chat marks its ticket Local (blue), QA on stage 0–11 (orange), Review (purple)
  or Prod (green), shown as a colored dot and a label on the chat.
- **Worktrees:**
  - *New worktree* in the New chat window (the folder icon on a repo opens it that way) creates
    `.claude/worktrees/<name>` on branch `<name>` (the existing branch, else a new one
    from origin's default branch, as of the last fetch). Before Claude starts, it links in what git ignores in the main
    checkout (`.claude/`, `CLAUDE.md` files, config overrides, `.env`, `node_modules`),
    so the chat starts with your settings and the services can run.
  - A repo's merged worktrees without a chat fold into one row, *N merged worktrees*: click it to see them,
    or *Clean up…* to delete them all.
  - *Clean up…* and *Delete worktree…* (in ⋮) ask first, then close the worktree's chats. A worktree is kept when it
    has uncommitted files, a chat you weren't asked about, or another branch by then. They can delete the branch too,
    except when it has commits that are neither pushed nor in its merged pull request.
- **Changes:** the chat's changed files and their diffs, *Uncommitted* or for the *Whole branch* (since it left its
  pull request's base, else origin's default branch; CCC doesn't fetch).
  In a monorepo they are grouped by service, the repo's top folders; click a service to fold it, for every chat.
  Code has the colors of VS Code's dark theme.
- **Notes:** click a line of a diff, or press Enter on it, and write what Claude should do there. *Send notes to
  Claude* types them all into the chat as one message. CCC doesn't type while the chat waits for an answer, shows a
  menu or is in `!` shell mode; if the chat holds text you haven't sent, the notes are added to it and you press
  Enter. Unsent notes are kept.
- **Teammates:** a chat's agent team, live in tmux panes, under the changes. Only shown when it has one.
- **Plan:** Alt+P shows the chat's plan file.
- **Notifications:** a desktop notification when a chat starts waiting for you while CCC
  is in the background; clicking it opens the chat.
- **`ccc-term`:** lets a chat read and type into its own terminal tabs (the
  `ccc-terminal` skill tells Claude how).

### Board

*Your turn* (chats that wait for an answer, then chats that finished and you haven't opened since), *Working* and *Idle*.
*Your turn* is only there when it has a chat. Simple questions can be answered on the card.
A card shows the chat's repo, worktree and branch (when it isn't named like the worktree), and the end of Claude's last reply.

![The board: three columns of chats, with answer buttons on the ones that wait](images/board.png)

### New chat

With *New worktree*, the name is also the branch, and the chat starts in its own copy of the repo.

![The New chat window, set to a new worktree](images/new-worktree.png)

### Teammates

A chat that leads an agent team shows its teammates live on the right, next to the files they changed.

![A lead chat with two teammates in the Teammates pane](images/teammates.png)

## Keyboard shortcuts

| Keys | Action |
| --- | --- |
| Alt+↑ / Alt+↓ | previous / next chat shown in Projects (sorted, filtered and folded as you see it) |
| Alt+0 | the board of all chats (again: back to the chat) |
| Alt+W | next chat that needs you |
| Alt+K | go to a chat or action |
| Alt+N | new chat (Ctrl+Enter in its window: start) |
| Shift+Enter / Alt+Enter | a new line in the message to Claude |
| Alt+O | resume a past chat |
| Alt+X | close the chat |
| Alt+R | rename the chat |
| Alt+J | terminal under the chat (again: hide) |
| Ctrl+B then % / " | split the chat side by side / top and bottom (tmux keys; Ctrl+B twice sends Ctrl+B to Claude) |
| Ctrl+Shift+T / W | new / close terminal tab |
| Ctrl+PgUp / PgDn | previous / next tab |
| Ctrl+Shift+F | find in the terminal |
| Ctrl+= / − / 0 | bigger / smaller / normal text |
| Alt+← / Alt+→ | show / hide the left / right pane |
| Alt+D / Alt+T | open / fold Changes / Teammates |
| Alt+P | the chat's plan |
| Alt+H | these shortcuts |
| Ctrl+Shift+C / V | copy / paste |
| Shift+drag | select text in a terminal |

## Files

| Path | What |
| --- | --- |
| `ccc-app` | the app (one Python file) |
| `ccc-term` | CLI a chat uses to read and drive its terminal tabs |
| `skills/ccc-terminal` | Claude Code skill for `ccc-term` |
| `skills/coordinator` | Claude Code skill: lead a team of agents (`/coordinator`) |
| `icon/` | app icon |
| `install.sh` | installer |
| `test_ccc.py` | tests of `ccc-app`'s logic (`python3 test_ccc.py`) |

Settings: `CCC_CLAUDE` (the command a chat runs, default
`claude --dangerously-skip-permissions`) and `CCC_PREFIX` (tmux session prefix, default
`ccc-app-`). Window state lives in `~/.config/ccc-app-state.json`.
