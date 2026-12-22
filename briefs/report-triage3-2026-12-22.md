# Triage report round 3 — 2026-12-22

## 0. Outcome

**No candidate passes every check.** The verdict for all 14 is `soltar`. The closest one is
**#36986** (Convert to Sheet Metal refusal on a plain plate); the second closest is **#36913**
(Patch loop indices after deleting a 3D-sketch loop). Both are described below with what blocks
them.

Everything in this report was read at `origin/main` = `a48f9c97b7d003444c2c71e7418c054541e066ca`.
Nothing was built, tested, committed or written to GitHub. The full list of open pull requests
(1765, `--limit 3000`) was written once to `/tmp/opencode/open-prs3.json` and filtered there.
The claim guard was run just before reporting for #36986 (rc 0) and #36913 (rc 3).

## 1. Contract of `triage.md`, for the closest candidate (#36986)

```
issue: 36986
titulo: CONVERT TO SHEET METAL: the panel from the face at (47.000, 22.500, 1.500), the panel from the face at (-47.000, 22.500, 1.500), the panel from the face at (-47.000, -22.500, 1.500) and the panel…
area: sheet metal / crates/doc/src/sheet_surface_convert.rs (labels: bug, area:render, needs-triage, needs-screenshot; area:render is a mislabel)
esfuerzo: 3 if it were changed (behaviour change in read_surfaces + existing refusal tests to change)
repro disponible: sí — the issue's steps (sketch rectangle 94 × 45, extrude 3 mm, sheet.convert body), and the existing test a_plate_converted_whole_is_refused_pointing_to_recognize
PR en conflicto: 16 open PRs touch crates/doc/src/sheet_surface_convert.rs, notably #34909 "Convert to Sheet Metal: a body that is sheet metal already is recognized at its own thickness instead of refused", whose hunk is in the same read_surfaces function; 3 open PRs touch crates/engine/src/cmd/sheet_surface_convert_tests.rs (#34909, #35454, #36425)
PR que lo reclama: ninguno
claim-guard: 0 — "the issue #36986 can be claimed (our open PRs of the loop: 0/10)"
veredicto: soltar
motivo: check (d) (16 open PRs touch the file, #34909 the same function and tests) and the refusal is deliberate, tested behaviour (#22938), so the requested change is a behaviour decision and has to flip existing tests.
```

Checks (a)–(e) for #36986: **a)** open, labels `bug, area:render, needs-triage, needs-screenshot`;
none of the excluded labels in `config.env` (`in progress, kernel-paused, status:decision,
needs-info, area:kernel`), 1 comment (the needs-screenshot bot; the image is already embedded in
the body), no "Duplicate of", no "Cluster note", no maintainer decision. **b)** still open, not
`in progress`; `claim-guard.sh 36986` → `0`. **c)** reproducible by command (and by the existing
unit test). **d)** fails: see §6.2. **e)** the cause is located (§2); it is in `crates/doc` (not a
vetoed kernel crate), but the test build needs the engine/kernel (§3).

## 2. The cause (#36986)

`crates/doc/src/sheet_surface_convert.rs:read_surfaces` (function starts at line 1341), lines
**2997–3023**, with the decision at **3014**:

```rust
    let gone: Vec<usize> = development
        .panels
        .iter()
        .enumerate()
        .filter(|(i, flat)| planar(*i) && flat.as_ref().is_some_and(|f| f.region.outer.signed_area() <= 0.0))
        .map(|(i, _)| i)
        .collect();
...
        // A body that is sheet metal already, as a plate (#22938), is Recognize's: said first,
        // with the thickness Recognize reads.
        let advice = match (!recognizing).then(|| measure_sheet_body(mb, None, &[], to_world)) {
            Some(Ok(m)) => format!(
                "The body is sheet metal {:.3} mm thick already: Recognize it instead, or skip those faces{names}, or use a thinner rule",
                m.thickness
            ),
            _ => format!("Skip those faces{names}, or use a thinner rule"),
        };
        return err(format!(
            "{list}: the rips round each leave it no material, the rule's {t:.3} mm mitred in from its edges past each other. {advice}"
        ));
```

A 3 mm plate converted whole has four 3 mm-high side faces; each is narrower than the default
rule's 2.5 mm mitre taken in from both its long edges, so each side panel's developed outline has
`signed_area() <= 0`, it is collected in `gone`, `recognizing` is false for `sheet.convert`, and
the refusal at 3021 prints the advisory. The fix the issue asks for (make the conversion succeed,
i.e. recognize the plate) is **not a bug fix in a few lines**: it is the behaviour introduced for
#22938 and asserted by existing tests.

## 3. The regression test (#36986)

- **Where:** `crates/engine/src/cmd/sheet_surface_convert_tests.rs` — included as
  `cmd::sheet::convert_tests::surfaces` via `#[path = "sheet_surface_convert_tests.rs"] mod
  surfaces;` at `crates/engine/src/cmd/sheet_convert_tests.rs:2090`, itself `mod convert_tests` in
  `crates/engine/src/cmd/sheet.rs:3053`. The existing tests that already pin the current behaviour
  are `a_whole_thin_block_under_a_thick_rule_is_refused_naming_its_sides` (line 436) and
  `a_plate_converted_whole_is_refused_pointing_to_recognize` (line 449, a 199 × 85 × 2 plate
  under the default 2.5 rule). A new test for the requested behaviour would contradict them; the
  existing test must be changed instead.
- **What it asserts:** the refusal names the four side faces, contains `leave it no material`
  and `The body is sheet metal 2.000 mm thick already: Recognize it instead`, and leaves
  `surface_sheets` empty.
- **Command:** `cargo test -p solidcraft-engine --lib cmd::sheet::convert_tests::surfaces::a_plate_converted_whole_is_refused_pointing_to_recognize`
  (the loop's gate would run `cargo nextest run -p solidcraft-engine -E 'test(a_plate_converted_whole_is_refused_pointing_to_recognize)'`).
- **Packages that command compiles:** `solidcraft-engine` and its whole dependency tree:
  `solidcraft-doc`, `solidcraft-io`, `solidcraft-kernel` (`crates/kernel`) with the default
  `solidcore` feature, which pulls `crates/kernel-solidcore` and `solidcore/`: **both kernel and
  solidcore crates this box cannot build**. With `--no-default-features` the kernel is the stub
  and cannot evaluate the sheet conversion. The doc-only route
  (`cargo test -p solidcraft-doc --lib ...`) also defaults to `solidcore` in
  `crates/doc/Cargo.toml`, so it is not affordable here either. **Not run** (read-only task).

## 4. Is the change visible in the UI? (#36986)

Yes: the Convert to Sheet Metal dialog either refuses with this error or converts/recognizes the
plate. A PR would need before/after screenshots. Note the issue carries `needs-screenshot` (the
bot comment asks for a screenshot although one is embedded) and a mislabeled `area:render`.

## 5. Message catalogs under `assets/locales/` (#36986)

No. The refusal and its advisory are assembled in
`crates/doc/src/sheet_surface_convert.rs:read_surfaces:3014-3023`; no locale key is involved, so
no `assets/locales/` file is touched.

## 6. What could make it bigger than it looks (#36986)

1. **It changes deliberate, tested behaviour.** Two existing tests in
   `crates/engine/src/cmd/sheet_surface_convert_tests.rs` (lines 436 and 449) assert the refusal;
   the issue's expected `sheet.convert` success on a plate is the #22938 design and would need a
   maintainer decision and test rewrites.
2. **Check (d): open PRs already own this code.** 16 open PRs touch
   `crates/doc/src/sheet_surface_convert.rs`, and #34909 ("Convert to Sheet Metal: a body that is
   sheet metal already is recognized at its own thickness instead of refused") edits
   `read_surfaces` starting at line 2974 and also edits
   `crates/engine/src/cmd/sheet_surface_convert_tests.rs`; #35454 and #36425 also edit the test
   file. The property is also a sheet-metal recognizer decision shared with `sheet.recognize` and
   the UI dialog's default advice.
3. **Test build** (§3): the engine tests require the real kernel + solidcore, not buildable on
   this box.

## 7. Rejected candidates, one line each

1. **#36795** (Image Relief: orange preview tint hides the picture) — the Image Relief feature is
   not on `origin/main`; it exists only in the open PR #31369, which this issue depends on, and
   the reporter's comment says the fix "follows once #31369 is merged". Dropped.
2. **#36934** (Split Body, Keep One Piece: no Piece to Keep list and no highlight) — not
   reproduced (no design, Windows, history marker rolled back), no reproducible trigger, cause
   not found, and `crates/ui-egui/src/dialogs_split_trim.rs` is touched by the open PR #36047
   (check d). Dropped.
3. **#36883** (Convert Mesh, Reconstruct: UVEdge/UVEdge Gap) — the failure is SMLib's check on the
   reconstructed B-rep; the cause is in the vetoed `crates/smlib` / kernel-solidcore area, which
   this box cannot build. Dropped.
4. **#36900** (macOS: nothing in the 3D view can be selected until reopen) — not reproduced, needs
   a Mac GUI with pan/zoom, no cause or headless repro. Dropped.
5. **#36901** (Linux Intel Iris Plus: GPU tessellation flicker; `SOLIDCRAFT_CPU_TESS=1` stops it)
   — `area:render` (paused area per `triage.md`) and hardware/driver-specific, not reproducible
   headlessly. Dropped.
6. **#36986** (Convert to Sheet Metal refusal on a plate) — closest; dropped: check (d) (16 open
   PRs touch the file, #34909 in the same function and tests), and the refusal is deliberate
   tested behaviour (#22938), so the fix is a behaviour decision changing existing tests.
7. **#36957** (Sketch groups: text on a circle stays at the top when its group turns) — groups of
   text do not exist on `origin/main`: it depends on the open PR #34554 (`crates/sketch/src/group.rs:327`
   still refuses "groups of text"); not reproducible before that PR merges. Dropped.
8. **#36878** (Parameters: each added number parameter costs more the more the design holds) —
   performance issue; cause not profiled (probably the per-command undo copy of the whole
   document, architecture), 16 open PRs touch `crates/doc/src/params.rs` including the related
   #36293, and a timing-based regression test is not a small deterministic test. Dropped.
9. **#36839** (Surface Blend: G2/G3 blend from a sheet trimmed at a spline knot) — the issue
   points at `Support::station` in `crates/kernel-solidcore/src/bridge.rs`; geometry maths in the
   vetoed kernel-solidcore/solidcore area. Dropped.
10. **#36969** (Thicken: Ruled Surface strip with round corners refused) — `SMLib thicken: result
    is not a closed solid`; kernel/SMLib sheet-solid geometry, not traced in Rust app code and in
    the vetoed kernel area. Dropped.
11. **#36950** (Surface Trim: cylinder wall cut by a slanting plane cannot be measured) — SMLib
    face-point classification (`solidcore: smlib_brep_face_points`), vetoed solidcore/smlib area,
    number-dependent. Dropped.
12. **#36941** (Extend: straight edge of a half disc patch refused) — cause is explicitly
    `solidcore/crates/solidcore-kernel/src/topology/brep/trim_extend.rs:551`
    ("not supported yet: an outer loop of two edges"); vetoed solidcore kernel area. Dropped.
13. **#36913** (Patch: deleting a 3D-sketch loop moves the patch to another loop) — exact CLI
    repro and cause located, but claimed by the open PR #36889 (`claim-guard.sh 36913` → 3,
    "Patch dialog: editing a Patch and pressing OK keeps the loops and profiles it was made on");
    the fix needs saving loop curve membership in `FeatureKind::Patch` (feature data/format
    change, `crates/doc/src/eval_surface.rs:133` and `crates/doc/src/eval.rs:37743`; 241 open PRs
    touch `eval.rs`), not a few lines. Dropped.
14. **#36968** (Surface Trim: two keep points silently drop a corner face on a large sheet) —
    likely cause in `crates/kernel-solidcore/src/surface_trim.rs` (vetoed), and the issue says a
    fix "needs a result version". Dropped.

## The two closest, with what blocks them

- **#36986** (Convert to Sheet Metal refusal on a 3 mm plate). Cause located at
  `crates/doc/src/sheet_surface_convert.rs:read_surfaces:2997`/`:3014`, exact headless repro,
  claimable (`claim-guard` 0). Blocked by: check (d) — 16 open PRs touch the file, including
  #34909 whose patch is in the same `read_surfaces` function and the same test file; and the
  refusal is deliberate, tested behaviour (#22938, tests at
  `sheet_surface_convert_tests.rs:436,449`), so "making it succeed" is a maintainer behaviour
  decision, not a few-line bug fix. The test build also compiles engine + kernel + solidcore,
  which this box cannot build.
- **#36913** (Patch: deleting a loop of a 3D sketch moves the Patch). Exact CLI repro; cause at
  `crates/doc/src/eval_surface.rs:eval:133` (`ss.profiles_3d.get(i)`), with `profiles_3d`
  recomputed from the edited sketch at `crates/doc/src/eval.rs:37743` and the stored indices in
  `FeatureKind::Patch` at `crates/doc/src/document.rs:3915`. Blocked by: the claim — open PR
  #36889 holds it (`claim-guard` 3) — and the fix is a feature-data/format change (save the
  curves of each loop with the Patch), with `eval.rs` touched by 241 open PRs; not a few lines.

## Evidence kept on disk

- `/tmp/opencode/open-prs3.json` — the 1765 open PRs with their files.
- `/tmp/opencode/triage3/issue-*.json` — the 14 candidate issues with labels, bodies and comments.
- `/tmp/opencode/triage3/guard-36913.txt` — the claim-guard result for #36913 (rc 3).
