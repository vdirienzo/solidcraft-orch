# Brief: fix the two valid CodeRabbit findings on PR #23548 (issue #21119)

The pull request https://github.com/tangency-labs/solidcraft/pull/23548 (branch `fix-21119`, head
`4dc1a02f1dd332cf39f70ed2af861ac85888587d`) is open, ready for review and green in CI. CodeRabbit
left five Minor findings on it. The orchestrator verified them one by one against the code: **two
are valid and must be fixed**, two are wrong for this repository and the orchestrator answers them,
and one is a tidy-up you may take.

You fix the two valid ones. You do NOT touch the pull request's title, its body, its labels or its
comments: the orchestrator answers the threads.

## Where you work

- The worktree is already checked out: `/home/user/solidcraft-wt/issue-21119`, branch `fix-21119`.
- The fork is `fork` (vdirienzo/solidcraft). **Never push to `origin`** (upstream is read-only).
- The target dir is `CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-21119`.
- `nice -n 19` and `--profile ci`. This box is small (12 cores, 15 GB) and **one heavy build at a
  time**: take the token with
  `bash ~/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600 --owner issue-21119`
  and release it with `--heavy --release` when you are done. Another slot (the #9223 capture) is
  waiting for it, so do not hold it longer than you need.
- **`/tmp` is a tmpfs of 7.7 GB and it fills up.** If a build fails with "No space left on device",
  look at `df /tmp` before anything else.

## Finding 1 (VALID, the important one) — `crates/sketch/src/redundancy.rs:115`

> **Use one consistent dependency basis for the final classification.**
> Fix the endpoints of a radius-10 semicircle. Add its radius constraint, then constrain its
> centre onto the chord. At the current pose, `classify_rows` marks the radius dependent and the
> centre-on-chord constraint independent. At the lifted pose, these results reverse. This
> intersection marks neither constraint redundant. The radius and equal-distance arc constraint
> already force the centre onto the chord. The later constraint must remain redundant.
> `determined_by` also loses its explanation here. Reconcile the ordered basis across poses
> instead of intersecting independently selected dependency flags. Preserve the intended case
> where the radius alone becomes driving.

**Why it is right.** The fix in this branch judges the redundancy at TWO poses and intersects the
two flags:

```rust
let (dependent, by) = classify_rows(&j, &owner, blocks.len(), support);
let Some(lifted) = lifted else { return (dependent, by) };
let (_, j, owner) = local_system(sk, lay, blocks, lifted, &col, vars.len());
let (off, _) = classify_rows(&j, &owner, blocks.len(), None);
let dependent: Vec<bool> = dependent.iter().zip(&off).map(|(a, b)| *a && *b).collect();
```

Each `classify_rows` call builds its OWN ordered basis (each block is judged against the rows of
the blocks before it). So the two calls do not answer the same question: at the sketch's own pose
the radius row is zero (the centre is on the chord, `dr/dh = h/r = 0`), so the radius block adds no
rank and the centre-on-chord block takes that rank instead; at the lifted pose the radius row is not
zero, so the radius takes the rank and the centre-on-chord block does not. The intersection then
marks NEITHER as redundant — and the centre-on-chord constraint, which really is implied by the
radius and the arc's own geometry, is silently not reported as redundant any more. **That is a
regression this branch introduced** (before it, the own pose alone reported it as redundant), and
it also loses the `determined_by` explanation, because `by` is read at the own pose only.

**What to do.** Judge the dependency structure in ONE consistent basis, at the pose where the
geometry is well posed. The lifted pose (see `lifted_pose` in `crates/sketch/src/solver.rs`: it
returns `None` when there is no chord arc at all, so nothing changes for the rest of the world) is
that pose: the radius row is not degenerate there, so the radius is correctly independent (the
dimension drives) and the centre-on-chord block, judged in the SAME ordered basis right after it,
is correctly dependent (it stays redundant, with its explanation). Judge how you prefer, but the
invariant is:

- the radius dimension on an exact half circle is **driving** (never redundant, never refused);
- a constraint that the radius and the arc's geometry already imply (the centre on the chord) stays
  **redundant**, and `determined_by` still names what determines it;
- a genuine redundancy unrelated to arcs (a second vertical on a vertical line) stays redundant.

**Write the RED test first**, in the area's own test file, and show it failing before the fix:
`crates/engine/tests/unit/cmd/sketch_redundant_tests.rs` (the file this branch added for #21119)
already has the helper `half_circle(through)` that builds the exact half circle (a line from (0,0) to
(20,0), an arc through (10,10), the line horizontal and dimensioned 20). Add the radius dimension
and then a constraint that puts the arc's centre on the chord, and assert that the second
constraint is reported `"redundant": true` with a non-empty `determined_by`, and that the sketch's
degrees of freedom do not change.

## Finding 2 (VALID) — `crates/sketch/src/solver.rs:3050`

> **Keep each eligible arc's lift when two arcs share a centre.**
> `lift_arc_centres` computes each lift from the recorded original centre `at` and writes it with
> `set_point`. When two eligible arcs share one centre point, the second write replaces the first.
> If the chords are perpendicular, the surviving lift is parallel to the first chord, so the first
> arc's centre remains on its own chord.

**Why it is right.** `lift_arc_centres` writes `at + off * (radius * ARC_LIFT)` per arc. Two arcs
that share one centre point get two writes to the same point: the last one wins, and the first
arc's centre stays on its own chord, so its radius row stays degenerate and the analysis is wrong
for it. Accumulate the offsets of the arcs that share a centre instead of overwriting them (the
lift of a centre is the sum of the lifts of the arcs that use it), and keep the behaviour for arcs
that do not share a centre exactly as it is. If you can build a sketch where two arcs share a
centre (two arcs of one circle, each with a driving radius dimension), write the test that shows
it; if you cannot build that sketch with the commands of the engine, say so in your report and
still fix the accumulation.

## Finding 3 (OPTIONAL, a tidy-up) — `crates/sketch/src/tests.rs:3711`

> **Read the arc radius through `Sketch::radius` instead of computing a distance in the test.**

`Sketch::radius(ci)` is in `crates/sketch/src/model.rs:2098`. Take the suggestion if the value it
returns is the arc's radius (check it before you use it). If `Sketch::radius` returns something
else for an arc, leave the test as it is and say why.

## What must NOT change

- The four cases the branch already proves, all of them must keep their measured behaviour:
  - the exact half circle: the radius dimension drives, `dof 0`, the centre stays on the chord
    (within 1e-9 mm) and the radius stays 10.0 mm;
  - a radius typed as 12: accepted, the centre moves off the chord by 6.63325 mm
    (= sqrt(12² − 10²)) and the arc keeps the line's two ends;
  - the near half circle (through (9,10)): `measured 10.000125`, `dof 0`, unchanged;
  - a genuine redundancy (a second vertical on a vertical line): still `redundant: true`, `dof 1`.
- The fix stays in the application layer. **Do not move geometry into `solidcore/`**: this box does
  not build the kernel, and the sketch solver is not covered by `cargo xtask app-geometry` (its
  `CRATES` list is `crates/doc`, `crates/engine`, `crates/ui-egui`, `crates/io`, `crates/kernel`,
  `crates/geom`; `crates/sketch` is not in it and the ledger `xtask/app-geometry.txt` has no
  `crates/sketch` line). The check passes on this branch: "1494 sites compute geometry ...; no new
  ones".
- No new file per bug: the regression tests go in the area's existing test files.

## The gate (before you push)

```
export CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-21119
nice -n 19 cargo test --profile ci -p solidcraft-sketch --lib
nice -n 19 cargo test --profile ci -p solidcraft-engine --lib -- redundant_tests
nice -n 19 cargo clippy --profile ci -p solidcraft-sketch -p solidcraft-engine --all-targets -- -D warnings
nice -n 19 cargo xtask fmt --check
```

All of them must be green. The engine suite has 17 failures on this machine (missing fonts and
SMLib geometry tolerances) and they fail on the unmodified `main` too: they are not yours.

Push with `git push fork HEAD:fix-21119` (the branch is already on the fork; a plain push is
enough, there is no force push needed unless you rewrite the history — and if you do, use
`--force-with-lease`).

## Your last message

One JSON object and nothing else:

```json
{"verdict": "ready|blocked", "head": "<sha>", "pr": 23548,
 "red": "<the RED test and what it printed before the fix>",
 "green": "<the GREEN result and what it printed after the fix>",
 "cases": "<the four cases, measured after the fix>",
 "gate": "<the gate commands and their result>",
 "blocked": "<what blocks you, or empty>"}
```

Write the same, with more detail, to `/tmp/opencode/findings-21119-coderabbit.md`: your last
message can be cut short, that file cannot.
