#!/usr/bin/env bash
# ------------------------------------------------------------------
# rules-gate.sh - the pre-issue check of upstream's rules: before a NEW
# issue is claimed, are AGENTS.md, CONTRIBUTING.md, the skills, the claim bot
# and the PR parser the ones this orchestrator reviewed?
#
# The logic is bin/rules_gate.py (its header says why it exists, what it
# classifies and what it writes). This wrapper only resolves the paths of
# the machine (bin/paths.sh), so the cron, the wave and prepare-slot.sh all
# measure the same checkout.
#
# WHO RUNS IT:
#   - bin/prepare-slot.sh, before the claim arbiter: exit != 0 and no PR of
#     ours on the slot -> exit 7, the issue does not start. It writes the
#     commit and the pack into the brief and the slot's state.
#   - bin/wave.sh, before it starts the free slots (3a).
#   - the cron solidcraft-rules-gate (bin/crons.txt), node upstream-rules of
#     workflow.yaml: the check also runs when nobody dispatches.
#   - a person, at the start of a session (HANDOFF.md).
#
# USAGE:
#   bash bin/rules-gate.sh [--env|--json] [--fresh] [--no-fetch]
#
# EXIT: 0 PASS / PASS_DRIFT / PASS_FALLBACK, 1 HOLD, 6 UNKNOWN, 2 usage.
#
# WHAT IT WRITES: only under the state directory (state/rules/): the pack,
# last-check.json, history.jsonl, pending-review.md. It never writes the
# snapshot, never pushes, never touches a pull request.
# ------------------------------------------------------------------
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
if [ -z "${SOLIDCRAFT_REPO:-}" ] && [ -f "$HERE/paths.sh" ]; then
  # shellcheck disable=SC1090
  . "$HERE/paths.sh"
fi
export SOLIDCRAFT_REPO="${SOLIDCRAFT_REPO:-}"
exec python3 -I "$HERE/rules_gate.py" "$@"
