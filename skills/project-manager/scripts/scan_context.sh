#!/usr/bin/env bash
# List a project's instructions, memory, knowledge docs, recent tasks and Git state. Read-only.
# Usage: scan_context.sh [project-folder]
set -u

LIMIT=60
project=$(cd "${1:-.}" 2>/dev/null && pwd -P) || {
  echo "Not a folder: ${1:-.}" >&2
  exit 1
}

# Print stdin, capped at LIMIT lines, or "(none)".
show() {
  awk -v max="$LIMIT" '
    NR <= max { print }
    END {
      if (NR == 0) print "(none)"
      if (NR > max) printf "... and %d more\n", NR - max
    }'
}

is_git=no
root=$project
memory_root=$project
if git -C "$project" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  is_git=yes
  root=$(git -C "$project" rev-parse --show-toplevel)
  # Linked worktrees share the main checkout's memory and task log; it is listed first.
  memory_root=$(git -C "$project" worktree list --porcelain | sed -n '1s/^worktree //p')
fi

echo "PROJECT: $project"
[ "$root" = "$project" ] || echo "GIT ROOT: $root"

echo; echo "== Instructions =="
{
  for f in "$HOME/.claude/CLAUDE.md"; do [ -f "$f" ] && echo "$f"; done
  find "$root" \( -name node_modules -o -name .git -o -name worktrees -o -name vendor -o -name .venv \) -prune -o \
    -type f \( -name CLAUDE.md -o -name CLAUDE.local.md -o -name AGENTS.md -o -path '*/.claude/rules/*.md' \) -print 2>/dev/null | sort
} | show

echo; echo "== Memory =="
config=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
{
  printf '%s\n' "$project" "$root" "$memory_root" | sort -u | while IFS= read -r p; do
    slug=$(printf '%s' "$p" | sed 's/[^A-Za-z0-9]/-/g')
    find "$config/projects/$slug/memory" -type f -name '*.md' 2>/dev/null | sort
  done
} | show

echo; echo "== Knowledge =="
{
  find "$root" -maxdepth 1 -type f \( -iname 'README*' -o -iname 'PLAN*.md' -o -iname 'ROADMAP*.md' -o -iname 'TODO*.md' -o -iname 'ARCHITECTURE*.md' \) 2>/dev/null | sort
  for d in docs doc knowledge knowledge-base kb wiki notes specs memory .claude/knowledge .claude/memory; do
    [ -d "$root/$d" ] && find "$root/$d" -name node_modules -prune -o -type f \( -name '*.md' -o -name '*.mdx' -o -name '*.txt' \) -print 2>/dev/null | sort
  done
} | show

# Print one line per log entry, oldest first: heading, status, open items.
tasks() {
  find "$memory_root/.task-log" -maxdepth 1 -type f -name '*.md' 2>/dev/null | sort | while IFS= read -r f; do
    awk '
      function flush() { if (t != "") print t " [" s "]" (o != "" && o != "none" ? " open: " o : "") }
      /^## / { flush(); t = substr($0, 4); s = "?"; o = ""; next }
      /^- Status: / { s = substr($0, 11) }
      /^- Open: / { o = substr($0, 9) }
      END { flush() }' "$f"
  done
}

echo; echo "== Unfinished tasks (.task-log) =="
tasks | grep -F ' [in-progress]' | show

echo; echo "== Recent tasks (.task-log) =="
tasks | tail -n 10 | show

echo; echo "== Log months to summarize =="
y=$(date +%Y); m=$((10#$(date +%m) - 1))
[ "$m" -gt 0 ] || { m=12; y=$((y - 1)); }
previous=$(printf '%04d-%02d' "$y" "$m")
find "$memory_root/.task-log" -maxdepth 1 -type f -name '[0-9][0-9][0-9][0-9]-[0-9][0-9].md' 2>/dev/null | sort |
  while IFS= read -r f; do
    month=$(basename "$f" .md)
    [[ $month < $previous ]] && echo "$month"
  done | show

echo; echo "== Git =="
if [ "$is_git" = yes ]; then
  git -C "$root" status --short --branch | show
  echo "Recent commits:"
  git -C "$root" log -5 --format='%h %ad %s' --date=short 2>/dev/null | show
else
  echo "(not a Git repository)"
fi
