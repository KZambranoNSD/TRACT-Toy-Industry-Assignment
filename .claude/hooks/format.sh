#!/usr/bin/env bash
# ----------------------------------------------------------------------------
# HOOK: PostToolUse  (runs AFTER Claude has finished an Edit / Write)
# PURPOSE: automatically format the file Claude just changed, so code style
#          is always consistent (ruff for Python, Prettier for the frontend).
#
# This hook never blocks anything: formatting is a nicety, so every path ends
# in `exit 0`, and tool output is silenced so it doesn't clutter the session.
# It also quietly does nothing if the tools aren't installed yet (the
# backend/ and frontend/ folders don't exist until roadmap phase 1).
# ----------------------------------------------------------------------------

# Read the file path from the JSON that Claude Code sends on STDIN
# (see protect.sh for the full explanation of this JSON).
f=$(jq -r '.tool_input.file_path // empty')

# Bail out if there is no path, or the file doesn't exist.
# Precedence note: bash reads `A || B && C` as `(A || B) && C`, so this means
# "if (path empty OR file missing) then exit".
[ -z "$f" ] || [ ! -f "$f" ] && exit 0

# $CLAUDE_PROJECT_DIR is set by Claude Code to the project's root folder.
# `${VAR:-default}` falls back to the current directory if it isn't set.
root="${CLAUDE_PROJECT_DIR:-$(pwd)}"

case "$f" in
  # ---- Python files inside backend/ -------------------------------------
  "$root"/backend/*.py)
    # Only continue if the backend is a real uv project AND `uv` is installed.
    # `command -v uv` succeeds if the `uv` command exists; `>/dev/null`
    # throws away its output. `|| exit 0` = otherwise, quietly stop.
    [ -f "$root/backend/pyproject.toml" ] && command -v uv >/dev/null || exit 0

    # The parentheses run these commands in a subshell, so the `cd` doesn't
    # affect the rest of the script. `uv run` executes the tool from the
    # project's locked environment (as the tech-stack spec requires).
    #   ruff check --fix : lint, and auto-fix what it safely can (unused imports...)
    #   ruff format      : reformat the code (like Black)
    # `>/dev/null 2>&1` discards both normal output and errors.
    (cd "$root/backend" \
      && uv run ruff check --fix --quiet "$f" >/dev/null 2>&1
      uv run ruff format --quiet "$f" >/dev/null 2>&1) ;;

  # ---- Web files inside frontend/ ---------------------------------------
  # Several patterns separated by `|` -> match any of these extensions.
  "$root"/frontend/*.ts|"$root"/frontend/*.tsx|"$root"/frontend/*.js|"$root"/frontend/*.jsx|"$root"/frontend/*.css|"$root"/frontend/*.json)
    # Never touch third-party code installed by npm.
    case "$f" in */node_modules/*) exit 0 ;; esac

    # `-x` = "exists and is executable". If Prettier isn't installed yet
    # (no `npm install` run), skip silently.
    [ -x "$root/frontend/node_modules/.bin/prettier" ] || exit 0

    # Run the project-local Prettier on just this file; `--write` edits in place.
    (cd "$root/frontend" && ./node_modules/.bin/prettier --write "$f" >/dev/null 2>&1) ;;
esac

# Files elsewhere (README, specs, ...) fall through untouched. Always succeed.
exit 0
