#!/usr/bin/env bash
# Move one summarized month of the task log to the archive. Deletes nothing.
# Refuses unless the month is old enough, has no in-progress entry, and its
# summary repeats every entry heading.
# Usage: archive_month.sh <log-folder> <YYYY-MM>
set -eu

log=$1
month=$2
full=$log/$month.md
summary=$log/summary/$month.md
archived=$log/archive/$month.md

die() { echo "Not archived: $*" >&2; exit 1; }

[[ $month =~ ^[0-9]{4}-(0[1-9]|1[0-2])$ ]] || die "month must be YYYY-MM"
y=$(date +%Y); m=$((10#$(date +%m) - 1))
[ "$m" -gt 0 ] || { m=12; y=$((y - 1)); }
previous=$(printf '%04d-%02d' "$y" "$m")
[[ $month < $previous ]] || die "$month is still within the two full months"
[ -f "$full" ] || die "no $full"
[ -f "$summary" ] || die "no $summary; write the summary first"
[ ! -e "$archived" ] || die "$archived already exists"
! grep -q '^- Status: in-progress' "$full" || die "$month has an in-progress entry"

missing=$(grep '^## ' "$full" | grep -vxFf <(grep '^## ' "$summary") || true)
[ -z "$missing" ] || die "the summary lacks these entries:
$missing"

mkdir -p "$log/archive"
mv -n "$full" "$archived"
echo "Archived $archived"
