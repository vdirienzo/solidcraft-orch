#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# test-rules-gate.sh - the tests of bin/rules-gate.sh (bin/rules_gate.py).
#
# IT NEVER TOUCHES THE NETWORK: "upstream" is a git repository in a temporary
# directory, and the checkout fetches it through a local path. The snapshot,
# the review record and the state live in the same temporary directory.
#
# WHAT IS TESTED:
#   1. with no snapshot the gate holds (a gate that passes with nothing to
#      compare protects nothing);
#   2. after --mark-reviewed it passes, writes the pack with the hard rules
#      VERBATIM, the record and one line of history;
#   3. a second call in the same minutes reuses the verdict (no new fetch, no
#      new history line);
#   4. an area skill that moved passes with its diff in the pack (PASS_DRIFT)
#      and leaves a note for the person (pending-review.md);
#   5. AGENTS.md, the claim bot or a CONTRIBUTING.md section about sending a
#      change that moved holds (exit 1); another CONTRIBUTING.md section does not;
#   6. a modelling skill of the MCP (skills/) is information only;
#   7. a file the manifest did not track yet, unchanged since the review, is
#      not drift;
#   8. a failed fetch passes on a recent good check (PASS_FALLBACK) and is
#      UNKNOWN (exit 6) on an old one; an UNKNOWN is never reused;
#   9. --env prints the commit, the verdict and the pack for prepare-slot.sh;
#  10. the gate never writes the review record (REVIEWED).
#
# Run:  bash bin/test-rules-gate.sh
# ---------------------------------------------------------------------------
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck disable=SC1091
. "$HERE/test-guard.sh"

PASS=0
FAIL=0
ok() { PASS=$((PASS + 1)); printf 'ok   - %s\n' "$1"; }
no() { FAIL=$((FAIL + 1)); printf 'FALLA- %s\n' "$1"; [ $# -gt 1 ] && printf '       %s\n' "$2"; }

TMP="$(mktemp -d "${TMPDIR:-/tmp}/test-rules-gate.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
export ORCH_DIR="$TMP/orch"
test_guard_orch_dir
mkdir -p "$ORCH_DIR"

UP="$TMP/upstream"
CO="$TMP/checkout"
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
git init -q -b main "$UP"
mkdir -p "$UP/.agents/skills/solidcraft-file-pr" "$UP/.agents/skills/solidcraft-ui" \
         "$UP/scripts/claim" "$UP/skills/solidcraft-modeling" "$UP/.github"
cat > "$UP/AGENTS.md" <<'MD'
# Instructions for agents

## Hard rules (what enforces each)
- Never crash: no unwrap outside tests.
- Kernel ops go in solidcore.

## Skills
| skill | when |
MD
cat > "$UP/CONTRIBUTING.md" <<'MD'
# Contributing

## Sending a change
Claim with a draft PR.

## Labels and triage
The bot labels issues.
MD
echo "title rule v1" > "$UP/.agents/skills/solidcraft-file-pr/SKILL.md"
echo "ui rule v1" > "$UP/.agents/skills/solidcraft-ui/SKILL.md"
echo "const CLAIM_HOURS = 72;" > "$UP/scripts/claim/claim.js"
echo "modeling v1" > "$UP/skills/solidcraft-modeling/SKILL.md"
echo "Changes a default: no" > "$UP/.github/pull_request_template.md"
git -C "$UP" add -A && git -C "$UP" commit -qm base
git clone -q "$UP" "$CO"

commit_up() {  # <file> <text> [append]
  if [ "${3:-}" = "append" ]; then printf '%s\n' "$2" >> "$UP/$1"; else printf '%s\n' "$2" > "$UP/$1"; fi
  git -C "$UP" commit -qam "change $1"
}

export SOLIDCRAFT_REPO="$CO"
export RULES_SNAPSHOT="$TMP/snap/SHA256SUMS"
export RULES_STATE_DIR="$TMP/state/rules"
export RULES_RETRY_SLEEP_S=0 RULES_FETCH_RETRIES=2
mkdir -p "$TMP/snap"
GATE=(bash "$HERE/rules-gate.sh")
mark() { bash "$HERE/rules-snapshot.sh" --mark-reviewed >/dev/null 2>&1; }
verdict() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["verdict"])' "$RULES_STATE_DIR/last-check.json" 2>/dev/null; }
hist_lines() { [ -f "$RULES_STATE_DIR/history.jsonl" ] && wc -l < "$RULES_STATE_DIR/history.jsonl" || echo 0; }

# --- 1. no snapshot --------------------------------------------------------
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 1 ] && [ "$(verdict)" = HOLD ] && printf '%s' "$OUT" | grep -q 'no reviewed snapshot' \
  && ok "with no snapshot the gate holds (rc=1)" || no "with no snapshot the gate holds" "rc=$RC $OUT"

# --- 2. reviewed: PASS, the pack, the record -------------------------------
mark
[ -f "$TMP/snap/REVIEWED" ] && ok "--mark-reviewed writes the snapshot and REVIEWED" \
  || no "--mark-reviewed writes the snapshot and REVIEWED"
DUPS="$(grep -v '^#' "$TMP/snap/REVIEWED" | awk '{print $2}' | sort | uniq -d)"
[ -z "$DUPS" ] && ok "REVIEWED names each document once" || no "REVIEWED names each document once" "$DUPS"
grep -q ' skills/solidcraft-modeling/SKILL.md$' "$RULES_SNAPSHOT" \
  && ok "the snapshot tracks the modelling skills of skills/" \
  || no "the snapshot tracks the modelling skills of skills/"
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 0 ] && [ "$(verdict)" = PASS ] && ok "after the review the gate passes (rc=0)" \
  || no "after the review the gate passes" "rc=$RC $OUT"
PACK="$(ls "$RULES_STATE_DIR"/pack-*.md 2>/dev/null | head -1)"
if [ -n "$PACK" ] && grep -q 'Never crash: no unwrap outside tests.' "$PACK" && grep -q 'Hard rules' "$PACK"; then
  ok "the pack carries the hard rules of AGENTS.md verbatim"
else
  no "the pack carries the hard rules of AGENTS.md verbatim" "$PACK"
fi
[ ! -f "$RULES_STATE_DIR/pending-review.md" ] && ok "nothing to review: no pending-review.md" \
  || no "nothing to review: no pending-review.md"
H1="$(hist_lines)"
[ "$H1" -ge 1 ] && ok "the history has the verdict" || no "the history has the verdict" "$H1"

# --- 3. reuse ----------------------------------------------------------------
OUT="$("${GATE[@]}" 2>&1)"; RC=$?
[ "$RC" = 0 ] && printf '%s' "$OUT" | grep -q 'reused' && [ "$(hist_lines)" = "$H1" ] \
  && ok "a second call reuses the verdict (no new history line)" \
  || no "a second call reuses the verdict" "rc=$RC $OUT"

# --- 4. an area skill moved: PASS_DRIFT ----------------------------------------
commit_up .agents/skills/solidcraft-ui/SKILL.md "ui rule v2: a new UI rule"
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
PACK="$(ls -t "$RULES_STATE_DIR"/pack-*.md | head -1)"
if [ "$RC" = 0 ] && [ "$(verdict)" = PASS_DRIFT ] && grep -q '^+ui rule v2: a new UI rule' "$PACK"; then
  ok "an area skill that moved passes, with its diff in the pack (PASS_DRIFT)"
else
  no "an area skill that moved passes, with its diff in the pack" "rc=$RC $OUT"
fi
[ -f "$RULES_STATE_DIR/pending-review.md" ] && grep -q 'solidcraft-ui' "$RULES_STATE_DIR/pending-review.md" \
  && ok "the drift leaves a note for the person (pending-review.md)" \
  || no "the drift leaves a note for the person (pending-review.md)"

# --- 9. --env --------------------------------------------------------------------
ENVOUT="$("${GATE[@]}" --env 2>/dev/null)"
UPSHA="$(git -C "$UP" rev-parse HEAD)"
if printf '%s\n' "$ENVOUT" | grep -qx 'RULES_VERDICT=PASS_DRIFT' \
   && printf '%s\n' "$ENVOUT" | grep -qx "RULES_SHA=$UPSHA" \
   && printf '%s\n' "$ENVOUT" | grep -q '^RULES_PACK=/.*pack-'; then
  ok "--env prints the verdict, the commit and the pack"
else
  no "--env prints the verdict, the commit and the pack" "$ENVOUT"
fi

# --- 5. what holds ---------------------------------------------------------------
commit_up AGENTS.md "- One feature's math goes in a feature crate through kernel-api." append
# (appended after the router: AGENTS.md holds whatever section moved)
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 1 ] && [ "$(verdict)" = HOLD ] && ok "AGENTS.md moved: the gate holds (rc=1)" \
  || no "AGENTS.md moved: the gate holds" "rc=$RC $OUT"
PACK="$(ls -t "$RULES_STATE_DIR"/pack-*.md | head -1)"
grep -q "feature crate through kernel-api" "$PACK" \
  && ok "a held change is still in the pack, for the slots already in flight" \
  || no "a held change is still in the pack" "$PACK"
REV_BEFORE="$(sha256sum "$TMP/snap/REVIEWED" | cut -d' ' -f1)"
"${GATE[@]}" --fresh >/dev/null 2>&1
[ "$(sha256sum "$TMP/snap/REVIEWED" | cut -d' ' -f1)" = "$REV_BEFORE" ] \
  && ok "the gate never writes the review record (REVIEWED)" \
  || no "the gate never writes the review record (REVIEWED)"
mark
OUT="$("${GATE[@]}" 2>&1)"; RC=$?
[ "$RC" = 0 ] && [ "$(verdict)" = PASS ] && ! printf '%s' "$OUT" | grep -q reused \
  && [ ! -f "$RULES_STATE_DIR/pending-review.md" ] \
  && ok "--mark-reviewed lifts the hold at once (the manifest changed: no reuse)" \
  || no "--mark-reviewed lifts the hold at once" "rc=$RC $OUT"

commit_up CONTRIBUTING.md "More about labels." append
# (the append lands in the last section, "Labels and triage")
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 0 ] && [ "$(verdict)" = PASS_DRIFT ] \
  && ok "a CONTRIBUTING.md section outside sending, rules and tests does not hold" \
  || no "a CONTRIBUTING.md section outside sending, rules and tests does not hold" "rc=$RC $OUT"
python3 - "$UP/CONTRIBUTING.md" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read().replace("Claim with a draft PR.", "Claim with a draft PR; push daily.")
open(p, "w").write(s)
PY
git -C "$UP" commit -qam "sending a change"
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 1 ] && printf '%s' "$OUT" | grep -q 'Sending a change' \
  && ok "the 'Sending a change' section of CONTRIBUTING.md holds" \
  || no "the 'Sending a change' section of CONTRIBUTING.md holds" "rc=$RC $OUT"
mark

commit_up scripts/claim/claim.js "const CLAIM_HOURS = 48;"
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 1 ] && ok "the claim bot moved: the gate holds" || no "the claim bot moved: the gate holds" "rc=$RC $OUT"
mark

# --- 6. the MCP skills are information -------------------------------------------
commit_up skills/solidcraft-modeling/SKILL.md "modeling v2"
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 0 ] && printf '%s' "$OUT" | grep -q 'info: a modelling skill' \
  && ok "a modelling skill of skills/ is information only" \
  || no "a modelling skill of skills/ is information only" "rc=$RC $OUT"
mark

# --- 7. newly tracked and unchanged ------------------------------------------------
grep -v ' skills/solidcraft-modeling/SKILL.md$' "$RULES_SNAPSHOT" > "$RULES_SNAPSHOT.tmp" && mv "$RULES_SNAPSHOT.tmp" "$RULES_SNAPSHOT"
OUT="$("${GATE[@]}" 2>&1)"; RC=$?
[ "$RC" = 0 ] && [ "$(verdict)" = PASS ] && printf '%s' "$OUT" | grep -q 'unchanged, not in the manifest yet' \
  && ok "a file the manifest did not track, unchanged since the review, is not drift" \
  || no "a file the manifest did not track, unchanged since the review, is not drift" "rc=$RC $OUT"
mark

# --- 8. the fetch fails ------------------------------------------------------------
"${GATE[@]}" --fresh >/dev/null 2>&1
git -C "$CO" remote set-url origin "$TMP/no-such-upstream"
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 0 ] && [ "$(verdict)" = PASS_FALLBACK ] \
  && ok "a failed fetch passes on a recent good check (PASS_FALLBACK)" \
  || no "a failed fetch passes on a recent good check" "rc=$RC $OUT"
OUT="$(RULES_FALLBACK_MAX_H=0 "${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 6 ] && [ "$(verdict)" = UNKNOWN ] \
  && ok "a failed fetch with an old good check is UNKNOWN (rc=6)" \
  || no "a failed fetch with an old good check is UNKNOWN" "rc=$RC $OUT"
OUT="$(RULES_FALLBACK_MAX_H=0 "${GATE[@]}" 2>&1)"; RC=$?
[ "$RC" = 6 ] && ! printf '%s' "$OUT" | grep -q reused \
  && ok "an UNKNOWN is never reused: the next call tries again" \
  || no "an UNKNOWN is never reused" "rc=$RC $OUT"
OUT="$(SOLIDCRAFT_REPO="$TMP/no-clone" RULES_FALLBACK_MAX_H=0 "${GATE[@]}" --fresh 2>&1)"; RC=$?
[ "$RC" = 6 ] && printf '%s' "$OUT" | grep -q 'no SolidCraft clone' \
  && ok "no clone: UNKNOWN, with the reason" || no "no clone: UNKNOWN, with the reason" "rc=$RC $OUT"

echo
echo "$PASS ok, $FAIL fallas"
[ "$FAIL" -eq 0 ]
