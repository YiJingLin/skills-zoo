#!/usr/bin/env bash
# Create a project's local task log and keep it out of Git. Prints the log folder.
# Uses .git/info/exclude, which is local to this computer, so no tracked file changes.
# Usage: init_log.sh [project-folder]
set -eu

project=$(cd "${1:-.}" && pwd -P)
root=$project
if git -C "$project" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  # The main checkout is listed first; linked worktrees share its log.
  root=$(git -C "$project" worktree list --porcelain | sed -n '1s/^worktree //p')
  if ! git -C "$root" check-ignore -q .task-log/x; then
    exclude=$(cd "$root" && cd "$(git rev-parse --git-common-dir)" && pwd -P)/info/exclude
    mkdir -p "$(dirname "$exclude")"
    printf '\n# Local task log of the project-manager skill\n.task-log/\n' >> "$exclude"
  fi
  git -C "$root" check-ignore -q .task-log/x || {
    echo "Git does not ignore $root/.task-log; not creating the log" >&2
    exit 1
  }
fi
mkdir -p "$root/.task-log"
echo "$root/.task-log"
