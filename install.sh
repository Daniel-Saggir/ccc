#!/usr/bin/env bash
# CCC installer for Ubuntu (24.04+): the CCC desktop app, ccc-term, and the ccc-terminal + coordinator
# Claude Code skills, linked to this checkout so a `git pull` updates them. Run: bash install.sh
set -euo pipefail
repo="$(cd "$(dirname "$0")" && pwd)"

need=()
for p in python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-vte-3.91 python3-pygments tmux git; do
  dpkg -s "$p" >/dev/null 2>&1 || need+=("$p")
done
if ((${#need[@]})); then
  echo "Installing: ${need[*]}"
  sudo apt-get update
  sudo apt-get install -y "${need[@]}"
fi

# Run on its own (downloaded from a release): clone the repo, then install from the clone.
if [ ! -f "$repo/ccc-app" ]; then
  dest="${CCC_DIR:-$HOME/Documents/ccc}"
  [ -d "$dest/.git" ] || git clone https://github.com/Daniel-Saggir/ccc.git "$dest"
  exec bash "$dest/install.sh"
fi

mkdir -p ~/.local/bin ~/.claude/skills ~/.local/share/icons/hicolor/scalable/apps ~/.local/share/applications
for b in ccc-app ccc-term; do
  chmod +x "$repo/$b"
  ln -sfn "$repo/$b" ~/.local/bin/"$b"
done
for s in "$repo"/skills/*; do
  rm -rf ~/.claude/skills/"$(basename "$s")"
  ln -s "$s" ~/.claude/skills/"$(basename "$s")"
done
cp "$repo"/icon/local.ccc.App.svg ~/.local/share/icons/hicolor/scalable/apps/
cat > ~/.local/share/applications/local.ccc.App.desktop <<EOF
[Desktop Entry]
Type=Application
Name=CCC
Comment=Claude Code chats: projects, chat, changes and teammates
Exec=$HOME/.local/bin/ccc-app
Icon=local.ccc.App
Terminal=false
Categories=Development;
StartupWMClass=local.ccc.App
EOF
update-desktop-database ~/.local/share/applications 2>/dev/null || true
# Start at login, so chats a reboot ended are resumed right away.
mkdir -p ~/.config/autostart
ln -sfn ~/.local/share/applications/local.ccc.App.desktop ~/.config/autostart/local.ccc.App.desktop
gtk-update-icon-cache -q ~/.local/share/icons/hicolor 2>/dev/null || true

# Agent teams in tmux panes: needed by /coordinator and CCC's teammates pane. Keeps every other setting.
python3 - <<'PY'
import json, os
p = os.path.expanduser('~/.claude/settings.json')
d = json.load(open(p)) if os.path.exists(p) else {}
d.setdefault('env', {})['CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS'] = '1'
d['teammateMode'] = 'tmux'
os.makedirs(os.path.dirname(p), exist_ok=True)
json.dump(d, open(p, 'w'), indent=2)
PY

echo
echo "CCC installed from $repo. Open it from the app grid (CCC) or run: ~/.local/bin/ccc-app"
command -v claude >/dev/null || echo "Warning: Claude Code (claude) is not on PATH; install it first: https://claude.com/claude-code"
command -v gh >/dev/null || echo "Note: gh is not installed; CCC then can't show a worktree's PR and CI status."
pgrep -f "$HOME/.local/bin/ccc-app" >/dev/null && echo "CCC is running: close and reopen it to load the new version."
exit 0
