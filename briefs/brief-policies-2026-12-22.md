# Policy sweep brief — 2026-12-22: what changed for agents since the reviewed snapshot

## Where this fits

The SolidCraft orchestrator reviewed upstream's rules at `49ba772859` (2026-12-15). `origin/main`
is now `820addfabba`. The rules gate watches `AGENTS.md`, `CONTRIBUTING.md`, `.agents/skills/`,
`scripts/claim/claim.js`, `scripts/pr-checks/pr-checks.js` and the pull request template; those
are unchanged except one line in `CONTRIBUTING.md` (the minimum Rust went from 1.95 to 1.98).
The person asked whether there are **new policies about how agents have to deal with the
repository**. Your job is to find what the gate does **not** watch.

## Hard rules for this task

- **Read-only.** No edits, no commits, no `cargo`, no pull requests, no comments or any other
  write on GitHub.
- **Do not dispatch subagents.** You are the only agent on this task.
- The local checkout `/home/user/Projects/solidcraft-orch` is at `49ba772859`, more than 20
  commits behind. Read the current state with git against the ref, never from the working tree:
  `git -C /home/user/Projects/solidcraft-orch show origin/main:<path>` and
  `git -C /home/user/Projects/solidcraft-orch diff 49ba772859..origin/main -- <paths>`.

## What to look for

1. **CI workflows.** `git -C /home/user/Projects/solidcraft-orch diff 49ba772859..origin/main --
   .github/workflows/`, and the new `.github/workflows/windows-check.yml`. For every job that is
   new, removed, or whose steps or conditions changed: its name, when it runs (`on:`), whether it
   runs on pull requests from forks, what it requires, and whether a contributor's pull request
   could fail it for a reason that is not about the change. Report names and one line each; do
   not paste the files.
2. **Documentation.** `git -C /home/user/Projects/solidcraft-orch diff --name-status
   49ba772859..origin/main -- docs/ README.md`: list the new pages. Then, in added lines of
   markdown under `docs/` and at the root, find statements that tell agents or contributors what
   they must or must not do (must, never, always, do not, required, forbidden, policy). Quote
   each with `file:line`, two lines at most. Ignore documentation of a feature's behaviour.
3. **Scripts that gate a contribution.** Under `scripts/`, any new or changed file other than
   `claim.js` and `pr-checks.js` that a pull request runs (`scripts/pr-checks/`, `scripts/claim/`,
   `scripts/test-*.sh`, anything a workflow calls): what it now requires.
4. **Anything else that reads as a rule for agents.** Search the added lines of the whole diff in
   non-source files for the words `agent`, `AI-generated`, `LLM`, `assistant`, `policy`:

   ```
   git -C /home/user/Projects/solidcraft-orch diff 49ba772859..origin/main -- '*.md' '*.yml' '*.yaml' '*.js' '*.sh' '*.toml' \
     > /tmp/opencode/policy-diff.txt
   grep -n -i -E '^\+.*(agent|AI-generated|LLM|assistant|policy)' /tmp/opencode/policy-diff.txt | head -80
   ```

   Read only the hits that are rules; say what each one requires.
5. **Stale numbers in the orchestrator's own documents.** Does anything in
   `/home/user/Projects/solidcraft-orch/solidcraft-orch` still quote a value the change made
   stale (the minimum Rust 1.95, a count, a tool name)? `grep -rn "1\.95" <that dir> --include=*.md
   --include=*.sh --include=*.py`. Report the file and line of each hit.

## What you read costs

A tool result stays in your context and is paid again on every later step. Cap big results by
writing them to a file and reading back the slice you need; read each file once, in ranges.

## Report

Write the report to
`/home/user/Projects/solidcraft-orch/solidcraft-orch/briefs/report-policies-2026-12-22.md`
(60 lines at most) and return a summary of at most 12 lines. The report starts with one verdict
line:

`new policies for agents since 49ba772859: none` — or the list, one per line.

Then one section per item above, with the evidence (`file:line`, the job name, the quoted
sentence). Say plainly when a section found nothing. Do not invent a finding.
