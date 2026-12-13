#!/usr/bin/env python3
"""What the agents read, and what each reader cost.

WHY THIS EXISTS (2026-12-13): bin/read-cost.py and bin/oc-tokens measure the
turns of the OLD loop (~/.local/share/solidcraft-loop/logs/turns/*.jsonl and
opencode.db). Since 2026-12-03 the agents run in the MiniMax Code runtime and
their turns live in its v2 store, which neither of those reads: the loop could
not say which reader cost what. The 2026-12-05..10 wave was measured by hand
(reports/lectores-2026-12-13.md); this script is that measurement, so the next
wave is measured the same way and the two are comparable.

THE METRIC (the one of the 17-11..03-12 ranking):

    cost(reader) = sum over the tool results of that reader of
                   output tokens x steps after it

  * output tokens: the text the tool returned, 4 characters per token;
  * steps after it: the assistant messages that follow the result in the SAME
    context window, plus every assistant message of the later windows of the
    session (the session metric, the one of the old ranking), or only the ones
    of its own window (--per-generation);
  * a call that reads several things is split in equal parts (1/R each), and
    the result of a `run_code` is split in equal parts between its child calls.

WHY BOTH METRICS: the session metric keeps counting a result for the steps that
follow it even when a compaction already dropped it from the context. In the
2026-12-05..10 wave that is 41.6% of the reader cost, and 87.6% of it is the
orchestrator's own session. --per-generation counts a result only while it is
in the context: that is the number to act on.

THE STORE IS THE RUNTIME'S, NOT OURS: <store>/YYYY/MM/DD/<dir>/ with
manifest.json, messages.jsonl and snapshots/g*.jsonl (one file per context
window, the last one being messages.jsonl). The format can change with the
runtime; when it does not look like this, the script says so and exits 2
instead of guessing. It only READS the store.

USAGE:
    python3 bin/readers.py --root <session-id-or-suffix> [--top 25]
    python3 bin/readers.py --root <id> --per-generation --top 10
    python3 bin/readers.py --since 2026-12-05 --until 2026-12-10 --top 25
    python3 bin/readers.py --root <id> --json

EXIT CODES:
    0  the report
    2  bad usage, or the store is not there / not the format this script reads
"""

import argparse
import collections
import glob
import json
import os
import re
import sys

CHARS_PER_TOKEN = 4.0

# The paths of this machine, the way bin/paths.sh resolves them: the
# environment first, then the default that keeps THIS machine working.
HOME = os.path.expanduser("~")
MAIN = os.environ.get("SOLIDCRAFT_REPO") or (HOME + "/Projects/solidcraft-orch")
ORCH_RT = os.environ.get("ORCH_DIR") or (HOME + "/.local/share/solidcraft-orch")
LOOP_RT = os.environ.get("LOOP_DIR") or (HOME + "/.local/share/solidcraft-loop")
WT = os.environ.get("WORKTREES_DIR") or (HOME + "/solidcraft-wt")
ORCH_REPO = MAIN + "/solidcraft-orch"
STORE = os.environ.get("MINIMAX_SESSIONS") or (HOME + "/.minimax/v2/sessions")

# The quoting characters, as names: the classifier below builds its regexes
# and its tokenizer out of them, which keeps a pattern readable when it has to
# carry a quote, a backslash or a backtick.
BS = "\\"
NL = "\n"
BT = "`"
SQ = "'"
DQ = '"'
DOLLAR = "$"

def load(p):
    out = []
    with open(p, errors='replace') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out

def text_of(content):
    if isinstance(content, str):
        return content
    out = []
    for it in content or []:
        if isinstance(it, dict) and it.get('type') == 'text':
            out.append(it.get('text', ''))
    return ''.join(out)

def split_outside(s, seps):
    parts = []; cur = []; i = 0; n = len(s); q = None; depth = 0
    qmap = {SQ: 's', DQ: 'd', BT: 'b'}
    while i < n:
        ch = s[i]
        if q:
            if q == 'd' and ch == BS and i + 1 < n:
                cur.append(ch); cur.append(s[i+1]); i += 2; continue
            cur.append(ch)
            if (q == 's' and ch == SQ) or (q == 'd' and ch == DQ) or (q == 'b' and ch == BT):
                q = None
            i += 1; continue
        if ch in qmap:
            q = qmap[ch]; cur.append(ch); i += 1; continue
        if ch == BS and i + 1 < n:
            cur.append(ch); cur.append(s[i+1]); i += 2; continue
        if ch == DOLLAR and i + 1 < n and s[i+1] == '(':
            depth += 1; cur.append(ch); cur.append(s[i+1]); i += 2; continue
        if ch == '(':
            depth += 1; cur.append(ch); i += 1; continue
        if ch == ')':
            if depth > 0:
                depth -= 1
            cur.append(ch); i += 1; continue
        if depth == 0:
            hit = None
            for sep in seps:
                if s.startswith(sep, i):
                    hit = sep; break
            if hit:
                parts.append(''.join(cur)); cur = []; i += len(hit); continue
        cur.append(ch); i += 1
    parts.append(''.join(cur))
    return parts

def tokenize(seg):
    toks = []; cur = []; i = 0; n = len(seg); q = None
    while i < n:
        ch = seg[i]
        if q == 's':
            if ch == SQ:
                q = None
            else:
                cur.append(ch)
            i += 1; continue
        if q == 'd':
            if ch == BS and i + 1 < n:
                cur.append(seg[i+1]); i += 2; continue
            if ch == DQ:
                q = None; i += 1; continue
            cur.append(ch); i += 1; continue
        if ch == SQ:
            q = 's'; i += 1; continue
        if ch == DQ:
            q = 'd'; i += 1; continue
        if ch == BS and i + 1 < n:
            cur.append(seg[i+1]); i += 2; continue
        if ch in (' ', chr(9), NL):
            if cur:
                toks.append(''.join(cur)); cur = []
            i += 1; continue
        if ch in '()<>&;':
            if cur:
                toks.append(''.join(cur)); cur = []
            toks.append(ch); i += 1; continue
        cur.append(ch); i += 1
    if cur:
        toks.append(''.join(cur))
    return toks

def strip_heredoc(cmd):
    m = re.search('<<-?' + BS + 's*(?:' + SQ + '|' + DQ + ')?(' + BS + 'w+)', cmd)
    if not m:
        return cmd
    tag = m.group(1)
    rest = cmd[m.end():]
    k = rest.find(NL)
    if k < 0:
        return cmd
    head = cmd[:m.end()] + rest[:k+1]
    lines = rest[k+1:].split(NL)
    for j, ln in enumerate(lines):
        if ln.strip() == tag:
            return head + NL.join(lines[j+1:])
    return head

FOR_RE = re.compile('for' + BS + 's+(' + BS + 'w+)' + BS + 's+in' + BS + 's+([^;]+);' + BS + 's*do' + BS + 's*(.*?)' + BS + 's*;' + BS + 's*done', re.S)
VAR_RE = re.compile('^' + BS + 's*([A-Za-z_]' + BS + 'w*)=(.*)$', re.S)

def sub_var(text, var, val):
    text = re.sub(re.escape(DOLLAR + chr(123) + var + chr(125)), lambda m: val, text)
    text = re.sub(re.escape(DOLLAR + var) + '(?!' + BS + 'w)', lambda m: val, text)
    return text

def expand_for(cmd, depth=0):
    if depth > 2:
        return cmd
    def rep(m):
        var = m.group(1); vals = m.group(2).split(); body = m.group(3)
        if not vals:
            return m.group(0)
        return ' ; '.join(sub_var(body, var, v) for v in vals)
    new = FOR_RE.sub(rep, cmd)
    if new != cmd:
        return expand_for(new, depth + 1)
    return new

def collect_vars(cmd):
    vs = {}
    for stmt in split_outside(cmd, ['&&','||',';', NL]):
        m = VAR_RE.match(stmt.strip())
        if m:
            k = m.group(1); v = m.group(2).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in (SQ, DQ):
                v = v[1:-1]
            vs[k] = v
    return vs

VALUE_FLAGS = {
 'head': ('-n','-c','--lines','--bytes'), 'tail': ('-n','-c','--lines','--bytes'),
 'sed': ('-e','-f','--expression','--file'), 'awk': ('-F','-f','-v'), 'gawk': ('-F','-f','-v'), 'mawk': ('-F','-f','-v'),
 'grep': ('-e','-m','-f','-A','-B','-C','--regexp','--max-count','--file','--include','--exclude','-g','--glob','--type','-t','--color'),
 'egrep': ('-e','-m','-f','-A','-B','-C','--regexp','--max-count','--file'),
 'fgrep': ('-e','-m','-f','-A','-B','-C','--regexp'),
 'rg': ('-e','-m','-f','-A','-B','-C','--regexp','--max-count','--file','--include','--exclude','-g','--glob','--type','-t'),
 'wc': ('--files0-from',), 'cut': ('-d','-f','-c','--delimiter','--fields'),
 'sort': ('-t','-k','-S','--key','--field-separator','--buffer-size'),
 'jq': ('--arg','--argjson','--argstr','-f','--from-file','--slurpfile','--rawfile'),
 'stat': ('-c','--format'), 'du': ('-d','--max-depth','--exclude'), 'column': ('-t','-s','-o'),
}
FILE_CMDS = set(['cat','bat','nl','head','tail','sed','awk','gawk','mawk','grep','egrep','fgrep','rg','wc','cut','sort','uniq','tr','jq','tac','rev','diff','cmp','stat','file','md5sum','sha256sum','base64','od','xxd','strings','less','more','paste','comm','fold','expand','column','realpath','readlink','basename','dirname','du','ls','tree','find','locate','tee'])
PATTERN_FIRST = set(['sed','awk','gawk','mawk','grep','egrep','fgrep','rg','jq'])
SYS_READERS = set(['ps','pgrep','top','free','uptime','uname','df','mount','lsblk','lscpu','nproc','id','whoami','hostname','which','type','dmesg','journalctl','env','printenv','pwd','tty','groups','lsof','ss','netstat','ip','ifconfig','vmstat','iostat','sar','pmstat'])
WRITER_CMDS = set(['rm','mv','cp','mkdir','rmdir','touch','chmod','chown','ln','truncate','tee','install','tar','zip','unzip','gzip','gunzip','cargo','rustc','rustup','make','ninja','npm','npx','node','yarn','pnpm','pip','pip3','apt','apt-get','docker','podman','flatpak','crontab','mold','sccache','pytest','rsync','scp','dd','sync','kill','pkill'])
GIT_READERS = set(['diff','show','log','status','ls-remote','rev-parse','rev-list','branch','ls-files','blame','describe','cat-file','shortlog','reflog','name-rev','merge-base','whatchanged','diff-tree','diff-index','count-objects','check-ignore','ls-tree','for-each-ref','symbolic-ref','verify-commit','show-branch','show-ref','cherry','range-diff','diffstat','fetch','grep','remote'])
GIT_WRITERS = set(['commit','push','merge','rebase','checkout','switch','reset','add','rm','mv','pull','clean','cherry-pick','revert','apply','am','gc','update-ref','write-tree','commit-tree','hash-object','restore','init','clone','sparse-checkout','maintenance','repack','prune','fsck','notes','submodule','bisect','filter-branch','update-index'])
GH_READ_SUB2 = set(['view','list','checks','status','diff'])
GH_WRITE_SUB2 = set(['create','merge','edit','comment','review','ready','close','reopen','lock','unlock','delete','run','rerun','cancel','enable','disable','clone','fork','set','add','remove','transfer','push','sync','apply','download','upload','start','stop','restart','archive','unarchive','pin','unpin','resolve','unresolve','dismiss','approve','request-changes','submit','update','upgrade','install','uninstall','publish','trigger','dispatch'])
SCRIPT_RE = re.compile('((?:[' + BS + 'w.~/-]*/)?(?:loop/)?bin/([' + BS + 'w.-]+))')
INVENTORY = set()
for d in (ORCH_REPO + '/bin', ORCH_REPO + '/loop/bin', ORCH_RT + '/bin', LOOP_RT + '/bin'):
    try:
        INVENTORY.update(os.listdir(d))
    except Exception:
        pass
CODE_DIRS = ('crates/','solidcore/','python/','tests/','tools/','xtask/','scripts/','apps/','packaging/','typescript/','assets/','vendor/','examples/','types/')
RULES_FILES = ('skills/','.agents/','AGENTS.md','CLAUDE.md','CLAUDE.local.md','CONTRIBUTING.md','ROADMAP.md','SECURITY.md','DISCLAIMER.md','ATTRIBUTION.md','NOTICE','THIRD-PARTY-LICENSES.txt','.coderabbit.yaml')
BAD_ARG = re.compile('^[0-9]+$')

def canon(p, cwd):
    if not p or not isinstance(p, str):
        return None
    p = p.strip()
    if not p or p in ('-','/dev/null','/dev/stdin','/dev/stdout','/dev/stderr','/dev/tty','&1','&2','EOF','PY','SH'):
        return None
    if BAD_ARG.match(p):
        return None
    if any(c in p for c in '()|<>;' + BT):
        return None
    if p.startswith('~'):
        p = HOME + p[1:]
    if p.startswith('/'):
        ap = os.path.normpath(p)
    else:
        cands = []
        if cwd:
            cands.append(cwd)
        cands.extend([MAIN, ORCH_REPO, ORCH_RT, LOOP_RT])
        ap = None
        for c in cands:
            cand = os.path.normpath(c + '/' + p)
            if os.path.exists(cand):
                ap = cand
                break
        if ap is None:
            ap = os.path.normpath((cwd or MAIN) + '/' + p)
    if ap == MAIN:
        return ('repo', 'repo raiz')
    if ap == WT:
        return ('~/solidcraft-wt', 'repo raiz')
    if ap.startswith(WT + '/'):
        rest = ap[len(WT)+1:]
        parts = rest.split('/')
        if len(parts) == 1:
            return ('repo', 'repo raiz')
        return ('/'.join(parts[1:]), 'repo')
    if ap.startswith(ORCH_REPO + '/'):
        return ('orq:' + ap[len(ORCH_REPO)+1:], 'orq')
    if ap == ORCH_REPO:
        return ('orq:', 'orq')
    if ap.startswith(ORCH_RT + '/'):
        return ('orq:' + ap[len(ORCH_RT)+1:], 'orq')
    if ap == ORCH_RT:
        return ('orq:', 'orq')
    if ap.startswith(LOOP_RT + '/'):
        return ('loop:' + ap[len(LOOP_RT)+1:], 'loop')
    if ap == LOOP_RT:
        return ('loop:', 'loop')
    if ap.startswith(MAIN + '/'):
        return (ap[len(MAIN)+1:], 'repo')
    if ap.startswith('/tmp/') or ap.startswith('/var/tmp/'):
        return (ap, 'tmp')
    if ap.startswith('/proc/') or ap == '/proc':
        return (ap, 'proc')
    if ap == HOME:
        return ('~', 'home')
    if ap.startswith(HOME + '/'):
        return (ap[len(HOME)+1:], 'home')
    return (ap, 'abs')

def old_item(name, g):
    if g == 'repo raiz':
        return ('archivo ' + name, 'repo: raiz y worktrees (listados)')
    if g == 'repo':
        rel = name
        if rel.startswith('.github/') or rel == '.github' or rel.startswith('docs/') or rel == 'docs':
            return ('archivo ' + rel, 'repo: docs/CI')
        if rel.startswith(CODE_DIRS):
            return ('archivo ' + rel, 'repo: codigo')
        if rel.startswith(RULES_FILES):
            return ('archivo ' + rel, 'repo: reglas y skills')
        return ('archivo ' + rel, 'otros archivos')
    if g == 'orq':
        rel = name[4:]
        if rel == '':
            return ('archivo orch', 'otros archivos')
        if rel.startswith('bin/') or rel.startswith('loop/bin/'):
            return ('archivo orch/' + rel, 'orquestador: codigo de scripts')
        if rel.startswith('prompts/'):
            return ('archivo orch/' + rel, 'prompts del loop')
        if rel.startswith('briefs/'):
            return ('archivo orch/' + rel, 'orquestador: briefs')
        if rel.startswith('reports/') or rel.startswith('docs/'):
            return ('archivo orch/' + rel, 'orquestador: reports/docs')
        if rel.startswith('state/') or rel in ('README.md','RULES.md','HANDOFF.md'):
            return ('archivo orch/' + rel, 'orquestador: estado')
        if rel.startswith('locks/') or rel.startswith('targets/'):
            return ('archivo orch/' + rel, 'orquestador: otros')
        return ('archivo orch/' + rel, 'otros archivos')
    if g == 'loop':
        return ('archivo loop/' + name[5:], 'loop: runtime (ledger, bin, config)')
    if g == 'tmp':
        return ('archivo ' + name.lstrip('/'), 'scratch (/tmp)')
    if g == 'proc':
        return ('archivo ' + name, 'otros archivos')
    if g == 'home':
        if name == '~':
            return ('archivo ~', 'otros archivos')
        return ('archivo ~/' + name, 'otros archivos')
    if g == 'abs':
        return ('archivo ' + name, 'otros archivos')
    return None

def positionals(base, args):
    vflags = VALUE_FLAGS.get(base, ())
    pos = []
    i = 0
    n = len(args)
    while i < n:
        a = args[i]
        if a == '--':
            pos.extend(args[i+1:])
            break
        if a.startswith('-') and len(a) > 1:
            if a in vflags:
                i += 2
                continue
            i += 1
            continue
        pos.append(a)
        i += 1
    return pos

def leading_paths(args):
    pos = []
    for a in args:
        if a.startswith('-') or a in ('!', '('):
            break
        pos.append(a)
    return pos

def strip_prefixes(toks):
    i = 0
    while i < len(toks):
        t = toks[i]
        if t in ('do','then','else','elif','fi','done','{','}','!','time','sudo','env','nohup','command','exec','builtin','if','while','for','in','(',')'):
            i += 1
            continue
        if re.match('^[A-Za-z_][A-Za-z0-9_]*=', t):
            i += 1
            continue
        break
    return toks[i:]

def classify_tokens(toks, is_producer, cwdbox):
    items = []
    toks = strip_prefixes(toks)
    if not toks:
        return items
    cmdw = toks[0]
    base = os.path.basename(cmdw)
    args = toks[1:]
    if base == 'cd':
        if args and not args[0].startswith('-'):
            cwdbox[0] = args[0] if args[0].startswith('/') else os.path.normpath((cwdbox[0] or MAIN) + '/' + args[0])
        return items
    if base in ('bash','sh','zsh','dash') and '-c' in args:
        k = args.index('-c')
        if k + 1 < len(args):
            items.extend(classify_bash_items(args[k+1], cwdbox))
        return items
    if base in ('xargs','timeout','watch','nohup','env','command','exec','builtin','sudo','time'):
        rest = args
        if base == 'timeout' and rest and re.match('^[0-9]+[smhd]?$', rest[0]):
            rest = rest[1:]
        if base == 'env':
            rest = [a for a in rest if not re.match('^[A-Za-z_][A-Za-z0-9_]*=', a)]
        if base == 'xargs':
            rest = [a for a in rest if not a.startswith('-')]
        if rest:
            items.extend(classify_tokens(rest, is_producer, cwdbox))
        return items
    if base == 'git':
        k = 0
        sub = None
        while k < len(args):
            a = args[k]
            if a in ('-C','-c','--git-dir','--work-tree','--namespace','--exec-path'):
                k += 2; continue
            if a.startswith('-'):
                k += 1; continue
            sub = a; break
        if sub is None:
            return items
        rest = args[k+1:]
        if sub == 'worktree':
            act = rest[0] if rest and not rest[0].startswith('-') else ''
            if act == 'list':
                items.append(('git worktree list', 'git (lectura)', 'reader'))
            elif act in ('add','remove','prune','move','lock','unlock','repair'):
                items.append(('git worktree ' + act, 'git (escritura)', 'action'))
            else:
                items.append(('git worktree', 'git (lectura)', 'reader'))
            return items
        if sub == 'stash':
            act = rest[0] if rest and not rest[0].startswith('-') else 'push'
            items.append(('git stash ' + act, 'git (lectura)' if act == 'list' else 'git (escritura)', 'reader' if act == 'list' else 'action'))
            return items
        if sub == 'tag':
            dl = any(a in ('-d','--delete') for a in rest)
            items.append(('git tag', 'git (escritura)' if dl else 'git (lectura)', 'action' if dl else 'reader'))
            return items
        if sub == 'config':
            rd = any(a.startswith('--get') or a in ('--list','-l') for a in rest)
            items.append(('git config', 'git (lectura)' if rd else 'git (escritura)', 'reader' if rd else 'action'))
            return items
        if sub in GIT_READERS:
            items.append(('git ' + sub, 'git (lectura)', 'reader'))
        elif sub in GIT_WRITERS:
            items.append(('git ' + sub, 'git (escritura)', 'action'))
        else:
            items.append(('git ' + sub, 'otros', 'other'))
        return items
    if base == 'gh':
        k = 0
        while k < len(args) and args[k].startswith('-'):
            k += 1
        sub = args[k] if k < len(args) else None
        sub2 = args[k+1] if k + 1 < len(args) and not args[k+1].startswith('-') else None
        if sub == 'api':
            method = None
            for j, a in enumerate(args):
                if a in ('-X','--method') and j + 1 < len(args):
                    method = args[j+1]
                elif a.startswith('--method='):
                    method = a.split('=', 1)[1]
            nm = 'gh api graphql' if sub2 == 'graphql' else 'gh api'
            if method and method.upper() in ('POST','PATCH','PUT','DELETE'):
                items.append((nm + ' (escritura)', 'GitHub (gh)', 'action'))
            else:
                items.append((nm, 'GitHub (gh)', 'reader'))
            return items
        key = 'gh ' + ' '.join([x for x in (sub, sub2) if x])
        if sub2 in GH_READ_SUB2:
            items.append((key, 'GitHub (gh)', 'reader'))
        elif sub2 in GH_WRITE_SUB2:
            items.append((key, 'GitHub (gh)', 'action'))
        else:
            items.append((key, 'otros', 'other'))
        return items
    if base in FILE_CMDS:
        if base == 'sed' and any(a.startswith('-i') for a in args):
            items.append(('sed -i', 'otros', 'action'))
            return items
        if base == 'find':
            pos = leading_paths(args)
        else:
            pos = positionals(base, args)
            if base in PATTERN_FIRST and pos:
                pos = pos[1:]
        if base == 'tee':
            for p in pos:
                c = canon(p, cwdbox[0])
                if c:
                    o = old_item(c[0], c[1])
                    if o:
                        items.append((o[0], o[1], 'action'))
            return items
        for p in pos:
            c = canon(p, cwdbox[0])
            if c:
                o = old_item(c[0], c[1])
                if o:
                    items.append((o[0], o[1], 'reader'))
        return items
    if base in SYS_READERS:
        return items
    if base in WRITER_CMDS:
        items.append((base, 'acciones', 'action'))
        return items
    if base in ('python','python3','python2'):
        items.append(('python inline' if (not args or args[0].startswith('-')) else 'python script', 'otros', 'other'))
        return items
    if base in ('bash','sh','zsh','dash'):
        items.append(('shell script', 'otros', 'other'))
        return items
    items.append((base, 'otros', 'other'))
    return items

def classify_bash_items(cmd, cwdbox):
    items = []
    if not cmd or not isinstance(cmd, str):
        return [('bash (vacio)', 'otros', 'other')]
    cmd = strip_heredoc(cmd)
    vs = collect_vars(cmd)
    for k in ('HOME','ORCH','LOOP','TARGET_DIR','WT','ORCH_DIR'):
        if k not in vs:
            vs[k] = {'HOME': HOME, 'ORCH': ORCH_RT, 'LOOP': LOOP_RT, 'WT': WT, 'ORCH_DIR': ORCH_RT}.get(k, vs.get(k))
    for k, v in vs.items():
        if v:
            cmd = sub_var(cmd, k, v)
    cmd = expand_for(cmd)
    for k, v in vs.items():
        if v:
            cmd = sub_var(cmd, k, v)
    for stmt in split_outside(cmd, ['&&','||',';', NL]):
        stmt = stmt.strip()
        if not stmt:
            continue
        segs = split_outside(stmt, ['|'])
        for j, seg in enumerate(segs):
            seg = seg.strip()
            if not seg:
                continue
            toks = tokenize(seg)
            reads = []; writes = []; clean = []
            i = 0
            while i < len(toks):
                t = toks[i]
                nxt = toks[i+1] if i + 1 < len(toks) else None
                if t in ('>','>>') or (t == '&' and nxt in ('>','>>')):
                    k = i + 1
                    if t == '&':
                        k = i + 2
                    if k < len(toks) and toks[k] == '&':
                        i = k + 2
                        continue
                    if k < len(toks):
                        tgt = toks[k]
                        if tgt not in ('/dev/null','/dev/stdout','/dev/stderr'):
                            writes.append(tgt)
                        i = k + 1
                        continue
                    i = k
                    continue
                if t == '<':
                    if nxt:
                        reads.append(nxt)
                        i += 2
                        continue
                    i += 1
                    continue
                clean.append(t)
                i += 1
            for p in reads:
                c = canon(p, cwdbox[0])
                if c:
                    o = old_item(c[0], c[1])
                    if o:
                        items.append((o[0], o[1], 'reader'))
            for p in writes:
                c = canon(p, cwdbox[0])
                if c:
                    o = old_item(c[0], c[1])
                    if o:
                        items.append((o[0], o[1], 'action'))
            segtext = ' '.join(clean)
            found = False
            for m in SCRIPT_RE.finditer(segtext):
                full, name = m.group(1), m.group(2)
                if ('solidcraft-orch' in full) or ('solidcraft-loop' in full) or full.startswith('bin/') or full.startswith('./bin/') or full.startswith('loop/bin/') or full.startswith('./loop/bin/'):
                    if name in INVENTORY:
                        repo_copy = ('/Projects/solidcraft-orch/solidcraft-orch/' in full)
                        items.append(('script repo/bin/' + name if repo_copy else 'script bin/' + name, 'otros scripts' if repo_copy else 'orquestador: scripts ejecutados', 'reader'))
                        found = True
            if found:
                continue
            items.extend(classify_tokens(clean, j == 0, cwdbox))
    if not items:
        items.append(('bash (sin clasificar)', 'otros', 'other'))
    return items

def classify_child(tn, inp, det=None):
    if tn == 'read':
        c = canon(inp.get('path'), None)
        if c:
            o = old_item(c[0], c[1])
            if o:
                return [(o[0], o[1], 'reader')]
        return []
    if tn == 'grep':
        return [('grep (tool)', 'busqueda (grep/glob)', 'reader')]
    if tn == 'glob':
        return [('glob (tool)', 'busqueda (grep/glob)', 'reader')]
    if tn == 'bash':
        return classify_bash_items(inp.get('command', ''), [None])
    if tn in ('edit','write'):
        c = canon(inp.get('file_path') or inp.get('path'), None)
        if c:
            o = old_item(c[0], c[1])
            if o:
                return [(o[0], o[1], 'action')]
        return []
    if tn in ('task','task_output'):
        return [('informe de subagente', 'informes de subagente', 'report')]
    if tn and tn.startswith('mcp__tickets__'):
        nm = 'tickets ' + tn.replace('mcp__tickets__', '')
        kind = 'reader' if tn.replace('mcp__tickets__', '').startswith(('list','search','get','pr_status','view','show','my_prs')) else 'action'
        return [(nm, 'tickets (mcp)', kind)]
    if tn == 'skill':
        nm = det.get('skill') if isinstance(det, dict) else None
        if not nm:
            nm = inp.get('name')
        return [('archivo skill ' + str(nm or '?'), 'otros archivos', 'reader')]
    if tn == 'web_fetch':
        return [('archivo webfetch ' + str(inp.get('url') or '')[:120], 'otros archivos', 'reader')]
    if tn == 'web_search':
        return [('archivo websearch ' + str(inp.get('query') or '')[:120], 'otros archivos', 'reader')]
    if tn in ('tool_search','ask_user','todowrite','task_query','task_stop','task_append','get_goal','update_goal','save_run_code_script','tool_code'):
        return [(tn, 'otros', 'other')]
    return [(tn or '?', 'otros', 'other')]


# --- the store -------------------------------------------------------------

def gen_files(directory):
    """The context windows of a session, oldest first: the snapshots, then the
    live messages.jsonl (the window that is open now)."""
    files = sorted(glob.glob(os.path.join(directory, "snapshots", "g*.jsonl")))
    live = os.path.join(directory, "messages.jsonl")
    if os.path.exists(live):
        files.append(live)
    return files


def manifest_sessions(store, since, until):
    """Every session of the store, with the day of its directory."""
    out = []
    pattern = os.path.join(store, "*", "*", "*", "*", "manifest.json")
    for man in sorted(glob.glob(pattern)):
        directory = os.path.dirname(man)
        day_dir = os.path.dirname(directory)
        month_dir = os.path.dirname(day_dir)
        year_dir = os.path.dirname(month_dir)
        day = "-".join([
            os.path.basename(year_dir),
            os.path.basename(month_dir),
            os.path.basename(day_dir),
        ])
        if since and day < since:
            continue
        if until and day > until:
            continue
        try:
            with open(man, encoding="utf-8") as fh:
                manifest = json.load(fh)
        except (OSError, ValueError):
            continue
        sid = manifest.get("sessionId")
        if not sid:
            continue
        out.append((sid, directory, day))
    return out


AGENT_CONTEXT = re.compile("<agent-context>(.*?)</agent-context>", re.S)


def agent_context(directory):
    """The <agent-context> of a session (agentName, sessionRole, sessionId,
    parentSessionId): the first user message that carries it. Read as a stream:
    the messages of a session are not loaded to find one line."""
    for path in gen_files(directory):
        try:
            with open(path, errors="replace", encoding="utf-8") as fh:
                for line in fh:
                    if "agent-context" not in line:
                        continue
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    msg = event.get("message") or {}
                    if msg.get("role") != "user":
                        continue
                    found = AGENT_CONTEXT.search(text_of(msg.get("content")))
                    if not found:
                        continue
                    out = {}
                    for raw in found.group(1).splitlines():
                        raw = raw.strip()
                        if ":" in raw:
                            key, value = raw.split(":", 1)
                            out[key.strip()] = value.strip()
                    return out
        except OSError:
            continue
    return {}


def select(store, root, since, until):
    """The sessions to measure: the tree of --root, or every session of the
    window that has an agent context."""
    sessions = manifest_sessions(store, since, until)
    if not sessions:
        raise SystemExit("readers: no session in %s%s" % (
            store, "" if not (since or until) else " between %s and %s" % (since or "-", until or "-")))
    index = {}
    ctxs = {}
    for sid, directory, _day in sessions:
        index[sid] = directory
        ctxs[sid] = agent_context(directory)
    if not root:
        tree = [sid for sid in index if ctxs[sid]]
        if not tree:
            raise SystemExit("readers: no session of the window carries an agent context")
        return tree, ctxs, index
    hits = [sid for sid in index if sid == root or sid.endswith(root)]
    if not hits:
        raise SystemExit("readers: no session matches --root %s" % root)
    if len(hits) > 1:
        raise SystemExit("readers: %d sessions match --root %s: %s" % (
            len(hits), root, ", ".join(sorted(hits)[:5])))
    root_sid = hits[0]
    tree = [root_sid] + [sid for sid in index if ctxs[sid].get("parentSessionId") == root_sid]
    return tree, ctxs, index


# --- the metric ------------------------------------------------------------

def measure(tree, ctxs, index):
    """The cost of every reader over the sessions of the tree."""
    agg = {}
    groups = collections.defaultdict(lambda: dict(calls=0.0, puras=0, out=0.0, ctx=0.0, ctxg=0.0))
    agents = collections.defaultdict(lambda: dict(sessions=0, steps=0, real=0, ctx=0.0, ctxg=0.0, calls=0))
    totals = dict(
        msgs=0, steps=0, real=0, out=0, generations=0, compacted=0,
        reader_calls=0, pure=0, mixed=0,
        reader_ctx=0.0, reader_ctxg=0.0, reader_out=0.0,
    )
    per_sess = []
    for sid in tree:
        gens = [load(path) for path in gen_files(index[sid])]
        if not gens:
            continue
        totals["generations"] += len(gens)
        if len(gens) > 1:
            totals["compacted"] += 1
        # The steps of every window, and the ones that come after a window: the
        # session metric counts a result for the steps of its own window AND for
        # every step of the windows that follow it.
        gsteps = [sum(1 for o in g if (o.get("message") or {}).get("role") == "assistant") for g in gens]
        suffix = [0] * (len(gens) + 1)
        for gi in range(len(gens) - 1, -1, -1):
            suffix[gi] = suffix[gi + 1] + gsteps[gi]
        agent = (ctxs[sid].get("agentName") or "?").split(" ")[0]
        s_real = 0
        s_steps = 0
        s_ctx = 0.0
        s_ctxg = 0.0
        s_calls = 0
        for gi, g in enumerate(gens):
            calls = {}
            for o in g:
                m = o.get("message") or {}
                if m.get("role") == "assistant":
                    for it in m.get("content") or []:
                        if isinstance(it, dict) and it.get("type") == "toolCall":
                            calls[it.get("id")] = (it.get("name"), it.get("arguments") or {})
            after = [0] * (len(g) + 1)
            seen = 0
            for i in range(len(g) - 1, -1, -1):
                after[i] = seen
                if (g[i].get("message") or {}).get("role") == "assistant":
                    seen += 1
            for i, o in enumerate(g):
                m = o.get("message") or {}
                role = m.get("role")
                if role == "assistant":
                    u = m.get("usage") or {}
                    s_real += (u.get("input", 0) or 0) + (u.get("cacheRead", 0) or 0) + (u.get("cacheWrite", 0) or 0)
                    totals["out"] += (u.get("output", 0) or 0)
                    s_steps += 1
                    continue
                if role != "toolResult":
                    continue
                out_tok = len(text_of(m.get("content"))) / CHARS_PER_TOKEN
                det = m.get("details") or {}
                cname, cargs = calls.get(m.get("toolCallId"), (m.get("toolName"), {}))
                items = []
                if cname == "run_code":
                    kids = ((det.get("ptc") or {}).get("child_calls")) or []
                    if kids:
                        share = out_tok / len(kids)
                        for k in kids:
                            sub = classify_child(k.get("tool_name"), k.get("input") or {}, None)
                            w = share / len(sub) if sub else 0.0
                            for nm, grp, kind in sub:
                                items.append((nm, grp, kind, w))
                    else:
                        items.append(("run_code (sin hijos)", "otros", "other", out_tok))
                else:
                    sub = classify_child(cname, cargs, det)
                    w = out_tok / len(sub) if sub else 0.0
                    for nm, grp, kind in sub:
                        items.append((nm, grp, kind, w))
                readers = [x for x in items if x[2] == "reader"]
                if not readers:
                    continue
                R = len(readers)
                totals["reader_calls"] += 1
                if R == 1:
                    totals["pure"] += 1
                else:
                    totals["mixed"] += 1
                steps_sess = after[i] + suffix[gi + 1]
                for nm, grp, kind, tok in readers:
                    a = agg.setdefault(nm, dict(calls=0.0, puras=0, out=0.0, ctx=0.0, ctxg=0.0, sessions=set(), group=grp))
                    a["calls"] += 1.0 / R
                    if R == 1:
                        a["puras"] += 1
                    a["out"] += tok
                    a["ctx"] += tok * steps_sess
                    a["ctxg"] += tok * after[i]
                    a["sessions"].add(sid)
                    gg = groups[grp]
                    gg["calls"] += 1.0 / R
                    if R == 1:
                        gg["puras"] += 1
                    gg["out"] += tok
                    gg["ctx"] += tok * steps_sess
                    gg["ctxg"] += tok * after[i]
                    totals["reader_ctx"] += tok * steps_sess
                    totals["reader_ctxg"] += tok * after[i]
                    totals["reader_out"] += tok
                    s_ctx += tok * steps_sess
                    s_ctxg += tok * after[i]
                    s_calls += 1
        totals["real"] += s_real
        totals["steps"] += s_steps
        totals["msgs"] += sum(len(g) for g in gens)
        st = agents[agent]
        st["sessions"] += 1
        st["steps"] += s_steps
        st["real"] += s_real
        st["ctx"] += s_ctx
        st["ctxg"] += s_ctxg
        st["calls"] += s_calls
        per_sess.append([sid[-8:], agent, len(gens), s_steps, s_real, int(s_ctx), int(s_ctxg), s_calls])

    rows = []
    for nm, a in agg.items():
        rows.append([nm, round(a["calls"], 2), a["puras"], int(a["out"]), int(a["ctx"]), int(a["ctxg"]), len(a["sessions"]), a["group"]])
    meta = dict(
        sessions=len(tree), msgs=totals["msgs"], steps=totals["steps"], real_ctx=totals["real"],
        out_tok=totals["out"], reader_calls=totals["reader_calls"], pure_calls=totals["pure"],
        mixed_calls=totals["mixed"], reader_ctx=int(totals["reader_ctx"]), reader_ctxg=int(totals["reader_ctxg"]),
        reader_out=int(totals["reader_out"]), names=len(rows),
        sessions_with_compaction=totals["compacted"], generations=totals["generations"],
        groups={k: dict(calls=round(v["calls"], 2), puras=v["puras"], out=int(v["out"]), ctx=int(v["ctx"]), ctxg=int(v["ctxg"])) for k, v in groups.items()},
        agents={k: dict(sessions=v["sessions"], steps=v["steps"], real=v["real"], ctx=int(v["ctx"]), ctxg=int(v["ctxg"]), calls=v["calls"]) for k, v in agents.items()},
        per_sess=sorted(per_sess, key=lambda x: -x[5])[:14],
    )
    return meta, rows


# --- the report ------------------------------------------------------------

def pct(part, whole):
    return 0.0 if not whole else (100.0 * part) / whole


def report(meta, rows, top, per_generation):
    key = 5 if per_generation else 4
    rows = sorted(rows, key=lambda r: -r[key])
    real = meta["real_ctx"] or 1
    print("readers: %d sessions, %d messages, %d steps, real context %d, output %d" % (
        meta["sessions"], meta["msgs"], meta["steps"], meta["real_ctx"], meta["out_tok"]))
    print("readers: %d reader calls (%d pure, %d mixed), %d names, %d output tokens" % (
        meta["reader_calls"], meta["pure_calls"], meta["mixed_calls"], meta["names"], meta["reader_out"]))
    print("readers: session metric %d (%.2f%% of the real context), per generation %d (%.2f%%)" % (
        meta["reader_ctx"], pct(meta["reader_ctx"], real), meta["reader_ctxg"], pct(meta["reader_ctxg"], real)))
    gap = meta["reader_ctx"] - meta["reader_ctxg"]
    print("readers: the compaction artifact is %d (%.2f%% of the session metric); %d sessions compacted, %d windows" % (
        gap, pct(gap, meta["reader_ctx"]), meta["sessions_with_compaction"], meta["generations"]))
    print("")
    print("by agent:")
    print("  %-10s %8s %8s %14s %14s %14s" % ("agent", "sessions", "steps", "real", "ctx session", "ctx generation"))
    for name, a in sorted(meta["agents"].items(), key=lambda kv: -kv[1]["ctx"]):
        print("  %-10s %8d %8d %14d %14d %14d" % (name, a["sessions"], a["steps"], a["real"], a["ctx"], a["ctxg"]))
    print("")
    print("top %d by %s:" % (min(top, len(rows)), "generation" if per_generation else "session"))
    print("  %-4s %-52s %8s %6s %10s %14s %7s %14s %7s %5s  %s" % (
        "#", "reader", "calls", "pure", "out", "ctx session", "%real", "ctx gen", "%real", "sess", "group"))
    for n, r in enumerate(rows[:top], 1):
        print("  %-4d %-52s %8.2f %6d %10d %14d %7.2f %14d %7.2f %5d  %s" % (
            n, r[0][:52], r[1], r[2], r[3], r[4], pct(r[4], real), r[5], pct(r[5], real), r[6], r[7]))
    print("")
    print("by group:")
    print("  %-38s %8s %10s %14s %7s %14s %7s" % ("group", "calls", "out", "ctx session", "%real", "ctx gen", "%real"))
    for name, g in sorted(meta["groups"].items(), key=lambda kv: -kv[1]["ctx"]):
        print("  %-38s %8.2f %10d %14d %7.2f %14d %7.2f" % (
            name[:38], g["calls"], g["out"], g["ctx"], pct(g["ctx"], real), g["ctxg"], pct(g["ctxg"], real)))


def main(argv=None):
    parser = argparse.ArgumentParser(description="What the agents read, and what each reader cost.")
    parser.add_argument("--root", help="the session id of the root (or its suffix): the tree of that session")
    parser.add_argument("--since", help="the first day to measure (YYYY-MM-DD, the directory of the session)")
    parser.add_argument("--until", help="the last day to measure (YYYY-MM-DD)")
    parser.add_argument("--store", default=STORE, help="the sessions of the runtime (default: %s)" % STORE)
    parser.add_argument("--top", type=int, default=25, help="how many readers to print (default 25)")
    parser.add_argument("--per-generation", action="store_true", help="rank by the cost inside one context window")
    parser.add_argument("--json", action="store_true", help="the whole measurement as JSON")
    args = parser.parse_args(argv)
    if not args.root and not (args.since or args.until):
        parser.error("--root, or --since/--until, or both: say which sessions to measure")
    if not os.path.isdir(args.store):
        sys.stderr.write("readers: no hay store del runtime en %s\n" % args.store)
        return 2
    tree, ctxs, index = select(args.store, args.root, args.since, args.until)
    meta, rows = measure(tree, ctxs, index)
    if meta["steps"] == 0:
        sys.stderr.write("readers: the sessions of the window have no assistant message: not the format this script reads\n")
        return 2
    if args.json:
        print(json.dumps(dict(meta=meta, rows=sorted(rows, key=lambda r: -r[4]))))
        return 0
    report(meta, rows, args.top, args.per_generation)
    return 0


if __name__ == "__main__":
    sys.exit(main())
