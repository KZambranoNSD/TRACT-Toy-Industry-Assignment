#!/usr/bin/env bash
# ----------------------------------------------------------------------------
# HOOK: Stop  (runs when Claude thinks it is finished and is about to stop)
# PURPOSE: a quality gate. Run the linters, then the tests. If anything fails,
#          exit 2 so Claude is told the errors and must fix them before it is
#          allowed to finish. This enforces the roadmap's "done when tests pass".
#
# Exit codes (same convention as the other hooks):
#   exit 0 -> fine, let Claude stop
#   exit 2 -> don't stop; STDERR is fed back to Claude as feedback
# ----------------------------------------------------------------------------

# Read the whole JSON payload from STDIN into a variable (we need it once,
# and STDIN can only be read once).
input=$(cat)

# SAFETY VALVE against infinite loops: after we block a stop, Claude retries
# and the next Stop event arrives with "stop_hook_active": true. If we blocked
# again forever, Claude would never finish. So if it's already a retry, allow it.
[ "$(echo "$input" | jq -r '.stop_hook_active // false')" = "true" ] && exit 0

# Work from the project root. `|| exit 0` = if cd fails, just allow the stop.
root="${CLAUDE_PROJECT_DIR:-$(pwd)}"
cd "$root" || exit 0

# `git status --porcelain` lists changed/new files, one per line, like:
#    M backend/app/main.py
# We use it to run checks only when code actually changed, so sessions that
# only touch docs/specs finish instantly. `2>/dev/null` hides git errors.
changed=$(git status --porcelain 2>/dev/null)

# ---- helper: report a failure and block ------------------------------------
# $1 = name of the check that failed, $2 = its captured output
fail() {
  echo "$1 failed:" >&2
  # Show only the last 40 lines so a huge test log doesn't flood Claude.
  echo "$2" | tail -n 40 >&2
  exit 2
}

# ---- helper: run one check -------------------------------------------------
# Usage: run "<label>" <directory> <command and args...>
run() {
  local label=$1 dir=$2   # `local` keeps variables private to this function
  shift 2                 # drop the first two args; "$@" is now just the command
  local out rc
  # Run the command inside <dir> in a subshell and capture stdout+stderr
  # (`2>&1` merges them). `$?` is the exit code of that command.
  out=$(cd "$dir" && "$@" 2>&1)
  rc=$?
  # pytest exits with code 5 when it finds NO tests at all. That's normal
  # early in the project (roadmap phase 1 has none yet), so don't block on it.
  [ "$label" = "pytest" ] && [ "$rc" -eq 5 ] && return 0
  # Any other non-zero exit is a real failure: report it and block.
  [ "$rc" -ne 0 ] && fail "$label" "$out"
  return 0
}

# ---- Backend checks --------------------------------------------------------
# Condition: backend files changed (note the leading space in ' backend/' that
# matches the status column) AND it's a uv project AND uv is installed.
if echo "$changed" | grep -q ' backend/' && [ -f backend/pyproject.toml ] && command -v uv >/dev/null; then
  run "ruff check" backend uv run ruff check .   # lint first: fast and cheap
  run "pytest"     backend uv run pytest -q      # then tests (-q = quiet output)
fi

# ---- Frontend checks -------------------------------------------------------
# Same idea. `-d frontend/node_modules` ensures `npm install` has been run.
if echo "$changed" | grep -q ' frontend/' && [ -f frontend/package.json ] && [ -d frontend/node_modules ]; then
  # The hook's shell starts on the default Node (old). Switch to the version
  # pinned in frontend/.nvmrc if nvm is available, in this shell only.
  if [ -s "$HOME/.nvm/nvm.sh" ] && [ -f frontend/.nvmrc ]; then
    . "$HOME/.nvm/nvm.sh" >/dev/null 2>&1
    nvm use --silent "$(cat frontend/.nvmrc)" >/dev/null 2>&1
  fi
  run "eslint"          frontend npx eslint .
  # `--` passes `--run` through npm to Vitest so it runs once and exits
  # instead of staying in watch mode (which would hang the hook).
  # `--passWithNoTests` is Vitest's equivalent of the pytest exit-5 case above.
  run "frontend tests"  frontend npm test --silent -- --run --passWithNoTests
fi

# Everything passed (or there was nothing to check): let Claude stop.
exit 0
