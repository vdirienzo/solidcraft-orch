# Brief: fix the CodeRabbit finding on PR #23859 (the shared-centre lift)

PR https://github.com/tangency-labs/solidcraft/pull/23859 (branch `fix-21119`, head `9021831fe1`)
is open, ready for review and green in CI. CodeRabbit reviewed it and found three things. **Two are
valid and must be fixed**; the orchestrator answers the third.

You fix the two. You do NOT touch the pull request's title, its body, its labels or its comments.

## Finding 1 (VALID, the important one) — `crates/sketch/src/solver.rs`

> **Shared-centre lifts can leave the centre on the first chord.**
>
> When two arcs share a centre and their lifts cancel along the first arc's chord, the sum is still
> nonzero. The guard keeps the sum, and the centre stays on that chord. The guard tests only the
> total length of the sum, not whether the centre leaves each chord it lies on.
>
> For example, take centre `(0,0)`, arc 1 from `(8,0)` to `(-8,0)` with radius 8, and arc 2 from
> `(-8,6)` to `(8,-6)` with radius 10. Their lifts `(0,-0.008)` and `(0.006,0.008)` sum to
> `(0.006,0)`. That sum passes the guard and places the centre on the first chord, the line
> `y = 0`. Before this change, the last lift won, and the centre left that chord.
>
> At the lifted pose, the first arc's radius row is then empty. A driving radius dimension on that
> arc can be classified as already determined and refused. The fix does not cover this case.
>
> Require each shared-centre lift to leave every chord that its centre lies on. The check must
> measure the distance from the centre to each chord, not the length of the summed lift. Choose the
> combination rule for cancelling lifts in the design.

**Why it is right.** The current code (in `lift_arc_centres`, `crates/sketch/src/solver.rs`):

```rust
let d = if sum.len() > first.len() * 1e-9 { sum } else { first };
set_point(x, v, at + d);
```

The guard asks "is the sum longer than the first lift?" — it does not ask "does the centre leave
EVERY chord it lies on?". With the example above, the sum `(0.006, 0)` is not parallel to the
second chord but it IS parallel to the first one (`y = 0`), so the centre stays on the first chord,
that arc's radius row is empty at the lifted pose, and a driving radius dimension on it can be
refused again — the very bug #21119 is about. The same class of bug the last review found.

**What to do.** The lift of a centre must leave every chord that centre lies on. Each arc's own
lift is perpendicular to its chord, so it leaves that chord; the sum of two lifts can be parallel to
one of them, as the example shows. Design the rule (which combination of lifts, and how to check
it) and make the check measure **the distance from the moved centre to each chord**, not the length
of the offset. Two arcs of one circle (the same chord line) must keep the behaviour the old
last-write-wins had: their lifts cancel, and the first lift is kept.

**Write the RED test first**, in the area's existing test file
(`crates/engine/tests/unit/cmd/sketch_redundant_tests.rs`, where the tests for #21119 live),
using the example the finding gives: centre `(0,0)`, arc 1 from `(8,0)` to `(-8,0)` with radius
8, arc 2 from `(-8,6)` to `(8,-6)` with radius 10, a driving radius dimension on the first arc. It
must be accepted and drive. Show it failing before the fix.

The tests already in that file must keep passing, in particular
`a_radius_dimension_on_each_of_two_arcs_that_share_a_centre_is_driving` (two half circles with
perpendicular chords that share one centre).

## Finding 2 (VALID, cheap) — `crates/sketch/src/solver.rs`

> **Avoid a full scan for every centre.** For `N` distinct centres, this lookup performs
> `N(N-1)/2` comparisons. With 10,000 sized half circles, one invocation performs 49,995,000
> unsuccessful comparisons. This replaces the previous linear writes on an every-solve path.
>
> Keep the ordered vector and add a variable-to-index lookup. This preserves first-seen order and
> each centre's floating-point accumulation order.

The lookup is `lifts.iter_mut().find(|(w, _, _, _)| *w == v)`. Add the variable-to-index map the
finding describes, keeping the ordered vector (so the first-seen order and the accumulation order
per centre stay as they are). The engine's sketch solver runs on every solve, so this path has to
stay linear.

## Finding 3 (NOT applicable — the orchestrator answers it)

> **Move the lift construction into the kernel layer.** The new vector sum computes geometry in
> `crates/sketch`. Put the shared-centre lift construction in a kernel primitive under
> `solidcore/crates/solidcore`.

The same answer as on #23548: the check that enforces this rule is `cargo xtask app-geometry`, and
its list of crates is `crates/doc`, `crates/engine`, `crates/ui-egui`, `crates/io`, `crates/kernel`
and `crates/geom` — `crates/sketch` is not in it and the ledger `xtask/app-geometry.txt` has no
`crates/sketch` line, so the check passes on this head ("1494 sites compute geometry ...; no new
ones"). The sketch solver is two-dimensional, over the sketch's own points, and the rest of the
crate computes the same way (`nudge_line_angles` and the neighbouring code). Moving a lift of an arc
centre into a kernel primitive is the migration `solidcore/docs/layers.md` describes, one
primitive at a time with its own tests, and it belongs to upstream's own work, not to a bug fix.

## Where you work

- Worktree: `/home/user/solidcraft-wt/issue-21119`, branch `fix-21119`, head `9021831fe1`. Push only
  to `fork` (vdirienzo/solidcraft). **Never push to `origin`.**
- Target dir `CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-21119`
  (already built; reuse it). `nice -n 19`, `--profile ci`.
- One heavy build at a time: take the token with
  `bash ~/.local/share/solidcraft-orch/bin/slot-lock.sh --heavy --take --wait 3600 --owner issue-21119`
  and release it with `--heavy --release` when you are done. Another slot (the #23865 fix) takes the
  same token: wait for it.
- `/tmp` is a tmpfs of 7.7 GB; if a build fails with "No space left on device", check `df /tmp`.

## The gate (before you push)

```
export CARGO_TARGET_DIR=/home/user/.local/share/solidcraft-orch/targets/slot-21119
nice -n 19 cargo test --profile ci -p solidcraft-sketch --lib
nice -n 19 cargo test --profile ci -p solidcraft-engine --lib -- redundant_tests
nice -n 19 cargo clippy --profile ci -p solidcraft-sketch -p solidcraft-engine --all-targets -- -D warnings
nice -n 19 cargo fmt --all -- --check
```

All green. The engine suite has 17 pre-existing failures on this machine (missing fonts, SMLib
tolerances); they fail on the unmodified `main` too and are not yours.

**Commit and push early**: the pull request is open and the maintainer may merge it at any moment
(the last one was merged within minutes of a label). Commit the RED test with a message that says
it is the RED step, push it, and then commit the fix and push again. Write your findings to
`/tmp/opencode/findings-23859-coderabbit.md` **as you go**: a previous agent died before writing
anything and only the worktree survived.

## Your last message

One JSON object and nothing else:

```json
{"verdict": "ready|blocked", "head": "<sha>", "pr": 23859,
 "red": "<the RED test and what it printed before the fix>",
 "green": "<the GREEN result and what it printed after the fix>",
 "rule": "<the rule you chose for the combination of lifts, in one or two sentences>",
 "kept": "<the tests of the branch and their numbers>",
 "gate": "<the gate commands and their result>",
 "blocked": "<what blocks you, or empty>"}
```
