# Gate brief — 2026-12-22: the rules gate watches every file that tells agents how to work with the repository

## Where this fits

The SolidCraft orchestrator (`/home/user/Projects/solidcraft-orch/solidcraft-orch`) asks its rules
gate (`bin/rules-gate.sh` → `bin/rules_gate.py`, snapshot in `bin/rules-snapshot.sh`) whether
upstream's rules are the ones the orchestrator reviewed, before a new issue starts. Today the gate
watches 37 files. A read-only sweep (`briefs/report-policies-2026-12-22.md`) found rules for
agents that the gate does not watch: a dependency policy, a new required CI check, agent
instructions in subdirectories and in the MCP crate, and rules in design documents. The person
asked that the gate keep **all** of that up to date. You own the gate's code and its tests.

## What to build

Extend the watch list (the manifest `bin/rules-snapshot.sh` builds, and the classification in
`bin/rules_gate.py`) with the paths below. **Every new path is tier `info`**: the gate reports a
change in its verdict and in `state/rules/pending-review.md`, it never holds on it, and its diff
never goes into the agents' pack (`build_pack` already leaves `info` out). Give each one a short
`why` in the gate's own words, in English.

1. **Agent instructions in subdirectories** — `assets/AGENTS.md`, `crates/look/icons/AGENTS.md`,
   `solidcore/AGENTS.md`. The root `AGENTS.md` stays in the `hold` tier exactly as it is.
   Why: "instructions for agents in a subdirectory".
2. **The dependency policy** — `docs/dependencies.md`, `deny.toml`.
   Why: "the dependency policy and the config that enforces it".
3. **What a pull request has to pass** — `.github/workflows/ci.yml`,
   `.github/workflows/windows-check.yml`, `.github/workflows/pr-checks.yml`,
   `.github/workflows/claim.yml`, `scripts/ci/affected.py`.
   Why: "what a pull request has to pass".
4. **Rules for agents in documents** — `docs/design/ui-architecture.md`,
   `docs/design/joint-plate.md`, `assets/README.md`.
   Why: "a rule for agents in a design document" / "in the assets README".
5. **The app's MCP server instructions** — every Markdown file under `skills/` at the upstream
   commit (today 18, of which the seven `SKILL.md` are already watched), and
   `crates/mcp/src/conjure_skill.md`, `crates/mcp/src/conjure_reference.md`.
   Why: "instructions for an agent in the app's MCP server". The seven `skills/*/SKILL.md` keep
   their current classification.

## What must not change

- The `hold` tier is untouched: `AGENTS.md`, `scripts/claim/claim.js`,
  `scripts/pr-checks/pr-checks.js`, `.github/pull_request_template.md`, the five claim and pull
  request skills, and the `CONTRIBUTING.md` sections that hold. A change in any of them still
  answers `HOLD` (exit 1).
- The `pack` tier is untouched: a change in an area skill or in `CONTRIBUTING.md` outside the
  holding sections still goes into the pack verbatim and answers `PASS_DRIFT` (exit 0).
- Exit codes, the verdict names, the shape of `state/rules/last-check.json`, the pack and
  `pending-review.md` stay as they are; only more paths are watched and reported.
- A path of the new list that upstream does not have any more (deleted or renamed) must not break
  the check: report it as drift in the `info` tier, the way the gate already treats a path it
  cannot read. Say how you verified that.

## How to do it

1. Read `bin/rules-snapshot.sh` (how the manifest is built, `--check`, `--diff`,
   `--mark-reviewed`), `bin/rules_gate.py` (`CODE_FILES`, `classify`, `TIER_ORDER`, `build_pack`,
   `build_pending`, `main`) and `bin/test-rules-gate.sh` (the gate's suite). Read
   `loop/bin/test-rules.py` only if it turns out to cover this gate; it is long.
2. Before changing anything, run `bash bin/test-rules-gate.sh` and record the result (it is the
   baseline you must not break).
3. Make the change in the way that fits the existing code. For item 5, prefer "every Markdown
   file under `skills/` at the upstream commit" over a list of today's 18 paths, so a reference
   file added upstream tomorrow is watched without a change here; if the manifest's design makes
   that awkward, say so and do the closest thing that is robust.
4. Add tests to `bin/test-rules-gate.sh` (or the suite that covers this gate) for:
   - a change in a new watched path → reported with tier `info`, verdict `PASS_DRIFT`, exit 0, and
     the path is **not** in the pack;
   - a change in the root `AGENTS.md` → still `HOLD`, exit 1 (this guards against a mistake in
     the classification of the subdirectory files);
   - a new watched path that upstream does not have → no crash, reported as drift.
   If a test hard-codes the number or the list of watched files, update it to the new list and say
   which test and why; do not weaken any other assertion.
5. Run the gate's suite again and the whole fast suite of the orchestrator
   (`bash bin/test-all.sh --fast`), and report both results. A suite that cannot run is a failure,
   never a skip.

## Hard rules

- English in code, comments and messages.
- Edit only the gate's own files and its tests: `bin/rules-snapshot.sh`, `bin/rules_gate.py`,
  `bin/test-rules-gate.sh` (and `loop/bin/test-rules.py` only if it covers this gate). Other
  agents are editing `RULES.md`, `README.md` and `prompts/agent-brief.md` right now: do not touch
  them, and do not touch `bin/rules-verdict.sh`, `bin/rules-sync.sh` or `HANDOFF.md`.
- Do **not** run `bin/rules-snapshot.sh --mark-reviewed` or `--update`, and do not run
  `bin/rules-gate.sh` in a way that writes a new snapshot: the orchestrator marks the review
  after everything is aligned. Running `--check` / `--diff` is fine (read-only on the snapshot).
- No commits, no `git add`, no push. No `cargo`. No writes on GitHub. No subagents.
- The kernel is paused for this box: nothing in this brief asks you to change `solidcore/`,
  `crates/kernel` or its adapter.

## Report

Write the report to
`/home/user/Projects/solidcraft-orch/solidcraft-orch/briefs/report-gate-2026-12-22.md` and return
a summary of at most 15 lines: what you changed (files), the tier and `why` of each new group, the
before and after results of the gate's suite and of `bin/test-all.sh --fast`, the tests you
added, and anything that did not fit the existing design.
