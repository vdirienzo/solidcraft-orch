# Alignment brief C — 2026-12-22: the agent brief, and an audit of the orchestrator's documents

## Where this fits

The SolidCraft orchestrator (`/home/user/Projects/solidcraft-orch/solidcraft-orch`) renders
`prompts/agent-brief.md` into the brief every agent gets. Upstream's rules moved since the last
review (snapshot `49ba772859`, 2026-12-15). The person asked to bring everything up to date. You
own **one file, `prompts/agent-brief.md`**, and you audit the rest of the repository read-only.

## The facts (already verified by the orchestrator)

- Reviewed snapshot: `49ba772859` (2026-12-15). Current upstream: `origin/main` (`820addfabba`
  when this was written; it moves, so read against `origin/main`).
- `bash bin/rules-snapshot.sh --diff` reports 6 watched files changed, +45/−55:
  1. **`CONTRIBUTING.md`**, one line, in "Setting up": the minimum Rust is now "Rust 1.98 or newer
     (`rust-version` in Cargo.toml, required by the TypeScript parser in `craft-script`)"; it was
     "Rust 1.95 or newer (`rust-version` in Cargo.toml, required by egui/eframe 0.36)". The pinned
     toolchain (`rust-toolchain.toml`) is still 1.99.1, and the box runs 1.99.1.
  2. **`skills/solidcraft-checking/SKILL.md`, `-mechanisms`, `-modeling`, `-plugins`,
     `-sheetmetal`**: the app's MCP server skills (how an agent drives the SolidCraft MCP). Three
     reference files were added: `skills/solidcraft-modeling/code-mode.md`,
     `skills/solidcraft-plugins/reference/usage-counters.md`,
     `skills/solidcraft-plugins/references/quickstarts.md`.
- Nothing else in the watch list moved: `AGENTS.md`, `CLAUDE.md`, `.agents/skills/**`,
  `scripts/claim/claim.js`, `scripts/pr-checks/pr-checks.js`,
  `.github/pull_request_template.md`, `docs/book/src/dev/contributing.md`,
  `docs/book/src/dev/testing.md`, `solidcore/docs/layers.md`.
- The upstream checkout `/home/user/Projects/solidcraft-orch` is at `49ba772859`, more than 20
  commits behind. Read the current text with git against the ref, never from the working tree:

  ```
  git -C /home/user/Projects/solidcraft-orch diff 49ba772859..origin/main -- CONTRIBUTING.md skills/
  ```

- A parallel read-only sweep is looking for new rules in paths the gate does not watch. If
  `/home/user/Projects/solidcraft-orch/solidcraft-orch/briefs/report-policies-2026-12-22.md`
  exists when you are done, read it and fold what it found that is a rule for agents into your
  audit; if it does not exist yet, skip it (the orchestrator handles it).

## What to do

1. **The brief.** Read `prompts/agent-brief.md` once. Does anything in it become stale or wrong
   after the change above, or should anything be added? The brief carries upstream's hard rules
   verbatim through the `{{UPSTREAM_RULES}}` placeholder, so it does not quote them itself; check
   the template's own text (tool names such as `execute` or `list_commands` or `call_command`,
   counts, a Rust version, a date). If a change is needed, make it, minimal and in the file's
   style. If none is needed, say so; an empty diff is a valid result.
2. **The audit, read-only.** Search the rest of the orchestrator repository for statements the
   change made stale. At least:
   - `grep -rn "1\.95\|egui/eframe" <repo> --include=*.md --include=*.sh --include=*.py`
   - `grep -rn "list_commands\|\bexecute\b" <repo> --include=*.md --include=*.py --include=*.sh`
     (the MCP tool names the skills renamed on 2026-12-14/15 and that changed again now)
   - the date lists of upstream rule changes: `grep -rn "2026-12-15\|2026-12-14" <repo> --include=*.md`
     in `docs/`, `HANDOFF.md`, `briefs/brief-triage.md`, `loop/prompts/`, `bin/`.
   For each hit decide whether it is really stale (a statement about upstream that is no longer
   true) or only a mention that stays correct. Report the stale ones as `file:line` plus the
   sentence and the change you would make. **Do not edit those files.**
3. Do not edit anything except `prompts/agent-brief.md`.

## Hard rules

- English, always (this repository's documents are English).
- No commits, no `git add`, no push.
- Do **not** run `bin/rules-snapshot.sh --mark-reviewed` or `--update`: the orchestrator does that
  after the person's order.
- No `cargo`, no writes on GitHub, no subagents.
- The kernel is paused for this box: nothing in this brief asks you to change `solidcore/`,
  `crates/kernel` or its adapter.

## Report

Return: the output of `git diff -- prompts/agent-brief.md` (or "no change needed, because …"),
then the audit list (stale hits with `file:line` and the suggested change; then one line saying
how many hits you checked and how many were only mentions), then anything else that looked wrong
without your being sure (say what would settle it).
