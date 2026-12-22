# Fix wave report — 2026-12-22: the seven Minor findings of the final review

Note: the kernel is paused for this box (RULES.md, rule 5); this document names kernel paths only as watched or out-of-scope paths.

Fix agent's report, condensed to what the re-review needs. Only `RULES.md` and `README.md` were
edited; no commits, no snapshot or gate run, no `cargo`. The working tree also carries older
uncommitted changes in these two files (the 2026-12-14/15 bullets), left alone.

## 1. `README.md` — "33 ok" → "34 ok" (line 671)

- Before: ``paths at `origin/main` (`820addfabba`), and `bash bin/test-rules-gate.sh` covers it (33 ok, 0``
- After: ``paths at `origin/main` (`820addfabba`), and `bash bin/test-rules-gate.sh` covers it (34 ok, 0``
- Checked statically (suite not run): `bin/test-rules-gate.sh` has 34 `ok` call sites, each paired
  with a `no`, none inside a loop; the section-16 assertion is the one at line 422.

## 2. `README.md` — four named workflow files (lines 302-304)

- Before: `` `.github/workflows/`, `docs/dependencies.md` and `deny.toml` in the `info` tier: reported, `` / `` `never a hold, not in the pack.` ``
- After: `` `.github/workflows/ci.yml`, `windows-check.yml`, `pr-checks.yml`, `claim.yml`, `` / `` `docs/dependencies.md` and `deny.toml` in the `info` tier: reported, never a hold, not in the `` / `` `pack.` ``
- Evidence: `bin/rules_gate.py:119-122` and `bin/rules-snapshot.sh:160,184-185` list exactly those four.

## 3. `RULES.md` — the 6 files / 26 new paths (lines 57-58)

- Before: ``are the 6 files the gate reports, +45/−55), 14 files under `skills/` in all, and three``
- After: ``are the 6 files of the old watch list that the gate reports as changed (+45/−55); the 26 paths`` / ``added on 2026-12-22 are reported as new), 14 files under `skills/` in all, and three``

## 4. `PASS_DRIFT` — the `info` tier as a cause

`RULES.md` (lines 16-18):

- Before: ``(an area skill, a document, an MCP skill): the issue starts, the brief carries upstream's diff`` / ``verbatim, and `state/rules/pending-review.md` asks for the review. **0 PASS_FALLBACK**: upstream``
- After: ``(an area skill, a document, an MCP skill), or a path in the `info` tier, whose diff stays out of`` / ``the brief: the issue starts, the brief carries upstream's diff verbatim,`` / ``and `state/rules/pending-review.md` asks for the review. **0 PASS_FALLBACK**: upstream``

`README.md`, the `PASS_DRIFT` row of the table (line 658):

- Before: ``| PASS_DRIFT | 0 | a skill or document the agent reads (not a process one), or an MCP skill | …``
- After: ``| PASS_DRIFT | 0 | a skill or document the agent reads (not a process one), or an MCP skill, or a path in the `info` tier, whose diff stays out of the brief | …``

The `HOLD` row and the rest of the table are untouched.

## 5. `RULES.md` — the open maths crates (lines 183-184)

- Before: `` `solidcore-numerics`/`-geom`/`-nurbs` (today `cad-geom`/`cad-nurbs`), callable from any crate; ``
- After: `` `solidcore-numerics`/`-geom`/`-nurbs` (today `solidcore-numerics`/`cad-geom`/`solidcore-nurbs`; `` / `` `solidcore-geom` is a planned cut), callable from any crate; ``
- Verified at `origin/main`: `solidcore/crates/` holds `solidcore-numerics`, `cad-geom` and
  `solidcore-nurbs`; no path named `cad-nurbs` (commit `499f042f57`, a pure rename); no path named
  `solidcore-geom`. The wording matches `prompts/agent-brief.md:71-72`.

## 6. `RULES.md` — the `1\.95` hits (line 53)

- Before: `` `state/`, `logs/`, `briefs/`, `reports/`, and the two bullets that record the old value, in ``
- After: `` `state/`, `logs/`, `briefs/`, and the two bullets that record the old value, in ``
- `grep -rn "1\.95"` in the orchestrator repository returns 22 lines, all under `state/`, `logs/`,
  `briefs/`, plus `RULES.md` and `README.md`; nothing under `reports/`.

## 7. `RULES.md` — three pull request numbers (lines 75-76)

- Before: ``(#34621), checks a cable's bends with `od` (`folds`, `route.body`, a ribbon `section`, #34088)``
- After: ``(#34621), checks a cable's bends with `od` (`folds` #33322, `route.body` #33937, a ribbon`` / `` `section` #34088) and says …``
- Verified against `origin/main` for `skills/solidcraft-checking/reference/check-loop.md`: `folds`
  arrives with merge `7d68f40f9f` (#33322), the ribbon `section` with `047d0dcb7f` (#34088), the
  dedicated `route.body` bullet with `fd41b3fe9a` (#33937).
