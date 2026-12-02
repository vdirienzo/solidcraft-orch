#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# prepare-slot.sh - the slot of an issue, ready for an agent.
#
# WHAT IT DOES, IN ORDER (the order is the rule):
#   0. asks the RULES GATE (bin/rules-gate.sh, 2026-12-02): are upstream's
#      rules the ones the orchestrator reviewed? If not, a NEW issue does not
#      start (exit 7); a slot that already has our PR goes on, with
#      upstream's text in its brief.
#   1. asks the ARBITER of the claim (bin/claim-verify.sh): a label is not a
#      claim, and the lowest-numbered open PR wins. If somebody else holds the
#      issue, NOTHING happens here.
#   2. takes the lock of the slot: two waves never touch the same slot.
#   3. creates the worktree and the branch from the upstream's main.
#   4. creates the target directory of the slot: every slot compiles in its
#      own directory, or cargo queues the builds in front of each other.
#   5. renders the brief (prompts/agent-brief.md) into prompts/agent-<issue>.md,
#      ALWAYS from the template, plus the repair note prompts/repair-<issue>.md
#      when there is one.
#   6. writes the slot in the state, so a session that dies finds the work
#      where it was left.
#
# USAGE:
#   bash bin/prepare-slot.sh <issue> [owner]
#
# EXIT CODES:
#   0  the slot is ready (the brief is on stdout)
#   3  the claim is not free (somebody else's PR is lower)
#   4  the lock of the slot is taken
#   5  the worktree could not be created
#   6  the card says the cause is in the kernel (this box does not build it)
#   7  upstream's rules are not reviewed (bin/rules-gate.sh HOLD or UNKNOWN)
#      and the slot has no PR of ours: nothing started
#
# ENVIRONMENT:
#   RULES_GATE_BIN                    the gate (default: bin/rules-gate.sh)
#   PREPARE_ALLOW_UNREVIEWED_RULES=1  start a new issue anyway; the brief and
#                                     the state say under which verdict
# ---------------------------------------------------------------------------
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ORCH_DIR="${ORCH_DIR:-$HOME/.local/share/solidcraft-orch}"
# The siblings live next to this script: the crontab runs the scripts of the
# repo (2026-11-21). ORCH_BIN is only the fallback for a copy of the script
# that runs outside bin/ without them.
if [ -f "$HERE/claim-verify.sh" ]; then ORCH_BIN="$HERE"; else ORCH_BIN="${ORCH_BIN:-$ORCH_DIR/bin}"; fi
# The machine's own paths know where the checkout and the worktrees are (bin/paths.sh,
# 2026-11-24): the defaults below are only the fallback for a machine without that file.
if [ -f "$HERE/paths.sh" ] && { [ -z "${SOLIDCRAFT_REPO:-}" ] || [ -z "${WORKTREES_DIR:-}" ]; }; then
  # shellcheck disable=SC1090
  . "$HERE/paths.sh"
fi
REPO="${SOLIDCRAFT_REPO:-/home/user/Projects/solidcraft-orch}"
WORKTREES_DIR="${WORKTREES_DIR:-/home/user/solidcraft-wt}"
UPSTREAM_REPO="${UPSTREAM_REPO:-tangency-labs/solidcraft}"
ISSUE="${1:-}"
OWNER="${2:-wave-$$}"

[ -n "$ISSUE" ] || { echo "prepare-slot: falta el issue" >&2; exit 2; }
BRANCH="${SLOT_BRANCH:-fix-$ISSUE}"
# SLOT_BRANCH (2026-11-22): el nombre de la rama del slot. Por defecto es
# fix-<issue>, pero un PR que ya esta abierto puede vivir en otra rama (el
# #19168 vive en chore/19158-run-cargo-xtask-shared-in-the-ci): para reparar un
# PR abierto hay que trabajar EN SU RAMA, o el trabajo no llega al PR. Sin el
# override, el repair se haria en una rama nueva que nadie mira.

# 0. NUESTRO PROPIO PR, ANTES DEL CLAIM (2026-11-21).
#
# POR QUE: el arbitro sin nuestro numero de PR no sabe cual es el nuestro, y
# nuestro propio PR abierto (el #20081, rama fix-19690, del slot 19690) le
# parecia un competidor: OCUPADO. El slot 19690 no se podia volver a preparar
# NUNCA, y la wave lo reintentaba en cada turno. Se busca el PR abierto de la
# rama del slot cuyo autor somos nosotros (solo lectura) y se le pasa al
# arbitro con --our-pr. El filtro por la rama va tambien en el --jq: el
# resultado no depende de que el --head del gh filtre bien.
# Quien somos: la misma fuente que el arbitro (FORK_OWNER, despues gh).
ME="${OUR_LOGIN:-${FORK_OWNER:-$(gh api user --jq .login 2>/dev/null || true)}}"
[ -n "$ME" ] || ME="vdirienzo"
OUR_PR="$(gh pr list -R "$UPSTREAM_REPO" --head "$BRANCH" --state open --json number,author,headRefName \
  --jq "[.[] | select(.headRefName == \"$BRANCH\" and .author.login == \"$ME\")] | .[0].number // empty" 2>/dev/null | head -1)"
[[ "$OUR_PR" =~ ^[0-9]+$ ]] || OUR_PR=""
if [ -n "$OUR_PR" ]; then
  echo "prepare-slot: el slot $ISSUE ya tiene nuestro PR #$OUR_PR (rama $BRANCH)" >&2
  # El PR queda en el estado YA: la wave deja de tratar el slot como "guardado
  # sin PR" aunque el resto de la preparacion falle.
  python3 "$ORCH_BIN/state-set.py" --merge slots "$ISSUE" "{\"pr\": $OUR_PR}" >/dev/null 2>&1 || true
fi

# 0b. THE RULES GATE, BEFORE THE CLAIM (2026-12-02).
#
# WHY: the agent follows AGENTS.md and the skills it finds in its worktree,
# and a resumed slot's worktree is born from ITS branch, not from origin/main.
# On 2026-12-02 upstream changed a hard rule (a feature's own math goes in a
# SolidCraft feature crate through kernel-api) and nothing would have told the
# next agent. The gate says whether the rules are the reviewed ones, and its
# pack (upstream's hard rules verbatim, plus the diff not reviewed yet) goes
# into the brief, so every agent reads TODAY's rules whatever its branch.
#
# A new issue does not start on HOLD or UNKNOWN. A slot with our PR goes on:
# its claim lapses if nobody pushes (72 h for a draft), and its brief carries
# the new text anyway.
RULES_GATE="${RULES_GATE_BIN:-$ORCH_BIN/rules-gate.sh}"
RULES_VERDICT="UNKNOWN"; RULES_SHA=""; RULES_PACK=""; RULES_CHECKED_AT=""
RULES_ENV="$(bash "$RULES_GATE" --env 2>/dev/null)"
RULES_RC=$?
while IFS= read -r line; do
  case "$line" in
    RULES_VERDICT=*)    RULES_VERDICT="${line#*=}" ;;
    RULES_SHA=*)        RULES_SHA="${line#*=}" ;;
    RULES_PACK=*)       RULES_PACK="${line#*=}" ;;
    RULES_CHECKED_AT=*) RULES_CHECKED_AT="${line#*=}" ;;
  esac
done <<< "$RULES_ENV"
if [ "$RULES_RC" -ne 0 ]; then
  [ "$RULES_RC" -eq 1 ] || [ "$RULES_RC" -eq 6 ] || RULES_VERDICT="UNKNOWN (rules-gate rc=$RULES_RC)"
  if [ -n "$OUR_PR" ]; then
    echo "prepare-slot: upstream rules $RULES_VERDICT, but slot $ISSUE already has our PR #$OUR_PR: it resumes, with upstream's text in its brief" >&2
  elif [ "${PREPARE_ALLOW_UNREVIEWED_RULES:-0}" = "1" ]; then
    echo "prepare-slot: upstream rules $RULES_VERDICT: PREPARE_ALLOW_UNREVIEWED_RULES=1, issue #$ISSUE starts anyway (the brief and the state say so)" >&2
  else
    echo "prepare-slot: upstream rules are not reviewed ($RULES_VERDICT): issue #$ISSUE does not start. What is missing: bash bin/rules-gate.sh" >&2
    exit 7
  fi
fi

# 1. EL ARBITRO DEL CLAIM. Si dice que lo tiene otro, no se toca nada.
# Lo que dice el arbitro va al stderr: la wave lo escribe en su salida, y un
# "no se pudo preparar" sin el motivo no se puede arreglar.
#
# LA FOTO DE next-issue.py (2026-11-21): la wave llama a next-issue.py y en
# seguida a este script, y los dos le preguntaban a GitHub por los ~1000 PRs
# abiertos (~11 paginas cada vez). El arbitro lee la foto de bin/gh_snapshot.py
# si tiene menos de GH_SNAPSHOT_MAX_AGE_MIN minutos (15) y conoce el issue; si
# no, pregunta en vivo como antes. El gate y publish-pr.sh siguen en vivo.
SNAPSHOT="${GH_SNAPSHOT:-$ORCH_DIR/state/cache/gh-snapshot.json}"
if [ -n "$OUR_PR" ]; then
  CLAIM_OUT="$(bash "$ORCH_BIN/claim-verify.sh" "$ISSUE" --our-pr "$OUR_PR" --snapshot "$SNAPSHOT" 2>&1)"
else
  CLAIM_OUT="$(bash "$ORCH_BIN/claim-verify.sh" "$ISSUE" --snapshot "$SNAPSHOT" 2>&1)"
fi
CLAIM_RC=$?
if [ "$CLAIM_RC" -ne 0 ]; then
  echo "prepare-slot: el issue #$ISSUE no está libre (claim-verify rc=$CLAIM_RC${OUR_PR:+, nuestro PR #$OUR_PR}): $(printf '%s' "$CLAIM_OUT" | tail -3 | tr '\n' ' ')" >&2
  exit 3
fi

# 1b. LA CAUSA EN EL KERNEL (2026-11-21): el slot 19690 (un slot retomado, que
# no pasa por next-issue ni por su ficha) gasto 51 minutos de agente en
# "planar regions: solidcore failed", y esta caja no compila solidcore. La
# mitad script de la ficha (sin modelo, ~2 s) lo dice antes de tomar el lock.
# PREPARE_ALLOW_KERNEL=1 lo saltea.
if [ "${PREPARE_ALLOW_KERNEL:-0}" != "1" ]; then
  CARD_KERNEL="$(python3 "$ORCH_BIN/issue-card.py" "$ISSUE" --no-llm --snapshot "$SNAPSHOT" 2>/dev/null \
    | python3 -c 'import json,sys
try: c=json.load(sys.stdin)
except Exception: sys.exit(0)
if c.get("kernel_cause"): print(", ".join(c.get("crates") or []) or "solidcore")' 2>/dev/null)"
  if [ -n "$CARD_KERNEL" ]; then
    echo "prepare-slot: la ficha del issue #$ISSUE dice que la causa esta en el kernel ($CARD_KERNEL): no se prepara (PREPARE_ALLOW_KERNEL=1 lo fuerza)" >&2
    exit 6
  fi
fi

# 2. EL LOCK DEL SLOT.
if ! bash "$ORCH_BIN/slot-lock.sh" --slot "$ISSUE" --take --owner "$OWNER" >/dev/null 2>&1; then
  echo "prepare-slot: el slot $ISSUE ya está tomado" >&2
  exit 4
fi

WT="$WORKTREES_DIR/issue-$ISSUE"
BRIEF="$ORCH_DIR/prompts/agent-$ISSUE.md"
TEMPLATE="$ORCH_DIR/prompts/agent-brief.md"
# The template of the brief lives in the repo: on a machine where ORCH_DIR is
# not the repo (a symlink, a copy), the repo's copy is the one that is there.
[ -f "$TEMPLATE" ] || TEMPLATE="$(cd "$ORCH_BIN/.." && pwd)/prompts/agent-brief.md"
REPAIR="$ORCH_DIR/prompts/repair-$ISSUE.md"
[ -f "$REPAIR" ] || REPAIR="$(cd "$ORCH_BIN/.." && pwd)/prompts/repair-$ISSUE.md"

# 3. EL WORKTREE CON SU RAMA, desde el main del upstream.
if [ ! -f "$TEMPLATE" ]; then
  echo "prepare-slot: no está el template del brief: $TEMPLATE" >&2
  bash "$ORCH_BIN/slot-lock.sh" --slot "$ISSUE" --release >/dev/null 2>&1
  exit 5
fi
git -C "$REPO" fetch origin >/dev/null 2>&1
# EL FORK TAMBIEN (2026-11-20): la rama de un slot puede estar SOLO en el
# fork (el agente la pusheo y esta maquina la borro). El worktree tiene que
# nacer en el head del fork, no en origin/main ni en una rama local vieja: el
# agente de repair del PR #20017 trabajo sobre b292d76a9 (la base que no era)
# en vez de 471445c5e (el head del PR), y no podia ver los fallos que tenia
# que arreglar.
git -C "$REPO" fetch fork "$BRANCH:refs/remotes/fork/$BRANCH" >/dev/null 2>&1 || true
FORK_SHA="$(git -C "$REPO" rev-parse -q --verify "refs/remotes/fork/$BRANCH" 2>/dev/null || true)"
if [ ! -d "$WT" ]; then
  # THE BRANCH THAT IS ALREADY THERE (the rescue of a slot whose work was
  # saved): `git worktree add -b` FAILS when the branch exists, and the work of
  # the rescued slot (the RED test, the fix a medias) would stay in a branch
  # that nobody checks out. The worktree is attached to the branch as it is.
  #
  # LA RAMA QUE YA ESTA EN OTRO WORKTREE (2026-11-22): el PR #19168 vive en
  # chore/19158-run-cargo-xtask-shared-in-the-ci, y esa rama esta CHECKED OUT
  # en el checkout principal: `git worktree add` se niega ("already checked
  # out"). La rama del checkout principal no se cambia (regla 19), asi que el
  # worktree del slot nace DESPEGADO (detached) en el head del fork, que es el
  # head del PR. El agente pushea `git push fork HEAD:<rama>`, que funciona
  # igual con la rama checkouteada que con el HEAD pegado.
  BRANCH_CHECKED_OUT_ELSEWHERE=0
  if git -C "$REPO" rev-parse --verify -q "refs/heads/$BRANCH" >/dev/null; then
    if git -C "$REPO" worktree list --porcelain | grep -A2 "^worktree " | grep -qx "branch refs/heads/$BRANCH"; then
      BRANCH_CHECKED_OUT_ELSEWHERE=1
    fi
  fi
  if [ "$BRANCH_CHECKED_OUT_ELSEWHERE" = "1" ]; then
    BASE="${FORK_SHA:-$(git -C "$REPO" rev-parse -q --verify "refs/remotes/fork/$BRANCH" 2>/dev/null || true)}"
    BASE="${BASE:-origin/main}"
    git -C "$REPO" worktree add -q --detach "$WT" "$BASE" >/dev/null 2>&1 || {
      echo "prepare-slot: no se pudo crear el worktree en $WT sobre $BASE" >&2
      bash "$ORCH_BIN/slot-lock.sh" --slot "$ISSUE" --release >/dev/null 2>&1
      exit 5
    }
    echo "prepare-slot: la rama $BRANCH esta checkouteada en otro worktree: el slot nace pegado (detached) en $BASE; el push es 'git push fork HEAD:$BRANCH'" >&2
  elif git -C "$REPO" rev-parse --verify -q "refs/heads/$BRANCH" >/dev/null; then
    git -C "$REPO" worktree add -q "$WT" "$BRANCH" >/dev/null 2>&1 || {
      echo "prepare-slot: no se pudo crear el worktree sobre la rama $BRANCH: $WT" >&2
      bash "$ORCH_BIN/slot-lock.sh" --slot "$ISSUE" --release >/dev/null 2>&1
      exit 5
    }
  elif [ -n "$FORK_SHA" ]; then
    # The branch is only in the fork: the worktree starts from THERE (the head
    # of the PR), not from origin/main.
    git -C "$REPO" worktree add -q -b "$BRANCH" "$WT" "$FORK_SHA" >/dev/null 2>&1 || {
      echo "prepare-slot: no se pudo crear el worktree sobre la rama $BRANCH: $WT" >&2
      bash "$ORCH_BIN/slot-lock.sh" --slot "$ISSUE" --release >/dev/null 2>&1
      exit 5
    }
  else
    git -C "$REPO" worktree add -q -b "$BRANCH" "$WT" origin/main >/dev/null 2>&1 || {
      echo "prepare-slot: no se pudo crear el worktree: $WT" >&2
      bash "$ORCH_BIN/slot-lock.sh" --slot "$ISSUE" --release >/dev/null 2>&1
      exit 5
    }
  fi
fi

# 4. EL TARGET DIR DEL SLOT.
TD="$(bash "$ORCH_BIN/slot-target-dir.sh" --slot "$ISSUE" 2>/dev/null)"
[ -n "$TD" ] && mkdir -p "$TD"

# 5. EL BRIEF, con lo único que cambia por issue.
#
# SIEMPRE DESDE LA PLANTILLA (2026-11-21). Antes un brief que ya existia
# (prompts/agent-<N>.md) ganaba a la plantilla, y los briefs viejos seguian
# mandando lo que la plantilla ya no dice: el de 19690 le pedia al agente
# `rm -rf` de su target y `git worktree remove --force` de su worktree
# (lineas 109-110), con el gate en cola usandolos. Un brief generado es un
# artefacto: se regenera en cada preparacion.
#
# Lo que el brief escrito a mano tenia de valioso (un repair: los tests que
# fallan, el log del gate) va en prompts/repair-<N>.md, que se agrega al final
# bajo "## Notes for this slot", con sus marcadores rellenados tambien.
TITLE="$(gh issue view "$ISSUE" -R "$UPSTREAM_REPO" --json title --jq .title 2>/dev/null)"
python3 - "$TEMPLATE" "$BRIEF" "$ISSUE" "$TITLE" "$REPO" "$WT" "$BRANCH" "$TD" "$OUR_PR" "$REPAIR" \
  "$RULES_SHA" "$RULES_VERDICT" "$RULES_PACK" <<'PY'
import os, sys
template, out, issue, title, repo, wt, branch, target, pr, repair = sys.argv[1:11]
rules_sha, rules_verdict, rules_pack = sys.argv[11:14]
# Upstream's rules, from the gate's pack (bin/rules-gate.sh). Without a pack the
# agent is told where to read them: never a brief that silently carries none.
rules_text = ""
if rules_pack and os.path.isfile(rules_pack):
    with open(rules_pack, encoding="utf-8") as fh:
        rules_text = fh.read().strip()
if not rules_text:
    rules_text = ("The orchestrator could not attach upstream's rules to this brief. Before anything "
                  "else, read them at origin/main: `git show origin/main:AGENTS.md`, and the skills "
                  "with `git show origin/main:.agents/skills/<skill>/SKILL.md`.")
with open(template, encoding="utf-8") as fh:
    text = fh.read()
if os.path.isfile(repair):
    with open(repair, encoding="utf-8") as fh:
        note = fh.read().strip()
    if note:
        text = text.rstrip("\n") + "\n\n## Notes for this slot\n\n" + note + "\n"
for key, value in {
    "{{ISSUE}}": issue,
    "{{TITLE}}": title,
    "{{REPO}}": repo,
    "{{WORKTREE}}": wt,
    "{{BRANCH}}": branch,
    "{{TARGET_DIR}}": target,
    "{{PR}}": pr or "none yet",
    "{{RULES_SHA}}": rules_sha[:10] or "unknown",
    "{{RULES_VERDICT}}": rules_verdict or "UNKNOWN",
    "{{UPSTREAM_RULES}}": rules_text,
}.items():
    text = text.replace(key, value)
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8") as fh:
    fh.write(text)
PY

# 6. EL ESTADO: el slot queda escrito para que otra sesion lo encuentre.
python3 "$ORCH_BIN/state-set.py" slots "$ISSUE" "$(python3 - "$ISSUE" "$OWNER" "$BRANCH" "$WT" "$BRIEF" "$TD" "$OUR_PR" \
  "$RULES_SHA" "$RULES_VERDICT" "$RULES_CHECKED_AT" <<'PY'
import json, sys
issue, owner, branch, wt, brief, target, pr = sys.argv[1:8]
rules_sha, rules_verdict, rules_checked_at = sys.argv[8:11]
entry = {
    "issue": int(issue),
    "status": "prepared",
    "phase": "el brief está escrito; el agente todavía no arrancó",
    "owner": owner,
    "branch": branch,
    "worktree": wt,
    "brief": brief,
    "target_dir": target,
    # The upstream rules this slot was prepared under (bin/rules-gate.sh).
    "rules_sha": rules_sha,
    "rules_verdict": rules_verdict,
    "rules_checked_at": rules_checked_at,
}
# Nuestro PR, si lo hay: el slot no es "guardado sin PR" (2026-11-21).
if pr.isdigit():
    entry["pr"] = int(pr)
print(json.dumps(entry))
PY
)" >/dev/null 2>&1

echo "$BRIEF"
exit 0
