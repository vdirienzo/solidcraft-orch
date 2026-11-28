# Brief: finish the fix of the CodeRabbit finding on PR #23672 (issue #9223, follow-up)

A previous agent wrote the RED test for this task and then died before running it. **The test is
already in the worktree, uncommitted.** Your job is to run it, see it fail, fix the code, validate
and push. This is a continuation, not a fresh start: read the worktree before you plan.

## Where you work

- Worktree: `/home/user/solidcraft-wt/issue-9223`, branch `fix-9223-cancel-undo`, head
  `58efc53d5c`. Push only to `fork` (vdirienzo/solidcraft). **Never push to `origin`.**
- Target dir `CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-9223` (the
  engine is already built there; reuse it). `nice -n 19`, `--profile ci`.
- One heavy build at a time: take the token with
  `bash ~/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600 --owner issue-9223`
  and release it with `--heavy --release` when you are done. Another slot (the #21119 fix) takes
  the same token: wait for it.
- `/tmp` is a tmpfs of 7.7 GB; if a build fails with "No space left on device", check `df /tmp`.

## What is already in the worktree

`crates/engine/src/computed_commands_tests.rs` has two new items, UNCOMMITTED:

- `fn rolled_editor() -> (Session, Session, Session)` — a design with three boxes, the user's own
  `timeline.roll_to` to the middle and back to the end (each roll is an undoable step), then the
  editor's temporary rollback the way the window makes it (the history is set aside, the timeline
  is rolled to the middle, the history is put back). It returns `(session, source, original)` the
  same way the area's helper `extrusion_editor()` does.
- `#[test] fn a_users_own_rollback_step_survives_an_editors_cancel()` — adds a parameter while the
  editor is open, cancels the editor, undoes twice, and asserts that the second undo returns the
  design to the position the user rolled to (`session.doc.marker == Some(2)`), not to the end.

A backup of that patch is at `/tmp/opencode/23672-red-test.patch` (a copy, in case the worktree is
disturbed).

## The bug (verified by the orchestrator against the code)

`crates/engine/src/lib.rs`:

```rust
fn restore_editor_history(&mut self, source: &Arc<Document>, original: &Arc<Document>) {
    let pinned = source.params.len().min(original.params.len());
    let rolled = if source.params.len() > pinned { /* source without the gained params */ } else { source.clone() };
    for snapshot in self.undo.iter_mut().chain(&mut self.redo) {
        if is_editor_rollback(&snapshot.doc, &rolled) {
            snapshot.doc = restored_editor_document(original, &snapshot.doc);
        }
    }
}
```

`is_editor_rollback` compares **by content** (the snapshot's params must start with the rolled
design's params, and the rest of the design must be equal). A snapshot the USER made with an
explicit `timeline.roll_to` before the editor opened holds a design with the same content as the
editor's temporary rollback, so it matches and is rewritten into "the design as it was when the
editor was opened" — a design whose marker is at the end. The user's own undo step is then
corrupted: undoing returns to the end instead of to the position the user rolled to.

The rewrite exists for a good reason and must stay: the steps the **editor session itself**
recorded (the visibility change taken while the editor was open) hold the editor's rolled design,
and they must keep the parameter the design gained meanwhile (#9223).

**The invariant:** the rewrite touches only the snapshots the editor session recorded. A snapshot
the user made before the editor opened is left exactly as it is.

## The lead (measure it, do not trust it blindly)

The editor session is a **UI** concept, and the live session's history is what the rewrite walks:

- `crates/ui-egui/src/feature_edit.rs`, `prepare_feature_edit`: `let source = self.session.scratch();`
  — a scratch of the live session **at the moment the editor opens**; it carries the live history
  (`Session::scratch` clones `undo`/`redo`). Then the editor's temporary rollback is computed on
  further scratches and the live session does `restore_editor(&pending.source, restore)`.
- The Cancel path calls `self.session.restore_editor(&source, original)` with those same two
  sessions.

So `source.undo.len()` is the length of the live history **when the editor opened**, and every step
recorded by the editor session sits at an index at or after that boundary. The steps the user made
before the editor opened sit below it. That is the natural boundary for the rewrite — but **verify
it against the code**: read `Session::scratch`, `restore_editor`, `compute_editor_commands` (the
OK path calls `restore_editor_history` too, at `crates/engine/src/lib.rs:4247`) and how the undo
and redo vectors are pushed and trimmed (`MAX_UNDO` removes the oldest step, so an index is not a
stable identity — if you use indices, say how you handle that).

If the boundary turns out not to be available where you need it, the alternative the finding names
is to **mark** the snapshots the editor session recorded (a tag on the snapshot) instead of matching
them by content. Choose what the code supports, and say in your report which one you used and why.

Two things must keep working:
- the editor session's own steps keep the parameter the design gained (the branch's three tests:
  `cancelling_after_a_parameter_was_added_keeps_the_parameter`,
  `undoing_a_visibility_change_keeps_the_parameter_the_design_gained`,
  `a_parameter_added_while_the_editor_is_open_keeps_the_designs_poses`);
- the matching by pointer (`Arc::ptr_eq`, the editor's own document) keeps working.

## The order of the work

1. **Run the RED test first** and show it failing:
   `nice -n 19 cargo test --profile ci -p solidcraft-engine --lib -- a_users_own_rollback_step_survives_an_editors_cancel`
   If it does NOT fail, the sequence does not reproduce as described: say so in your report with
   what you measured, and write the test that does show the corruption. A measurement beats a guess.
2. Fix the code.
3. Re-run the RED test (green), then the whole area module:
   `nice -n 19 cargo test --profile ci -p solidcraft-engine --lib -- computed_commands`
   and the branch's other tests, then the guard tests that refuse a stale design.
4. `nice -n 19 cargo clippy --profile ci -p solidcraft-engine --all-targets -- -D warnings` and
   `nice -n 19 cargo fmt --all -- --check` (the CI failed on the last push because of rustfmt:
   `max_width = 150` and `use_small_heuristics = "Max"` in `rustfmt.toml`).
5. **Commit early and push early**: commit the test and the fix as soon as the gate is green, and
   push with `git push fork HEAD:fix-9223-cancel-undo`. If your session dies, the work is in the
   fork. Write your findings to `/tmp/opencode/findings-23672-coderabbit.md` **as you go**, not
   at the end: a previous agent died before writing anything and only the worktree survived.
6. The engine suite has 17 pre-existing failures on this machine (missing fonts, SMLib
   tolerances); they fail on the unmodified `main` too and are not yours.

## Your last message

One JSON object and nothing else:

```json
{"verdict": "ready|blocked", "head": "<sha>", "pr": 23672,
 "red": "<the RED test and what it printed before the fix>",
 "green": "<the GREEN result and what it printed after the fix>",
 "how": "<how you told the editor session's steps from the user's, in one or two sentences>",
 "kept": "<the three tests of the branch and their numbers>",
 "gate": "<the gate commands and their result>",
 "blocked": "<what blocks you, or empty>"}
```
