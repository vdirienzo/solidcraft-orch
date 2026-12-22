# Final review brief — 2026-12-22: the alignment of the orchestrator's rules and the gate's watch list

## What this is

The person asked: update what has to be updated so the orchestrator is up to date, and make the
rules gate keep up to date everything related to how agents have to behave with the repository.
This is the last review of that work, by a reviewer who has not seen it before. It is read-only.

## The change under review

Uncommitted in the working tree of `/home/user/Projects/solidcraft-orch/solidcraft-orch`
(base = HEAD). The package is `/tmp/opencode/review-final-2026-12-22.diff` (stat summary and the
full diff with context of six files):

| File | What changed |
|---|---|
| `RULES.md` | four bullets dated 2026-12-22 and the date in the section heading |
| `README.md` | the date list, four bullets in section 3, one paragraph in section 7 |
| `prompts/agent-brief.md` | the parenthetical that names the maths crates |
| `bin/rules-snapshot.sh`, `bin/rules_gate.py` | the gate watches 26 more paths, all tier `info` |
| `bin/test-rules-gate.sh` | tests for the new paths (sections 11–16) |

**Out of scope, do not report:** the working tree also carries uncommitted changes from
2026-12-15 that this session did not make — in `RULES.md` and `README.md` the dates `2026-12-14`
and `2026-12-15` and the bullets of those dates, in `RULES.md` the `now on call_command` tweak of
the 2026-12-13 bullet, and the other modified files of `git status` (`bin/claim_rule.py`,
`bin/test-claim-rule.py`, four old briefs, `rules-snapshot/`). They are shown in the diff because
the diff is against HEAD; they were there before this session.

The briefs and reports of the session are in `briefs/` (`brief-*-2026-12-22.md`,
`report-*-2026-12-22.md`); `briefs/report-policies-2026-12-22.md` is the sweep that found the rules
outside the gate's old watch list, and `briefs/brief-gate-2026-12-22.md` is the gate's
requirements.

## What to check, in this order

1. **Every new factual claim in `RULES.md` and `README.md` against `origin/main`.** This is the
   main risk: an agent reads these documents and acts on them, so a wrong number, file, section
   name, command, label, PR number or commit is a defect. The upstream checkout
   `/home/user/Projects/solidcraft-orch` is thousands of commits behind, so read with git against
   the ref, never from the working tree:
   `git -C /home/user/Projects/solidcraft-orch show origin/main:<path>` and
   `git -C /home/user/Projects/solidcraft-orch diff 49ba772859..origin/main -- <paths>`.
   Check at least: the Rust minimum 1.98 and the pinned 1.99.1; the section name "Get it running";
   the five MCP skills that moved and the three new reference files; the numbers and names in the
   MCP bullet (counts 1..10000, the expression operators, the PR numbers); the dependency policy's
   rules (14 days, one lockfile pull request per batch, major bumps, `workspace = true`,
   crates.io only) and the `cargo deny` command; the Windows Clippy command and that it is
   required; the stub-kernel step; the labels `checks:refresh` and `render-tests`; the
   `scripts/ci/affected.py` mappings; the icon and UI-architecture rules; the gate's new paths,
   their tier and the count "63 watched paths" in the README paragraph. Report each wrong claim
   with `file:line` and the right value. A claim you cannot verify, name it and say what would.
2. **Consistency.** Nothing in the three documents says the gate does not watch what it now
   watches; the tiers described match `bin/rules_gate.py`; `prompts/agent-brief.md` does not
   contradict `RULES.md`; the README paragraph and the RULES.md bullets say the same thing about
   the `info` tier (reported, never a hold, never in the pack).
3. **The gate's tests** (`bin/test-rules-gate.sh`, sections 11–16): do they pin all 15 fixed
   paths, the three required behaviours (a change in a new path is `info` / `PASS_DRIFT` / not in
   the pack; the root `AGENTS.md` still holds; a path upstream does not have does not break the
   check), a Markdown file added under `skills/` after the review, and a whole-string path match?
   Read the diff; do not re-run the suite unless a specific doubt arises, and then only that part.
4. **English and style.** The repository's documents are English; no leftover Spanish, no broken
   Markdown (a list inside a bullet, a code fence that does not close), no prose line far over
   100 columns.
5. **Scope.** Did anything change that the person did not ask for? Two open decisions were left
   for the person on purpose, and are not findings: whether the labels `checks:refresh` and
   `render-tests` join the list of labels the orchestrator never adds (rule 7), and whether the
   agent brief should say in one line that a fix never adds or bumps a dependency.

## Hard rules

- Read-only: do not change any file, the index, HEAD or any branch.
- Do not dispatch subagents. Do not run `cargo`. Do not write on GitHub. Do not run
  `bin/rules-snapshot.sh --mark-reviewed` or `--update`, and do not run the live gate.

## Report

Your final message is the report. Start with one verdict line:
`final review: clean` or `final review: findings`. Then the findings by severity (Critical,
Important, Minor), each with `file:line`, what is wrong, why it matters and the fix. Then one line
per check you ran that found nothing. No preamble, no closing summary.
