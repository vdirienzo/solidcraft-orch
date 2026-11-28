# Brief: fix the CodeRabbit finding on PR #23865 (the editor's own parameters)

PR https://github.com/tangency-labs/solidcraft/pull/23865 (branch `fix-9223-cancel-undo`, head
`23cd519306`) is open, ready for review and green in CI. CodeRabbit reviewed it and found one
**Major** finding. The orchestrator verified it against the code and it is **valid**. You fix it.

You do NOT touch the pull request's title, its body, its labels or its comments.

## The finding

> **Restore the editor rollback for a redo step that holds a parameter added in the editor.**
>
> When Undo removes one of several parameters added during an editor session, the redo entry keeps
> the full pre-undo document. That document includes the editor's rolled-back content and the
> removed parameter. `restore_editor_history` tests this step against the live `gained` list, which
> no longer contains that parameter. For example, after `len` and `width` are added and `width` is
> undone, the redo step holds `[len, width]`, but `gained` is `[len]`. The check fails, the step
> keeps its rolled-back content, and Cancel leaves it there. A later Redo can restore the temporary
> editor rollback instead of the design's timeline state. Before this change, the step was
> rewritten.
>
> The editor-step test must use the parameters the step holds beyond `pinned`, not the live `gained`
> list. A step that holds parameters the design did not have when the editor opened, and whose
> content matches the editor's rolled-back document, must be rewritten with
> `restored_editor_document`. Any change to the test must keep pre-editor user steps unchanged.

**Why it is right.** The fix of this branch (in `restore_editor_history`,
`crates/engine/src/lib.rs`) rewrites a step of the editor's history when it holds the editor's own
document, or when it holds a parameter the editor's design did not have **and** its content matches
the editor's rolled design. The second half of that test compares the step's parameters against
the live list of the parameters the design gained (`gained`). A **redo** step is a snapshot taken
BEFORE an undo: it holds the parameters as they were at that moment, which can be MORE than the
live list (the undo removed one of them). Then the test fails, the step keeps the editor's rolled
content, and a later Redo restores the temporary editor rollback instead of the design's timeline
state — a regression this branch introduced.

## What to do

1. **Write the RED test first**, in the area's existing test module
   (`crates/engine/src/computed_commands_tests.rs`, where this branch's tests live; the helper
   `extrusion_editor()` opens a feature's editor the way the window does). The sequence:
   - open the editor of a feature and add **two** parameters while it is open (`len`, `width`);
   - undo one of them (`width`), so the redo entry holds `[len, width]` while the live list of
     gained parameters is `[len]`;
   - cancel the editor (or apply it, depending on where the rewrite happens);
   - redo, and assert that the design comes back as the design's timeline state and **not** as the
     editor's temporary rollback.
   Show it failing before the fix. If the sequence does not reproduce as described, say so in your
   report with what you measured, and write the test that does show it.
2. **Fix it**: the editor-step test must use **the parameters the step holds beyond `pinned`**,
   not the live `gained` list. A step that holds parameters the design did not have when the editor
   opened, and whose content matches the editor's rolled-back document, must be rewritten with
   `restored_editor_document`.
3. **Do not break** what this branch fixed: a step the **user** made before the editor opened must
   stay untouched (that is the test `a_users_own_rollback_step_survives_an_editors_cancel`), and
   the three tests of the branch must keep passing:
   `cancelling_after_a_parameter_was_added_keeps_the_parameter`,
   `undoing_a_visibility_change_keeps_the_parameter_the_design_gained`,
   `a_parameter_added_while_the_editor_is_open_keeps_the_designs_poses`.
   The guard tests that refuse a stale design stay green too.

## Where you work

- Worktree: `/home/user/solidcraft-wt/issue-9223`, branch `fix-9223-cancel-undo`, head
  `23cd519306`. Push only to `fork` (vdirienzo/solidcraft). **Never push to `origin`.**
- Target dir `CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-9223` (already
  built; reuse it). `nice -n 19`, `--profile ci`.
- One heavy build at a time: take the token with
  `bash ~/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600 --owner issue-9223`
  and release it with `--heavy --release` when you are done. Another slot (the #23859 fix) takes the
  same token: wait for it.
- `/tmp` is a tmpfs of 7.7 GB; if a build fails with "No space left on device", check `df /tmp`.

## The gate (before you push)

```
export CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-9223
nice -n 19 cargo test --profile ci -p solidcraft-engine --lib -- computed_commands
nice -n 19 cargo clippy --profile ci -p solidcraft-engine --all-targets -- -D warnings
nice -n 19 cargo fmt --all -- --check
```

All green. The engine suite has 17 pre-existing failures on this machine (missing fonts, SMLib
tolerances); they fail on the unmodified `main` too and are not yours.

**Commit and push early**: the pull request is open and the maintainer may merge it at any moment
(the last ones were merged within minutes of a label). Commit the RED test with a message that says
it is the RED step, push it, and then commit the fix and push again. Write your findings to
`/tmp/opencode/findings-23865-coderabbit.md` **as you go**.

## Your last message

One JSON object and nothing else:

```json
{"verdict": "ready|blocked", "head": "<sha>", "pr": 23865,
 "red": "<the RED test and what it printed before the fix>",
 "green": "<the GREEN result and what it printed after the fix>",
 "kept": "<the tests of the branch and their numbers>",
 "gate": "<the gate commands and their result>",
 "blocked": "<what blocks you, or empty>"}
```
