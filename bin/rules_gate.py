#!/usr/bin/env python3
# ---------------------------------------------------------------------------
# rules_gate.py - before a NEW issue is claimed: are upstream's rules the ones
# this orchestrator reviewed? Run it through bin/rules-gate.sh (it resolves
# the paths of the machine first).
#
# WHY THIS EXISTS (2026-12-02): the rules check existed, but it could not stop
# anything that mattered.
#   - bin/wave.sh refreshed the snapshot BY ITSELF when only AGENTS.md or a
#     skill moved (`rules-snapshot.sh --update`), and that refresh also wrote
#     rules-snapshot/REVIEWED: the record that says "our documents were read
#     against this change". Nobody had read them. On 2026-12-02 upstream
#     changed a hard rule of AGENTS.md (a feature's own math goes in a
#     SolidCraft feature crate through kernel-api, not in solidcore) and the
#     next wave would have swallowed it.
#   - when the check could not run (no network), the wave started agents
#     anyway, with no limit on how old the rules were.
#   - an agent that resumes a slot works in a worktree born from ITS branch,
#     not from origin/main: the AGENTS.md and the skills it reads there are
#     the ones of its base, which can be days old.
#   - nothing recorded which rules an agent was dispatched under.
#
# WHAT IT DOES, IN ORDER:
#   1. REUSES a recent verdict (RULES_REUSE_MIN, 15 min) when the manifest did
#      not change: the wave and prepare-slot.sh ask in the same minute, and
#      the second one does not fetch again.
#   2. FETCHES upstream, with retries (RULES_FETCH_RETRIES, 3).
#   3. ASKS THE ONE IMPLEMENTATION of the hashes: bin/rules-snapshot.sh
#      --check --no-fetch. This script does not hash anything itself.
#   4. CLASSIFIES every file that moved:
#        hold  the orchestrator's code imitates it (claim.js, pr-checks.js,
#              the PR template), AGENTS.md (the hard rules and the router),
#              a skill of the claim and PR process, or a CONTRIBUTING.md
#              section about sending a change, the rules or the tests;
#        pack  any other dev skill or document the agent reads: the agent
#              gets upstream's diff verbatim in its brief, and we go on;
#        info  information only: the app's MCP server (skills/, conjure_*.md),
#              the agent instructions of a subdirectory, the dependency
#              policy, what a pull request has to pass and the rules for
#              agents that live in design documents (2026-12-22). Reported
#              in the verdict and in pending-review.md; never a hold, and
#              the diff never goes into an agent's brief.
#   5. WRITES THE PACK: state/rules/pack-<sha>.md, upstream's "Hard rules"
#      section of AGENTS.md copied word for word, plus the diff of what moved
#      since the review. bin/prepare-slot.sh puts it in the agent's brief.
#   6. LEAVES THE TRACE: state/rules/last-check.json (the verdict, the
#      commits, the drift), state/rules/history.jsonl (one line each time the
#      verdict or upstream changes) and state/rules/pending-review.md (what a
#      person has to review, while there is something to review).
#
# IT NEVER MARKS ANYTHING AS REVIEWED. That is `bash bin/rules-snapshot.sh
# --mark-reviewed`, and only a person (or a subagent a person sent) runs it,
# AFTER aligning RULES.md and prompts/ with the diff.
#
# A CHECK THAT COULD NOT RUN IS NOT A GREEN: if the fetch fails, the last
# good check is used when it is younger than RULES_FALLBACK_MAX_H (24 h);
# older than that, the answer is UNKNOWN (exit 6) and no new issue starts.
# A transient network failure never stops the loop; a week offline does.
#
# USAGE:
#   bash bin/rules-gate.sh            # the verdict, for a person or a log
#   bash bin/rules-gate.sh --env      # KEY=VALUE lines, for prepare-slot.sh
#   bash bin/rules-gate.sh --json     # the record of state/rules/last-check.json
#   ... [--fresh] (do not reuse a recent verdict) [--no-fetch]
#
# EXIT CODES (the exit code IS the verdict):
#   0  PASS           the rules are the reviewed ones
#      PASS_DRIFT     something an agent reads moved, nothing that holds: the
#                     pack carries the diff, and a person reviews it later
#      PASS_FALLBACK  upstream could not be read; the last good check is recent
#   1  HOLD           a rule that holds moved (or there is no snapshot): no
#                     NEW issue starts until --mark-reviewed
#   6  UNKNOWN        it could not be checked and the last good check is old
#   2  usage error
# ---------------------------------------------------------------------------
import argparse
import datetime as dt
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

# The files whose change stops new issues.
CODE_FILES = (
    "scripts/claim/claim.js",
    "scripts/pr-checks/pr-checks.js",
    ".github/pull_request_template.md",
)
PROCESS_SKILLS = (
    ".agents/skills/solidcraft-contributing/SKILL.md",
    ".agents/skills/solidcraft-file-pr/SKILL.md",
    ".agents/skills/solidcraft-babysit-pr/SKILL.md",
    ".agents/skills/solidcraft-full-stop/SKILL.md",
    ".agents/skills/solidcraft-takeover/SKILL.md",
)
# CONTRIBUTING.md is long and mostly for people: only these sections hold.
CONTRIBUTING_HOLD_SECTIONS = ("Sending a change", "Rules that aren't negotiable", "Tests")
# The paths the gate only REPORTS (2026-12-22): files that tell agents how to
# work with the repository and are neither imitated by the orchestrator nor
# copied into an agent's brief. bin/rules-snapshot.sh watches them; a change
# in one of them is drift in the verdict and in state/rules/pending-review.md,
# it never holds, and its diff never reaches build_pack. The words are the
# gate's own, one per group of the brief (briefs/brief-gate-2026-12-22.md).
INFO_FILES = {
    # Agent instructions in a subdirectory (the root AGENTS.md holds).
    "assets/AGENTS.md": "instructions for agents in a subdirectory",
    "crates/look/icons/AGENTS.md": "instructions for agents in a subdirectory",
    "solidcore/AGENTS.md": "instructions for agents in a subdirectory",
    # The dependency policy and the config that enforces it.
    "docs/dependencies.md": "the dependency policy and the config that enforces it",
    "deny.toml": "the dependency policy and the config that enforces it",
    # What a pull request has to pass.
    ".github/workflows/ci.yml": "what a pull request has to pass",
    ".github/workflows/windows-check.yml": "what a pull request has to pass",
    ".github/workflows/pr-checks.yml": "what a pull request has to pass",
    ".github/workflows/claim.yml": "what a pull request has to pass",
    "scripts/ci/affected.py": "what a pull request has to pass",
    # Rules for agents inside documents.
    "docs/design/ui-architecture.md": "a rule for agents in a design document",
    "docs/design/joint-plate.md": "a rule for agents in a design document",
    "assets/README.md": "a rule for agents in the assets README",
    # The app's MCP server, outside skills/.
    "crates/mcp/src/conjure_skill.md": "instructions for an agent in the app's MCP server",
    "crates/mcp/src/conjure_reference.md": "instructions for an agent in the app's MCP server",
}
# skills/<name>/SKILL.md: the shape the gate watched before 2026-12-22, and
# the words it used for it. Every other Markdown file under skills/ (a
# reference file, skills/README.md) is new and says what it is instead.
SKILL_OF_MCP_RE = re.compile(r"^skills/[^/]+/SKILL\.md$")

VERDICT_EXIT = {"PASS": 0, "PASS_DRIFT": 0, "PASS_FALLBACK": 0, "HOLD": 1, "UNKNOWN": 6}
# A verdict that came from a failed fetch is not reused: the next call tries again.
REUSABLE = ("PASS", "PASS_DRIFT", "HOLD")
DRIFT_RE = re.compile(r"^(CAMBIO|NUEVO|SE-FUE)\s+(\S+)\s*$")
DIFF_LINES_PER_FILE = 60
DIFF_LINES_TOTAL = 200
# What a person reads first: what holds, then what the agent reads, then information.
TIER_ORDER = {"hold": 0, "pack": 1, "info": 2}


def by_tier(drift):
    return sorted(drift, key=lambda d: (TIER_ORDER.get(d.get("tier"), 3), d.get("path", "")))


def utcnow():
    return dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(text):
    try:
        return dt.datetime.strptime(str(text), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def env_float(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


def git(repo, *args, timeout=60):
    try:
        p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                           errors="replace", timeout=timeout)
        return p.returncode, p.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 124, ""


def rev(repo, ref):
    rc, out = git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return out.strip() if rc == 0 else ""


def show(repo, sha, path):
    if not sha:
        return None
    rc, out = git(repo, "show", f"{sha}:{path}")
    return out if rc == 0 else None


def sha256_file(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return ""


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_atomic(path, text):
    tmp = f"{path}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def snapshot_commit(snapshot):
    try:
        with open(snapshot, encoding="utf-8") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) >= 3 and parts[0] == "#" and parts[1] == "upstream":
                    return parts[2]
    except OSError:
        pass
    return ""


def sections(text):
    """The '## ' sections of a markdown file, by title. Code fences are skipped."""
    out, title, buf, fence = {}, "(top)", [], False
    for line in (text or "").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        m = None if fence else re.match(r"^## +(.*?)\s*$", line)
        if m:
            out[title] = "\n".join(buf)
            title, buf = m.group(1), []
        else:
            buf.append(line)
    out[title] = "\n".join(buf)
    return out


def changed_sections(old, new):
    a, b = sections(old), sections(new)
    return [t for t in sorted(set(a) | set(b)) if a.get(t) != b.get(t)]


def hard_rules(agents_md):
    """The 'Hard rules' section of AGENTS.md, with its heading, word for word."""
    for title, body in sections(agents_md).items():
        if title.lower().startswith("hard rules"):
            return f"## {title}\n{body.strip()}\n"
    return ""


def classify(path, old, new):
    if path in CODE_FILES:
        return "hold", "the orchestrator's code imitates this file"
    if path == "AGENTS.md":
        return "hold", "the hard rules and the skill router"
    if path in PROCESS_SKILLS:
        return "hold", "a skill of the claim and pull-request process"
    if path == "CONTRIBUTING.md":
        if old is None or new is None:
            return "hold", "CONTRIBUTING.md, with no older copy to compare its sections"
        hit = [t for t in changed_sections(old, new)
               if any(t.startswith(h) for h in CONTRIBUTING_HOLD_SECTIONS)]
        if hit:
            return "hold", "CONTRIBUTING.md sections: " + ", ".join(hit)
        return "pack", "CONTRIBUTING.md, outside the sections about sending a change, the rules and the tests"
    if path in INFO_FILES:
        return "info", INFO_FILES[path]
    if path.startswith("skills/"):
        if SKILL_OF_MCP_RE.match(path):
            return "info", "a modelling skill of the app's MCP server"
        return "info", "instructions for an agent in the app's MCP server"
    return "pack", "an area skill or a document the agent reads"


def unified(path, old, new, a, b):
    lines = list(difflib.unified_diff((old or "").splitlines(), (new or "").splitlines(),
                                      fromfile=f"{a[:10]}:{path}", tofile=f"{b[:10]}:{path}",
                                      n=1, lineterm=""))
    if len(lines) > DIFF_LINES_PER_FILE:
        cut = len(lines) - DIFF_LINES_PER_FILE
        lines = lines[:DIFF_LINES_PER_FILE] + [f"... ({cut} more lines: git show {b[:10]}:{path})"]
    return lines


def build_pack(rec, agents_md, diffs):
    up, rv = rec["upstream_sha"], rec.get("reviewed_sha") or "none"
    out = [
        f"Source: tangency-labs/solidcraft@{up[:10]}, checked {rec['checked_at']} by bin/rules-gate.sh",
        f"({rec['verdict']}). The orchestrator reviewed its own documents against {rv[:10]}.",
        "",
        "These are upstream's words, copied, not summarised. If the AGENTS.md or a skill in your",
        f"worktree says something else, your branch is older: read the current file with",
        f"`git show {up[:10]}:<path>` and follow that. This machine departs from upstream only where",
        "its brief says so (the local gate, the kernel veto, the remotes).",
        "",
    ]
    rules = hard_rules(agents_md or "")
    if rules:
        out += ["### AGENTS.md, verbatim", "", rules.replace("## ", "#### ", 1).rstrip(), ""]
    else:
        out += [f"(AGENTS.md has no 'Hard rules' section at {up[:10]}: read it in full with "
                f"`git show {up[:10]}:AGENTS.md`.)", ""]
    # The agent gets what holds and what it reads; the MCP skills stay in pending-review.md.
    real = by_tier([d for d in rec["drift"] if not d.get("unchanged") and d.get("tier") != "info"])
    if real:
        out += ["### What changed upstream since the orchestrator's review", "",
                "The rest of this brief may not say this yet. Follow upstream's new text.", ""]
        for d in real:
            out.append(f"- {d['status']} `{d['path']}` ({d['tier']}: {d['why']})")
        body, total = [], 0
        for d in real:
            lines = diffs.get(d["path"]) or []
            if not lines:
                continue
            if total + len(lines) > DIFF_LINES_TOTAL:
                body.append(f"... (more diffs: git diff {rv[:10]} {up[:10]} -- {d['path']})")
                break
            body += lines
            total += len(lines)
        if body:
            out += ["", "```diff", *body, "```"]
        out.append("")
    return "\n".join(out)


def build_pending(rec):
    real = by_tier([d for d in rec["drift"] if not d.get("unchanged")])
    out = [
        f"# Upstream rules to review ({rec['checked_at']})",
        "",
        f"Upstream: `{rec['upstream_sha'][:10]}`. Reviewed: `{(rec.get('reviewed_sha') or 'none')[:10]}`. "
        f"Verdict: **{rec['verdict']}**.",
        "",
    ]
    for d in real:
        out.append(f"- {d['status']} `{d['path']}` ({d['tier']}: {d['why']})")
    out += [
        "",
        "What to do:",
        "1. `bash bin/rules-snapshot.sh --diff` (what moved, and by how much).",
        "2. Align `RULES.md`, `prompts/agent-brief.md`, `README.md` and the briefs with it.",
        "3. Only then: `bash bin/rules-snapshot.sh --mark-reviewed`.",
        "",
    ]
    return "\n".join(out)


def emit(rec, args):
    code = VERDICT_EXIT.get(rec["verdict"], 6)
    if args.json:
        print(json.dumps(rec, indent=2, sort_keys=True))
        return code
    if args.env:
        for key, value in (("RULES_VERDICT", rec["verdict"]), ("RULES_EXIT", code),
                           ("RULES_SHA", rec.get("upstream_sha") or ""),
                           ("RULES_REVIEWED_SHA", rec.get("reviewed_sha") or ""),
                           ("RULES_PACK", rec.get("pack") or ""),
                           ("RULES_CHECKED_AT", rec.get("checked_at") or ""),
                           ("RULES_STATE", rec.get("state_file") or "")):
            print(f"{key}={str(value).splitlines()[0] if str(value) else ''}")
        return code
    up = (rec.get("upstream_sha") or "unknown")[:10]
    rv = (rec.get("reviewed_sha") or "none")[:10]
    when = f"reused, checked {rec['checked_at']}" if rec.get("reused") else f"checked {rec['checked_at']}"
    print(f"rules-gate: {rec['verdict']} upstream={up} reviewed={rv} ({when})")
    for reason in rec.get("reasons") or []:
        print(f"  {reason}")
    for d in by_tier(rec.get("drift") or []):
        tag = "unchanged, not in the manifest yet" if d.get("unchanged") else f"{d['tier']}: {d['why']}"
        print(f"  {d['status']:<7} {d['path']}  [{tag}]")
    if rec.get("pack"):
        print(f"  the pack for the agents: {rec['pack']}")
    if rec["verdict"] in ("HOLD", "PASS_DRIFT"):
        print("  what to do: bash bin/rules-snapshot.sh --diff; align RULES.md, prompts/agent-brief.md")
        print("  and README.md with it; then bash bin/rules-snapshot.sh --mark-reviewed")
    if rec["verdict"] == "HOLD":
        print("  until then no NEW issue starts; the slots already in flight go on, with the pack.")
    if rec["verdict"] == "UNKNOWN":
        print("  no NEW issue starts until upstream can be read again (bash bin/rules-gate.sh --fresh).")
    return code


def main():
    ap = argparse.ArgumentParser(description="the pre-issue check of upstream's rules")
    ap.add_argument("--env", action="store_true", help="KEY=VALUE lines for a script")
    ap.add_argument("--json", action="store_true", help="the record, as JSON")
    ap.add_argument("--fresh", action="store_true", help="do not reuse a recent verdict")
    ap.add_argument("--no-fetch", action="store_true", help="measure the local ref (offline)")
    args = ap.parse_args()

    repo = os.environ.get("SOLIDCRAFT_REPO", "")
    remote = os.environ.get("RULES_REMOTE") or "origin"
    ref = os.environ.get("RULES_REF") or f"{remote}/main"
    snapshot = os.environ.get("RULES_SNAPSHOT") or os.path.join(HERE, "..", "rules-snapshot", "SHA256SUMS")
    snapshot_bin = os.environ.get("RULES_SNAPSHOT_BIN") or os.path.join(HERE, "rules-snapshot.sh")
    orch_dir = os.environ.get("ORCH_DIR") or os.path.expanduser("~/.local/share/solidcraft-orch")
    state_dir = os.environ.get("RULES_STATE_DIR") or os.path.join(
        os.environ.get("ORCH_STATE_DIR") or os.path.join(orch_dir, "state"), "rules")
    reuse_min = env_float("RULES_REUSE_MIN", 15)
    fallback_h = env_float("RULES_FALLBACK_MAX_H", 24)
    retries = max(1, int(env_float("RULES_FETCH_RETRIES", 3)))
    try:
        sleeps = [float(x) for x in os.environ.get("RULES_RETRY_SLEEP_S", "5 15").split()]
    except ValueError:
        sleeps = [5.0, 15.0]
    fetch = not (args.no_fetch or os.environ.get("RULES_NO_FETCH") == "1")

    try:
        os.makedirs(state_dir, exist_ok=True)
    except OSError as exc:
        print(f"rules-gate: cannot create {state_dir}: {exc}", file=sys.stderr)
        return 6
    last_file = os.path.join(state_dir, "last-check.json")
    last = load_json(last_file)
    manifest_hash = sha256_file(snapshot)
    now = utcnow()

    # 1. A recent verdict on the same manifest is reused.
    if not args.fresh and last.get("verdict") in REUSABLE and last.get("manifest_hash") == manifest_hash:
        t = parse_iso(last.get("checked_at"))
        if t and (now - t).total_seconds() < reuse_min * 60 and (not last.get("pack") or os.path.isfile(last["pack"])):
            last["reused"] = True
            return emit(last, args)

    rec = {
        "schema": 1,
        "checked_at": iso(now),
        "repo": repo,
        "ref": ref,
        "snapshot": os.path.abspath(snapshot),
        "manifest_hash": manifest_hash,
        "reviewed_sha": snapshot_commit(snapshot),
        "upstream_sha": "",
        "fetch_ok": None,
        "verdict": "UNKNOWN",
        "drift": [],
        "reasons": [],
        "pack": "",
        "state_file": last_file,
        "last_ok_at": last.get("last_ok_at") or "",
    }

    # 2. The fetch, with retries. A failure is not fatal: the local ref is still measured.
    if not repo or git(repo, "rev-parse", "--git-dir")[0] != 0:
        rec["reasons"].append(f"there is no SolidCraft clone at {repo or '(SOLIDCRAFT_REPO is empty)'}")
    elif fetch:
        rec["fetch_ok"] = False
        for attempt in range(retries):
            if git(repo, "fetch", "--quiet", remote, timeout=120)[0] == 0:
                rec["fetch_ok"] = True
                break
            if attempt < retries - 1 and sleeps:
                time.sleep(sleeps[min(attempt, len(sleeps) - 1)])
        if not rec["fetch_ok"]:
            rec["reasons"].append(f"'git fetch {remote}' failed {retries} time(s): the local {ref} is measured")
    rec["upstream_sha"] = rev(repo, ref) if repo else ""

    # 3. The hashes: the one implementation.
    env = dict(os.environ, SOLIDCRAFT_REPO=repo, RULES_REMOTE=remote, RULES_REF=ref,
               RULES_SNAPSHOT=snapshot, RULES_NO_FETCH="1")
    try:
        p = subprocess.run(["bash", snapshot_bin, "--check", "--no-fetch"], env=env,
                           capture_output=True, text=True, errors="replace", timeout=300)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        rc, out, err = 2, "", str(exc)
    drift = [m.groups() for m in (DRIFT_RE.match(l) for l in out.splitlines()) if m]

    # 4. The verdict.
    checked = rc in (0, 1) and bool(rec["upstream_sha"])
    diffs = {}
    if checked and rc == 1 and not drift:
        rec["verdict"] = "HOLD"
        rec["reasons"].append(f"there is no reviewed snapshot ({snapshot}): bash bin/rules-snapshot.sh --mark-reviewed")
    elif checked:
        for status, path in drift:
            old = show(repo, rec["reviewed_sha"], path)
            new = show(repo, rec["upstream_sha"], path)
            item = {"status": status, "path": path}
            if status == "NUEVO" and old is not None and old == new:
                # Newly tracked by the manifest, and unchanged since the reviewed commit.
                item.update(tier="info", why="unchanged since the review", unchanged=True)
            else:
                tier, why = classify(path, old, new)
                item.update(tier=tier, why=why)
                diffs[path] = unified(path, old, new, rec["reviewed_sha"] or "none", rec["upstream_sha"])
            rec["drift"].append(item)
        if any(d["tier"] == "hold" for d in rec["drift"]):
            rec["verdict"] = "HOLD"
        elif any(not d.get("unchanged") for d in rec["drift"]):
            rec["verdict"] = "PASS_DRIFT"
        else:
            rec["verdict"] = "PASS"
    else:
        tail = (err.strip().splitlines() or [f"rules-snapshot.sh exit {rc}"])[-1]
        rec["reasons"].append(f"the snapshot could not be compared: {tail}")

    # A view that may be old (no fetch) only passes while the last good check is recent.
    fresh = checked and rec["fetch_ok"] is True
    if rec["verdict"] != "HOLD" and not fresh:
        ok_at = parse_iso(rec["last_ok_at"])
        if ok_at and (now - ok_at).total_seconds() < fallback_h * 3600:
            rec["verdict"] = "PASS_FALLBACK"
            rec["reasons"].append(f"the last good check ({rec['last_ok_at']}) is younger than {fallback_h:g} h: it stands")
        else:
            rec["verdict"] = "UNKNOWN"
            rec["reasons"].append(f"no good check in the last {fallback_h:g} h (last: {rec['last_ok_at'] or 'never'})")
    if fresh and rec["verdict"] in ("PASS", "PASS_DRIFT"):
        rec["last_ok_at"] = rec["checked_at"]

    # 5. The pack and the note for the person.
    if rec["upstream_sha"]:
        pack = os.path.join(state_dir, f"pack-{rec['upstream_sha'][:12]}.md")
        write_atomic(pack, build_pack(rec, show(repo, rec["upstream_sha"], "AGENTS.md"), diffs))
        rec["pack"] = pack
    pending = os.path.join(state_dir, "pending-review.md")
    if any(not d.get("unchanged") for d in rec["drift"]) or (rec["verdict"] == "HOLD" and not rec["drift"]):
        write_atomic(pending, build_pending(rec))
    elif rec["verdict"] == "PASS" and os.path.exists(pending):
        os.remove(pending)

    # 6. The trace.
    write_atomic(last_file, json.dumps(rec, indent=2, sort_keys=True) + "\n")
    key = [rec["verdict"], rec["upstream_sha"], rec["reviewed_sha"],
           sorted(f"{d['status']} {d['path']}" for d in rec["drift"])]
    hist = os.path.join(state_dir, "history.jsonl")
    prev = None
    try:
        with open(hist, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        prev = json.loads(lines[-1]).get("key") if lines else None
    except (OSError, ValueError, AttributeError):
        prev = None
    if prev != key:
        with open(hist, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": rec["checked_at"], "key": key, "verdict": rec["verdict"],
                                 "upstream": rec["upstream_sha"], "reviewed": rec["reviewed_sha"],
                                 "reasons": rec["reasons"]}) + "\n")
    return emit(rec, args)


if __name__ == "__main__":
    sys.exit(main())
