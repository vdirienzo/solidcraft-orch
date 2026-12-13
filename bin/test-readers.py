#!/usr/bin/env python3
"""test-readers.py - the metric of bin/readers.py on a store that is not the real one.

WHY THIS SUITE EXISTS (2026-12-13): bin/readers.py reads the sessions of the
runtime, and that store is not ours: a change of its format would change the
numbers the loop decides with, and nothing would notice. This suite builds a
store with KNOWN results in a temporary directory and checks the arithmetic:
the steps, the real context, both metrics, the attribution of a reader and the
split of a `run_code` between its child calls. It never touches the store of
the machine and never writes in the orchestrator.

Run:  python3 bin/test-readers.py
Exit: 0 every case passed, 1 at least one failed.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

PASS = 0
FAIL = 0


def ok(text):
    global PASS
    PASS += 1
    print("ok   - %s" % text)


def bad(text, detail=""):
    global FAIL
    FAIL += 1
    print("FALLA- %s" % text)
    if detail:
        print("     %s" % detail)


def line(message):
    return json.dumps({"message": message})


def user(text):
    return line({"role": "user", "content": [{"type": "text", "text": text}]})


def assistant(call=None, usage=None):
    content = []
    if call:
        content.append({"type": "toolCall", "id": call[0], "name": call[1], "arguments": call[2]})
    return line({"role": "assistant", "content": content, "usage": usage or {}})


def tool_result(call_id, name, text, details=None):
    return line({
        "role": "toolResult",
        "toolCallId": call_id,
        "toolName": name,
        "content": [{"type": "text", "text": text}],
        "details": details or {},
    })


def agent_context(agent, role, parent=""):
    extra = "  parentSessionId: %s\n" % parent if parent else ""
    return user("<agent-context>\n  agentName: %s\n  sessionRole: %s\n%s</agent-context>\n" % (agent, role, extra))


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def build(store, repo):
    """Three sessions of a tree whose numbers are known by hand."""
    root = os.path.join(store, "2026", "12", "05", "root")
    write(os.path.join(root, "manifest.json"), [json.dumps({"sessionId": "mvs_root", "createdAtMs": 1, "layout": "v2-final-dated-session"})])
    # Window 0 of the root: one grep, two steps. The result is paid for the one
    # step that follows it here and for the two steps of the next window.
    write(os.path.join(root, "snapshots", "g000000000000--ctx_test.jsonl"), [
        agent_context("mavis", "root"),
        assistant(("c0", "grep", {"pattern": "x"}), {"input": 100, "cacheRead": 900, "output": 10}),
        tool_result("c0", "grep", "A" * 40),
        assistant(None, {"input": 50, "cacheRead": 950, "output": 5}),
    ])
    # Window 1 (the live one): one bash that reads a diff, two steps.
    write(os.path.join(root, "messages.jsonl"), [
        user("go on"),
        assistant(("c1", "bash", {"command": "git diff --stat"}), {"input": 10, "cacheRead": 2000, "output": 20}),
        tool_result("c1", "bash", "B" * 80),
        assistant(None, {"input": 5, "cacheRead": 3000, "output": 1}),
    ])
    # A branch of the root: one read of a file of the repo, two steps.
    branch = os.path.join(store, "2026", "12", "06", "branch")
    write(os.path.join(branch, "manifest.json"), [json.dumps({"sessionId": "mvs_branch", "createdAtMs": 2, "layout": "v2-final-dated-session"})])
    write(os.path.join(branch, "messages.jsonl"), [
        agent_context("worker", "branch", "mvs_root"),
        assistant(("c2", "read", {"path": os.path.join(repo, "crates", "x.rs")}), {"input": 1, "cacheRead": 100, "output": 1}),
        tool_result("c2", "read", "C" * 8),
        assistant(None, {"input": 1, "cacheRead": 200, "output": 1}),
    ])
    # A second branch: a run_code whose result is split between two children.
    branch2 = os.path.join(store, "2026", "12", "07", "branch2")
    write(os.path.join(branch2, "manifest.json"), [json.dumps({"sessionId": "mvs_branch2", "createdAtMs": 3, "layout": "v2-final-dated-session"})])
    write(os.path.join(branch2, "messages.jsonl"), [
        agent_context("explore", "branch", "mvs_root"),
        assistant(("c4", "run_code", {"code": "..."}), {"input": 2, "cacheRead": 20, "output": 2}),
        tool_result("c4", "run_code", "D" * 16, {"ptc": {"child_calls": [
            {"tool_name": "read", "input": {"path": os.path.join(repo, "crates", "y.rs")}, "status": "completed"},
            {"tool_name": "bash", "input": {"command": "git log --oneline -5"}, "status": "completed"},
        ]}}),
        assistant(None, {"input": 2, "cacheRead": 30, "output": 2}),
    ])


def main():
    tmp = tempfile.mkdtemp(prefix="test-readers.")
    try:
        store = os.path.join(tmp, "store")
        repo = os.path.join(tmp, "repo")
        os.makedirs(repo)
        build(store, repo)
        env = dict(os.environ)
        env["MINIMAX_SESSIONS"] = store
        env["SOLIDCRAFT_REPO"] = repo
        env["ORCH_DIR"] = os.path.join(tmp, "orch")
        env["LOOP_DIR"] = os.path.join(tmp, "loop")
        env["WORKTREES_DIR"] = os.path.join(tmp, "wt")
        run = subprocess.run(
            [sys.executable, os.path.join(HERE, "readers.py"), "--root", "mvs_root", "--json"],
            env=env, capture_output=True, text=True)
        if run.returncode != 0:
            bad("readers.py runs on the fixture", "rc=%d %s" % (run.returncode, run.stderr.strip()[:400]))
            print("\n%d casos, %d fallan" % (PASS + FAIL, FAIL))
            return 1
        ok("readers.py runs on the fixture")
        data = json.loads(run.stdout)
        meta = data["meta"]
        rows = {r[0]: r for r in data["rows"]}

        for name, got, want in [
            ("the tree is the root and its two branches", meta["sessions"], 3),
            ("every message of every window is counted", meta["msgs"], 16),
            ("a step is an assistant message", meta["steps"], 8),
            ("the real context is input + cacheRead + cacheWrite", meta["real_ctx"], 7371),
            ("the output is the usage of the assistant messages", meta["out_tok"], 42),
            ("a tool result with readers is a reader call", meta["reader_calls"], 4),
            ("a call with one reader is pure", meta["pure_calls"], 3),
            ("a call with two readers is mixed", meta["mixed_calls"], 1),
            ("the names are the readers, not the calls", meta["names"], 5),
            ("the output tokens of the readers", meta["reader_out"], 36),
            ("the session metric", meta["reader_ctx"], 56),
            ("the per-generation metric", meta["reader_ctxg"], 36),
            ("the root has two windows and compacted once", meta["sessions_with_compaction"], 1),
            ("every window of the tree", meta["generations"], 4),
        ]:
            if got == want:
                ok("%s (%s)" % (name, want))
            else:
                bad(name, "got %s, wanted %s" % (got, want))

        # A reader that lives in the window that compacted is paid for the steps
        # of the next window too (session metric) and only for its own (generation).
        want_rows = {
            "grep (tool)": (10, 30, 10),
            "git diff": (20, 20, 20),
            "archivo crates/x.rs": (2, 2, 2),
            "archivo crates/y.rs": (2, 2, 2),
            "git log": (2, 2, 2),
        }
        for name, (out, ctx, ctxg) in want_rows.items():
            row = rows.get(name)
            if not row:
                bad("the reader %s is measured" % name, "it is not in the ranking")
                continue
            if (row[3], row[4], row[5]) == (out, ctx, ctxg):
                ok("the reader %s costs out=%d session=%d generation=%d" % (name, out, ctx, ctxg))
            else:
                bad("the reader %s costs out=%d session=%d generation=%d" % (name, out, ctx, ctxg),
                    "got out=%s session=%s generation=%s" % (row[3], row[4], row[5]))

        # The split of a run_code: two children, one reader each, half of the
        # result each; and the call is counted once, as mixed.
        row = rows.get("archivo crates/y.rs")
        if row and abs(row[1] - 0.5) < 1e-9:
            ok("a child of a run_code is half a call (%.2f)" % row[1])
        else:
            bad("a child of a run_code is half a call", "got %s" % (row[1] if row else "nothing"))

        # Without --root and without a window the script asks instead of guessing.
        run2 = subprocess.run(
            [sys.executable, os.path.join(HERE, "readers.py")],
            env=env, capture_output=True, text=True)
        if run2.returncode == 2 and "root" in run2.stderr:
            ok("without --root and without a window it asks which sessions to measure")
        else:
            bad("without --root and without a window it asks which sessions to measure",
                "rc=%d %s" % (run2.returncode, run2.stderr.strip()[:200]))

        # A store that is not there is an error, not an empty report.
        env2 = dict(env)
        env2["MINIMAX_SESSIONS"] = os.path.join(tmp, "nowhere")
        run3 = subprocess.run(
            [sys.executable, os.path.join(HERE, "readers.py"), "--root", "mvs_root"],
            env=env2, capture_output=True, text=True)
        if run3.returncode == 2:
            ok("a store that is not there exits 2")
        else:
            bad("a store that is not there exits 2", "rc=%d" % run3.returncode)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n%d casos, %d fallan" % (PASS + FAIL, FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
