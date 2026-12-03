#!/usr/bin/env bash
# Link every skill in ./skills into ~/.claude/skills (personal skills). Re-run after pulling; safe to repeat.
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)/skills"
dest="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
mkdir -p "$dest"
for d in "$src"/*/; do
  name="$(basename "$d")"
  if [ -e "$dest/$name" ] && [ ! -L "$dest/$name" ]; then
    echo "skip $name: $dest/$name exists and is not a link" >&2; continue
  fi
  ln -sfn "${d%/}" "$dest/$name"
  echo "linked $name"
done
