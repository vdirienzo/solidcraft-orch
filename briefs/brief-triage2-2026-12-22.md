# Triage brief, round 2 — 2026-12-22: the orchestrator's scorer candidates

## Where this fits

The SolidCraft orchestrator turns an issue of the upstream (`tangency-labs/solidcraft`) into a
pull request from the fork `vdirienzo/solidcraft`. This is the `buscar-issue` node of
`workflow.yaml`: an agent chooses the issue; it does not implement it. The person asked for an
issue that is **not complex**.

Round 1 examined the 13 candidates of the loop's funnel and dropped all of them; its report is
`/home/user/Projects/solidcraft-orch/solidcraft-orch/briefs/report-triage-2026-12-22.md`. Do not
repeat it. Round 2 examines the candidates the orchestrator's own scorer keeps
(`python3 bin/next-issue.py --list`, 448 kept of 5561 open issues), which the loop's funnel does
not reach: its list is the 100 newest issues with the `bug` label.

## Hard rules for this task

- **Read-only.** No edits, no commits, no branches, no `cargo` builds or tests, no pull requests,
  no comments on GitHub, no claims, no labels. Only `gh` reads, `git` reads and file reads.
- **Do not dispatch subagents.** You are the only agent on this task.
- Never run `gh pr merge`, `gh pr close`, `gh issue close`, or anything that writes to GitHub.

## Method

Follow `/home/user/Projects/solidcraft-orch/solidcraft-orch/loop/prompts/triage.md`: it is the
loop's triage specification (what is worth taking, the five checks, the output contract). The
parts that do not apply to you are the claim and the PR: you never claim. The same checks and
the same definition of "not complex" are in
`/home/user/Projects/solidcraft-orch/solidcraft-orch/briefs/brief-triage-2026-12-22.md`; read
sections "What 'not complex' means here" and "The checks, per issue" there.

Two corrections to what round 1 did:

- **Check (d), open pull requests touching the same files.** The upstream has 1746 open pull
  requests, so `--limit 200` truncates. Write the whole list to a file once and filter it there:

  ```
  gh pr list -R tangency-labs/solidcraft --state open --limit 3000 --json number,title,files \
    > /tmp/opencode/open-prs.json
  jq -r '.[] | select(.files[].path == "<path>") | "\(.number) \(.title)"' /tmp/opencode/open-prs.json
  ```

  For a pull request that touches the file, read its hunks
  (`gh api --paginate repos/tangency-labs/solidcraft/pulls/<n>/files --jq '.[] | select(.filename=="<path>") | .patch'`)
  and say whether they overlap the lines the fix would change. A file touched by an open pull
  request is a reason to drop the issue, whatever the hunks; say what the overlap is so that a
  person can decide.
- **The claim check** is the loop's guard, which reads the issue timeline and the bodies of the
  open pull requests: `bash ~/.local/share/solidcraft-loop/bin/claim-guard.sh <N>` (0 = claimable,
  3 = claimed, 4 = closed, 6 = unknown). Run it for the issue you choose, right at the end.

## The candidates, in the order to examine them

1. **#36718** Save: 'Model cache not saved: feature X has an error' on a design with no bodies, where there is nothing to store
2. **#35223** [Bug] Drawing Dimension: Unable to dimension overa… (read the full title from the issue)
3. **#36698** Sketch: Tangent leaves an arc slightly off (0.0000…)
4. **#36753** Transform Face: a pocket floor turned past a close…
5. **#36009** Elipse pas reconnue comme surface dans une esquiss…
6. **#35086** Joints: a body transferred into a jointed componen…

Examine them in this order and **stop at the first one that passes every check**. Spend at most
about 10 minutes on each; if one fails, write the reason in one line and move on.

## Reading the code

The local checkout `/home/user/Projects/solidcraft-orch` is 20 commits behind, so read the
current code with git against the ref `origin/main` (`6fc7c8262c`), not from the working tree:

```
git -C /home/user/Projects/solidcraft-orch grep -n "<pattern>" origin/main -- <path>
git -C /home/user/Projects/solidcraft-orch show origin/main:<path>
```

## What you read costs

A tool result stays in your context and is paid again on every later step. Search narrow
(`--json` with `--jq` for `gh`, a `path` for `grep`), cap big results by writing them to a file
and reading back the slice you need, read each file once in ranges. Never parse `gh`'s human
output.

## Report

Write the full report to
`/home/user/Projects/solidcraft-orch/solidcraft-orch/briefs/report-triage2-2026-12-22.md`
and return a summary of at most 15 lines. The report has:

1. The contract of `triage.md` for the chosen issue: `issue`, `titulo`, `area`, `esfuerzo`,
   `repro disponible`, `PR en conflicto`, `PR que lo reclama`, `claim-guard`, `veredicto`,
   `motivo`.
2. **The cause**: `file:function:line` at `origin/main`, with the two or three lines of code
   involved quoted, and the fix in one or two sentences (the literal code when it is short).
3. **The regression test**: the existing test file and module it goes in, what it asserts, and
   the exact command that runs it (package and filter). Say which packages that command compiles
   and whether any of them is `solidcore/`, `crates/kernel`, `crates/kernel-solidcore` or
   `crates/smlib` (this box cannot build those).
4. Whether the change is visible in the UI (it then needs before and after screenshots) or not.
5. Whether the fix touches the message catalogs under `assets/locales/`.
6. Anything that could make it bigger than it looks (a second call site, a shared helper, a
   golden, a test that would have to change).
7. One line per candidate you rejected, with the reason.

If no candidate passes, say so and give the two closest ones with what blocks them. Do not
invent a verdict.
