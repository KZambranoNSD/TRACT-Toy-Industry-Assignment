#!/usr/bin/env bash
# ----------------------------------------------------------------------------
# HOOK: PreToolUse on the Bash tool (runs BEFORE Claude executes a shell command)
# PURPOSE: never let `git push` run without the user explicitly approving it.
#
# Unlike protect.sh (which blocks with exit 2), this hook ASKS. A hook can
# answer by printing JSON on STDOUT and exiting 0:
#   permissionDecision: "allow" -> run without prompting
#   permissionDecision: "deny"  -> block
#   permissionDecision: "ask"   -> show the normal approval prompt to the user
# "ask" is what we want: the user stays in control and can approve a push
# each time, even if they've allowed other Bash commands in their settings.
# ----------------------------------------------------------------------------

# For the Bash tool, the command text is in .tool_input.command
cmd=$(jq -r '.tool_input.command // empty')

# Nothing to inspect -> not our business.
[ -z "$cmd" ] && exit 0

# Does the command contain `git ... push`?
#  (^|[;&|(][[:space:]]*)  : `git` must start the command or follow ; & | (
#                            so we match `cd x && git push` as well
#  git[[:space:]]+         : the word git
#  ([^;&|]*[[:space:]])?   : optional options between, e.g. `git -C dir push`
#  push([[:space:]]|$)     : the word push (not e.g. `pushd`)
# Trade-off: a commit message containing "push" may also match. That only
# causes an extra prompt, which is the safe direction to fail.
if echo "$cmd" | grep -Eq '(^|[;&|(][[:space:]]*)git[[:space:]]+([^;&|]*[[:space:]])?push([[:space:]]|$)'; then
  # `jq -n` builds the JSON response; the reason is shown to the user.
  jq -n '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "ask",
      permissionDecisionReason: "git push needs your explicit approval (project hook: confirm-push.sh)."
    }
  }'
fi

# Not a push (or we've already asked): exit 0 so normal permission rules apply.
exit 0
