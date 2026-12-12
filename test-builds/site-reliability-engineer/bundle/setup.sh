#!/usr/bin/env bash
# Idempotent setup for the Site Reliability Engineer agent bundle. Safe to re-run.
# Usage: ./setup.sh [target-project-dir]   (default: current directory)
set -u
here="$(cd "$(dirname "$0")" && pwd)"
target="${1:-$PWD}"
ok()   { printf '  \033[32mok\033[0m   %s\n' "$1"; }
miss() { printf '  \033[33mmiss\033[0m %s\n' "$1"; }

echo "Prerequisites"
for t in python3 node npx uv git kubectl aws; do
  command -v "$t" >/dev/null 2>&1 && ok "$t" || miss "$t"
done
for t in helm terraform promtool amtool argocd gh logcli docker; do
  command -v "$t" >/dev/null 2>&1 && ok "$t" || miss "$t (optional; see tools/tool-map.md)"
done
kubectl argo rollouts version >/dev/null 2>&1 && ok "kubectl argo rollouts" || miss "kubectl argo rollouts plugin (optional)"

echo "Environment (names only; values are never printed)"
for v in GRAFANA_URL GRAFANA_SERVICE_ACCOUNT_TOKEN PAGERDUTY_USER_API_KEY ARGOCD_BASE_URL ARGOCD_API_TOKEN GITHUB_PAT AWS_PROFILE PROM_URL; do
  [ -n "${!v:-}" ] && ok "$v set" || miss "$v not set"
done

echo "sre-kit"
if command -v srek-mcp >/dev/null 2>&1; then ok "srek-mcp already installed"
else
  if command -v pipx >/dev/null 2>&1; then pipx install "$here/mcp/sre-kit" >/dev/null && ok "installed with pipx" || miss "pipx install failed"
  elif command -v uv >/dev/null 2>&1; then uv tool install "$here/mcp/sre-kit" >/dev/null && ok "installed with uv tool" || miss "uv tool install failed"
  else python3 -m pip install --user "$here/mcp/sre-kit" >/dev/null && ok "installed with pip --user" || miss "install failed: pip install $here/mcp/sre-kit"
  fi
fi

echo "Skills -> $target/.claude/skills"
mkdir -p "$target/.claude/skills"
for d in "$here"/skills/*/; do
  name="$(basename "$d")"; mkdir -p "$target/.claude/skills/$name"
  sed 's#`kb/#`.sre/kb/#g; s#`mcp/sre-kit/#`.sre/mcp/sre-kit/#g' "$d/SKILL.md" > "$target/.claude/skills/$name/SKILL.md"
done
ok "$(ls "$here/skills" | wc -l | tr -d ' ') skills copied"

echo "Knowledge base and role files -> $target/.sre"
mkdir -p "$target/.sre/mcp/sre-kit"
cp -R "$here/kb" "$here/tools" "$here/role-profile.md" "$target/.sre/" && \
  cp "$here/mcp/sre-kit/README.md" "$target/.sre/mcp/sre-kit/README.md" && ok "copied"

echo "MCP config"
if [ -f "$target/.mcp.json" ]; then
  miss "$target/.mcp.json exists: merge entries from $here/.mcp.json by hand"
else
  cp "$here/.mcp.json" "$target/.mcp.json" && ok "wrote $target/.mcp.json"
fi
if [ ! -f "$target/CLAUDE.md" ]; then
  sed 's#`kb/#`.sre/kb/#g; s#`tools/#`.sre/tools/#g; s#`role-profile.md`#`.sre/role-profile.md`#g; s#`skills/#`.claude/skills/#g' \
    "$here/CLAUDE.md" > "$target/CLAUDE.md" && ok "wrote $target/CLAUDE.md"
else
  miss "$target/CLAUDE.md exists: append $here/CLAUDE.md to it by hand"
fi
echo
echo "Remote servers (GitHub) sign in on first use; run /mcp in Claude Code to check every server."
echo "Optional servers (AWS EKS, Datadog) are in $here/.mcp.optional.json."
