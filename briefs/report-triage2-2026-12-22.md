# Triage report, round 2 — 2026-12-22: the scorer's candidates

## 0. Outcome

**No candidate passes every check.** The verdict for all six is `soltar`. The closest one is
**#36718**; the second closest is **#35223**. Both are described below with what blocks them.

Everything in this report was read at `origin/main` = `6fc7c8262c`. Nothing was built, nothing was
written to GitHub. The full list of open pull requests (1740, `--limit 3000`) was written once to
`/tmp/opencode/triage2/open-prs.json` and filtered there. The claim guard was run once, for #36718.

## 1. Contract of `triage.md`, for the closest candidate (#36718)

```
issue: 36718
titulo: Save: 'Model cache not saved: feature X has an error' on a design with no bodies, where there is nothing to store
area: engine / file.save (labels: bug, area:ui, needs-triage) — crates/engine/src/cmd/file.rs
esfuerzo: 2 for the one-line change; 4 once the rule for "nothing to store" is settled (see §6.1)
repro disponible: sí — the issue's own command list, run with `solidcraft-cli run part.json --allow-errors` (two saves: with-body.sc, no-body.sc)
PR en conflicto: 68 open PRs touch crates/engine/src/cmd/file.rs; none changes missing_save_cache (§6.2)
PR que lo reclama: ninguno
claim-guard: 0
veredicto: soltar
motivo: check (d) (the file is touched by 68 open PRs), the regression test cannot be built or run on this box (engine → kernel + solidcore), and the one-line fix breaks the existing test that asserts the opposite (#18815).
```

Checks (a)–(e) for #36718: **a)** open, labels `bug, area:ui, needs-triage` (none of them excluded in
`config.env`), 0 comments, no "Duplicate of", no "Cluster note", no maintainer decision. **b)** still
open, not `in progress`; `claim-guard.sh 36718` → `0` ("the issue #36718 can be claimed (our open PRs
of the loop: 0/10)"). **c)** reproducible in minutes from the issue's commands (headless). **d)** fails:
see §6.2. **e)** the cause is located: §2; it is not in a vetoed area by itself, but its test build is
(§3).

## 2. The cause (#36718)

`crates/engine/src/cmd/file.rs:3495` — `fn missing_save_cache`, line **3519**:

```rust
    if evaluated && s.model.state().bodies.is_empty() && first_error().is_none() && (s.active_sketch.is_none() || s.doc.marker.is_none()) {
        return None;
    }
```

and lines **3526–3527**, the branch the bodyless design falls into:

```rust
    } else if s.model.state().bodies.is_empty() {
        first_error().unwrap_or_else(|| "there are no evaluated bodies to cache".into())
```

With the body removed the design is fully evaluated, has no bodies, and `first_error()` (line 3504)
finds `Fillet1`'s error, so `first_error().is_none()` is false, the guard at 3519 does not return, and
the branch at 3526 reports the feature error as a cache problem. The call site is line 3795
(`let cache_not_saved = missing_save_cache(s, cache, skip_reason, reader.as_ref());`).

**The fix the issue asks for (first bullet)** is one line: drop `&& first_error().is_none()` from line
3519, so a design with no bodies never gets a model-cache notice. The issue's second bullet ("say
directly that a feature has an error, not as a cache problem") is a new warning with new wording: a
maintainer decision, and it should not ride along in a minimal fix.

## 3. The regression test (#36718)

- **Where:** `crates/engine/src/cmd/file.rs`, `mod tests` (declared at line 6989, `#[cfg(test)]`), next
  to `saving_when_all_features_fail_reports_missing_cache` (line 11108) and
  `saved_model_cache_presence_is_detected_without_recomputing_bodies` (line 11129). No new file.
- **What it asserts:** the issue's commands in a `Session::default()` (sketch → extrude → `solid.fillet`
  → `sketch.fillet` so `Fillet1` errors), `solid.remove` of `Body1`, then `file.save`: the reply has
  neither `cache_not_saved` nor `warnings`. Before the fix `cache_not_saved` is
  `"Model cache not saved: feature Fillet1 has an error; opening this design will rebuild its model."`.
- **Command:** `cargo test -p solidcraft-engine --lib cmd::file::tests::<test_name>` (as the loop's gate
  runs it: `cargo nextest run -p solidcraft-engine -E 'test(<test_name>)'`). The module path is
  `cmd::file::tests` (`crates/engine/src/cmd/mod.rs:315` declares `mod file;`).
- **Packages that command compiles:** `solidcraft-engine` and its whole dependency tree —
  `solidcraft-doc`, `solidcraft-io`, `solidcraft-kernel` (`crates/kernel`) with the engine's default
  feature `solidcore`, which forwards to `solidcraft-kernel/solidcore` and pulls
  `crates/kernel-solidcore` and `solidcore/`: **the crates this box cannot build**. With
  `--no-default-features` the kernel is the stub, and then `solid.box` / `solid.fillet` are not
  evaluated, so the test cannot run that way either. Round 1 also recorded ~9 GB RSS for a single
  `engine` rustc; `free -g` on this box now shows 15 GB total and 5 GB available. **Not run** (read-only
  task).

## 4. Is the change visible in the UI? (#36718)

Yes: the warning that Save shows after the body is removed disappears. A PR would need before/after
screenshots of that save, although the headless evidence (`--results` JSON with `cache_not_saved` and
`warnings`) is what the test asserts.

## 5. Message catalogs under `assets/locales/` (#36718)

Not for the one-line fix. The notice is assembled in the engine and localized through
`diagnostic.save_cache_not_saved` plus the reason keys in
`assets/locales/pending/save-cache-warnings.json` (read by `crates/ui-egui/src/i18n.rs`), and
suppressing a notice adds no string. The issue's second bullet would add a user-visible string, i.e. a
new `assets/locales/pending/<slug>.json` and `attribution/pending/<slug>.md`: another reason to leave
it out.

## 6. What could make it bigger than it looks (#36718)

1. **The one-line fix breaks an existing test.** `saving_when_all_features_fail_reports_missing_cache`
   (file.rs:11108, written for #18815) builds a design whose only body feature is suppressed and whose
   remaining feature errors; it asserts `s.model.state().bodies.is_empty()` and that
   `cache_not_saved` names the failing feature. In that state every feature is evaluated, so the only
   thing that keeps the notice is `first_error().is_none()` — the clause the fix removes. Telling
   #36718's case (the body was removed, nothing to store) from #18815's (the design failed) needs a rule
   about what "nothing to store" means, i.e. a behaviour decision, and either a refined condition or a
   changed test. Effort 2 → 4.
2. **Check (d): 68 of the 1740 open PRs touch `crates/engine/src/cmd/file.rs`.** The overlap in lines is
   nil: the patches of all 68 contain no added or removed line with `missing_save_cache`,
   `first_error` or the guard at 3519, so no open PR changes the function (lines 3495–3534). The
   nearest hunks: #31696, #32671 and #35297 each change one doc-comment line of `errored_cache_note`
   (about 20 lines after the function); #27206 has the call site (line 3795) as context in a hunk of
   `temp_folder_save_warning`; #16388 rewrites `impl Session`'s write path; #29587, #30440, #35011,
   #35060 and #35473 add lines in `write` / `write_file` / `write_bytes`. By the brief's rule the issue
   is dropped whatever the hunks; a person can decide from this overlap.
3. **The test build** (§3): the engine's unit tests need the real kernel, and this box cannot build it.

## 7. Rejected candidates, one line each

1. **#36718** — dropped: check (d) (68 open PRs touch the file, none in the function), the regression
   test needs the engine + kernel + `solidcore/` that this box cannot build, and the one-line fix
   contradicts the existing #18815 test (§6.1).
2. **#35223** — dropped: it is a feature request, not a bug fix — it asks for new Center / Min / Max
   reference options in the Dimension tool (a new UI piece and a behaviour decision) — and both
   comments tie it to the open #28247 ("Same ask as the open #28247", "it makes sense to merge or link
   this issue with #28247"); the pick logic lives in `crates/ui-egui` (the refusal text is asserted in
   `crates/ui-egui/src/drawing_sheet_page_tests.rs`), which this box cannot build, and the repro is a
   zip in the GUI.
3. **#36698** — dropped: it carries `needs-info`, an excluded label in `config.env`
   (`CLAIM_EXCLUDED_LABELS="in progress,kernel-paused,status:decision,needs-info,area:kernel"`), and
   its cause is sketch-solver numerics (how Tangent is solved and where it stops), i.e. geometry maths.
4. **#36753** — dropped: the wrong result is the solid-modelling kernel's (the block's open skin is
   dropped and the hollow's closed skin is kept as the part), a vetoed area this box cannot build; no
   area label.
5. **#36009** — dropped: no repro — the triager reproduced the ellipse case by command (2 profiles) and
   asked for the `.sc`; the reporter answered "Je n'ai pas pensé à la sauvegarder". It is `needs-info`
   in substance, and the area is sketch profile detection.
6. **#35086** — dropped: no repro ("No design attached (the user's design is not included in this
   report)"), and the fix is a semantics decision about how a `BodyTransfer` transform is evaluated
   against the destination component's occurrence (assemblies + transforms), which is not a few lines.

## The two closest, with what blocks them

- **#36718** (Save: cache notice on a design with no bodies). Cause located, repro by command, claimable
  (`claim-guard` 0), one-line fix in `crates/engine/src/cmd/file.rs:3519`. Blocked by: check (d) — 68
  open PRs touch the file, none in the function; the test build — `solidcraft-engine` + `crates/kernel`
  + `solidcore/`, which this box cannot build; and the existing #18815 test, which asserts the opposite
  behaviour for a design whose only body was suppressed.
- **#35223** (Drawing Dimension: no dimension to an arc's outermost extent). Blocked by: it is a feature
  request with a new option in the tool, it is linked to the open #28247 as the same ask, the change is
  in `crates/ui-egui` (whole-application build on this box), and the repro is GUI-only.

## Evidence kept on disk

- `/tmp/opencode/triage2/open-prs.json` — the 1740 open PRs with their files.
- `/tmp/opencode/triage2/prs-file-rs.txt` — the 68 that touch `crates/engine/src/cmd/file.rs`.
- `/tmp/opencode/triage2/file-rs-hunks.txt`, `file-rs-tokens.txt` — their hunk headers for that file and
  every added/removed line mentioning `missing_save_cache`, `first_error`, `cache_not_saved`,
  `bodies.is_empty` or `evaluated`.
- `/tmp/opencode/triage2/file-main.rs` — `crates/engine/src/cmd/file.rs` at `6fc7c8262c`.
