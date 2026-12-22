# Triage brief — 2026-12-22: pick ONE issue that is cheap and verifiable

## Where this fits

The SolidCraft orchestrator turns an issue of the upstream (`tangency-labs/solidcraft`) into a
pull request from the fork `vdirienzo/solidcraft`. This is the `buscar-issue` node of
`workflow.yaml`: an agent chooses the issue; it does not implement it. The person asked for an
issue that is **not complex**, so the choice has to favour the cheapest verifiable bug.

## Hard rules for this task

- **Read-only.** No edits, no commits, no branches, no `cargo` builds or tests, no pull requests,
  no comments on GitHub, no claims, no labels. Only `gh` reads, `git` reads and file reads.
- **Do not dispatch subagents.** You are the only agent on this task.
- Never run `gh pr merge`, `gh pr close`, `gh issue close`, or anything that writes to GitHub.

## Method

Follow `/home/user/Projects/solidcraft-orch/solidcraft-orch/loop/prompts/triage.md`: it is the
loop's triage specification (filters, what is worth taking, the five checks, the output
contract). The parts that do not apply to you are the claim and the PR: you never claim.

The candidate list below is what the loop's funnel returned today
(`bash ~/.local/share/solidcraft-loop/bin/claim-guard.sh --candidates`, rc=0, 13 candidates,
scanned 2026-12-22). It is already filtered by labels and by claims, so do not repeat those
filters; do run the guard once for the issue you choose, to confirm it right now:

```
bash ~/.local/share/solidcraft-loop/bin/claim-guard.sh <N>     # 0 = claimable, 3 = claimed, 6 = unknown
```

## The candidates, in the order to examine them

1. **#36487** Create Issue: reports from some tools are titled with an internal key such as 'ui.gusset_title'
2. **#36607** sketch.text: `font: "Arial"` with `bold` or `italic` is drawn in Arial Narrow when Arial Narrow is installed
3. **#36544** Update Links: renaming a body in the linked design breaks every host feature that uses it
4. **#36538** Hole: clicks can take sketch points hidden behind the part, and one OK then drills from both sides without saying so
5. **#36567** Right to left: words in reverse order in the Drawing Browser and in text fields, and wrapped text with its lines bottom to top
6. #36706 Timeline / Move Copy: Chained Move/Copy with rotation stores a hardcoded world pivot instead of evaluating relative to the moved input body
7. #36576 Minimum Radius: the inner wall of a shelled spline part has no reading and is called straight
8. #36676 Project to Surface drops part of a circle that crosses a cylinder's seam and outline
9. #36579 STEP import: many ISO short entity names aren't recognised, so files are refused as 'no bodies' or read at the wrong size
10. #36372 Convert Mesh, Reconstruct: at a tight tolerance it reports success, but the solid is up to 3.6 mm away from the mesh
11. #36275 Assemblies: dragging an arm in a flexible linked subassembly leaves its revolute joint unchanged with Local joint selected
12. #36345 OpenGL: grey patches over faces in the Perspective view (reversed depth loses its precision)
13. #36440 CI: the Linux tests job may run an outdated xtask from the shared build disk

Examine them in this order and **stop at the first one that passes every check**. Spend at most
about 10 minutes on each; if one fails, write the reason in one line and move on. If none of the
first five passes, continue down the list.

## What "not complex" means here

- The fix is a few lines (say under 20) in one or two files under `crates/`.
- The regression test goes into the **existing** test file of the area (never a new file named
  after the bug, upstream issue #3226), and it can fail before the fix and pass after it.
- The test build is affordable on a 12-core, 15 GB box: prefer a leaf crate over the engine or
  the UI crate; say which packages the test command compiles.
- No geometry maths, no kernel, no default change, no public API change, no new UI piece, no
  CI or workflow change. This box **cannot** build or test `solidcore/`, `crates/kernel`,
  `crates/kernel-solidcore` or `crates/smlib`: an issue whose cause is there is dropped.

## The checks, per issue

a. Read the issue and its comments (`gh issue view <N> -R tangency-labs/solidcraft --json
   number,title,labels,state,body,comments`). Drop it on "Duplicate of #N", "Cluster note", "the
   fix belongs in the kernel", "already fixed", or a maintainer decision.
b. Is it still open, without `in progress`, and not claimed by an open pull request? The guard
   answers the claim; confirm with `gh pr list -R tangency-labs/solidcraft --state open --search
   "<words of the title>" --json number,title,files`.
c. Is it reproducible in about 15 minutes from what the issue says?
d. Does an open pull request touch the files the fix would touch? If so, drop it.
e. **Locate the cause in the code** at `origin/main` (`6fc7c8262c`): file, function, line. The
   local checkout `/home/user/Projects/solidcraft-orch` is 20 commits behind, so read the
   current code with git against the ref, not from the working tree:

   ```
   git -C /home/user/Projects/solidcraft-orch grep -n "<pattern>" origin/main -- <path>
   git -C /home/user/Projects/solidcraft-orch show origin/main:<path>
   git -C /home/user/Projects/solidcraft-orch log --oneline 49ba772859..origin/main -- <path>
   ```

   If the cause is in a vetoed area (see "not complex"), drop the issue.

## What you read costs

A tool result stays in your context and is paid again on every later step. Search narrow
(`--json` with `--jq` for `gh`, a `path` for `grep`, `files_with_matches` before content), cap
big results by writing them to a file and reading back the slice you need, read each file once
in ranges. Never parse `gh`'s human output.

## Report

Write the full report to
`/home/user/Projects/solidcraft-orch/solidcraft-orch/briefs/report-triage-2026-12-22.md`
and return a summary of at most 15 lines. The report has:

1. The contract of `triage.md` for the chosen issue: `issue`, `titulo`, `area`, `esfuerzo`,
   `repro disponible`, `PR en conflicto`, `PR que lo reclama`, `claim-guard`, `veredicto`,
   `motivo`.
2. **The cause**: `file:function:line` at `origin/main`, with the two or three lines of code
   involved quoted, and the fix in one or two sentences (the literal code when it is short).
3. **The regression test**: the existing test file and module it goes in, what it asserts, and
   the exact command that runs it (package and filter). Say which packages that command compiles.
4. Whether the change is visible in the UI (it then needs before and after screenshots) or not.
5. Whether the fix touches the message catalogs under `assets/locales/`.
6. Anything that could make it bigger than it looks (a second call site, a shared helper, a
   golden, a test that would have to change).
7. One line per candidate you rejected, with the reason.

If no candidate passes, say so and give the two closest ones with what blocks them. Do not
invent a verdict.
