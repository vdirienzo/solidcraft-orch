# The orchestrator's rules (2026-12-02)

SolidCraft's rules live upstream, not here: `AGENTS.md`, `CONTRIBUTING.md` and
`.agents/skills/*/SKILL.md` at `origin/main` (the development skills are in `.agents/skills/`; the
ones in `skills/` belong to the app's MCP server). The local checkout
(`/home/user/Projects/solidcraft-orch`) follows `origin/main`; when it falls behind,
`git merge --ff-only origin/main` brings it up to date (the agents read code there).
For a PR: `solidcraft-full-stop` (end to end), `solidcraft-file-pr`, `solidcraft-babysit-pr` (its
`scripts/pr-wait`), `solidcraft-takeover`, `solidcraft-repro-first` and `solidcraft-kernel-rules`.

**Before a new issue, the rules gate** (`bash bin/rules-gate.sh`, 2026-12-02). It is the one
decision about upstream's rules: it runs `git fetch origin` (three tries), compares with
`rules-snapshot/SHA256SUMS` and answers with its exit code:

- **0 PASS**: the rules are the reviewed ones. **0 PASS_DRIFT**: something the agent reads moved
  (an area skill, a document, an MCP skill): the issue starts, the brief carries upstream's diff
  verbatim, and `state/rules/pending-review.md` asks for the review. **0 PASS_FALLBACK**: upstream
  could not be read, but the last good check is younger than 24 h.
- **1 HOLD**: `AGENTS.md` moved, or a claim or PR skill (contributing, file-pr, babysit-pr,
  full-stop, takeover), `claim.js`, `pr-checks.js`, the PR template, or the sections of
  `CONTRIBUTING.md` about sending a change, the rules or the tests. **6 UNKNOWN**: upstream could
  not be read and the last good check is older than 24 h. In both cases **no new issue starts**
  and no saved slot without a PR is resumed; a slot with our PR goes on, with the new text in its
  brief.

`bin/prepare-slot.sh` calls it before the claim arbiter (exit 7), `bin/wave.sh` calls it in 3a, and
the cron `solidcraft-rules-gate` runs it every 6 h (node `upstream-rules` of `workflow.yaml`). That
cron replaces the external automation `solidcraft-rules-watch` (`aut_2228f2ea80017aGM26OozSO5bM`),
which can be turned off. Every brief carries the rules commit (the `RULES:` line, `rules_sha` in the
slot's state) and **the hard rules of `AGENTS.md` copied verbatim** from that commit, so an agent on
an old branch reads today's rules. The trace is in `~/.local/share/solidcraft-orch/state/rules/`
(`last-check.json`, `history.jsonl`, `pack-<sha>.md`, `pending-review.md`).

**The gate never marks anything as reviewed.** When it holds: `bash bin/rules-snapshot.sh --diff`,
align this file, `prompts/agent-brief.md` and `README.md` with the change, and only then
`bash bin/rules-snapshot.sh --mark-reviewed`, which a person runs (or a subagent a person sent).
Until 2026-12-02 the wave ran that refresh by itself when only `AGENTS.md` or the skills moved, and
`rules-snapshot/REVIEWED` said our documents had been read when nobody had read them.
`bash bin/rules-verdict.sh` stays as the long diagnosis (it also checks that the upstream paths our
documents and briefs cite still exist).

## What upstream changed (2026-11-25, 2026-11-28, 2026-12-02, 2026-12-06 and 2026-12-13) and what the orchestrator does now

- **All geometry maths is `solidcore/`'s (2026-12-13)**: a hard rule of `AGENTS.md` now reads
  "All geometry maths goes in `solidcore/`, from every crate; feature crates keep only choices"
  (`.agents/skills/solidcraft-layers/SKILL.md`, step 0; `solidcore/docs/layers.md`): a
  `crates/feature-*` crate keeps choices (parameters, tables, which edges, call order) and its
  geometry is solidcore's; maths on plain numbers and `cad-values` lives in the open maths crates
  `solidcore-numerics`/`-geom`/`-nurbs` (today `cad-geom`/`cad-nurbs`), callable from any crate;
  `crates/math` and the maths of `crates/geom` move into solidcore, one job per pull request; the
  adapter is `crates/kernel-solidcore` and `crates/smlib` (the STEP reader is now
  `crates/kernel-solidcore/src/step_in`, `.agents/skills/solidcraft-file-formats/SKILL.md`).
  `cargo xtask app-geometry` now runs over every crate of the application, found from
  `cargo metadata`, and its ledger only shrinks. What the orchestrator does: feature math is no
  longer work this box can do, because it is a change inside `solidcore/`; the brief tells the
  agent to stop with verdict `blocked` when the fix needs geometry maths, the kernel's crates or
  `solidcore/`.
- **What a maintainer will not accept (2026-12-13)**: `AGENTS.md` adds the hard rule "Title-bar
  items, new modes, non-kit UI, gamed checks: never accepted; ask the owner first", and
  `.agents/skills/solidcraft-contributing/SKILL.md` ("Review is strict") lists what closes a pull
  request: anything added to the title bar, a new mode (a workspace, an editing mode, a global
  switch that changes how tools behave), UI built outside the kit (`crates/ui-kit`: every control
  from the kit, every icon from the app's icon set, every colour from theme tokens; if the kit
  lacks it, open an issue first), gaming a check (editing a test, a ledger, a label, an
  expectation or the description only so a gate passes) and slipping scope (a change to UI,
  defaults, dependencies, CI or agent rules that the first lines do not mention). Big new things
  are talked over with the owner first, on Discord or in an issue. What the orchestrator does:
  nobody here can talk to the owner, so an issue that asks for one of these is a decision for a
  human and the triage drops it like any design decision; the agent reads the rule itself, because
  every brief copies the hard rules of `AGENTS.md` verbatim.
- **The speed gate moved to nightly (2026-12-13)**: `CONTRIBUTING.md` ("Sending a change"),
  `.agents/skills/solidcraft-kernel-rules/SKILL.md` ("Speed") and
  `.agents/skills/solidcraft-performance/SKILL.md` now say: run `cargo xtask perf --area <area>`
  (or `--ladder`) before you push a kernel speed change, and CI does not time pull requests, it
  compares `main` nightly and opens an issue naming the cases and the day's merged pull requests
  (`tests/kernel-cases/README.md`). What the orchestrator does: nothing new, the rig does not run
  on this box.
- **A changed kernel result raises a family's number (2026-12-13)**: `CONTRIBUTING.md` ("Changing
  a kernel result") and `.agents/skills/solidcraft-kernel-rules/SKILL.md`: when a kernel change
  makes a family's operations (make, boolean, blend, offset, split, exchange) give another result
  for the same input, add `crates/kernel/src/result_versions/pending/<family>-<what-changed>.txt`
  with one line `<family>: <why>` and edit nothing shared (`BASE` and `RESULT_VERSIONS` in
  `crates/kernel/src/result_versions.rs`); a kernel result change is still `Changes a default: no`
  (same skill, "The PR"). The same skill asks for the affected units' results unchanged against
  the latest `main` (`solidcore/crates/goldens/README.md`), and solidcore's goldens run nightly
  (`.agents/skills/solidcraft-layers/SKILL.md`, `.github/workflows/solidcore-nightly.yml`). What
  the orchestrator does: kernel work is vetoed here (rule 5), so no agent writes those files.
- **What a pull request does not run (2026-12-13)**: `docs/book/src/dev/testing.md` adds a second
  list that runs only nightly and in the Run workflow (the release gate too): the geometry tests
  that took over about 45 s on a CI runner, the certified-geometry tests and the whole naming
  corpus. The merge queue and pushes to `main` skip them as well (the `ci-merge` profile in
  `.config/nextest.toml`), and `tests::hostile_params_never_panic` moved from the pull-request
  list to this one. `cargo xtask fast` runs nextest's `local-ci` profile, which inherits `ci`, so
  a green local gate proves neither list; the brief says so.
- **`cargo xtask ci` numbers its steps (2026-12-13)**: `docs/book/src/dev/testing.md`: every step
  is numbered as it starts and timed as it ends (`ci: [7/17] clippy -D warnings: ok in 3m12s`), a
  failure names its step, and `--status-file PATH` keeps one line of JSON about the current step.
  `ci` also gained the always-run check `maths-copies` (no application copies solidcore's maths,
  `solidcore/docs/layers.md`) next to `app-geometry` and `ui-text-ids`; `fast` runs none of the
  three, so the local gate (`fast` plus `app-geometry`) leaves `maths-copies` and `ui-text-ids`
  to the CI.
- **A new button is not a changed default (2026-12-13)**: `CONTRIBUTING.md`, the comment of
  `.github/pull_request_template.md` and `scripts/pr-checks/pr-checks.js` now say that a new
  button, command or tool is `Changes a default: no`, unless it replaces, moves or rearranges UI
  people already use; the template also shows the third form
  `Changes a default: yes — <what>, approved by the owner`, which needs the `owner-approved`
  label (the parser already accepted it). What the orchestrator does: the brief says so, and
  `owner-approved` joins the labels we never add and never ask for (rule 7).
- **The app's MCP skills (2026-12-13)**: `skills/solidcraft-checking/SKILL.md` adds "The check
  loop" (write the checks first, with the command, the expected number and the tolerance; never
  plan or check by volume; a screenshot is never a check) and "Checks in Python" (the `solidcraft`
  package from PyPI); `solidcraft-modeling`, `solidcraft-editing` and `solidcraft-mechanisms`
  point at it (`report: true` on `batch`, `delta: true` on `execute`, `inspect.interference`,
  `inspect.holes`); `solidcraft-reporting` adds `diagnostics.report_issue`, which uploads a report
  to tickets.solidcraft.io and has to be asked for first. What the orchestrator does: nothing —
  these are the MCP's skills (`skills/`), our three documents state none of them, and the gate
  never holds on them.
- **The heavy tests a pull request skips (2026-12-06)**: `CONTRIBUTING.md` and
  `docs/book/src/dev/testing.md` now also list "the tests that take over a minute on a CI
  runner (#25666)" among the heavy tests a pull request skips; they run in full validation
  (merge queue, nightly, manual runs). A green `cargo xtask fast` and a green PR CI therefore
  do not prove those tests: the list is in `.config/nextest.toml`. The same change says that
  the tests of nextest's `gpu-path` group (the GPU path tracer's) run one at a time in a batch
  of their own, unless the caller chooses tests or threads (arguments after `--`, or
  `RUST_TEST_THREADS`).
- **The speed and quality gate (2026-12-06)**: `CONTRIBUTING.md` ("Sending a change") says
  that a change which can make geometry slower or worse (the kernel, `solidcore/`, evaluation,
  feature commands) also runs `cargo xtask perf --area <area>` (or `--ladder`): the kernel rig's
  cases on your build and on `main`'s, side by side. CI does not time pull requests: it compares
  `main` nightly and opens an issue for a case made more than 2x and 0.25 s slower, or with a
  worse output (`tests/kernel-cases/README.md`); a slowdown worth its price is a maintainer's
  decision, carried by the `slowdown-accepted` label.
  `scripts/pr-checks/pr-checks.js` gained the matching check: a PR that adds a line to
  `tests/kernel-cases/SLOWDOWNS_ACCEPTED` needs that label, which only a maintainer adds, and the
  label comes off again once the PR adds no such line. The kernel rig does not run on this box, so
  the local gate does not cover it: an agent that touches evaluation or a feature command measures
  the way `docs/perf.md` says and puts the numbers in the PR. **`slowdown-accepted` is a
  maintainer's label like `approved-for-ci`: we never add it and never ask for it.**
- **A new layer inside `solidcore/` (2026-12-06)**: `solidcore/docs/layers.md` adds
  `solidcore-failure`, the plain data of a failure (`ErrorKind` with the registry of its codes,
  `Response`), which `solidcore-kernel` may depend on. It is inside `solidcore/`, so the veto
  of rule 5 covers it like the rest of the kernel.

- **Kernel or feature (2026-12-02; replaced on 2026-12-13)**: a hard rule of `AGENTS.md` changed.
  It then read: a kernel operation (one any CAD app needs: booleans, blends, intersections, fits,
  meshes, STEP) goes in `solidcore/`; the math of ONE feature (a cam profile, a sheet-metal flat
  pattern, shaft spline teeth) goes in a `crates/feature-*` crate: plain values from `cad-values`,
  maths from `crates/math` (no module of its own), the kernel only through `kernel-api`, and no
  `solidcore*` dependency (`.agents/skills/solidcraft-layers/SKILL.md`, step 0; also
  `solidcraft-kernel-rules`, `solidcraft-contributing` and `CONTRIBUTING.md`, "Kernel work goes in
  solidcore/"), so feature math could be done on this box. The rule now is the 2026-12-13 one
  above: all geometry maths is `solidcore/`'s, so feature math is vetoed here like the rest of the
  kernel (rule 5).
- **The title**: the **claim draft** carries the number (`<summary> (#N)`), because the claim bot
  reads the issue there. The **PR ready for review does not**: `Area: what the user now gets`, in
  the present tense, no `feat:`/`fix:`, no emoji, about 100 characters. The merge adds the `(#N)`.
  A follow-up says so in its title: `(follow-up to #23431)`.
- **The body**: `Fixes #N` (a closing keyword; `Refs` does not close) and the
  `Changes a default:` line. The parser accepts `no` (also with a note after it,
  `no. Only a fix.`), the heading `## Changes a default` with the value under it, a backticked
  value, and `yes - <what>, old behaviour kept behind setting <name>`. A fix of jank or of
  unintended behaviour is `no` and leaves **no** setting to keep the old behaviour; `yes` is only a
  deliberate change of something people already rely on.
- **`Test change: <why the old value was wrong>`** whenever the diff changes or deletes a line of
  an existing test or golden, with the derivation (a closed form, a rounding analysis, a certified
  bound; "matches the new output" is not a reason). The skills (`solidcraft-file-pr`,
  `solidcraft-kernel-rules`) ask for it on any test; upstream's parser only enforces it when the
  diff also touches kernel source (`solidcore/`, `crates/smlib/`). The brief follows the skills:
  adding it is never wrong. New tests need no line. And an expected value is never changed, a
  bound never loosened and a test never `#[ignore]`d to get green.
- **Media**: upstream asks for pictures in two cases only: a visible UI change, or a change in how
  the model looks. A kernel or geometry fix proven by tests needs no media ("nothing else needs
  media"). When it is needed, it goes in the description as links, never in the diff, and without
  private details (home paths, user names, tokens).
- **`tests/KNOWN_FAILING_TESTS`**: if the fix makes a listed test pass, its line is removed in the
  same PR (the CI fails both on a regression and on a listed test that now passes).
- **The gate**: upstream says "Before pushing: `cargo xtask ci`", but that `ci` ALWAYS runs the
  clippy of the whole workspace, the whole suite (78 test binaries, 56-90 min measured on this
  box), the wasm build of every crate and the doc tests; only five checks are picked by the
  touched paths (`i18n --check`, `kernel-cases --coverage`, `plugin-examples`,
  `scripts/test-format-pending.sh`, `scripts/test-result-versions-pending.sh`). On this box the
  local gate is
  **`cargo xtask fast --base origin/main`** (it tests only the packages the change touches) plus
  **`cargo xtask app-geometry`** (new, `fast` does not run it) and the path gates the change
  touches; the complete `ci` belongs in the CI.
- **Up to date with `main`**: the cheap way is to **merge `main` in** (the CI carries the green run
  when the merge leaves the change as it was); a rebase re-runs the whole suite. Rebasing is fine
  too, with `--force-with-lease` and only on your own branch.
- **The claim**: an empty commit `claim: #N` on `fix-N` from the latest `origin/main`, a draft PR
  with `Fixes #N` in the body, and `bash bin/claim-verify.sh N --our-pr <pr>` (0 ours, 1 lost,
  2 unknown). The lowest-numbered open PR wins; if we lose, we close ours. The bot assigns, adds
  `in progress` and comments "Claimed by @...": that comment is the record of who holds the issue.
  **A draft with no pushes for 72 h may be taken over by someone else** (they comment first and
  open their own claim: "Push daily" in the contributing skill), so our drafts are pushed at least
  once a day. The bot's automatic cleanup is separate: a `/claim` without a PR lapses after 72 h;
  one with a PR, after 14 days without pushes.
- **The PR is opened ready for review** when the change is done: the draft is only the claim.
- **UI text (2026-11-29)**: upstream's `solidcraft-ui-text` skill changed its step 2: a message is
  read with `tr!("ui.some_id")` (placeholders by name: `tr!("ui.saved", path = &path)`; a run-time
  id with `tr_by_id`), no longer with `app.tr(...)` or `Locale::format`, and `app.tr_label` stays
  only for the old tables. The same change added the plugins skill to the router of `AGENTS.md`
  (`skills/solidcraft-plugins/SKILL.md`, the app's MCP one): an agent that writes or packages a
  plugin reads it.
- **UX defaults and "fixes" (2026-12-06)**: `AGENTS.md` changed the hard rule. A UX default now
  changes **only after a talk with the maintainers** (still with a format legacy value, the choice
  in tool options and the `Changes a default:` line), and a "fix" of a behaviour someone dislikes
  checks the settings first: `.agents/skills/solidcraft-repro-first/SKILL.md`, whose router row is
  now "behaviour, OS, graphics, updater". The skill adds: push back first and ask why and which
  settings are on; when a setting or tool option already controls it, or the behaviour is intended,
  the answer is that setting, not a code change; and defaults (camera, orbit and navigation feel
  above all) never change in a PR on their own, the maintainers are talked to on Discord first.
  What the orchestrator does: an issue that asks for a changed default is a decision for a human,
  so the triage drops it like any design decision, and the brief tells the agent to stop with
  verdict `blocked` when the fix turns out to need one.

## Only for this orchestrator

1. Push only to the fork (`fork` = vdirienzo). `origin` is upstream: it is read, never pushed to.
2. The claim comes first (see above), with the draft's title carrying the issue number.
3. English everywhere: titles, bodies, commits and comments upstream, and every comment, message
   and document of this repository.
4. No status comments, and never ask for `approved-for-ci` (the maintainer adds it).
5. This box (12 cores, 15 GB) does not build or test the kernel: issues whose fix changes
   `solidcore/`, `crates/kernel` or its adapter (`crates/kernel-solidcore`, `crates/smlib`) are
   vetoed. Upstream accepts them; the veto is ours, because of the machine. Since 2026-12-13 all
   geometry maths is `solidcore/`'s, so a fix that needs feature math is vetoed too; a
   `crates/feature-*` crate that keeps only choices and calls the kernel through `kernel-api` is
   not kernel and is not vetoed. The agent compiles only under the heavy token (rule 6), never the whole workspace.
6. One heavy build at a time: `bash bin/slot-lock.sh --heavy --take --wait 3600`, with `nice`.
   If a subagent dies holding the token, the token is orphaned and **the whole box waits**: look
   at `bash bin/slot-lock.sh --list`, check that the token's owner is dead
   (`cat ~/.local/share/solidcraft-orch/locks/heavy-token-*/pid` and `ps -p <pid>`) and release it
   with `bash bin/slot-lock.sh --heavy --release`.
7. Never merge, never queue, never add `ready to merge`, `approved-for-ci`, `owner-approved` or
   `slowdown-accepted` to our PR (the maintainer adds them), and never ask another agent to do it.
8. A merged PR of ours that is missing something is followed by a follow-up PR from the branch,
   with its own title; the closed issue is referenced with `Refs`.
9. The canonical briefs live in `~/.local/share/solidcraft-orch/briefs/` (not in `/tmp`) and
   `bash bin/test-briefs.sh` validates them: it checks that the paths they cite exist upstream.
10. The orchestrator's own turns read answers, not payloads (2026-12-13). Ask a script
    for the verdict (`bin/next-issue.py`, `bash bin/orch-state.sh`, `bin/slot-prs.py`) and
    read a subagent's JSON; never a raw API page, a worktree log or a whole diff into the
    session. What has to survive a compaction lives in
    `~/.local/share/solidcraft-orch/state/ORCH-PLAN.md`, not in the context. Measured on the
    2026-12-05..10 wave: the orchestrator's session was 894 steps long and compacted six
    times, and 83% of the reading cost attributed to it was context a compaction had already
    dropped. `python3 bin/readers.py --root <session>` measures the next wave the same way
    (`reports/lectores-2026-12-13.md`).
