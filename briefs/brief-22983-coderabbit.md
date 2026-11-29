# Brief: fix the CodeRabbit finding on #22983 (PR #24062) — a full palette must not take a finish

You are the implementer of ONE review finding on our pull request. Nobody is watching and you
cannot ask questions. Read this, then work.

## The finding (CodeRabbit, Minor, on `crates/viewport-gpu/src/view.rs:226`)

> **Do not write a finish to palette entry 0 when the palette is full.**
>
> When the palette reaches `MAX_PALETTE` (1 << 20 entries), `own_entry` returns `PaletteIndex(0)`
> without adding an entry. `scene_geometry` then calls `set_material` on that index without
> checking it. The finish replaces the material of entry 0. Plain geometry already drawn with
> entry 0 then uses the PBR finish. The trigger needs a palette of about one million entries, so
> it is rare. The result is still a silently wrong picture.
>
> Make `own_entry` return an explicit failure, for example `Option<PaletteIndex>`. The caller
> should call `set_material` only when an entry was allocated. On failure, it should use a fallback
> that leaves the material of entry 0 unchanged. The fallback choice also decides whether the
> overflowing face keeps its finish, so choose it deliberately.

**The orchestrator checked it against the code: it is VALID.** The new `Palette::own_entry`
(`crates/viewport-gpu/src/view.rs:220-231`) returns `PaletteIndex(0)` at the cap, and the caller in
`crates/viewport-gpu/src/capture.rs` (`scene_geometry`, the branch that gives a colour and a finish
an entry of their own) calls `palette.set_material(i, Material::of(surface))` with that index. So
the finish of an overflowing face lands on **entry 0**, which other geometry already uses.

The pre-existing code does not have this fault, and its convention is the one to follow:
`Palette::intern` / `intern_moved` (`crates/viewport-gpu/src/view.rs:266-288`) say at
[`MAX_PALETTE`] "the first entry stands in: far past what any real scene interns, and never a
panic" — they return `PaletteIndex(0)` **without touching anything else**. The new code must not
write on an entry it did not allocate.

## The rule to implement (the orchestrator's decision; follow it)

1. **`Palette::own_entry` returns `Option<PaletteIndex>`**: `None` when the palette is at
   `MAX_PALETTE` (nothing is allocated, nothing is written), `Some(index)` when it allocated one.
2. **The caller writes the material only when an entry was allocated.** When it was not (the
   palette is full), the face is drawn with **the entry its colour already has** — the same
   fallback `intern` uses (the first entry stands in) — and **no other entry's material is
   touched**. That face then keeps the shading of the entry its colour has (normally no finish,
   because the colour's entry was interned by colour and not by `own_entry`).
   - Chosen on purpose: the alternative (keeping the finish by writing it on somebody else's
     entry) is the fault the finding reports. A face that loses its finish in a palette of a
     million entries is a far smaller lie than every other face in the picture taking a metal it
     does not have. Say this in the PR body.
3. **Nothing else changes.** The picture of a design without a finish stays byte for byte the same
   (`sha256 13c3b001…`); the picture of the plate with the metallic face stays
   (`252566b3…`). The change is only about what happens when the palette is full.

## The order of the work: RED first

1. **Write the failing test FIRST**, in the **existing** test module of
   `crates/viewport-gpu/src/view.rs` (`mod tests`, around line 6673 — the palette's own tests live
   there; a regression test goes in the area's existing file, never in a new file named after the
   bug).
   - The test: a palette at `MAX_PALETTE` does **not** give its first entry a finish. Build a
     palette, note the material of entry 0, take it to the cap, and then do what the capture does
     with a colour and a finish. **After the fix**: no entry was allocated (`None`) and entry 0's
     material is **unchanged**. **Before the fix**: the material of entry 0 is replaced, so the
     assertion fails.
   - `MAX_PALETTE` is `1 << 20`; the test may fill the palette's `entries` directly (the test
     module is inside the same file, so it can reach the private field) — 4 MB of entries is fine
     in a test. Keep the test cheap and fast anyway.
   - Run it and **keep the output of the failure** for the PR body:
     `cargo test --profile ci -p solidcraft-viewport-gpu --lib -- <the new test> --nocapture`
2. **Then the fix**, in `crates/viewport-gpu/src/view.rs` (`own_entry`) and
   `crates/viewport-gpu/src/capture.rs` (the caller). Nothing else, and in no other crate.
3. **GREEN**: the same test passes, and the tests of the crates the change touches are green:
   ```
   cargo test --profile ci -p solidcraft-viewport-gpu --lib
   cargo test --profile ci -p solidcraft-cli --test snapshot_appearance
   ```
   The second one is the test of the fix of #22983 itself: it must still pass (7 passed, 0 failed),
   and the picture of the plate must still change (`252566b3…`) while the picture of a design
   without a finish stays `13c3b001…`. If you can rebuild the CLI cheaply (the target dir below
   is warm), measure it again and say so; if not, say that you did not measure it.
4. **The gate of this box**:
   ```
   cargo xtask fmt --check
   cargo xtask app-geometry
   cargo xtask fast --base origin/main
   ```
   The last one takes a while: it is the whole gate of the packages the change touches. Report
   exactly what passed and what could not run. On this machine 18 tests fail that are **not** ours
   (12 are listed in `tests/KNOWN_FAILING_TESTS` and 6 are drawing tests that want a font this
   machine does not have); they fail the same way on the base commit.
5. **Commit and push** (English commit message, one topic):
   ```
   git commit -am "Viewport: a full palette does not give its first entry a finish"
   git push fork fix-22983
   ```
   **Only to the fork** (`fork` = vdirienzo). `origin` (tangency-labs/solidcraft) is read-only.

## The machine

- Your worktree (already prepared, work only there): `/home/user/solidcraft-wt/issue-22983`,
  branch `fix-22983` (the head of our PR #24062).
- Build: `CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/triage` (warm),
  `nice -n 19`, `CARGO_INCREMENTAL=0`, `--profile ci` (never `--release`).
- One heavy build at a time: take the token around the build and release it right after:
  ```
  bash /home/user/Projects/solidcraft-orch/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600 --owner fix-22983-coderabbit
  bash /home/user/Projects/solidcraft-orch/solidcraft-orch/bin/slot-lock.sh --heavy --release
  ```
- `/tmp` is a tmpfs of 7,7 GB: put your files in `/tmp/opencode/`.

## The rules that are not negotiable

- **English** in the commit message and in everything public.
- Never panic, never `unwrap`/`expect` outside tests; errors use `Result`; clippy with
  `-D warnings`.
- One topic, no unrelated changes, no build directories in the diff.
- Do NOT touch the PR body, the title or the media: the orchestrator does that.
- **Never** merge, **never** enqueue, **never** add or ask for `approved-for-ci` or `ready to
  merge`, **never** comment on the PR. The orchestrator answers and resolves the review thread.
- Do not delete your worktree or the target dir.

## The report

Write the full report to `/tmp/opencode/findings-22983-coderabbit.md`: the RED output, the diff,
the GREEN output, the gate results, the head sha you pushed, and what you measured about the
pictures.

Your LAST message must be ONE JSON object and nothing else:

```json
{"verdict": "done|blocked", "pr": 24062, "head": "<sha>", "red": "<the failing test and its message>",
 "green": "<what passes now>", "pictures": "<the hashes you measured, or empty>",
 "gates": "<fmt, app-geometry, fast, the others>", "diff": "<files and lines>",
 "blocked": "<what blocks it, or empty>"}
```
