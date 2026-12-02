# Brief: triage cycle 6 — pick the issue, prove it, claim it, write the implementer's brief

You are the triage agent of the SolidCraft orchestrator. Nobody is watching and you cannot ask
questions. Your job: pick ONE issue worth fixing, prove it still happens on the current `main`,
claim it, and write the brief that the implementer agent will follow. **You do NOT implement the
fix.**

## The machine (it is the law)

- 12 cores, 15 GB RAM, no swap. **One heavy build at a time.**
- Your scratch target dir (build the CLI here, not in a slot's):
  `/home/user/.local/share/solidcraft-orch/targets/triage` — it is a **warm 50 GB cache**, reuse it,
  do not create another one. `CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/triage`
- Around a big build take the heavy token and give it back:
  ```bash
  bash /home/user/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600
  bash /home/user/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --release
  ```
  If the token is taken and the owner is dead, release it and say so in your report.
- Build with `nice -n 19` and `--profile ci`. The CLI lands at
  `/home/user/.local/share/solidcraft-orch/targets/triage/ci/solidcraft-cli`.
- The upstream checkout is `/home/user/Projects/solidcraft-orch` (remotes: `origin` = upstream
  tangency-labs/solidcraft, `fork` = ours vdirienzo/solidcraft). It is at `origin/main`
  (`59eca8d7e8`). Agents read code there.
- The orchestrator's tools live in `/home/user/Projects/solidcraft-orch/solidcraft-orch` (`bin/`).
- **Push ONLY to the fork.** NEVER push to `origin`.
- English in everything public.
- **Never** merge, never enqueue, never add or ask for `approved-for-ci` or `ready to merge`, never
  comment on the issue or the PR, never open more than one PR.
- Read `/home/user/Projects/solidcraft-orch/solidcraft-orch/RULES.md` and the upstream `AGENTS.md`
  before you start. `AGENTS.md` is the law; `RULES.md` says what this box can and cannot do.

## What to do

### 1. Pick the issue

The orchestrator's scorer ranks the open issues of upstream:

```bash
cd /home/user/Projects/solidcraft-orch/solidcraft-orch
python3 bin/next-issue.py --list      # every candidate, why it was kept, and its score
python3 bin/next-issue.py --explain <N>
python3 bin/issue-card.py <N>          # the card: flags a kernel cause, a crash with no replay, etc.
```

**Do NOT take #23298** (COIL: "the coil's profile must be on a plane through its axis"): upstream
already fixed it. PR #23310 (merged 2026-11-27T23:25Z) restored the 0.50 behaviour for a section
across the axis, and its regression test
`coil_cuts_from_end_face_sectors_make_helical_flutes` in
`crates/engine/src/cmd/features_more_tests.rs` is #23298's own scenario (a Ø10 × 100 shaft whose
end face is split into 45° sectors, four of them cut as coils). Do not claim it, do not comment on
it.

Try the candidates in the order the scorer gives them (highest score first), and also consider the
two that the previous session left in the queue:

- **#23014** — isometric dimensions are read wrong: the default `reading` is Projected.
- **#23508** — curves of equation: degrees vs radians (no maintainer triage yet).

For each candidate you intend to try:

- Read the issue and its whole discussion. `gh issue view <N> -R tangency-labs/solidcraft` works;
  `gh issue view --comments` does NOT work on this repo (GraphQL "Projects (classic)"): read the
  comments with `gh api repos/tangency-labs/solidcraft/issues/<N>/comments`.
- **Check whether upstream already fixed it** (this is the cheapest check and it saves the whole
  cycle): look at the issue's own state and labels, then
  ```bash
  cd /home/user/Projects/solidcraft-orch
  git log --oneline origin/main --since=2026-09-01 --grep="#<N>"
  git log --oneline -S "<the error text of the issue>" origin/main -- crates/ solidcore/ apps/
  ```
  A recent merge that fixes it means: **drop the candidate, do not claim it**, and say so in your
  report with the commit and the PR.
- Check the issue card (`bin/issue-card.py <N>`) for the flags: a kernel cause, a crash with no
  replay, a platform-only bug, more than 300 lines of diff.
- Download any attached design into a scratch dir of your own (`/tmp/opencode/triage-<N>/`), never
  into the repo.

### 2. Prove the issue still happens on the current `main`

**REPRODUCE FIRST. Nothing else matters until the symptom is on the current `main`.**

- Rebuild the CLI if the checkout moved under it (the warm cache makes this incremental):
  ```bash
  cd /home/user/Projects/solidcraft-orch
  CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/triage nice -n 19 \
    cargo build --profile ci -p solidcraft-cli
  ```
- Reproduce headlessly. The tools:
  - `solidcraft-cli run <script.json> --in "<design.sc>" --results` runs a command script on a
    design and prints the results (and the error of the step that failed);
  - `solidcraft-cli eval <script.json> --in "<design.sc>"` measures;
  - `solidcraft-cli script <design.sc>` prints the design's history as a command script, which is
    often the fastest way to see what to replay;
  - `solidcraft-cli --help` lists everything.
  A command script is a JSON array of `[command, params]` steps, the same shape the issues print
  under "Settings and selection".
- **If the symptom does not reproduce on the current `main`, drop that candidate and say so with
  the evidence.** A candidate that does not reproduce is not worth a PR: do not claim it.
- For an issue whose failure is a dialog interaction, find the engine-level decision that produces
  it and reproduce THAT headlessly (the command the app sent with the wrong parameters, or the code
  path that refuses it). If you cannot reproduce it headlessly at all, drop it: an issue we cannot
  verify is an issue we cannot fix with evidence.
- **Locate the cause and the layer.** The cause must be in the app layer — `crates/engine`,
  `crates/doc`, `crates/sketch`, `crates/ui-egui`, `apps/solidcraft-cli` — or the issue is out of
  reach for this box. **If the fix would have to land in `solidcore/` or `crates/kernel`, the
  answer is `blocked`** (this box has 15 GB and does not build the kernel; upstream accepts those
  PRs, our veto is about the machine, not the repo). Write down the file and the line of the cause
  either way.
- **Decide the scope.** An issue can carry two different things behind one message (a bug and a
  product decision). Use the three tests that worked last time:
  1. Is there a **checkable rule** ("the image must change when the appearance changes")? If yes,
     it is a bug; if not, it is a decision.
  2. Does upstream **document** the behaviour? A documented behaviour is the contract; changing it
     is a change of a default, not a fix.
  3. Did a **maintainer** ask for it? The issue has 0 comments and the label `needs-triage`: nobody
     asked for the big half. The precedent of the repo is to ask for the decision before opening a
     PR.
  Keep the fix on the small half and say so.

### 3. Claim the one you picked

```bash
cd /home/user/Projects/solidcraft-orch/solidcraft-orch
bash bin/prepare-slot.sh <N> orch-session      # claim verify + lock + worktree + target dir
```
It creates `/home/user/solidcraft-wt/issue-<N>` on branch `fix-<N>` from `origin/main` and prints
the path of the brief it rendered. Exit 3: the issue is not free (someone else's PR is lower) —
pick another. Exit 6: the card says the cause is in the kernel — pick another.

Then, in that worktree:

```bash
git commit --allow-empty -m "claim: #N"
git push fork HEAD:fix-<N>
```
and open the DRAFT pull request against upstream:
```bash
gh pr create -R tangency-labs/solidcraft --head vdirienzo:fix-<N> --base main --draft \
  --title "<Area>: <what the user now gets> (#N)" --body-file <your body file>
```
- The **draft** title carries the issue number: the claim bot reads the number there.
- The body must have, in this order: a `## Change` section saying what the user gets now and what
  happened before, in plain English, without the names of internal functions; the line `Fixes #N`;
  the line `Changes a default: no` (if the change alters behaviour users rely on, it is
  `yes - <what>, old behaviour kept behind preference <name>` — decide honestly and say which one
  you chose in your report); a `## Validation` section with the reproduction you measured (leave a
  placeholder, the implementer fills it in); and the `## Screenshots of the behavior` heading from
  the upstream template (`.github/pull_request_template.md` in the worktree has the whole template:
  read it and keep its headings).
- The title's form is `Area: what the user or caller now gets, in plain words` — the area is what
  people recognise (Sketch, Sheet metal, Patterns, STEP import, ...), the behaviour is in the
  present tense, under about 100 characters, important words first. Examples of merged titles:
  - `Shell: a feature narrower than twice the wall stays solid instead of refusing the shell`
  - `Split Body: an open sheet of one face splits a body`

Then verify the claim:
```bash
bash bin/claim-verify.sh <N> --our-pr <PR>     # exit 0 = ours
```
Exit 1: someone else won — close your draft PR (one English line saying the claim was lost to the
lower-numbered PR) and pick another candidate. Exit 2: it could not be checked; report and stop.

### 4. Write the implementer's brief

Write `/home/user/.local/share/solidcraft-orch/briefs/brief-<N>-fix.md` with everything the
implementer needs and nothing it can read on disk for itself:

- the issue number and title, the PR number, the worktree path, the branch, the target dir
  (`bash bin/slot-target-dir.sh --slot <N>`);
- the **exact** reproduction command and the **exact** error it gives today;
- the measured evidence (face counts, volumes, error strings, the steps of the script);
- the place in the code where the cause is (file and line) and what you think is wrong there;
- the method: **REPRODUCE FIRST**, then a RED test in the **EXISTING test module of the area**
  (never a new per-bug test file), then the smallest fix, then GREEN;
- the hard rules from `AGENTS.md` (never crash: no `unwrap`/`expect`/`panic` in non-test code;
  layering; a regression test goes in the area's existing test file; English everywhere; no
  generated files; a new user-visible string goes to `assets/locales/pending/<slug>.json`; a
  changed default needs a format legacy value);
- the machine limits (12 cores, 15 GB, one heavy build at a time, `nice`, `--profile ci`, the
  heavy token);
- the deliverable: commit and push to the fork after every commit that builds, never push to
  origin, never merge, never mark the PR ready, never comment, never clean up the worktree or the
  target dir, and end with the JSON verdict
  `{"verdict": "ready|blocked", "pr": <PR>, "head": "<sha>", "proof": "...", "fast": "...",
  "blocked": "..."}`.

## Write your findings on disk as you go

Write `/tmp/opencode/findings-<N>.md` **while you work**, not at the end: a subagent can die
without answering, and the file is what survives. The orchestrator reads that file, not your word.

## What to report

One JSON object and nothing else:

```json
{"issue": <N>, "title": "<the issue title>", "pr": <PR>, "claim": "<the claim-verify verdict>",
 "reproduce": "<the exact command and the exact error it gives today>",
 "cause": "<file and line where the cause is, and why>",
 "layer": "<the crate the fix would land in>",
 "rejected": "<the candidates you dropped and why: already fixed, by design, kernel, or not verifiable headlessly>",
 "evidence": "<the measured numbers>",
 "brief": "/home/user/.local/share/solidcraft-orch/briefs/brief-<N>-fix.md",
 "findings": "/tmp/opencode/findings-<N>.md"}
```
