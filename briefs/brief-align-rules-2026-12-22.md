# Alignment brief A — 2026-12-22: bring `RULES.md` up to date with upstream's rules

## Where this fits

The SolidCraft orchestrator (`/home/user/Projects/solidcraft-orch/solidcraft-orch`) keeps its own
copy of what upstream's rules say and what the orchestrator does about each change, in `RULES.md`.
Upstream's rules moved since the last review (snapshot `49ba772859`, 2026-12-15). The person asked
to bring everything up to date. You own **one file: `RULES.md`**.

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
  exists when you are done, read it and add what it found that is a rule for agents; if it does not
  exist yet, skip it (the orchestrator handles it).

## What to change

1. Read the section `## What upstream changed (...) and what the orchestrator does now` of
   `RULES.md` and the first bullets under it, to match the style: each bullet is
   "**<what> (<date>)**: <what upstream changed, with the file and the commit or PR>. What the
   orchestrator does: <…>". The list is newest first.
2. Add `2026-12-22` to the date list in that heading.
3. Add two bullets at the top of the list:
   - **the minimum Rust is 1.98**: what `CONTRIBUTING.md` says now and what it said, the pinned
     toolchain, and "What the orchestrator does": nothing, the box runs 1.99.1 and no document of
     ours quotes the minimum (checked with `grep -rn "1\.95"` in the orchestrator repo: no hit
     outside `state/`, `logs/`, `briefs/`, `reports/`).
   - **the app's MCP skills**: read the diff and say concretely what changed (the facts, not a
     summary of the summary), and "What the orchestrator does": nothing — these are the MCP's
     skills, our three documents state none of them, and the gate never holds on them.
4. While you have the file open, check the rest of `RULES.md` for a statement the diff made stale
   (a tool name, a count, a limit, a date). Fix only what is really stale and say what you changed.
5. Change nothing else. Do not reword existing bullets, do not touch other sections, do not edit
   any other file.

## Hard rules

- English, always (this repository's documents are English).
- Edit only `RULES.md`. No commits, no `git add`, no push.
- Do **not** run `bin/rules-snapshot.sh --mark-reviewed` or `--update`: the orchestrator does that
  after the person's order.
- No `cargo`, no writes on GitHub, no subagents.
- The kernel is paused for this box: nothing in this brief asks you to change `solidcore/`,
  `crates/kernel` or its adapter.

## Report

Return: the output of `git diff -- RULES.md` (the full diff, it is small), then one line per stale
statement you fixed, then anything you found that belongs in another file (without editing it).
