# Brief: fix #18817 — the tangent constraint's badge must sit on the point where the curves touch

**Issue:** #18817 — "Hiển thị ràng buộc đang không đúng vị trí và thừa" (the constraint glyphs are
shown in the wrong place, and there are too many of them). Labels: `bug`, `area:sketch`,
`needs-triage`. Opened 2026-11-18 by `cong363`.
**PR:** **#24315** (draft, against `tangency-labs/solidcraft`, branch `fix-18817`, head
`vdirienzo:fix-18817`, base `main`) — https://github.com/tangency-labs/solidcraft/pull/24315
(the claim was verified ours: `bin/claim-verify.sh 18817 --our-pr 24315` → `VEREDICTO=OK`, exit 0)
**Worktree:** `/home/user/solidcraft-wt/issue-18817` (branch `fix-18817`, based on `origin/main`
`faf2694db2`)
**Target dir:** `bash /home/user/Projects/solidcraft-orch/solidcraft-orch/bin/slot-target-dir.sh --slot 18817`
→ `/home/user/.local/share/solidcraft-orch/targets/slot-18817` (cold). A **warm** cache also exists at
`/home/user/.local/share/solidcraft-orch/targets/triage` (the CLI binary and the ui-egui test binary
are already built there); reuse it if the cold slot build is too slow, but the slot's own dir is the
canonical one. There is 112 GB of free disk; do not create a third target dir.
**Push to:** the fork only (`fork` = `vdirienzo`). NEVER to `origin`.

---

## 1. What the issue asks (and the half we keep)

The issue carries two different things behind one message:

1. **The bug we fix:** a *tangent* constraint's badge is not drawn at the point where the two
   curves touch. The reporter's words: "hiển thị ràng buộc không nằm trên điểm tiếp tuyến, mà nằm
   ở giữa 2 đoạn thẳng" — the constraint glyph is not on the tangent point but in the middle of the
   two straight segments.
2. **A product decision we do NOT touch:** "hãy mặc định là ẩn ràng buộc đi … và khi click vào 1
   điểm, nó sẽ hiện các ràng buộc tại điểm đó" — default to hiding the constraint badges, and show a
   clicked point's constraints. PR #18855 (merged 2026-11-28) already added the opt-in "only for
   selected geometry" option, **off by default**; turning it on by default is a change of a default
   that no maintainer has asked for.

**We keep half 1.** It has a checkable rule ("a tangent badge goes on the contact point"), upstream
has not fixed it, and the maintainer who merged #18855 wrote in that PR's body: *"The reported
tangency-glyph position requires a separate reproducible case."* and later (2026-11-19): *"Lỗi vị trí
biểu tượng tiếp tuyến k7 trong tệp mẫu vẫn chưa được sửa, nên vấn đề này còn mở."* (the tangent
k7 icon position in the sample file is still not fixed, so the issue stays open).

Do not change the badge-hiding preference, do not add a setting, and do not change how many badges
any *other* constraint draws.

---

## 2. REPRODUCE FIRST — the exact command and the exact output today

The design from the issue is already downloaded to
`/tmp/opencode/triage-18817/design/tangent.sc` (a copy of the issue's `tái hiện tiếp tuyến.sc`, a
container zip whose `document.json` is the sketch). If you need it again:
`curl -sL -o tangent.zip "https://github.com/user-attachments/files/35061770/tai.hi.n.ti.p.tuy.n.zip"`
and `unzip` it twice (the `.sc` is itself a zip).

The command that shows the badge position is the engine's own `sketch.glyphs` ("every constraint with
where to draw its glyph (sketch coordinates)"), run through the CLI:

```bash
cat > /tmp/opencode/triage-18817/glyphs.json <<'EOF'
[{"command":"sketch.edit","params":{"sketch":"Sketch1"}},
 {"command":"sketch.glyphs","params":{}}]
EOF

CLI=/home/user/.local/share/solidcraft-orch/targets/triage/ci/solidcraft-cli
cd /tmp/opencode/triage-18817
$CLI run glyphs.json --in design/tangent.sc --results
```

**What it prints today (measured on `origin/main`, 2026-11-29):**

```
k1   Horizontal     at=[37.96412200869155, 0.0]
k2   Vertical       at=[75.9282440173831, 26.97545638127262]
k3   Horizontal     at=[38.01754951798481, 53.95091276254526]
k4   Coincident     at=[75.56742376191409, 53.950912762545286]
k5   Coincident     at=[65.84426454175502, 47.00912106516154]
k6   Coincident     at=[65.84426454175502, 47.00912106516154]
k7   Tangent        at=[52.358799101542026, 53.950912762545244]     <-- WRONG
k8   Coincident     at=[60.88821364525698, 53.95091276254525]
```

**The expected place is `(65.84426454175502, 47.00912106516154)`** — the point where the line and
the circle touch. That is exactly where `k5` and `k6` (the two point-on-curve badges) already sit.

**Measured numbers:**

| what | value |
|---|---|
| tangent badge today | `(52.358799101542026, 53.950912762545244)` — the point diametrically opposite where the circle's polyline starts |
| the contact point (where the line touches the circle) | `(65.84426454175502, 47.00912106516154)` |
| distance badge → contact point | **15.167 mm** |
| the circle's centre | `(60.88821364525698, 53.95091276254525)`, r = 8.529414543714958 |
| the line l5 | from `(0, 0)` to `(75.56742376191409, 53.950912762545286)` |
| distance from the centre to the line | 8.529414543715497 mm = r (to 5e-13) → the line really is tangent |
| the UI's second badge (the line's middle) | `(37.78371188095704, 26.975456381272643)`, 34.478 mm from the contact point |

The UI draws **two** badges for a tangent (one per curve): on the circle at
`(52.3588, 53.9509)` and on the line at `(37.7837, 26.9755)`. The engine's `sketch.glyphs` reports
one anchor (the circle's), but the UI is what the user sees.

**If `sketch.glyphs` refuses** ("no sketch is being edited"), the `sketch.edit` step in the script is
what opens the sketch; keep it.

---

## 3. The cause, with file and line

Two places compute where a constraint's badge goes, and both put the tangent badge in the wrong
place. The sketch itself already knows the right answer.

### a) The engine (what `sketch.glyphs` reports)

`crates/engine/src/cmd/sketch_constraints.rs:641` — `fn anchor(sk: &Sketch, k: &ConstraintKind) -> Option<Vec2>`:

```rust
669:        Tangent { a, b } | Smooth { a, b } => {
670:            // At the shared end when there is one.
671:            let ends = |c: usize| sk.curves.get(c).and_then(|c| c.kind.ends());
672:            match (ends(a), ends(b)) {
673:                (Some((a0, a1)), Some((b0, b1))) => [a0, a1].into_iter().find(|x| *x == b0 || *x == b1).and_then(pt).or_else(|| mid(a)),
674:                _ => mid(a),
675:            }
676:        }
```

`ends(circle)` is `None` (a circle has no ends), so the arm falls to `_ => mid(a)` — the middle of
the circle's polyline. The "shared end" case (a line tangent to an arc at a common end) is already
right; everything else is wrong.

### b) The UI (what the user sees)

`crates/ui-egui/src/sketch_tools.rs:3039` — `fn glyph_anchors(sk: &Sketch, k: &ConstraintKind) -> Vec<(Vec2, Option<Vec2>)>`:

```rust
3064:        Parallel { a, b }
3065:        | Perpendicular { a, b }
3066:        | Collinear { a, b }
3067:        | Equal { a, b }
3068:        | Concentric { a, b }
3069:        | Tangent { a, b }
3070:        | Smooth { a, b } => [mid(a), mid(b)].into_iter().flatten().collect(),
```

`mid(c)` is "half way along the curve" (the polyline's midpoint), so the tangent badge is drawn at
the middle of the circle and at the middle of the line — never at the contact point.

### c) What is already there, in the sketch crate

`crates/sketch/src/solver.rs:1030` — `pub(crate) fn touch_point(sk: &Sketch, k: &ConstraintKind, on_curve: &[(usize, usize)]) -> Option<usize>`:
it returns the **point index** where a tangency happens:

* an end point the two curves share;
* an end of one curve that is a point-on-curve of the other;
* a contact reached through coincident constraints (`contact_through_coincident`, same file).

For the issue's design it returns the point `p2` = `(65.84426454175502, 47.00912106516154)` — the
right answer — because `p2` lies on the circle (constraint `k6`) and on the line `l5` (constraint
`k5`). It is `pub(crate)`, so the engine and the UI cannot call it today, and neither of them asks.

**What I think is wrong:** the badge position is computed twice (engine and UI), in two places, and
neither asks the sketch where the tangency is. The fix is to make the contact point available to
both and use it for `Tangent`.

**Two open upstream PRs move this code** (they are not about the tangent's position, but they touch
the same files, so check after you merge `main`): #18276 "Sketch: group repeated constraint glyphs
by geometry and expand badges on hover or click" and #20894 "Sketch: delete constraint glyphs on
right-click, preview break-off glyphs, and flash history diffs" — both add a
`crates/ui-egui/src/constraint_glyphs/` module and #20894 also touches
`crates/engine/src/cmd/sketch_constraints_tests.rs` (the file where the engine's test goes). If
either has been merged when you start, find where `glyph_anchors` and the engine's `anchor` moved
to and put your tests there.

---

## 4. The method (follow it in this order)

1. **REPRODUCE FIRST.** Run the command of §2 on the branch as it is now and keep the output. If it
   does not print the wrong `at` for `k7`, stop and say so.
2. **RED test, in the EXISTING test module of the area. Never a new per-bug test file.**
   * Engine: `crates/engine/src/cmd/sketch_constraints_tests.rs` (the existing module for these
     commands) — a test that builds the sketch of the issue (a line, a circle, the point on both,
     the `Tangent` constraint) and asserts that `sketch.glyphs` reports the tangent's `at` at the
     contact point. Today it fails.
   * UI: `crates/ui-egui/src/sketch_tools.rs`, in the existing `mod glyph_zoom_tests` (it already
     tests `glyph_anchors`: `a_point_along_constraint_has_a_glyph_on_its_point`) — a test that
     asserts the tangent's badge anchor is the contact point. Today it fails.

   This one is measured and **fails on current `main`**; paste it into
   `crates/ui-egui/src/sketch_tools.rs` (right after
   `a_point_along_constraint_has_a_glyph_on_its_point`, inside `mod glyph_zoom_tests`):

   ```rust
    /// A tangent constraint's badge sits on the point where the two curves touch, not on the
    /// middle of each of them (#18817).
    #[test]
    fn a_tangent_constraints_badge_sits_on_its_contact_point() {
        use solidcraft_engine::sketch::{ConstraintKind, CurveKind, Sketch};
        let mut sk = Sketch::new();
        let (Ok(a), Ok(b), Ok(c)) = (
            sk.add_point(super::Vec2::new(0.0, 0.0), None),
            sk.add_point(super::Vec2::new(40.0, 0.0), None),
            sk.add_point(super::Vec2::new(20.0, 10.0), None),
        ) else {
            panic!("points");
        };
        let Ok(line) = sk.add_curve(CurveKind::Line { a, b }, None) else { panic!("line") };
        let Ok(circle) = sk.add_curve(CurveKind::Circle { c, r: 10.0 }, None) else { panic!("circle") };
        // The contact point, on both curves, the way the issue's sketch carries it.
        let Ok(p) = sk.add_point(super::Vec2::new(20.0, 0.0), None) else { panic!("contact point") };
        sk.add_constraint(ConstraintKind::PointOnCurve { p, c: line }, None).unwrap();
        sk.add_constraint(ConstraintKind::PointOnCurve { p, c: circle }, None).unwrap();
        let k = ConstraintKind::Tangent { a: circle, b: line };
        let anchors = super::glyph_anchors(&sk, &k);
        assert!(!anchors.is_empty(), "the tangent has a badge");
        for (at, _) in &anchors {
            assert!((at.x - 20.0).abs() < 1e-9 && at.y.abs() < 1e-9, "the badge is on the contact point (20, 0): {at:?}");
        }
    }
   ```

   How it fails today (measured on `origin/main`):

   ```
   running 1 test
   test sketch_tools::glyph_zoom_tests::a_tangent_constraints_badge_sits_on_its_contact_point ... FAILED
   thread '...' panicked at crates/ui-egui/src/sketch_tools.rs:3334:13:
   the badge is on the contact point (20, 0): Vec2 { x: 10.000992322504873, y: 10.000000000000034 }
   test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 8872 filtered out
   ```

   The badge is at `(10.001, 10.0)` — the middle of the circle (centre `(20, 10)`, r = 10), 14.142 mm
   from the contact point `(20, 0)`.

   The same test in the engine (`sketch.glyphs` on the issue's design) is the same rule on the other
   side: the engine's `anchor` puts the tangent's badge at the circle's middle too.
3. **The smallest fix that makes both green.** The shape it should take:
   * in `crates/sketch`, expose the contact point to the app crates — e.g. a public
     `pub fn tangent_touch_point(sk: &Sketch, k: &ConstraintKind) -> Option<Vec2>` next to
     `touch_point` in `crates/sketch/src/solver.rs` (re-exported from `crates/sketch/src/lib.rs`,
     the way `measure_dimension` and `point_along` are), returning the point's coordinates;
   * in `crates/engine/src/cmd/sketch_constraints.rs`, use it for `Tangent` in `anchor`, keeping the
     existing fallbacks (shared end, then `mid(a)`) for the cases where there is no contact point;
   * in `crates/ui-egui/src/sketch_tools.rs`, use it for `Tangent` in `glyph_anchors`, so the tangent
     draws **one** badge, on the contact point (a point has no direction: `None`), instead of one on
     the middle of each curve.
   * Keep the layers right: the new helper belongs to `crates/sketch` (app layer), not to
     `solidcore/`. Upstream's CI now refuses app crates that reach into solidcore
     (`xtask/kernel-coupling.txt`, merged as #23715) — do not add such a dependency.
4. **Cases to think about, in this order of importance:**
   * the issue's case (a point on both curves) — the mandatory one;
   * a line and an arc/circle that share an end (already right in the engine, wrong in the UI);
   * the *touch-free* tangency the smart constrainer creates (no point at the contact: the circle's
     centre is simply at radius distance from the line). There the contact is the foot of the
     perpendicular from the round curve's centre to the line; computing it is a small piece of
     sketch-level geometry and would make the fix complete for the common case, but it is **not
     required** by the issue. If you add it, keep it in `crates/sketch` (the app layer) and give it
     a test of its own; if you do not, keep today's fallback and say so in the PR body.
   * `Smooth` (G1) sits in the same arm of both matches. The issue is about `Tangent`. If you fix
     `Smooth` too, it must be a deliberate, tested change — otherwise leave `Smooth` exactly as it
     is.
5. **GREEN.** Both tests pass; the command of §2 prints the contact point for `k7`.
6. **Screenshots.** The change is visible (a badge moves), so the PR needs a picture of the badge on
   the contact point. `solidcraft-cli snapshot --in design/tangent.sc --out shot.png --view top`
   renders the model, not the sketch's badges; the badge is sketch UI, so take the picture in the
   app (the Sketch Palette's badge rendering) or explain in the PR body why a screenshot is not
   possible. Ask the orchestrator if you need the app running on this box.

---

## 5. The hard rules (from upstream's AGENTS.md)

* **Never crash**: no `unwrap`, `expect`, `panic` or `unsafe` outside tests; errors are `Result`;
  hostile input must not panic (`cargo xtask ci` runs `hostile_params_never_panic`).
* **Layers**: kernel maths and kernel operations live in `solidcore/`; the app crates
  (`crates/engine`, `crates/doc`, `crates/sketch`, `crates/ui-egui`, `apps/solidcraft-cli`) call the
  kernel API. `cargo xtask layers` and `cargo xtask app-geometry` check this. App crates must not
  use solidcore directly (new CI check, #23715).
* **Everything is a command**: programmatic calls never open a dialogs.
* **A regression test goes in the area's existing test file**, never in a new per-bug file
  (upstream rule, #3226).
* **No generated files** are edited by hand (`docs/features.md`, `THIRD-PARTY-LICENSES.txt`).
* **A new user-visible string** goes to `assets/locales/pending/<slug>.json` (sorted; `cargo xtask
  lists`). This change should need **no** new string: it moves a badge, it does not add a message.
  If you do add one, the locale file is mandatory.
* **A changed default** needs a format legacy value. This change is a bug fix: the PR body says
  `Changes a default: no`.
* **English** in everything public (the PR title, the body, the commits).
* `cargo xtask ci` is what upstream asks for before a push; **on this box** the gate is
  `cargo xtask fast --base origin/main` (it tests the packages your change touches) plus
  `cargo xtask app-geometry` and whatever path-gates your change touches.

---

## 6. The machine

* 12 cores, 15 GB RAM, no swap. **One heavy build at a time.**
* Around a heavy build take the token and give it back:
  ```bash
  bash /home/user/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600
  bash /home/user/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --release
  ```
  If the token is held by a dead process, release it and say so in the report.
* Build with `nice -n 19` and `--profile ci`:
  ```bash
  cd /home/user/solidcraft-wt/issue-18817
  CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-18817 nice -n 19 \
    cargo build --profile ci -p solidcraft-cli
  ```
  The CLI lands at `$CARGO_TARGET_DIR/ci/solidcraft-cli`.
* The `solidcraft-ui-egui` test binary is the heavy one (egui + wgpu + solidcore). Measured on this
  box: **21 min 27 s** to build it cold in the warm `triage` target dir (it compiles `solidcore`,
  egui and wgpu), and **7 min 07 s** for one incremental rebuild of the crate + link after an edit.
  Plan for it and do not run two heavy builds at once.
* `cargo xtask fast --base origin/main` also runs `cargo clippy --workspace --all-targets`, so the
  ui-egui test targets must compile on this box. The warm target dir
  `/home/user/.local/share/solidcraft-orch/targets/triage` already has that test binary built; reuse
  it if the cold slot build is too slow.

---

## 7. What to deliver

* Commit and push to the **fork** after every commit that builds:
  `git push fork HEAD:fix-18817` (never `origin`).
* **Never** merge, never mark the PR ready, never enqueue it, never ask for `approved-for-ci` or
  "ready to merge", never comment on the issue or the PR, never open a second PR.
* Never clean up the worktree or the target dir.
* Fill the PR body: the `## Validation` section with the reproduction you measured (before and
  after) and the tests you ran; the `## Screenshots of the behavior` section; the `## Integration
  status` section with the upstream commit you based the branch on.
* End with the JSON verdict and nothing else:
  ```json
  {"verdict": "ready|blocked", "pr": <PR>, "head": "<sha>", "proof": "<the command and what it
   prints now>", "fast": "<the gate you ran and its result>", "blocked": "<why, if blocked>"}
  ```
