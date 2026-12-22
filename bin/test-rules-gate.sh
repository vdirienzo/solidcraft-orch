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
#  10. the gate never writes the review record (REVIEWED);
#  11. the paths added on 2026-12-22 are in the manifest, only Markdown is
#      watched under skills/, and a path of the list that upstream does not
#      have is left out of it;
#  12. every path of the new list is classified info, whatever it is compared
#      against (changed, new upstream, dropped upstream);
#  13. a change in a path of the new list is info: PASS_DRIFT, rc=0, in
#      pending-review.md and NOT in the pack;
#  14. the root AGENTS.md still holds (rc=1) while the AGENTS.md of a
#      subdirectory, watched in the same run, stays info;
#  15. a path of the new list that upstream does not have any more is info
#      drift (SE-FUE) and nothing crashes;
#  16. a Markdown file added under skills/ after the review is info drift
#      (NUEVO, PASS_DRIFT, rc=0) and is not in the pack.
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
         "$UP/scripts/claim" "$UP/scripts/ci" "$UP/skills/solidcraft-modeling/reference" \
         "$UP/skills/solidcraft-modeling/scripts" "$UP/.github/workflows" "$UP/assets" \
         "$UP/crates/look/icons" "$UP/crates/mcp/src" "$UP/solidcore" "$UP/docs/design"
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
# The paths the gate started to watch on 2026-12-22
# (briefs/brief-gate-2026-12-22.md), one group each: the 15 fixed paths are all
# here, so the manifest tests pin every one of them (a typo in the case arm or
# in the ls-tree pathspec of bin/rules-snapshot.sh fails the suite). The path of
# the list that upstream does NOT have is skills/solidcraft-modeling/reference/
# added-later.md: section 11 checks that it stays out of the manifest, and
# section 16 adds it upstream after the review.
echo "assets rules v1" > "$UP/assets/AGENTS.md"
echo "icon rules v1" > "$UP/crates/look/icons/AGENTS.md"
echo "solidcore rules v1" > "$UP/solidcore/AGENTS.md"
echo "dependency policy v1" > "$UP/docs/dependencies.md"
echo "[licenses] v1" > "$UP/deny.toml"
echo "ci v1" > "$UP/.github/workflows/ci.yml"
echo "windows-check v1" > "$UP/.github/workflows/windows-check.yml"
echo "pr-checks workflow v1" > "$UP/.github/workflows/pr-checks.yml"
echo "claim workflow v1" > "$UP/.github/workflows/claim.yml"
echo "affected v1" > "$UP/scripts/ci/affected.py"
echo "ui architecture v1" > "$UP/docs/design/ui-architecture.md"
echo "joint plate v1" > "$UP/docs/design/joint-plate.md"
echo "assets readme v1" > "$UP/assets/README.md"
echo "skills index v1" > "$UP/skills/README.md"
echo "modeling reference v1" > "$UP/skills/solidcraft-modeling/reference.md"
echo "modeling deep reference v1" > "$UP/skills/solidcraft-modeling/reference/deep.md"
echo "conjure skill v1" > "$UP/crates/mcp/src/conjure_skill.md"
echo "conjure reference v1" > "$UP/crates/mcp/src/conjure_reference.md"
# Not Markdown: it must stay out of the manifest.
echo "print('run')" > "$UP/skills/solidcraft-modeling/scripts/run.py"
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
# A line of the manifest is "<sha256>  <path>". This drops the first field and
# compares the rest with the path as a STRING, whole: the dots of a path are
# literal (a wrong path that differs only at a "." cannot satisfy it) and a
# longer path that merely starts with it cannot either. grep -q " $p\$" did
# neither: its "." was a wildcard.
manifest_has() {  # <path> -> 0 when the manifest carries exactly that path
  awk -v p="$1" '{ sub(/^[^ ]+ +/, ""); if ($0 == p) f = 1 } END { exit !f }' "$RULES_SNAPSHOT"
}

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

# --- 11. the paths of 2026-12-22 are in the manifest --------------------------
# The 15 fixed paths of the brief and the Markdown files under skills/ that the
# fixture has; skills/solidcraft-modeling/reference/added-later.md is the path
# of the list that upstream does not have (section 16 adds it later).
MISSING=""
for p in assets/AGENTS.md crates/look/icons/AGENTS.md solidcore/AGENTS.md \
         docs/dependencies.md deny.toml \
         .github/workflows/ci.yml .github/workflows/windows-check.yml \
         .github/workflows/pr-checks.yml .github/workflows/claim.yml scripts/ci/affected.py \
         docs/design/ui-architecture.md docs/design/joint-plate.md assets/README.md \
         skills/README.md skills/solidcraft-modeling/reference.md \
         skills/solidcraft-modeling/reference/deep.md \
         crates/mcp/src/conjure_skill.md crates/mcp/src/conjure_reference.md; do
  manifest_has "$p" || MISSING="$MISSING $p"
done
[ -z "$MISSING" ] && ok "the manifest tracks the paths added on 2026-12-22" \
  || no "the manifest tracks the paths added on 2026-12-22" "$MISSING"
if manifest_has skills/solidcraft-modeling/scripts/run.py; then
  no "under skills/ only Markdown is watched"
else
  ok "under skills/ only Markdown is watched"
fi
if manifest_has skills/solidcraft-modeling/reference/added-later.md; then
  no "a path of the list that upstream does not have stays out of the manifest"
else
  ok "a path of the list that upstream does not have stays out of the manifest"
fi

# --- 12. the classification of the paths of 2026-12-22 ------------------------
CLS="$(python3 - "$HERE" <<'PY'
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("rules_gate", sys.argv[1] + "/rules_gate.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

INFO = {
    "assets/AGENTS.md": "instructions for agents in a subdirectory",
    "crates/look/icons/AGENTS.md": "instructions for agents in a subdirectory",
    "solidcore/AGENTS.md": "instructions for agents in a subdirectory",
    "docs/dependencies.md": "the dependency policy and the config that enforces it",
    "deny.toml": "the dependency policy and the config that enforces it",
    ".github/workflows/ci.yml": "what a pull request has to pass",
    ".github/workflows/windows-check.yml": "what a pull request has to pass",
    ".github/workflows/pr-checks.yml": "what a pull request has to pass",
    ".github/workflows/claim.yml": "what a pull request has to pass",
    "scripts/ci/affected.py": "what a pull request has to pass",
    "docs/design/ui-architecture.md": "a rule for agents in a design document",
    "docs/design/joint-plate.md": "a rule for agents in a design document",
    "assets/README.md": "a rule for agents in the assets README",
    "crates/mcp/src/conjure_skill.md": "instructions for an agent in the app's MCP server",
    "crates/mcp/src/conjure_reference.md": "instructions for an agent in the app's MCP server",
    "skills/README.md": "instructions for an agent in the app's MCP server",
    "skills/solidcraft-modeling/reference.md": "instructions for an agent in the app's MCP server",
    "skills/solidcraft-plugins/reference/usage-counters.md":
        "instructions for an agent in the app's MCP server",
}
bad = []
for path, why in INFO.items():
    # Changed, new upstream (no older copy) and dropped upstream (no newer copy).
    for old, new in (("old", "new"), ("old", None), (None, "new")):
        got = m.classify(path, old, new)
        if got != ("info", why):
            bad.append(f"{path} old={old!r} new={new!r} -> {got}")
# The tiers that hold and the pack tier are untouched.
for path, tier in {
    "AGENTS.md": "hold",
    "scripts/claim/claim.js": "hold",
    ".agents/skills/solidcraft-file-pr/SKILL.md": "hold",
    ".agents/skills/solidcraft-ui/SKILL.md": "pack",
    "solidcore/docs/layers.md": "pack",
}.items():
    got = m.classify(path, "old", "new")[0]
    if got != tier:
        bad.append(f"{path} -> {got}, expected {tier}")
skill = m.classify("skills/solidcraft-modeling/SKILL.md", "old", "new")
if skill != ("info", "a modelling skill of the app's MCP server"):
    bad.append(f"skills/<name>/SKILL.md -> {skill}")
print("\n".join(bad))
sys.exit(1 if bad else 0)
PY
)"; CLS_RC=$?
[ "$CLS_RC" = 0 ] && ok "every path of the new list is info; the hold and pack tiers are untouched" \
  || no "every path of the new list is info; the hold and pack tiers are untouched" "$CLS"

# --- 13. a change in a path of the new list is information --------------------
commit_up assets/AGENTS.md "assets rules v2: read the style guide first"
commit_up deny.toml "[licenses] v2"
commit_up .github/workflows/windows-check.yml "windows-check v2: clippy on Windows"
commit_up docs/design/joint-plate.md "joint plate v2: a new icon follows the style guide"
commit_up skills/solidcraft-modeling/reference.md "modeling reference v2: pick the midpoint"
commit_up crates/mcp/src/conjure_skill.md "conjure skill v2"
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
PACK="$(ls -t "$RULES_STATE_DIR"/pack-*.md | head -1)"
IN_INFO=1
IN_PACK=""
for p in assets/AGENTS.md deny.toml .github/workflows/windows-check.yml \
         docs/design/joint-plate.md skills/solidcraft-modeling/reference.md \
         crates/mcp/src/conjure_skill.md; do
  printf '%s' "$OUT" | grep -qF "CAMBIO  $p  [info: " || IN_INFO=0
  if grep -qF "$p" "$PACK"; then IN_PACK="$IN_PACK $p"; fi
done
if [ "$RC" = 0 ] && [ "$(verdict)" = PASS_DRIFT ] && [ "$IN_INFO" = 1 ] && [ -z "$IN_PACK" ]; then
  ok "a change in a path of the new list is info: PASS_DRIFT (rc=0), not in the pack"
else
  no "a change in a path of the new list is info: PASS_DRIFT (rc=0), not in the pack" \
     "rc=$RC in_info=$IN_INFO in_pack=$IN_PACK $OUT"
fi
if grep -qF '(info: the dependency policy' "$RULES_STATE_DIR/pending-review.md" \
   && grep -qF '`crates/mcp/src/conjure_skill.md`' "$RULES_STATE_DIR/pending-review.md"; then
  ok "the note for the person lists the info drift (pending-review.md)"
else
  no "the note for the person lists the info drift (pending-review.md)" \
     "$(cat "$RULES_STATE_DIR/pending-review.md" 2>/dev/null)"
fi
mark

# --- 14. the root AGENTS.md still holds ---------------------------------------
# (the same run watches the AGENTS.md of a subdirectory: it must not hold)
commit_up assets/AGENTS.md "assets rules v3"
commit_up AGENTS.md "- A new hard rule of the root." append
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
if [ "$RC" = 1 ] && [ "$(verdict)" = HOLD ] \
   && printf '%s' "$OUT" | grep -qF "CAMBIO  AGENTS.md  [hold: " \
   && printf '%s' "$OUT" | grep -qF "CAMBIO  assets/AGENTS.md  [info: "; then
  ok "the root AGENTS.md holds (rc=1) and the AGENTS.md of a subdirectory stays info"
else
  no "the root AGENTS.md holds (rc=1) and the AGENTS.md of a subdirectory stays info" "rc=$RC $OUT"
fi
mark

# --- 15. a path of the new list that upstream does not have any more ----------
git -C "$UP" rm -q docs/dependencies.md
git -C "$UP" commit -qm "upstream dropped docs/dependencies.md"
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
PACK="$(ls -t "$RULES_STATE_DIR"/pack-*.md | head -1)"
if [ "$RC" = 0 ] && [ "$(verdict)" = PASS_DRIFT ] \
   && printf '%s' "$OUT" | grep -qF "SE-FUE  docs/dependencies.md  [info: " \
   && ! printf '%s' "$OUT" | grep -qi 'traceback' \
   && ! grep -qF 'docs/dependencies.md' "$PACK"; then
  ok "a path of the new list that upstream dropped is info drift, and nothing crashes"
else
  no "a path of the new list that upstream dropped is info drift, and nothing crashes" "rc=$RC $OUT"
fi
mark

# --- 16. a Markdown file added under skills/ after the review -----------------
# (the manifest is the reviewed one: the file did not exist when it was marked)
printf '%s\n' "added later: a rule an agent reads in the app's MCP server" \
  > "$UP/skills/solidcraft-modeling/reference/added-later.md"
git -C "$UP" add skills/solidcraft-modeling/reference/added-later.md
git -C "$UP" commit -qm "a new reference file of skills/"
OUT="$("${GATE[@]}" --fresh 2>&1)"; RC=$?
PACK="$(ls -t "$RULES_STATE_DIR"/pack-*.md | head -1)"
if [ "$RC" = 0 ] && [ "$(verdict)" = PASS_DRIFT ] \
   && printf '%s' "$OUT" | grep -qF "NUEVO   skills/solidcraft-modeling/reference/added-later.md  [info: " \
   && ! grep -qF 'added-later.md' "$PACK"; then
  ok "a Markdown file added under skills/ after the review is info drift (PASS_DRIFT, rc=0), not in the pack"
else
  no "a Markdown file added under skills/ after the review is info drift (PASS_DRIFT, rc=0), not in the pack" \
     "rc=$RC $OUT"
fi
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
