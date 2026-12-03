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
   `cargo xtask fast --base origin/main` plus `cargo xtask app-geometry` (which `fast` does
   not run) and the path gates the change touches**: upstream's own prepush check is
   `cargo xtask ci`, which always runs the whole suite (78 test binaries, 56-90 min here) and
   belongs in the CI. This is the one place where this machine departs from upstream's text.
   To be up to date with `main`, merging `main` in is the cheap way (the CI carries a
   passing run when the merge leaves the change as it was); rebasing is fine too, with
   `--force-with-lease` and only on your own branch.
4. **Kernel or feature (upstream's rule since 2026-12-02):** a kernel operation (one any CAD
   app needs: booleans, blends, intersections, fits, meshing, STEP) lives in `solidcore/`;
   one feature's own math (a cam profile, a flat pattern, shaft spline teeth) lives in a
   `crates/feature-*` crate: plain values from `cad-values`, maths from `crates/math` (no
   module of its own), the kernel only through `kernel-api`, and no `solidcore*` dependency
   (`.agents/skills/solidcraft-layers/SKILL.md`, step 0). Feature math is work you may do here.
   If the fix needs a change inside `solidcore/` or `crates/kernel`, measure the cause, write
   it down and stop with verdict `blocked`: this box does not build and test the kernel.
5. **Push after every commit that builds** (the RED test first, then the fix). A turn that
   dies keeps only what is in the fork. While the PR is a draft, push at least once a day:
   a draft with no pushes for 72 hours may be taken over by someone else
   (`.agents/skills/solidcraft-contributing/SKILL.md`, "Push daily").
6. **Waiting for CI:** run `pr-wait` from babysit-pr once, with `--until green --max-hours 1`,
   and again with `--until ready` for the final gate (the heavy tests, the review bot and no
   open thread). Do not wait for `approved-for-ci` and never ask for it.
7. **Do not clean up.** Leave the worktree, the target dir and the locks alone: the
   orchestrator removes them. If you opened a browser through chrome-devtools, close its
   pages before you finish.
8. **English, always:** code, comments, commit messages, branch names, test names, error
   messages and PR text. A comment in another language is a defect a reviewer rejects.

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
  deliberate change to established behaviour people rely on. The parser also accepts `no` with
  a note behind it, the heading form `## Changes a default` with the value under it, and
  `yes - <what>, approved by the owner` (that one needs the owner-approved label).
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
