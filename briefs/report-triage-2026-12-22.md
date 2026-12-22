# Triage report — 2026-12-22 (`buscar-issue`)

Read-only triage: no edits, no commits, no `cargo`, no writes on GitHub, no subagents.
All code readings are at `origin/main` = `6fc7c8262cbb9e9fc5b3a422383a502256fde73f` (the local
checkout is 20 commits behind, so nothing was read from the working tree).

## 0. Outcome in one line

**No candidate passes every check: the strict verdict is `soltar` for all 13.** The two closest
are **#36607** (cause located, fix of 1–2 lines, one hard blocker: check **d**) and **#36567**
(three-line fix for Fault 1, blocked by the cost of building and testing `crates/ui-egui`).
Both are detailed below so that a human can waive the blocker and the implementer can start.

---

## 1. Contract of `triage.md` — closest candidate (#36607)

```
issue: 36607
titulo: sketch.text: `font: "Arial"` with `bold` or `italic` is drawn in Arial Narrow when Arial Narrow is installed
area: sketch (labels: bug, area:sketch, priority:P2) — crates/sketch
esfuerzo: 2 (fix 1–2 lines; the test needs a ~40-line font builder variant in the existing test file)
repro disponible: sí — the issue's own `solidcraft-cli run` script with `--json-out` and a width/volume table; it needs Windows with Arial Narrow installed, so the real failure cannot be reproduced on this Linux box. The regression test is synthetic and runs anywhere.
PR en conflicto: #36516 (open, author maxwxyz, "Dimensions: show the diameter sign ⌀ in sketches, measurements and drawings", 100 files, MERGEABLE, no review yet; touches crates/sketch/src/fonts.rs with +4/−2 at lines 11–16 and 79–82)
PR que lo reclama: ninguno (claim-guard 0; `gh pr list --state open --search "Arial Narrow bold italic"` returns nothing)
claim-guard: 0 (run twice, the second time at the end of triage: "the issue #36607 can be claimed (our open PRs of the loop: 0/10)")
veredicto: soltar
motivo: check (d) — open PR #36516 touches crates/sketch/src/fonts.rs, one of the two files the fix would touch.
```

**What blocks it and what would unblock it.** The only hard blocker is check (d). The overlap is
in name only: #36516's two hunks are the `pub static DRAWING_SYMBOL_FONT` line and a doc comment
on `drawing_symbols()`, hundreds of lines above `FaceNames::score` (line 583), so git would merge
them cleanly. The brief's rule ("if so, drop it") is applied as written. If the human waives it
(or #36516 merges first), this issue becomes `tomar` with everything below already done.

## 2. Cause (#36607) at `origin/main`

**`crates/sketch/src/fonts.rs:583` — `FaceNames::score`** (the rule is line 593), together with
**`crates/sketch/src/fonts.rs:407` — `search_style`** (the tie rule is line 429) and
**`crates/sketch/src/fonts.rs:930` — `files.sort()`** in `font_files_scan`.

```rust
// crates/sketch/src/fonts.rs:583
fn score(&self, want: &str, bold: bool, italic: bool) -> u32 {
    use ttf_parser::name_id;
    let style =
        if self.bold == bold && self.italic == italic { 30 } else { 20 + 2 * u32::from(self.bold == bold) + u32::from(self.italic == italic) };
    self.names
        .iter()
        .filter(|(_, n)| n == want)
        .map(|(id, _)| match *id {
            name_id::FULL_NAME | name_id::POST_SCRIPT_NAME if self.bold == bold && self.italic == italic => FULL_NAME_SCORE,
            name_id::FULL_NAME | name_id::POST_SCRIPT_NAME => 10,
            name_id::FAMILY | name_id::TYPOGRAPHIC_FAMILY => style,   // <- line 593: the bug
            _ => 0,
        })
        .max()
        .unwrap_or(0)
}
```

```rust
// crates/sketch/src/fonts.rs:429 (search_style)
if score > 0 && best.as_ref().is_none_or(|b| score > b.0) {   // strict >: a tie keeps the first file
```

**Mechanism.** A legacy family name (name ID 1) and a typographic family name (name ID 16) score
the same. Arial Narrow ships as a width variant of Arial: its typographic family (ID 16) is
"Arial" and its typographic subfamily (ID 17) is "Narrow Bold". So for `want = "arial"`,
`bold = true`, both `arialbd.ttf` (Arial Bold: ID 1 "Arial") and `ARIALNB.TTF` (Arial Narrow
Bold: ID 16 "Arial") score **30**, and `search_style` keeps the first one in the sorted list of
the folder (`files.sort()` on `PathBuf`: byte order, so `ARIALNB.TTF` sorts before `arialbd.ttf`,
uppercase before lowercase). The same happens for italic (`ARIALNI.TTF` before `ariali.ttf`) and
bold+italic. Plain Arial is right because `arial.ttf`'s full name is "Arial" and scores
`FULL_NAME_SCORE` = 40 (line 576). Verdana and Times New Roman are right because they have no
narrow variant. Every row of the reporter's table is explained by this.

**Not verified here:** that `ARIALNB.TTF` really carries "Arial" in name ID 16 (the reporter also
marks this as "possible cause, not confirmed"); this box has no Windows fonts and the task builds
nothing. The mechanism is the only one that fits all seven rows of the table.

**Fix (one or two sentences).** Score a legacy family match above a typographic-family match, so
the family's own bold/italic face beats a width variant that borrows the family's typographic
name:

```rust
name_id::FAMILY => style,
name_id::TYPOGRAPHIC_FAMILY => style.saturating_sub(5),
```

25 (ID 16, exact style) still beats 22/21 (ID 1, wrong style), so a family that ships only
typographic names keeps resolving. The wider variant of the fix, if the maintainer wants it, is
to penalise faces whose typographic subfamily (ID 17) or subfamily (ID 2) carries a width word
(Narrow, Condensed, Compressed, Expanded); `FaceNames::names` already stores every name ID, so
that is a few more lines in the same function.

## 3. Regression test (#36607)

- **Where:** `crates/sketch/src/font_tests.rs` — lib unit tests (`crates/sketch/src/lib.rs:362
  mod font_tests;`), next to `fonts_resolve_by_file_by_installed_name_or_to_the_built_in_one`
  (line 248) and the `Folder` helper (line 156). No new file (upstream #3226).
- **What it asserts:** two synthetic fonts in one temp folder, written with the names Windows
  uses: `ARIALNB.TTF` (IDs 1 "Arial Narrow", 2 "Bold", 4 "Arial Narrow Bold", 16 "Arial",
  17 "Narrow Bold", OS/2 `fsSelection` bold) and `arialbd.ttf` (1 "Arial", 2 "Bold", 4 "Arial
  Bold", 16 "Arial", 17 "Bold", bold). `find_style_in(&dirs, "Arial", true, false)` must return
  `arialbd.ttf`. Before the fix it returns `ARIALNB.TTF` (tie at 30, uppercase sorts first);
  after it, `arialbd.ttf`. The italic and bold+italic cases go in the same test.
- **Hidden cost in the test:** `build_font_with` (line 38) writes only name IDs 1, 2 and 4 and no
  OS/2 table, and ttf-parser 0.25.1's `Face::is_bold()` reads **only** OS/2 `fsSelection`
  (`~/.cargo/registry/src/.../ttf-parser-0.25.1/src/lib.rs:1419`; no `head.macStyle` fallback).
  So the test needs a builder variant that writes OS/2 (bold bit 5, italic bit 0) and name IDs
  16/17: about 40 lines, in the same test file.
- **Command:**
  `cargo test -p solidcraft-sketch --no-default-features --lib <test_name>`
  (nextest, as the loop's gate runs it:
  `cargo nextest run -p solidcraft-sketch --no-default-features -E 'test(<test_name>)'`).
- **Packages that command compiles:** `solidcraft-sketch` and its dependencies `cad-values`,
  `cad-geom`, `cad-mesh`, `solidcore-nurbs`, `solidcraft-math`, `solidcraft-kernel-api`,
  `solidcraft-kernel-services`, `solidcraft-kernel` **in stub mode**, `solidcraft-geom`,
  `harfrust`, `ttf-parser`, `unicode-bidi`, `sha2`, `serde`, `thiserror`; dev-dependencies
  `serde_json` and `solidcraft-testkit` (only `rustix`). `--no-default-features` is not
  optional: the crate's default feature `solidcore` forwards to
  `solidcraft-kernel/solidcore` (`crates/sketch/Cargo.toml`), which pulls `crates/kernel-solidcore`
  and `solidcore/` — the crates this box cannot build. The kernel stub build is documented as
  running `--no-default-features --tests` (`crates/engine/Cargo.toml`), and no
  `#[cfg(feature = "solidcore")]` appears in `crates/sketch/src/lib.rs`, `fonts.rs` or `text.rs`.
  **I did not run the command** (read-only task).

## 4. Is the change visible in the UI? (#36607)

Yes: the outlines of a sketch text change (Arial Bold instead of Arial Narrow Bold). It is only
observable on a machine that has Arial Narrow installed, so this box cannot produce before/after
screenshots; the evidence for the PR would be the headless numbers (X extent and volume from
`--json-out`, as in the issue's table).

## 5. Message catalogs (`assets/locales/`)? (#36607)

No. No new string, no catalog file.

## 6. What could make it bigger than it looks (#36607)

- The test's font builder must grow an OS/2 table and name IDs 16/17 (section 3).
- Generality: the 1-line fix covers width variants that borrow the family's typographic name
  (Arial Narrow, Roboto Condensed). A font whose **legacy** family (ID 1) is the plain family
  with the width in ID 2 would need the width-word variant; the maintainer may ask for it.
- One shared helper: `score` is reached from `find_style_in`, and from there from
  `find_family_in`, `font_data_styled_in` and `font_data_saved`, so unstyled lookups and the
  saved-design fallback change with it (intended; plain "Arial" already wins by 40).
- Designs saved on Windows with text in Arial Narrow Bold will be re-set in Arial Bold after the
  fix — that is the point of the issue, but it changes existing designs' geometry.
- `crates/sketch/src/fonts/fallback.rs` has no name scoring (checked), so there is no second call
  site to keep in step.
- The name-table assumption in section 2 is unverified; the implementer should confirm it against
  a real `ARIALNB.TTF` (or against the synthetic fonts, which is what the test does).

---

## Runner-up: #36567 (contract and cause)

```
issue: 36567
titulo: Right to left: words in reverse order in the Drawing Browser and in text fields, and wrapped text with its lines bottom to top
area: UI / i18n (labels: bug, priority:P2) — crates/ui-egui (+ crates/ui-kit, crates/ui-text)
esfuerzo: 2 for Fault 1 alone (3–4 lines), 4–5 for the three faults
repro disponible: sí — screenshots and exact steps, but in the GUI with the interface language set to Arabic or Hebrew; no headless repro
PR en conflicto: ninguno (no open PR touches crates/ui-egui/src/drawing_workspace/browser.rs, crates/ui-egui/src/i18n.rs, crates/ui-kit/src/toast.rs or crates/ui-text/src/bidi.rs)
PR que lo reclama: ninguno (claim-guard 0)
claim-guard: 0
veredicto: soltar
motivo: the cheapest part (Fault 1) is a 3–4 line fix in crates/ui-egui, and its regression test would have to build and run in that crate — engine + doc + io + kernel + viewport-gpu + egui-wgpu, i.e. the whole application, on a 12-core / 15 GB box that cannot build the kernel; the other two faults are not small.
```

- **Fault 1 (the cheap one).** `crates/ui-egui/src/drawing_workspace/browser.rs` gives catalog
  labels to rows with `name: true` at lines **87** ("Source design"), **300** (sheet border,
  drawing border, title block) and **370** (view labels); line **327** (drawing objects) looks
  like the same case. For a name, `Locale::given_name` (`crates/ui-egui/src/i18n.rs:511`) runs
  `solidcraft_ui_text::bidi::visual` on text the catalogs already hold in display order
  (`crates/ui-egui/build.rs:246`), so the words turn round twice.
  `crates/ui-egui/src/sketch_link_tree.rs:200` has the same trap documented and uses
  `name: false`. The fix is `name: false` at those rows; the rows at lines 60, 94, 223, 456 and
  485 carry user names and must stay `name: true`.
- **Why it is not verifiable cheaply.** There is no test file under
  `crates/ui-egui/src/drawing_workspace/`; a test would have to drive the Drawing Browser with a
  session, a drawing and an Arabic locale from an existing `crates/ui-egui/src/*_tests.rs` file,
  and `crates/ui-egui`'s default features include `solidcore`. Even with `--no-default-features`
  the build is the whole application minus the kernel; the loop's own notes measure ~9 GB RSS
  for a single `engine` rustc, and this box has ~6 GB free.
- **Fault 2 is not small.** `crates/ui-kit/src/toast.rs:238` lays out text that the caller already
  put in display order (`painter.layout(text, …)`), so egui's wrapping puts the end of the
  sentence on the first line; `crates/ui-text/src/bidi.rs` (notes at the top) states the limit. A
  real fix means wrapping logical text and reordering each line, which changes what `toast::show`
  receives (a contract change with many call sites) and has a second call site (the help text in
  Drawing Settings, `crates/ui-egui`).
- **Fault 3 is large:** a text field that draws typed right-to-left text in visual order with
  caret and selection — egui has no bidirectional layout, and the issue says other fields on the
  same widget probably behave alike.

---

## 7. One line per rejected candidate

1. **#36487** (Create Issue titles with an internal key) — drop, check (d): open PR **#35795**
   ("Issue reports: a feature window is named in words, not by its message id (#35651)") changes
   `report_title` in `crates/ui-egui/src/dialogs.rs`, exactly where the fix would go; a comment on
   the issue says it is the same cause as #35651.
2. **#36607** (Arial Narrow) — `soltar` by check (d) only (PR #36516 touches
   `crates/sketch/src/fonts.rs`); everything else is done, see sections 1–6.
3. **#36544** (Update Links breaks host features after a rename in the linked design) — drop,
   check (d): the fix belongs in `crates/engine/src/cmd/component_link.rs` (`update_links` at
   line 5742 does not call `sync_names`, line 7547, which `component.relink` with
   `names: "sync"` uses), and open PRs **#36402** and **#36334** touch that file; on top of that
   the test would be an engine test (engine + doc + io + kernel) and #5308 proposes the root fix
   (stable body ids).
4. **#36538** (Hole: hidden sketch points, both sides) — drop, check (e): the guard answers
   "the open PR(s) 36726 hold the claim of the issue #36538".
5. **#36567** (right to left) — `soltar`: cheapest fault needs a test in `crates/ui-egui` (whole
   application build on this box); see the runner-up section.
6. **#36706** (chained Move/Copy keeps a hardcoded pivot) — drop: geometry maths in the timeline
   evaluation (`crates/doc`, label `area:doc`, still `needs-triage`), no design or script in the
   issue, and it references #13136 and #16377.
7. **#36576** (Minimum Radius has no reading for the inner wall of a shelled spline part) —
   drop: the curvature reading comes from the kernel adapter
   (`crates/kernel-solidcore/src/curvature_comb.rs`, the `inspect.curvature_comb` command in
   `crates/engine/src/cmd/sketch_inspect.rs:171`), a vetoed area for this box; the message only
   reports what the kernel answers.
8. **#36676** (Project to Surface drops part of a circle across a cylinder's seam) — drop:
   projection geometry (seam and outline handling), kernel-level maths.
9. **#36579** (STEP import: ISO short entity names) — drop: the cause is `SHORT_NAMES` in
   `solidcore-record/src/step/p21.rs`, inside `solidcore/`, which this box cannot build; the
   issue also says short names are part of the porting task #13794.
10. **#36372** (Convert Mesh / Reconstruct reports success 3.6 mm away) — drop: mesh
    reconstruction in `solidcore/` and SMLib (the comment quotes "fails SMLib's check"), vetoed
    areas.
11. **#36275** (flexible linked subassembly: dragging leaves the revolute joint unchanged) —
    drop: needs the GUI drag with two saved assemblies, joints solving in `crates/doc` and
    `crates/engine`, label `area:assemblies`; no headless repro in about 15 minutes.
12. **#36345** (OpenGL grey patches, reversed depth) — drop, check (c): "We haven't reproduced it
    on a graphics card" (OpenGL on Mesa radeonsi, seen from 0.51.2 to 0.69.2); the fix is in
    `crates/viewport-gpu/src/view.rs` (`reversed_depth`) and cannot be verified on this box.
13. **#36440** (CI: the Linux tests job may run an outdated xtask from the shared build disk) —
    drop: a CI/workflow change, excluded by the brief.

## Method notes (what was run)

- `claim-guard.sh <N>` for 36487, 36607, 36544, 36538, 36567, 36706 and 36579: 0, 0, 0, 3
  (claimed by #36726), 0, 0, 0.
- `gh issue view <N> --json …` for all 13; `gh pr list --state open --limit 200 --json
  number,title,files` filtered in the shell by file path (no PR list was read into context);
  `gh pr view 35795` and `gh api …/pulls/36516/files --paginate` for the two conflicting PRs.
- Code read with `git grep`/`git show` against `origin/main`; ttf-parser 0.25.1 read from the
  local cargo registry.
