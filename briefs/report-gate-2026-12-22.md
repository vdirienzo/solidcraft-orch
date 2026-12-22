# Gate report — 2026-12-22: the rules gate watches every file that tells agents how to work with the repository
Note: the kernel is paused for this box (RULES.md, rule 5); this document names kernel paths only as watched or out-of-scope paths.

Follow-up of the same day: the suite was hardened afterwards (34 assertions, all 15 fixed paths in the fixture, section 16 added); see the test file and `report-fix-wave-2026-12-22.md`.

Brief: `briefs/brief-gate-2026-12-22.md`. Three files changed, all of them the gate's own:
`bin/rules-snapshot.sh`, `bin/rules_gate.py`, `bin/test-rules-gate.sh`. `loop/bin/test-rules.py`
does not cover this gate (it has no reference to `rules-snapshot.sh`, `rules_gate.py`, the manifest
or the tiers), so it was not touched.

## What changed

**`bin/rules-snapshot.sh` (the manifest).** The `case` that filters the tree of `$REF` and the
`git ls-tree` pathspecs now carry the 15 fixed paths of the brief, and the `skills/` arm is
`skills/*.md` instead of `skills/*/SKILL.md`: every Markdown file under `skills/` at any depth
(`skills/README.md`, `skills/<name>/reference.md`, `skills/<name>/reference/<file>.md`, …). That is
the "every Markdown file under `skills/` at the upstream commit" the brief prefers, so a reference
file added upstream tomorrow is watched with no change here. Anything that is not Markdown under
`skills/` (the scripts, the templates) stays out. The header says what was added and why.

**`bin/rules_gate.py` (the classification).** A new `INFO_FILES` map (path → `why`) and a
`SKILL_OF_MCP_RE` for `skills/<name>/SKILL.md`; `classify` returns `info` for every path of the map
and for every other Markdown file under `skills/`. Nothing else in `classify` moved: `CODE_FILES`,
`PROCESS_SKILLS`, `AGENTS.md`, the `CONTRIBUTING.md` sections, the `pack` default, `TIER_ORDER`,
`build_pack`, `build_pending`, the exit codes, the verdict names and the shape of
`state/rules/last-check.json` are as they were.

## The new paths: tier and `why`

Every new path is tier `info`: reported in the verdict and in `state/rules/pending-review.md`, never
a hold, and its diff never reaches `build_pack` (which already leaves `info` out).

| Group | Paths | Tier | `why` |
|---|---|---|---|
| Agent instructions in a subdirectory | `assets/AGENTS.md`, `crates/look/icons/AGENTS.md`, `solidcore/AGENTS.md` | `info` | `instructions for agents in a subdirectory` |
| The dependency policy | `docs/dependencies.md`, `deny.toml` | `info` | `the dependency policy and the config that enforces it` |
| What a pull request has to pass | `.github/workflows/ci.yml`, `.github/workflows/windows-check.yml`, `.github/workflows/pr-checks.yml`, `.github/workflows/claim.yml`, `scripts/ci/affected.py` | `info` | `what a pull request has to pass` |
| Rules for agents in documents | `docs/design/ui-architecture.md`, `docs/design/joint-plate.md` | `info` | `a rule for agents in a design document` |
| | `assets/README.md` | `info` | `a rule for agents in the assets README` |
| The app's MCP server | every Markdown file under `skills/` that is not `skills/<name>/SKILL.md`, plus `crates/mcp/src/conjure_skill.md`, `crates/mcp/src/conjure_reference.md` | `info` | `instructions for an agent in the app's MCP server` |

The seven `skills/*/SKILL.md` keep their classification exactly as it was: tier `info`, `why`
`a modelling skill of the app's MCP server` (the existing assertion "a modelling skill of skills/
is information only" was not touched). The root `AGENTS.md` stays `hold` (exact match, and test 14
below proves it in the same run that watches `assets/AGENTS.md`).

## Tests added to `bin/test-rules-gate.sh` (8 assertions, all of them on a fake upstream, no network)

The fixture upstream now has one path per group, plus `skills/README.md`,
`skills/solidcraft-modeling/reference.md`, a reference file two levels under a skill, and a
non-Markdown file under `skills/` that the manifest does not watch, the way upstream's own scripts
under `skills/` (those of `skills/solidcraft-checking/scripts/`) are not watched. Two paths of the
brief's list (`.github/workflows/pr-checks.yml` and `scripts/ci/affected.py`) are deliberately
absent from it.

- **11.** the manifest tracks the paths of 2026-12-22; under `skills/` only Markdown is watched; a
  path of the list that upstream does not have stays out of the manifest.
- **12.** `classify` returns `info` with the `why` of its group for every path of the list, compared
  as changed, as new upstream (no older copy) and as dropped upstream (no newer copy); and
  `AGENTS.md`/`claim.js`/a process skill stay `hold`, an area skill and `solidcore/docs/layers.md`
  stay `pack`, `skills/<name>/SKILL.md` keeps its words. This one hard-codes the list of the brief
  on purpose: it is the contract, and it catches an entry removed from `INFO_FILES`.
- **13.** one commit per group (6 paths changed) → each reported `CAMBIO … [info: …]`, verdict
  `PASS_DRIFT`, exit 0, **none of the six paths in the pack**, and the note for the person lists
  them.
- **14.** `assets/AGENTS.md` and the root `AGENTS.md` change in the same run → `HOLD`, exit 1, with
  `assets/AGENTS.md` still `info` (the guard the brief asked for against a mistake in the
  classification of the subdirectory files).
- **15.** upstream drops `docs/dependencies.md` → `SE-FUE … [info: …]`, verdict `PASS_DRIFT`,
  exit 0, no traceback, not in the pack.

No test of the suite hard-coded the number or the list of watched files, so none had to be
rewritten; the only assertion about the manifest (`the snapshot tracks the modelling skills of
skills/`) still holds.

**The new tests are not vacuous.** I ran them against three deliberately broken copies of `bin/`
in `/tmp` (never in the repo): removing the `INFO_FILES` lookup fails 5 of them, making every
`*/AGENTS.md` hold fails 3, and restoring `skills/*/SKILL.md` in the manifest fails 2.

## Results

| Suite | Before | After |
|---|---|---|
| `bash bin/test-rules-gate.sh` | 25 ok, 0 fallas | 33 ok, 0 fallas |
| `bash bin/test-all.sh --fast` | 36 passed, 1 failed, 5 skipped | 36 passed, 1 failed, 5 skipped |

The failure of `bin/test-all.sh --fast` is the same before and after and is not the gate's:
`test-preflight.sh` fails because the machine has no `opencode` binary and no LOOP half
(`FALTA- opencode`, "La mitad LOOP del orquestador no esta en este repo"). It is reported as a
failure, not as a skip. `python3 -m py_compile bin/rules_gate.py` and `bash -n` on the two shell
files are clean; shellcheck is not installed on this machine.

## How I verified that a path upstream does not have does not break the check

1. **In the manifest:** `git ls-tree -r --name-only <sha> -- <paths>` answers 0 and no line for a
   pathspec that matches nothing (checked on a scratch repository), so a path of the list that
   upstream never had is simply not in `CURRENT`; the `case` then never sees it. Test 11 asserts
   that the two absent paths are not in the manifest and the suite goes on.
2. **In the check:** a path that was in an older manifest and is gone upstream is printed as
   `SE-FUE <path>` by the same `awk` that handles every other file, and the gate reads it with the
   same `DRIFT_RE`. Test 15 covers it end to end: `SE-FUE`, tier `info`, `PASS_DRIFT`, exit 0, no
   traceback. `classify` never looks at the content for these paths, so `new is None` changes
   nothing (test 12 checks that too).
3. **Against the real upstream, read-only:** `rules-snapshot.sh --check --no-fetch` with
   `RULES_SNAPSHOT` pointed at a scratch manifest in `/tmp` (never `--mark-reviewed`, never
   `--update`, never the live gate). It answers 63 watched paths at `origin/main` (`820addfabbaa`):
   the 37 of before, the 15 fixed paths of the brief and the 11 Markdown files under `skills/` that
   were not watched (18 in total there, 7 of them `SKILL.md`).

## What did not fit the existing design, and what a person should know

- **The default of `classify` stays `pack`.** The new paths are enumerated in `INFO_FILES`; a path
  added to the manifest without an entry there would fall into `pack`, and its diff would go into
  the agents' briefs. I left the default alone on purpose: the `pack` tier must not change, and an
  "unknown path is info" default would silently move the area skills and the book pages. Test 12 is
  the guard.
- **The 15 fixed paths are exact.** A rename upstream is reported as `SE-FUE` on the old name and
  the new name is not watched until someone adds it; `skills/` has no such limit (any depth, any
  Markdown). This is what the brief's list asks for.
- **A newly watched path that upstream did not touch is not drift.** The existing mechanism for a
  file the manifest did not track (`NUEVO` and identical to the reviewed commit → tier `info`,
  `unchanged`, "unchanged since the review") applies to the new paths as well. Against the live
  snapshot (`49ba772859`) and `origin/main` (`820addfabbaa`), of the 63 watched paths 40 are
  unchanged, 16 changed and 7 are new upstream. Of the 26 paths this change adds (15 fixed + the 11
  Markdown files under `skills/` that were not watched), 17 moved and will be reported as `info`
  drift, and 9 did not move and will be reported as "unchanged, not in the manifest yet". The 23
  paths that moved are all `info` except `CONTRIBUTING.md`, which was already watched and keeps its
  own rule. So the gate's next real run answers `PASS_DRIFT` (or `HOLD` if a holding file also
  moved), not a new kind of answer.
- **The live snapshot was not touched.** `rules-snapshot/SHA256SUMS` and `rules-snapshot/REVIEWED`
  were last written on 2026-12-15, before this session; I ran neither `--mark-reviewed` nor
  `--update`, and no run of the live gate. Until a person marks the review, the manifest still has
  37 paths.
- **Observation, not changed:** `rules-snapshot.sh --check` against a manifest with no entries at
  all (only the `#` header lines) prints every watched path as `SE-FUE`, because the `awk` that
  compares the two files uses `NR == FNR` and reads the first file as the "wanted" one. The real
  manifest is never empty (`--update` refuses to write an empty one), so this is a hand-edited
  manifest away from mattering; I hit it while building my scratch manifest and left it alone.

## Not done on purpose

No commits, no `git add`, no push, no `cargo`, nothing written on GitHub, no subagents, and no
touch to `RULES.md`, `README.md`, `prompts/agent-brief.md`, `bin/rules-verdict.sh`,
`bin/rules-sync.sh` or `HANDOFF.md`.
