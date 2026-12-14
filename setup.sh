#!/usr/bin/env bash
# Connects this repo's agents, skills and guard to your HQ session.
# Why: HQ starts Claude Code in your home folder, and Claude Code reads agents, skills and hooks from the folder it
# starts in (or from ~/.claude for every session). This script links the repo's files into Claude Code's user folder (CLAUDE_CONFIG_DIR, else ~/.claude), so every
# session of your NovaPay team sees them. Run it once after cloning:  bash ~/<this-repo>/setup.sh  then Restart.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# HQ runs Claude Code with CLAUDE_CONFIG_DIR set (/data/.claude-users/<id>/.claude): ~/.claude is NOT read there
CL="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
mkdir -p "$CL/agents" "$CL/skills" "$HOME/.local/bin"

n=0
for f in "$REPO"/.claude/agents/*.md; do ln -sfn "$f" "$CL/agents/$(basename "$f")"; n=$((n+1)); done
echo "Linked $n agents into ~/.claude/agents"
n=0
for d in "$REPO"/.claude/skills/*/; do [ -f "$d/SKILL.md" ] || continue; ln -sfn "${d%/}" "$CL/skills/$(basename "$d")"; n=$((n+1)); done
echo "Linked $n skills into ~/.claude/skills"

python3 - "$CL/settings.json" "$REPO/.claude/hooks/guard.py" <<'PY'
import json, os, sys
path, guard = sys.argv[1], sys.argv[2]
cfg = {}
if os.path.exists(path):
    try:
        cfg = json.load(open(path))
    except ValueError:
        os.rename(path, path + ".bak")
cmd = f'python3 "{guard}"'
pre = cfg.setdefault("hooks", {}).setdefault("PreToolUse", [])
entry = next((e for e in pre if e.get("matcher") == "Bash"), None)
if entry is None:
    entry = {"matcher": "Bash", "hooks": []}
    pre.append(entry)
# One NovaPay guard at a time: the repo you set up last decides the rules (a read-only track's guard would
# otherwise block another track's work). Other hooks are kept.
entry["hooks"] = [h for h in entry["hooks"]
                  if not ("/novapay-" in h.get("command", "") and h.get("command", "").endswith('/.claude/hooks/guard.py"'))]
entry["hooks"].append({"type": "command", "command": cmd})
# Claude Code's shell does not read ~/.bashrc or ~/.profile, so tools installed in ~/.local/bin (gh, Graphviz's dot) were
# "not found" in a new session (HQ test 10/12): put ~/.local/bin on the PATH Claude Code gives every command it runs.
env = cfg.setdefault("env", {})
lb = os.path.expanduser("~/.local/bin")
cur = env.get("PATH") or os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")
if lb not in cur.split(os.pathsep):
    env["PATH"] = lb + os.pathsep + cur
json.dump(cfg, open(path, "w"), indent=2)
print("Guard hook set in ~/.claude/settings.json (this repo's guard is now the active NovaPay guard)")
PY

if ! command -v gh >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/gh" ]; then
  V=2.62.0; ARCH=$(uname -m); case "$ARCH" in x86_64) A=amd64;; aarch64|arm64) A=arm64;; *) A=amd64;; esac
  T="$(mktemp -d)"
  curl -fsSL "https://github.com/cli/cli/releases/download/v$V/gh_${V}_linux_$A.tar.gz" -o "$T/gh.tgz"
  tar -xzf "$T/gh.tgz" -C "$T" && cp "$T/gh_${V}_linux_$A/bin/gh" "$HOME/.local/bin/gh"
  rm -rf "${T:?}"
  echo "Installed the GitHub CLI (gh $V) into ~/.local/bin"
fi
# Diagram tools: Graphviz (`dot`) + Pillow, so the draw-and-price skill draws real AWS icons with the `diagrams` library.
# The HQ Cloud Computer has no root, no apt and no bzip2: micromamba is ONE static binary that installs conda-forge's
# Graphviz into ~/.local/graphviz (your files only). Quiet: the details go to ~/.local/share/novapay-diagram-tools.log.
# Safe to run again: each part is skipped when it is already there.
export PATH="$HOME/.local/bin:$PATH"
mkdir -p "$HOME/.local/share"; LOG="$HOME/.local/share/novapay-diagram-tools.log"
command -v dot >/dev/null 2>&1 && python3 -c 'import PIL' >/dev/null 2>&1 || echo "Installing diagram tools (about a minute)..."
{
  if ! command -v dot >/dev/null 2>&1; then
    if [ ! -x "$HOME/.local/bin/micromamba" ]; then
      curl -fsSL "https://github.com/mamba-org/micromamba-releases/releases/download/2.0.5-0/micromamba-linux-64" -o "$HOME/.local/bin/micromamba" \
        && chmod +x "$HOME/.local/bin/micromamba" || rm -f "$HOME/.local/bin/micromamba"
    fi
    export MAMBA_ROOT_PREFIX="$HOME/.local/mamba"
    "$HOME/.local/bin/micromamba" create -y -q -p "$HOME/.local/graphviz" -c conda-forge graphviz || true
    "$HOME/.local/bin/micromamba" clean -a -y -q || true   # drop the ~1 GB download cache
    for b in dot neato fdp sfdp circo twopi; do
      [ -x "$HOME/.local/graphviz/bin/$b" ] && ln -sfn "$HOME/.local/graphviz/bin/$b" "$HOME/.local/bin/$b"
    done
    "$HOME/.local/bin/dot" -c || true   # register the output plugins (png, svg)
  fi
  if ! python3 -c 'import PIL'; then
    python3 -m pip install -q --user pillow || python3 -m pip install -q --user --break-system-packages pillow || true
  fi
  if [ -x "$HOME/.venvs/diagrams/bin/python" ]; then
    "$HOME/.venvs/diagrams/bin/python" -c 'import PIL' || "$HOME/.venvs/diagrams/bin/python" -m pip install -q pillow || true
  fi
} >> "$LOG" 2>&1
for rc in "$HOME/.bashrc" "$HOME/.profile"; do
  grep -q 'HOME/.local/bin' "$rc" 2>/dev/null || echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$rc"
done
if dot -V >/dev/null 2>&1 && python3 -c 'import PIL' >/dev/null 2>&1; then
  echo "Diagram tools: ready"
else
  echo "Diagram tools: not installed, diagrams will use Mermaid (details: ~/.local/share/novapay-diagram-tools.log)"
fi
echo "Done. Now click Restart on your HQ session so Claude Code loads the agents, skills and guard."
