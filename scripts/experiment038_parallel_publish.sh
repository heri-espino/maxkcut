#!/usr/bin/env bash
set -euo pipefail
source_dir="$1"
dest="$2"
branch=experiment038-parallel-hs-extension
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
git config core.autocrlf false
for attempt in 1 2 3 4; do
  git fetch origin "$branch"
  git switch --detach --force FETCH_HEAD
  mkdir -p "$dest"
  cp -a "$source_dir/." "$dest/"
  git add -f -- "$dest/"
  git diff --cached --check
  if git diff --cached --quiet; then exit 0; fi
  git commit -m 'experiment038: publish verified five-method extension'
  if git push origin HEAD:"$branch"; then exit 0; fi
  sleep 3
done
exit 1
