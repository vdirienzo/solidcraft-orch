# Alignment brief B — 2026-12-22: bring `README.md` up to date with upstream's rules

## Where this fits

The SolidCraft orchestrator (`/home/user/Projects/solidcraft-orch/solidcraft-orch`) keeps in
`README.md` the list of the dates on which upstream moved its rules and what moved. Upstream's
rules moved since the last review (snapshot `49ba772859`, 2026-12-15). The person asked to bring
everything up to date. You own **one file: `README.md`**.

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

1. Find in `README.md` the paragraph that starts `**Upstream moved its rules on 2026-11-25, …**`
   and the bullets under it (section 3, "What NOT to do", under "On the work"). Add `2026-12-22`
   to the list of dates and add one bullet, in the same style as the others, saying what moved:
   the minimum Rust in `CONTRIBUTING.md` (1.95 → 1.98, pinned toolchain still 1.99.1) and the five
   MCP skills, with "the gate never holds on them" as the existing MCP bullets say.
2. Read section 7 ("The tests"), the part "**The rules gate**", and check whether anything in it
   is stale after this change (the verdict table, the list of what holds). Change only what is
   really stale.
3. Search the rest of `README.md` for a statement the diff made stale (a tool name, a count, a
   date list that should carry 2026-12-22). Fix only what is really stale and say what you changed.
4. Change nothing else. Do not reword existing text, do not edit any other file.

## Hard rules

- English, always (this repository's documents are English).
- Edit only `README.md`. No commits, no `git add`, no push.
- Do **not** run `bin/rules-snapshot.sh --mark-reviewed` or `--update`: the orchestrator does that
  after the person's order.
- No `cargo`, no writes on GitHub, no subagents.
- The kernel is paused for this box: nothing in this brief asks you to change `solidcore/`,
  `crates/kernel` or its adapter.

## Report

Return: the output of `git diff -- README.md` (the full diff, it is small), then one line per
stale statement you fixed, then anything you found that belongs in another file (without editing
it).
