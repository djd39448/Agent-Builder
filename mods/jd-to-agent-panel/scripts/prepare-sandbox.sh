#!/bin/bash
# Lays out <run>/sandbox: a copy of the bundle with its skills under
# .claude/skills so a session opened there loads CLAUDE.md, the skills and kb/.
# The bundle itself is never changed. Prints a JSON summary on its last line.
#   prepare-sandbox.sh <run-dir>
set -euo pipefail
run=$1
b="$run/bundle"
s="$run/sandbox"
[ -f "$b/CLAUDE.md" ] || { echo "the bundle has no CLAUDE.md"; exit 3; }
rm -rf "$s"
mkdir -p "$s"
cp -R "$b/." "$s/"
mkdir -p "$s/.claude/skills"
if [ -d "$b/skills" ]; then cp -R "$b/skills/." "$s/.claude/skills/"; fi
skills=$(find "$s/.claude/skills" -mindepth 2 -maxdepth 2 -name SKILL.md | wc -l | tr -d ' ')
kb=0
[ -d "$s/kb" ] && kb=$(find "$s/kb" -type f -name '*.md' | wc -l | tr -d ' ')
echo "{\"skills\":$skills,\"kb\":$kb}"
