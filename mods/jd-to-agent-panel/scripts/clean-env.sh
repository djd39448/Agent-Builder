#!/bin/bash
# Runs a command without the variables that tie a process to the Claude
# session that started it (the desktop app's host auth, messaging socket,
# session ids), so a child `claude -p` is a session of its own and signs in
# with the CLI's own login. CLAUDE_CONFIG_DIR is kept.
#   clean-env.sh <command> [args...]
for v in $(compgen -e); do
  case "$v" in
    CLAUDE_CONFIG_DIR) ;;
    CLAUDECODE | CLAUDE_* ) unset "$v" ;;
  esac
done
exec "$@"
