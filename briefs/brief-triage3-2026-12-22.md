# Triage brief, round 3 — 2026-12-22 (scheduled re-sweep): new candidates since the two reports

## Where this fits

The SolidCraft orchestrator turns an issue of the upstream (`tangency-labs/solidcraft`) into a
pull request from the fork `vdirienzo/solidcraft`. This is the `buscar-issue` node: an agent
chooses the issue; it does not implement it. The person asked for an issue that is **not
complex**. Round 1 and round 2 examined 19 issues and all were dropped:
`briefs/report-triage-2026-12-22.md` and `briefs/report-triage2-2026-12-22.md`. Do not repeat
them. The rules now watch more paths and the snapshot is `a48f9c97b7d0`.

## Hard rules

- **Read-only.** No edits, no commits, no branches, no `cargo`, no pull requests, no comments on
  GitHub, no claims, no labels. Only `gh` reads, `git` reads and file reads.
- **Do not dispatch subagents.**
- Never run `gh pr merge`, `gh pr close`, `gh issue close`.
- The local checkout `/home/user/Projects/solidcraft-orch` is now at `origin/main`; still read
  upstream paths with `git -C /home/user/Projects/solidcraft-orch show origin/main:<path>` (it may
  move during your run).

## Method

Follow `loop/prompts/triage.md` (what is worth taking, the checks, the output contract) and the
same definition of "not complex" as in `briefs/brief-triage-2026-12-22.md`: fix of a few lines in
one or two files under `crates/`, regression test in the existing test file of the area, a test
build affordable on a 12-core 15 GB box, no geometry maths, no kernel, no default change, no
public API change, no new UI piece, no CI change (this box cannot build `solidcore/`,
`crates/kernel`, `crates/kernel-solidcore`, `crates/smlib`). An issue whose fix needs the engine
test build should be weighed against the ~15 GB box too.

The claim check is `bash ~/.local/share/solidcraft-loop/bin/claim-guard.sh <N>` (0 can be
claimed, 2 excluded label, 3 claimed, 4 closed, 6 unknown). Just before you report, run it again
for the issue you chose.

Check (d): the upstream has 1765 open pull requests. Write the list once:

```
gh pr list -R tangency-labs/solidcraft --state open --limit 3000 --json number,title,files \
  > /tmp/opencode/open-prs3.json
jq -r '.[] | select(.files[].path == "<path>") | "\(.number) \(.title)"' /tmp/opencode/open-prs3.json
```

For a pull request that touches the file, read its hunks
(`gh api --paginate repos/tangency-labs/solidcraft/pulls/<n>/files --jq '.[] | select(.filename=="<path>") | .patch'`)
and say whether they overlap the lines the fix would change. A file touched by an open pull
request is a reason to drop the issue; say what the overlap is.

## The new candidates, in the order to examine them

Six new from the loop's funnel (`claim-guard.sh --candidates`, all free):
1. **#36795** Image Relief: the orange tint of the picked face hides the picture in the preview (2026-12-22, area:ui? no area label, 1 comment)
2. **#36934** Split Body, Keep One Piece: no Piece to Keep list and nothing highlights, so the split can't be finished (not reproduced) (2026-12-22, area:ui)
3. **#36883** Convert Mesh, Reconstruct: rounded tapered blocks on a plate fail the check with "UVEdge/UVEdge Gap" (2026-12-22, area:io)
4. **#36900** macOS: nothing in the 3D view can be selected until the design is reopened (not reproduced) (2026-12-22, area:ui)
5. **#36901** Linux, Intel Iris Plus: bodies of a large assembly flicker with GPU tessellation; SOLIDCRAFT_CPU_TESS=1 stops it (2026-12-22, area:render)
6. **#36986** CONVERT TO SHEET METAL: the panels… (2026-12-22, area:render, needs-screenshot)

Eight recent (>= 36700) from the orchestrator's scorer (`bin/next-issue.py --list`) that were not
in the two reports:
7. **#36957** Sketch groups: text on a circle stays at the top w… (2026-12-22)
8. **#36878** Parameters: each added number parameter costs more… (2026-12-22)
9. **#36839** Surface Blend: a G2 or G3 blend from a sheet trimm… (2026-12-22)
10. **#36969** Thicken: a Ruled Surface strip with round corners … (2026-12-22)
11. **#36950** Surface Trim: a cylinder wall cut by a slanting pl… (2026-12-22)
12. **#36941** Extend: the straight edge of a half disc patch is … (2026-12-22)
13. **#36913** Patch: deleting a loop of a 3D sketch can move a p… (2026-12-22)
14. **#36968** Surface Trim: with two keep points, a large sheet … (2026-12-22)

Examine them in this order and **stop at the first one that passes every check**. Spend at most
about 10 minutes on each; if one fails, write the reason in one line and move on. Most of 9-14 are
geometry maths and will fail quickly.

## What you read costs

Search narrow, cap big results by writing them to a file and reading back the slice, read each
file once in ranges, never parse `gh`'s human output.

## Report

Write the full report to
`/home/user/Projects/solidcraft-orch/solidcraft-orch/briefs/report-triage3-2026-12-22.md`
(header `# Triage report round 3 — 2026-12-22`) and return a summary of at most 15 lines. The
report has the same seven parts as round 2 (`briefs/report-triage2-2026-12-22.md`): the contract
of `triage.md` for the chosen issue, the cause `file:function:line` at `origin/main`, the
regression test with the command and the packages it compiles (and whether any is kernel or
solidcore), whether the change is visible in the UI, whether it touches `assets/locales/`, what
could make it bigger, and one line per rejected candidate with the reason.

If no candidate passes, say so and give the two closest with what blocks them. Do not invent a
verdict.
