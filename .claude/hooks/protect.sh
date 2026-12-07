#!/usr/bin/env bash
# ----------------------------------------------------------------------------
# HOOK: PreToolUse  (runs BEFORE Claude uses Edit / Write / NotebookEdit)
# PURPOSE: stop Claude from modifying files that must never be hand-edited.
#
# How Claude Code hooks work (the key idea):
#   - Claude Code runs this script and sends a JSON description of the
#     pending tool call on STDIN, e.g.
#       {"tool_name":"Write","tool_input":{"file_path":"/abs/path/x.py", ...}}
#   - The script's EXIT CODE tells Claude Code what to do:
#       exit 0 -> allow the tool call
#       exit 2 -> BLOCK the tool call; whatever we print to STDERR is shown
#                 to Claude so it understands why and can adjust
# ----------------------------------------------------------------------------

# `jq` is a command-line JSON parser. `-r` prints the raw string (no quotes).
# `.tool_input.file_path // empty` means: take that field, or print nothing if
# it doesn't exist (some tools have no file path).
f=$(jq -r '.tool_input.file_path // empty')

# `-z` tests for an empty string. No file path -> nothing to protect -> allow.
[ -z "$f" ] && exit 0

# `case` is bash's pattern matching, like a switch statement. `*` matches any
# characters, so `*/data/*.csv` matches /any/path/data/anything.csv
case "$f" in
  # Source CSVs from the assignment: they are input data, not code.
  */data/*.csv)
    # `>&2` redirects the message to STDERR (the channel Claude reads on exit 2)
    echo "Blocked: data/*.csv is read-only source data." >&2; exit 2 ;;

  # `|` means "or". Matches `.env` and variants like `.env.local`.
  # These typically hold secrets (e.g. a JWT signing key).
  */.env|*/.env.*)
    echo "Blocked: .env files hold secrets and must not be edited by Claude." >&2; exit 2 ;;

  # uv generates this file; editing it by hand can corrupt dependency state.
  */uv.lock)
    echo "Blocked: uv.lock is managed by 'uv add' / 'uv sync', not by hand." >&2; exit 2 ;;
esac

# Nothing matched -> the file is fine to edit.
exit 0
