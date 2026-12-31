# CCC

A desktop app (GTK 4 / libadwaita) for running several Claude Code chats side by side:
projects on the left, the chat (with terminal tabs under it) in the middle, the chat's
changes and teammates on the right. A board shows all chats at once.

Every chat runs in its own tmux session (`ccc-app-*`), so closing the window leaves the
chats running and the next launch shows them again.
CCC starts at login. After a reboot (tmux gone), it resumes each chat with `claude --resume`
in its folder, with its terminal tabs.

![CCC: Projects with the quick buttons on a row, a chat with a terminal under it, and its changes with a note on a line](images/main.png)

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

- **Projects:** every chat under its repo and its worktree (or **master**, the repo's main folder, with its branch when that
  is another one). The list stays put: repos and worktrees go by name with master always first, a new chat comes last, and a chat
  that starts to work or needs you only changes its color. Drag a repo, a worktree or a chat to put it where you want it: a worktree stays in its repo,
  a chat in its worktree, and master first. Click a repo or worktree to fold it; the button next to
  the filter collapses or expands all. The open chat has a green bar and background; when it is folded away, the repo or worktree it is in has them. Every git worktree of the repo is
  listed; the dim ones have no chat: click one to start a chat in it. A repo stays listed after its last chat ends, until you take it off with its bin. Search, or filter with All / Needs you / Working / Idle.
- **Rows:** a chat's status dot, name, stage and how long ago its status changed. A worktree shows its PR's result
  (`✓` = CI passes, `CI ✗`, `merged`). Hover for the rest: status, changed files, folder, branch and PR.
- **Quick buttons** on the row under the pointer: a repo adds a worktree (green), a worktree or master adds a chat, the pencil (blue)
  renames, the bin (red) deletes a worktree or closes a chat. On a repo it closes all its chats and takes it off the list; its folder stays. All of them ask first.
  Renaming a repo or worktree only changes what Projects calls it, not its folder or branch.
- **⋮** on a row (or a right-click): rename the chat, copy it to a new one, start another one there, open its pull request, set its
  stage, close it, or delete its worktree.
- **Status:** an amber dot marks a chat that needs you, a thick blue ring one that is working, a solid green
  dot one that finished and that you haven't opened since, and a thin gray ring an idle one (dashed: a
  background chat; with a center dot: a chat running outside CCC).
- **New chat**, at the bottom of Projects: pick the repo (those with chats come first, then every repo in your Documents folder; *Add a repo…*,
  in the arrow menu of the button, adds one from anywhere else, and lists it in Projects) and where the chat works: in master, in a worktree you already
  have, or in a new worktree, a name (empty = none) and, if you like, a first message. Started from a worktree or master in Projects,
  it only asks for the name. Alt+R or ⋮ renames a chat.
- **In the cloud**, in the New chat window: the chat runs on Anthropic's machines, also while this computer is off. Your message becomes
  a GitHub issue with the label `claude-ready`, which starts a Claude cloud scheduled task; it works from what is on GitHub (not your
  `.env` or other ignored files) and opens a pull request. In a public repo everyone can read what you write to it and what it answers in the issue.
  The first time in a repo, a chat sets this up with you (`cloud-setup.md`). Needs `gh` and the Claude GitHub App.
  The board shows these chats under *In the cloud*, from what they report on their issue (looked up every 30 seconds while the board is open):
  answer a question with a click, write to one, or *Continue here*, which copies the chat into a worktree on its branch.
  They aren't in Projects, and don't count in *N need you*.
- **Copy to a new chat:** ⋮ on a chat starts a new one in the same folder that begins with the whole conversation so far;
  the original stays as it is.
- **N need you**, in the header, or Alt+W: the next chat that waits for you. The chip next to the chat's name
  opens its pull request.
- **Board (Alt+0, or the *Chat / Board* switch on top of Projects):** a preview of every conversation on one page: the chats that need your attention on top, with what they ask,
  then all others with the last thing Claude said, finished ones first. Filter by All, Needs you, Working, Finished or Idle.
  Click a card (or press Enter on it) to open the chat; ⋮ works as in Projects. The keys for the open chat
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
    has a chat you weren't asked about or another branch by then. With uncommitted files, *Clean up…* keeps it, and *Delete worktree…*
    shows them and asks again before it deletes them too. They can delete the branch too,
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
- **Links and files:** *Links* next to the chat's name, Alt+L, or ⋮ lists every link and file you and Claude named in the chat. Search it,
  open one with a click (text and code open in VS Code), or star it to keep it on top.
- **VS Code:** the button next to the chat's name, Alt+E, or ⋮ on a chat or worktree opens that worktree, on its branch.
- **Plan:** Alt+P shows the chat's plan file.
- **Notifications:** a desktop notification when a chat starts waiting for you while CCC
  is in the background; clicking it opens the chat.
- **`ccc-term`:** lets a chat read and type into its own terminal tabs (the
  `ccc-terminal` skill tells Claude how).

### Board

What waits for an answer comes first; simple questions can be answered on the card. Every card shows the chat's name and status,
what Claude said last, its repo, worktree and branch, and its changed files, CI and stage.

![The board: the chats that wait, with answer buttons, over previews of all other chats](images/board.png)

### New chat

With *In a new worktree*, the name is also the branch, and the chat starts in its own copy of the repo.

![The New chat window, set to a new worktree](images/new-worktree.png)

### Teammates

A chat that leads an agent team shows its teammates live on the right, next to the files they changed.

![A lead chat with two teammates in the Teammates pane](images/teammates.png)

## Keyboard shortcuts

| Keys | Action |
| --- | --- |
| Alt+↑ / Alt+↓ | previous / next chat shown in Projects (filtered and folded as you see it) |
| Alt+0 | switch between the chat and the board of all chats |
| Alt+W | next chat that needs you |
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
| Alt+L | links and files of the chat; Ctrl+D stars one |
| Alt+E | open the chat's worktree in VS Code |
| Alt+P | the chat's plan |
| Alt+H | these shortcuts |
| Ctrl+Shift+C / V | copy / paste |
| Shift+drag | select text in a terminal |

## Files

| Path | What |
| --- | --- |
| `ccc-app` | the app (one Python file) |
| `ccc-term` | CLI a chat uses to read and drive its terminal tabs |
| `cloud-setup.md` | how a chat sets up cloud chats for a repo, and what the cloud worker is told |
| `skills/ccc-terminal` | Claude Code skill for `ccc-term` |
| `skills/coordinator` | Claude Code skill: lead a team of agents (`/coordinator`) |
| `icon/` | app icon |
| `install.sh` | installer |
| `test_ccc.py` | tests of `ccc-app`'s logic (`python3 test_ccc.py`) |

Settings: `CCC_CLAUDE` (the command a chat runs, default
`claude --dangerously-skip-permissions`) and `CCC_PREFIX` (tmux session prefix, default
`ccc-app-`). Window state lives in `~/.config/ccc-app-state.json`.
