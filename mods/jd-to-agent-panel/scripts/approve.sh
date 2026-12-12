#!/bin/bash
# Pushes a staged bundle to roles/<slug>/ on a branch of the target repo.
# Works in a throwaway worktree, so the person's own checkout is untouched.
# Prints a JSON summary on its last line.
#   approve.sh <repo-path> <branch> <slug> <bundle-dir> <role-title>
set -euo pipefail
repo=$1 branch=$2 slug=$3 bundle=$4 title=$5
export GIT_TERMINAL_PROMPT=0

[ -f "$bundle/CLAUDE.md" ] || { echo "No bundle at $bundle"; exit 3; }
echo "Fetching origin in $repo"
git -C "$repo" fetch --prune origin

default=$(git -C "$repo" symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || echo origin/main)
if git -C "$repo" ls-remote --exit-code --heads origin "$branch" >/dev/null 2>&1; then
  start="origin/$branch"
  echo "Branch $branch exists on origin: adding to it"
else
  start=$default
  echo "New branch $branch from $default"
fi

tmp=$(mktemp -d)
wt="$tmp/wt"
cleanup() { git -C "$repo" worktree remove --force "$wt" >/dev/null 2>&1 || true; rm -rf "$tmp"; }
trap cleanup EXIT
git -C "$repo" worktree add --detach "$wt" "$start" >/dev/null
cd "$wt"

mkdir -p roles
rm -rf "roles/$slug"
cp -R "$bundle" "roles/$slug"
find "roles/$slug" \( -name __pycache__ -o -name '*.egg-info' -o -name .venv -o -name .pytest_cache -o -name node_modules -o -name .DS_Store \) -prune -exec rm -rf {} +

# Add the folder to the roles list in the root README (Phase 8), once.
if [ -f README.md ] && ! grep -q "roles/$slug/" README.md; then
  line=$(printf '%-39s%s' "roles/$slug/" "$title")
  alt="- \`roles/$slug/\`: $title"
  awk -v add="$line" -v alt="$alt" '
    { lines[NR] = $0 }
    /^roles\// { last = NR }
    END {
      for (i = 1; i <= NR; i++) { print lines[i]; if (i == last) print add }
      if (!last) { print ""; print alt }
    }' README.md > README.md.new
  mv README.md.new README.md
fi

git add -A "roles/$slug" README.md
if git diff --cached --quiet; then
  echo "Nothing changed: roles/$slug on $branch already matches the bundle"
else
  git commit -q -m "Add $title agent bundle (roles/$slug)" \
    -m "Built with jd-to-agent and approved in the jd-to-agent panel." \
    -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
  echo "Committed $(git rev-parse --short HEAD)"
fi
echo "Pushing to origin $branch"
git push origin "HEAD:refs/heads/$branch"

sha=$(git rev-parse HEAD)
remote=$(git -C "$repo" remote get-url origin)
web=$(echo "$remote" | sed -E 's#^git@([^:]+):#https://\1/#; s#^https://[^@/]+@#https://#; s#\.git$##')
url=""
case "$web" in https://github.com/*) url="$web/compare/$branch?expand=1" ;; esac
printf '{"sha":"%s","branch":"%s","url":"%s"}\n' "$sha" "$branch" "$url"
