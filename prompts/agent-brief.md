# One SolidCraft issue, all the way to a PR ready for review

ISSUE:      #{{ISSUE}} {{TITLE}}
OUR PR:     {{PR}}
WORKTREE:   {{WORKTREE}}  (branch `{{BRANCH}}`, already checked out)
TARGET_DIR: {{TARGET_DIR}}
RULES:      tangency-labs/solidcraft@{{RULES_SHA}} ({{RULES_VERDICT}}, checked by bin/rules-gate.sh)

Nobody is watching and you cannot ask questions. Follow
`.agents/skills/solidcraft-full-stop/SKILL.md` in the worktree; it routes to the
file-pr, babysit-pr and area skills. `AGENTS.md` is the law, and its hard rules are copied
below exactly as upstream has them today. If `.agents/skills/` is missing, or the AGENTS.md
in your worktree differs from the copy below, your branch is old: read the current files with
`git show {{RULES_SHA}}:<path>`, and rebase onto `origin/main` before you push a fix.
A message is read with `tr!("ui.some_id")` (placeholders by name, e.g.
`tr!("ui.saved", path = &path)`; a run-time id with `tr_by_id`), never with `app.tr(...)` or
`Locale::format`, and never with the `app.tr_label` adapter
(`.agents/skills/solidcraft-ui-text/SKILL.md`). `AGENTS.md` routes plugin work to
`skills/solidcraft-plugins/SKILL.md`.

## Upstream's rules for this slot

{{UPSTREAM_RULES}}

## What is different here
1. **Claim first, before any code**, unless OUR PR above is a number:
   `git commit --allow-empty -m "claim: #{{ISSUE}}"`, `git push fork HEAD:{{BRANCH}}`, then open
   a DRAFT titled `<summary> (#{{ISSUE}})` (the claim bot reads the issue number there) whose body
   has `Fixes #{{ISSUE}}` and `Changes a default: no`. Then run
   `bash ~/.local/share/solidcraft-orch/bin/claim-verify.sh {{ISSUE}} --our-pr <PR>`.
   Exit 1 means you lost the claim: close your draft and stop with verdict `blocked`.
   Exit 2 means it could not be checked: stop with verdict `blocked`.
   When the change is done the PR goes **ready for review** and **the title loses the issue
   number**: `Area: what the user now gets, in plain words` (the merge adds the `(#N)`).
   (`HEAD:{{BRANCH}}` and `{{BRANCH}}` are the same when the branch is checked out; the
   `HEAD` form also works when the slot's worktree was created detached, which happens when
   the PR's branch is checked out in another worktree.)
2. **Remotes:** push only to `fork` (vdirienzo/solidcraft). Never push to `origin`.
3. **This box is small** (12 cores, 15 GB). Use `--profile ci`, `nice -n 19` and
   `CARGO_TARGET_DIR={{TARGET_DIR}}`. Take the heavy-build token around `cargo xtask fast`
   and other big builds:
   `bash ~/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600`, then
   `--heavy --release`. Never build the whole workspace by hand; `cargo xtask fast` decides
   what to build, and it now tests only the packages the change touches. **The local gate is
   `cargo xtask fast --base origin/main` plus `cargo xtask app-geometry`, `cargo xtask
   maths-copies` and `cargo xtask ui-text-ids --base origin/main` (the three checks upstream's
   `ci` always runs and `fast` does not run) and the path gates the change touches**: upstream's own prepush check is
   `cargo xtask ci`, which always runs the whole suite (78 test binaries, 56-90 min here) and
   belongs in the CI. This is the one place where this machine departs from upstream's text.
   Upstream also runs `cargo xtask perf --area <area>` (or `--ladder`) before a kernel speed
   change is pushed, for a change that can make geometry slower or worse (the kernel,
   `solidcore/`, evaluation, feature commands); CI does not time pull requests, it compares
   `main` nightly and opens an issue for a case made more than 2x and 0.25 s slower or with a
   worse output. The kernel rig does not run on this box: if your change touches evaluation or a
   feature command, measure as `docs/perf.md` says and put the numbers in the PR.
   `slowdown-accepted` is a maintainer's label: never add it and never ask for it.
   A green gate does not run everything: upstream's pull requests skip a few heavy tests, and
   since 2026-12-06 also "the tests that take over a minute on a CI runner (#25666)", which
   run in full validation (`.config/nextest.toml`). Since 2026-12-13 a second list (the geometry
   tests that took over about 45 s on a CI runner, the certified-geometry tests and the whole
   naming corpus) runs only nightly and in the Run workflow: the merge queue and pushes to
   `main` skip it as well (`ci-merge` in `.config/nextest.toml`). The tests of nextest's
   `gpu-path` group run one at a time in a batch of their own unless you choose tests or threads.
   To be up to date with `main`, merging `main` in is the cheap way (the CI carries a
   passing run when the merge leaves the change as it was); rebasing is fine too, with
   `--force-with-lease` and only on your own branch.
4. **All geometry maths is solidcore's (upstream's rule since 2026-12-13):** all geometry maths
   goes in `solidcore/`, from every crate; a `crates/feature-*` crate keeps only choices
   (parameters, tables, which edges, call order) and its geometry is solidcore's
   (`.agents/skills/solidcraft-layers/SKILL.md`, step 0). Maths on plain numbers and
   `cad-values` types lives in the open maths crates `solidcore-numerics`/`-geom`/`-nurbs`
   (today `solidcore-numerics`/`cad-geom`/`solidcore-nurbs`; `solidcore-geom` is a planned
   cut), callable from any crate. If the fix needs geometry maths or a change inside
   `solidcore/`, `crates/kernel` or its adapter (`crates/kernel-solidcore`, `crates/smlib`),
   measure the cause, write it down and stop with verdict `blocked`: this box does not build
   and test the kernel.
5. **Push after every commit that builds** (the RED test first, then the fix). A turn that
   dies keeps only what is in the fork. While the PR is a draft, push at least once a day:
   a draft with no pushes for 72 hours may be taken over by someone else
   (`.agents/skills/solidcraft-contributing/SKILL.md`, "Push daily").
6. **Waiting for CI:** run `pr-wait` from babysit-pr once, with `--until green --max-hours 1`,
   and again with `--until ready` for the final gate (the heavy tests, the review bot and no
   open thread). Do not wait for `approved-for-ci` and never ask for it.
   `checks:refresh` and `render-tests` start a fresh CI run of the head: they are the
   maintainer's labels, never add them and never ask for them.
7. **Do not clean up.** Leave the worktree, the target dir and the locks alone: the
   orchestrator removes them. If you opened a browser through chrome-devtools, close its
   pages before you finish.
8. **English, always:** code, comments, commit messages, branch names, test names, error
   messages and PR text. A comment in another language is a defect a reviewer rejects.
9. **UX defaults and "fixes" (upstream's rule since 2026-12-06):** a change of a UX default
   (camera, orbit and navigation feel above all) never goes into a PR on its own: it needs a
   talk with the maintainers first, so when the issue asks for one, stop with verdict `blocked`.
   When an issue asks to "fix" a behaviour someone dislikes, push back first: ask why and which
   settings are on; when a setting or tool option already controls it, or the behaviour is
   intended, the answer is that setting and not a code change
   (`.agents/skills/solidcraft-repro-first/SKILL.md`).
10. **Dependencies:** a fix never adds or bumps a dependency. If the fix seems to need one,
    stop with verdict `blocked` and name the crate and why. Upstream's
    `docs/dependencies.md` has the policy for a dependency change, and a pull request that
    touches `Cargo.lock`, a `Cargo.toml` or `deny.toml` runs the whole `cargo deny` check
    (advisories, bans, sources).

## What you read costs (2026-12-13)

A tool result stays in your context for the rest of the turn and is paid again
on every later step, so a 40 KB search answer costs far more than the two lines
you needed from it. Measured on the 2026-12-05..10 wave: search results were 27%
of everything the agents read, the loop's own script output 2%.

1. **Search narrow, then widen.** Start with `output_mode: "files_with_matches"`
   (or `"count"`) and a `path`; only then `content`, always with a `path` and a
   `limit`. Never search the whole repository for content.
2. **Cap a result, spill the rest.** A result above ~2k tokens (about 8 KB) is
   not read: write it to `{{TARGET_DIR}}/spill/<what>.txt` and read back the
   slice you need (`offset`/`limit`), or grep that file. Say where it is; the
   orchestrator removes the directory with the slot.
3. **`gh` answers fields, not pages.** Always `--json <fields>` with `--jq`, and
   `-L`; `gh api` never without `--jq`. Never parse `gh`'s human output.
4. **`git` shows a summary first.** `git diff --stat` and `git show --stat`
   before a patch; `git show <sha>:<path>` for one file; `git log --oneline -n`.
5. **Read each file once, in ranges.** Never the same file twice; batch the
   reads you already know you need into one call, because a call costs about 3k
   tokens of history by itself.
6. **Do not re-read what you have.** Keep a note (`file:line`) instead of the
   text.

## The tests
- The regression test goes into the area's **existing** test file, never a new file named
  after the bug (#3226). Prove it fails before the fix and passes after it.
- **Never** change an expected value to match the new output, loosen a bound, or mark a test
  `#[ignore]` to get green (`.agents/skills/solidcraft-kernel-rules/SKILL.md`).
- If the fix makes a test that is listed in `tests/KNOWN_FAILING_TESTS` pass, **remove that
  line in this same pull request**: the CI fails on a listed test that now passes.

## The body and the pictures
- The body follows `.github/pull_request_template.md`: `## Change` (the problem as the user
  meets it, then the result), `Fixes #N`, `Changes a default: no` (or the long `yes` form),
  `## Validation` (what you ran and what came out, expected and measured values),
  `## Screenshots of the behavior (when observable)` and `## Integration status`. Write it in
  your own words: no chat transcripts, chat links or tool footers. Name every PR and issue
  with a few words and its full link.
- **The `Changes a default:` line**: a fix of jank or of unintended behaviour is `no`, and it
  adds **no** setting to keep the old behaviour nobody would choose; `yes` is only a
  deliberate change to established behaviour people rely on, and it needs the talk with the
  maintainers first (2026-12-06). A new button, command or tool is `no` as well, unless it
  replaces, moves or rearranges UI people already use (2026-12-13). The parser also accepts
  `no` with a note behind it, the heading form `## Changes a default` with the value under it,
  and `yes - <what>, approved by the owner` (that one needs the owner-approved label, which
  only the owner adds: never add it and never ask for it).
- **`Test change: <why the old expectation was wrong>`** whenever the diff changes or deletes a
  line of an existing test or golden expectation, with the derivation (a closed-form answer, a
  rounding analysis, a certified bound; "matches the new output" is not a reason). The skills
  ask for it on any test; upstream's parser enforces it when the diff also touches kernel
  source (`solidcore/`, `crates/smlib/`). New tests need no line.
- **Media only when it is about something to look at**: a change visible in the UI, or a change
  in how the model looks. A kernel or geometry fix proven by its tests needs none. When media
  is needed, it goes in the description as links, never in the diff, and it must not show
  private details (home paths, user names, tokens). Capture it yourself from the app.
- The PR is opened **ready for review** once the change is done: the draft is only the claim.

## Your last message
One JSON object and nothing else:

```json
{"verdict": "ready|waiting|blocked", "pr": 0, "head": "<sha>", "rules": "{{RULES_SHA}}",
 "proof": "<the RED and GREEN commands, and what they printed>",
 "gate": "<the cargo xtask fast (+ app-geometry) result>", "blocked": "<what blocks it, or empty>"}
```
