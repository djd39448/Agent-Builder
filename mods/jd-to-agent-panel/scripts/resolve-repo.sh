#!/bin/bash
# Turns what the person typed as the target repo into a local clone path,
# printed on the last line. A path is used as it is; owner/repo or a GitHub
# URL is cloned (or fetched) under <cache-root>.
#   resolve-repo.sh <spec> <cache-root>
set -euo pipefail
spec=$1 cache=$2
export GIT_TERMINAL_PROMPT=0
case "$spec" in
  "~"*) spec="$HOME${spec#\~}" ;;
esac
if [ -d "$spec" ]; then
  git -C "$spec" rev-parse --show-toplevel >/dev/null 2>&1 || { echo "$spec is not a git repository"; exit 4; }
  echo "$(cd "$spec" && pwd)"
  exit 0
fi
case "$spec" in
  https://*|git@*) url=$spec ;;
  */*) url="https://github.com/${spec%.git}.git" ;;
  *) echo "Target repo must be a local path, owner/repo or a git URL: $spec"; exit 4 ;;
esac
name=$(echo "$url" | sed -E 's#^.*[:/]([^/]+)/([^/]+)$#\1__\2#; s#\.git$##')
dest="$cache/$name"
mkdir -p "$cache"
if [ -d "$dest/.git" ]; then
  git -C "$dest" fetch --prune origin >&2
else
  git clone "$url" "$dest" >&2
fi
echo "$dest"
