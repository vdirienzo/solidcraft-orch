# Brief: fix the CodeRabbit finding on PR #23672 (issue #9223, follow-up)

The pull request https://github.com/tangency-labs/solidcraft/pull/23672 (branch
`fix-9223-cancel-undo`, head `58efc53d5c`) is open and **ready for review**; the maintainer added
`approved-for-ci`, so the full CI runs on it. CodeRabbit left one Minor finding on it that the
orchestrator verified against the code and believes is **valid**. You fix it.

You do NOT touch the pull request's title, its body, its labels or its comments: the orchestrator
answers the thread.

## The finding

> **Cancel rewrites earlier undo steps whose contents match the editor's temporary rollback.**
>
> `timeline.roll_to` is undoable, so each explicit roll saves the design before it as an undo
> step. Consider this sequence:
>
> 1. Roll to position 2. This saves an undo step with the end design.
> 2. Roll to the end. This saves an undo step with marker 2.
> 3. Open a feature editor at position 2. The editor's rolled design has marker 2 and the same
>    contents as the step saved in (2).
> 4. Cancel.
>
> `restore_editor_history` compares each undo and redo snapshot by content with the editor's
> rollback. The step saved in (2) matches, so it is replaced with the complete original design,
> whose marker is at the end. Undo then returns to the end, not to position 2.
>
> Content equality cannot separate an earlier intentional rollback from the editor's temporary
> rollback. Before this change, only the editor's own document matched, by pointer. Limit the
> rewrite to snapshots that the editor session recorded, and keep the parameter-bearing snapshots
> from that session as they are now.

## Why it is right (the code, not the bot's word)

`crates/engine/src/lib.rs`:

```rust
fn restore_editor_history(&mut self, source: &Arc<Document>, original: &Arc<Document>) {
    let pinned = source.params.len().min(original.params.len());
    let rolled = if source.params.len() > pinned { /* the source without the gained params */ } else { source.clone() };
    for snapshot in self.undo.iter_mut().chain(&mut self.redo) {
        if is_editor_rollback(&snapshot.doc, &rolled) {
            snapshot.doc = restored_editor_document(original, &snapshot.doc);
        }
    }
}
```

`is_editor_rollback` compares **by content**: the snapshot's parameters must start with the rolled
design's parameters, and the rest of the design must be equal. A snapshot the USER made with an
explicit `timeline.roll_to` (the History bar's rollback) holds a design with the same content as the
editor's temporary rollback, so it matches and gets rewritten into "the design as it was when the
editor was opened" — a design with the marker at the end. The user's undo step is then corrupted:
undoing returns to the end instead of to the position the user rolled to.

The rewrite exists for a good reason (do not lose it): the steps the **editor session itself**
recorded (the visibility change taken while the editor was open) hold the editor's rolled design,
and they must keep the parameter the design gained meanwhile (#9223). That part stays.

**The invariant to establish:** the rewrite touches only the snapshots that the editor session
recorded. A snapshot the user made before the editor opened is left exactly as it is.

## What to do

1. **Write the RED test first**, in the area's existing test file
   (`crates/engine/src/computed_commands_tests.rs`, where this branch's tests live; the helper
   `extrusion_editor()` opens a feature's editor the way the window does). The sequence:
   - build a design with at least three features;
   - `timeline.roll_to` to a position in the middle, then back to the end (the rolls are undoable
     and save steps);
   - open the editor of a feature at that middle position (`extrusion_editor()` or the same session
     the window uses);
   - add a parameter while the editor is open, and cancel the editor;
   - undo, and assert that the undo returns to the state the user rolled to (the design with the
     marker in the middle), NOT to the end.
   Show the test failing on the current head before you change anything. If the sequence does not
   reproduce as described (the roll might not save the step the finding assumes, or the editor might
   not open at that position), say so in your report with what you measured, and write the test that
   DOES show the corruption of a user-made step. A measurement beats a guess.
2. **Fix it** so the rewrite only touches the snapshots the editor session recorded. The natural
   shape is to mark the snapshots that the session pushed (a tag on the snapshot, or the range of
   the history the session added) instead of matching them by content. Whatever you choose:
   - the editor session's own steps keep the behaviour the branch promises: they keep the parameter
     the design gained, and the `determined_by`/volume numbers the branch's three tests measure do
     not change;
   - a step the user made before the editor opened is untouched;
   - `Arc::ptr_eq` matching (the editor's own document) keeps working.
3. Keep the three tests of this branch green (`cancelling_after_a_parameter_was_added_keeps_the_parameter`,
   `undoing_a_visibility_change_keeps_the_parameter_the_design_gained`,
   `a_parameter_added_while_the_editor_is_open_keeps_the_designs_poses`) and the guard tests that
   refuse a stale design.

## Where you work

- The worktree is already checked out: `/home/user/solidcraft-wt/issue-9223`, branch
  `fix-9223-cancel-undo`, head `58efc53d5c`.
- Push only to `fork` (vdirienzo/solidcraft). **Never push to `origin`** (upstream is read-only).
- The target dir is `CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-9223`
  (it already has the engine built: reuse it).
- `nice -n 19` and `--profile ci`. One heavy build at a time: take the token with
  `bash ~/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600 --owner issue-9223`
  and release it with `--heavy --release` when you are done. Another slot (the #21119 fix) is
  working and takes the same token: wait for it, do not build at the same time.
- `/tmp` is a tmpfs of 7.7 GB; if a build fails with "No space left on device", look at `df /tmp`.

## The gate (before you push)

```
export CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-9223
nice -n 19 cargo test --profile ci -p solidcraft-engine --lib -- computed_commands
nice -n 19 cargo clippy --profile ci -p solidcraft-engine --all-targets -- -D warnings
nice -n 19 cargo fmt --all -- --check
```

All green. The engine suite has 17 pre-existing failures on this machine (missing fonts and SMLib
tolerances); they fail on the unmodified `main` too and are not yours.

**`cargo fmt --all -- --check` matters**: the CI failed on the previous push because one line of
this branch's test was not formatted the way rustfmt wants it (`max_width = 150`,
`use_small_heuristics = "Max"` in `rustfmt.toml`). Run `cargo fmt` before you commit and check the
diff is only yours.

Push with `git push fork HEAD:fix-9223-cancel-undo`.

## Your last message

One JSON object and nothing else:

```json
{"verdict": "ready|blocked", "head": "<sha>", "pr": 23672,
 "red": "<the RED test and what it printed before the fix>",
 "green": "<the GREEN result and what it printed after the fix>",
 "kept": "<the three tests of the branch and their numbers>",
 "gate": "<the gate commands and their result>",
 "blocked": "<what blocks you, or empty>"}
```

Write the same, with more detail, to `/tmp/opencode/findings-23672-coderabbit.md`: your last
message can be cut short, that file cannot.
