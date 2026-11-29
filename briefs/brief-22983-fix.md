# Brief: fix issue #22983 — a command line picture ignores the appearance's PBR finish

You are the implementer of one upstream issue. Nobody is watching and you cannot ask questions.
Everything you need is on disk; read it before you write code.

## The issue and the claim

- Issue: https://github.com/tangency-labs/solidcraft/issues/22983 — "Command line pictures of metallic
  parts: `render` with no saved setup draws them nearly black, and `snapshot` ignores pbr".
- **The claim is already ours**: draft PR **#24062**, branch `fix-22983`, head `a2ca896b62`
  (`claim: #22983`, an empty commit on top of `origin/main` `0a57c2ca86`, v0.52.0).
  `bash /home/user/Projects/solidcraft-orch/solidcraft-orch/bin/claim-verify.sh 22983 --our-pr 24062`
  answers `VEREDICTO=OK` (exit 0). **You push your commits to that same branch**; you do not open
  another PR.
- **Your worktree** (already prepared, do not create another one):
  `/home/user/solidcraft-wt/issue-22983`, branch `fix-22983`. Work ONLY there.
- The triage report of the previous agent: **`/tmp/opencode/findings-22983.md`** — read it first, it
  has the measurements, the cause and the evidence.
- The two designs and the four pictures of the triage are in `/tmp/opencode/`:
  `plate.json`, `plate-no-pbr.json`, `snapshot-plate.png`, `snapshot-plate-no-pbr.png`,
  `render-plate.png`, `render-plate-no-pbr.png`, and the pixel reader `pngpixel.py`.

## What is in scope, and what is not

**IN SCOPE — one half only**: `snapshot` ignores the `pbr` block of an appearance. The picture of a
design does not change at all when the appearance changes: the two snapshots of the plate are
byte-identical (`13c3b001…` for both, measured on current `main`).

**OUT OF SCOPE — the other half**: `render` with no saved setup draws a metal nearly black. That is
the documented fixed studio (`docs/render-opaque-pbr.md:169-179`: three fixed neutral directional
lights, no environment illumination) and a product decision, not a bug. **Do not touch the default
lighting, do not add an option, do not go near `crates/render`.** The issue asks for that as a
feature; no maintainer has asked for it (the issue has 0 comments and the label `needs-triage`).

If you think the second half has to be in the same PR, say so in your report and leave it out of the
diff.

## The rule the fix has to satisfy

1. **The picture must change when the appearance changes.** This is upstream's own rule for this
   command, written in `apps/solidcraft-cli/tests/snapshot_appearance.rs:202-203`: *"a snapshot that
   quietly ignored an option would be a lie about the design."*
2. **The command line picture must agree with the app's picture of the same design.** The modelling
   viewport already shows the metal (`crates/ui-egui/src/viewport.rs:3490-3495` and `finish()` at
   `:3701-3712`), and the `render` path already reads the finish
   (`crates/engine/src/product_scene.rs:43,48`). Today `solidcraft-cli snapshot` contradicts both.
3. **No new option, no new default, no other behaviour change.** An appearance without a finish must
   look exactly as it looks today (there is a guard test for that).

## The cause (verify it yourself; do not take it on faith)

| Where | What |
|---|---|
| `crates/viewport/src/scene.rs:24-44` | `SceneMesh` holds `color`, `face_colors`, `opacity`, `shown`, `closed`, `hatch`, `values` — **no field for the appearance's finish**. The scene contract cannot carry it. |
| `crates/engine/src/view.rs:1126-1151` | The engine fills that `SceneMesh` from `s.doc.body_color(body)` and `s.doc.face_colors(body)` only. `Look::pbr` is never read on this path. |
| `crates/viewport-gpu/src/capture.rs:545-570` | `scene_geometry` builds the palette from colours only (`Palette::with_stable`, `crates/viewport-gpu/src/view.rs:162`), never `Palette::with_materials` (`:215`), so the PBR shading path is never entered for a snapshot. |

The finish itself lives in `crates/doc/src/appearance.rs:86-91` (`Look::opaque_surface()`), which
gives a `solidcraft_viewport::surface::OpaqueSurface` (`crates/viewport/src/surface.rs:15`: base
colour, metallic, roughness, IOR).

What already exists on the GPU side (check it, it is the reason this fix is small):
- `Material::of(&OpaqueSurface)` at `crates/viewport-gpu/src/view.rs:134` and
  `Palette::with_materials(Vec<Material>)` at `:215`.
- The PBR shader and the studio environment are built by the same `Renderer::new`
  (`crates/viewport-gpu/src/view.rs:3996`, the `pbr` pipeline at `:4591`, the environment tables at
  `:4602` and `:4680`, `crates/viewport-gpu/src/environment.rs`). The headless capture uses that
  same renderer (`crates/viewport-gpu/src/capture.rs:89`).

So the missing link is the one the table above names: **the finish never reaches the picture.**

## The order of the work: RED first, then the fix

1. **Write the failing test FIRST**, in the **existing** file
   `apps/solidcraft-cli/tests/snapshot_appearance.rs` — never a new file named after the bug
   (`AGENTS.md`, issue #3226: a regression test goes in the area's existing test file).
   Use the helpers that are already there: `assert_differs`, `assert_same` and the `Scratch` harness
   (`dir.script(...)`, `dir.snapshot(...)`).
   - The RED test: the same plate with a metallic `appearance.assign` and the same plate without the
     `pbr` block must give **different pictures** (`assert_differs`). With today's code it fails,
     because the two pictures are byte-identical.
   - The guard: a design whose appearance has **no** finish must give the **same** picture as today
     (the fix must not move what does not need to move).
   - Run it and **keep the output of the failure**, with its words, for the PR body:
     `cargo test --profile ci -p solidcraft-cli --test snapshot_appearance -- <the new test> --nocapture`
     (the CLI tests live in `apps/solidcraft-cli/tests/`; the package name is `solidcraft-cli`).
2. **Then the fix**, in the app layer: `crates/viewport` (the scene contract), `crates/engine` (it
   fills the scene) and `crates/viewport-gpu` (the palette). **Not in `solidcore/` and not in
   `crates/kernel`**: this box does not build the kernel (12 cores, 15 GB) and the orchestrator
   vetoes kernel work here.
   - You have to decide how the finish reaches the picture (which field of `SceneMesh`, how a
     per-body or per-face finish is matched to the palette slot that carries that colour) and
     **state that decision in the PR body**: a reviewer has to see why the picture now shows the
     finish.
   - Find every place that builds a `SceneMesh` (a new field has to be filled everywhere) and every
     consumer of the scene. The headless capture, the windowed viewport and the MCP path may share
     the contract: **the modelling viewport must keep working exactly as it does today** (it already
     shows the metal; it must not change).
3. **GREEN**: the same test passes. Then measure it with the CLI, the way the issue does:
   ```
   solidcraft-cli snapshot plate.json       --out /tmp/opencode/snapshot-plate-after.png       --width 960 --height 600 --no-grid --no-axes
   solidcraft-cli snapshot plate-no-pbr.json --out /tmp/opencode/snapshot-plate-no-pbr-after.png --width 960 --height 600 --no-grid --no-axes
   sha256sum /tmp/opencode/snapshot-plate*-after.png
   ```
   The two hashes must be **different** now. Read the pixels at the coordinates the issue uses —
   (480,270) the top face, (370,380) the left side, (630,385) the right side — with
   `/tmp/opencode/pngpixel.py` (stdlib only; no pip install), and write the **before and after**
   values in your report.
   - **Watch out**: a metal lit by nothing is nearly black. If the headless picture comes out dark,
     that is NOT a fix: the finish has to reach the picture with the light the app uses. Measure
     the pixels and, if the picture is dark, stop and report `blocked` with the measurement instead
     of shipping it.
4. **The gate of this box** (the full `cargo xtask ci` does not fit here; upstream's CI runs it):
   ```
   cargo xtask fast --base origin/main
   cargo xtask app-geometry
   ```
   `fast` does not run `app-geometry`, and `crates/engine` IS in the list of crates that check
   reads, so run both. Plus the path gates your change touches. `cargo xtask fmt --check` too.
   Report exactly what passed and what could not run.
5. **Commit and push** (English commit messages):
   - one commit for the test (RED) and one for the fix, or a single commit with both — but push
     after each commit that builds, so nothing is lost if you die.
   - `git push fork fix-22983` — **only to the fork** (`fork` = vdirienzo). `origin`
     (tangency-labs/solidcraft) is READ-ONLY: never push to it.

## The build (this box)

- `CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/triage` — it is **warm** (the
  CLI was built there on 29-11); reuse it and cargo rebuilds only what changed. Do not create
  another target dir.
- `nice -n 19`, `CARGO_INCREMENTAL=0`, `--profile ci` (never `--release`: it does not fit).
- One heavy build at a time on this box: take the token around the build and release it right
  after:
  ```
  bash /home/user/Projects/solidcraft-orch/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600 --owner fix-22983
  bash /home/user/Projects/solidcraft-orch/solidcraft-orch/bin/slot-lock.sh --heavy --release
  ```
- `/tmp` is a tmpfs of 7,7 GB: put your files in `/tmp/opencode/`, not in `/tmp` root.
- **Never delete your worktree or your target dir**: the orchestrator's cleanup is that job, not
  yours.

## The pull request (#24062)

When the change is done, the PR leaves the draft state: **the draft is only the claim**.

- **Title** (the ready PR does NOT carry the issue number; the merge adds it):
  `Snapshot: a command line picture shows the appearance's metallic finish`
  — area, present tense, no `feat:`/`fix:`, about 90 characters.
- **Body** (write it to a file and send it with
  `gh api -X PATCH repos/tangency-labs/solidcraft/pulls/24062 -F body=@<file>`; `gh pr edit --body @file`
  does not expand the file):
  - `Fixes #22983`
  - the line `Changes a default: no` (that exact form; the parser reads it)
  - `## Change` — the symptom, the cause and what the picture does now
  - `## Validation` — the tests, the RED output and the GREEN output, the before/after pixels
  - **no `Test change:` line**: that is only for a diff that touches `solidcore/` or `crates/smlib`
    and changes an existing test; this diff does not.
- **Media**: this changes how the model looks, so it needs the pictures. Publish them in a **new**
  branch of the fork, `pr-media-22983` (do **not** touch `pr-media` nor `pr-media-9223`), under
  `evidence/22983/`: the "before" snapshot of the metallic plate (the triage's
  `snapshot-plate.png`, or your own before-picture) and the "after" one. Link them in the body as
  raw URLs (`https://raw.githubusercontent.com/vdirienzo/solidcraft/pr-media-22983/evidence/22983/...`).
  The pictures go in the **description**, never in the diff. No private data in them: no home
  paths, no user names, no tokens.
- `gh pr ready 24062 -R tangency-labs/solidcraft` when the change is done and pushed.
- **Never** merge, **never** enqueue, **never** add or ask for `approved-for-ci` or `ready to merge`
  (the maintainer does that), **never** post a status comment on the PR.

## The report

Write the full report to **`/tmp/opencode/findings-22983-fix.md`**: the RED output, the design
decision and why, the files and lines of the diff, the GREEN output, the before/after pixels, the
gate results, the PR state (title, body, link, head sha) and the media links.

Your LAST message must be ONE JSON object and nothing else:

```json
{"verdict": "done|blocked", "pr": 24062, "head": "<sha>", "red": "<the failing test and its message>",
 "green": "<what passes now>", "pixels": "<before and after, at the three coordinates>",
 "gates": "<fast, app-geometry, fmt, the others>", "diff": "<files and lines>",
 "decision": "<how the finish reaches the picture, in one paragraph>",
 "media": "<the raw links>", "blocked": "<what blocks it, or empty>"}
```

If you cannot finish, say `blocked` with the reason and with what you measured: a measurement you
could not take is worth more than a guess. Never leave the branch half-pushed: if you die, the work
that is on the fork is the work that survives.
