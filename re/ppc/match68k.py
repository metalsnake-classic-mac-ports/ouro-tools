"""Name the routines of a PowerPC build that have no traceback name after
the 68k build of the same program, whose routines carry MacsBug names.

    python3 -I match68k.py PPC_DIR WORK_68K [--min SCORE] [--out names.txt]
                           [--keep SEG:START-END ...]

PPC_DIR is run_ghidra.sh's output (functions.txt, game.c); WORK_68K is
unpack_app.py's layout with symbols.txt (macsbug_syms.py: "seg start end
name"). Only 68k names the PPC build does not have yet are candidates.

Both builds come from one source, so a routine makes the same Toolbox
calls in the same order and calls the same routines: on the PPC side
`.glue::Name(` and the named routines in the decompiled C, on the 68k
side the A-line traps and the `bsr`/`jsr` targets. Each routine becomes a
list of those tokens; two routines score by the similarity of their lists
(difflib) and of their sizes. Steps:

- Far calls (CodeWarrior far model, `jsr $X.l`) go through a table the
  startup builds; each entry X is learnt from the routines named on both
  sides (same-length call lists, the n-th call to the n-th).
- Matches are taken best first, each name once; one with a rival within
  0.02 is reported with "?" and not taken. Each match names the PPC
  routine, so its callers and callees compare better in the next round.
  Routines without tokens get names from their place in a matched
  caller's call list, when all calls named on both sides agree.
- Source order: each file's routines are in order in both builds (the
  files may be linked in another order). Between two anchors that follow
  each other in one segment, as many unnamed routines on both sides are
  matched in order; a weak match that fits neither neighbour is dropped.
- --keep SEG:START-END: segment SEG's names only for PPC routines in that
  range, and no other names there (a library linked as one block).

Prints the matches with their scores and a caller check (callers in
common / PPC callers / 68k callers); --out writes names.txt lines
("address size name") for run_ghidra.sh. Review them before using them:
a short routine can match by chance, and a gap by order can be off when a
routine exists in only one build.
"""
import difflib
import re
import struct
import sys
from pathlib import Path

import capstone

# two candidates whose scores differ by less: neither is taken
AMBIGUOUS = 0.02

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from disasm import trap_name  # noqa: E402

SECTION = re.compile(r"^// ===== (\S+) @ ([0-9a-f]+)", re.M)
GLUE = re.compile(r"\.glue::(\w+)\(")
CALL = re.compile(r"(?<![\w.:])([A-Za-z_]\w*)\(")


def norm(name):
    """A Toolbox name as both sides spell it (`_NewHandle (auto-pop)`, `NewHandleClear`)."""
    name = name.split(" ")[0].lstrip("_").lower()
    for suffix in ("clear", "sys"):
        if name.endswith(suffix) and len(name) > len(suffix) + 3:
            name = name[: -len(suffix)]
    return name


def ppc_routines(ppc_dir):
    """name -> (address, size, [(kind, token)]) with kind 'trap' or 'call'."""
    functions = {}
    for line in open(ppc_dir / "functions.txt"):
        address, size, name = line.split()[:3]
        functions[name] = (int(address, 16), int(size))
    text = (ppc_dir / "game.c").read_text(errors="replace")
    marks = list(SECTION.finditer(text))
    routines = {}
    for k, mark in enumerate(marks):
        name = mark.group(1).split("::")[-1].lstrip(".")
        body = text[mark.end(): marks[k + 1].start() if k + 1 < len(marks) else len(text)]
        # the signature's own name is not a call
        body = body.split("{", 1)[1] if "{" in body else body
        tokens = []
        for m in re.finditer(r"\.glue::(\w+)\(|(?<![\w.:])([A-Za-z_]\w*)\(", body):
            if m.group(1):
                tokens.append(("trap", norm(m.group(1))))
            elif m.group(2) in functions and m.group(2) != name:
                tokens.append(("call", m.group(2)))
        if name in functions:
            routines[name] = (*functions[name], tokens)
    return routines


def m68k_routines(work):
    """name -> (segment, start, size, [(kind, token)])."""
    symbols = [line.split() for line in open(work / "symbols.txt")]
    by_place = {(int(s[0]), int(s[1], 16)): s[3] for s in symbols}
    cs = capstone.Cs(capstone.CS_ARCH_M68K, capstone.CS_MODE_BIG_ENDIAN)
    routines = {}
    for seg_text, start_text, end_text, name in symbols:
        seg, start, end = int(seg_text), int(start_text, 16), int(end_text, 16)
        code = (work / "code" / f"seg{seg:02d}.bin").read_bytes()
        tokens, pc = [], start
        while pc < end:
            word = struct.unpack(">H", code[pc:pc + 2])[0]
            if word & 0xF000 == 0xA000:
                tokens.append(("trap", norm(trap_name(word))))
                pc += 2
                continue
            insn = next(cs.disasm(code[pc:pc + 10], pc), None)
            if insn is None:
                pc += 2
                continue
            if insn.mnemonic.startswith(("bsr", "jsr")) and insn.op_str.startswith("$"):
                target = int(re.match(r"\$([0-9a-f]+)", insn.op_str).group(1), 16)
                if (seg, target) in by_place:
                    tokens.append(("call", by_place[(seg, target)]))
                elif insn.op_str.endswith(".l"):
                    # far model: an absolute address the loader relocates;
                    # which segment it points into is not known here, so
                    # the call counts as an unknown one (a guess by offset
                    # named WRAPCOPY's SATSETPORTOFFSCREEN call INITITEMLIST)
                    tokens.append(("call", f"?far{target:x}"))
            pc += insn.size
        routines[name] = (seg, start, end - start, tokens)
    return routines


def resolve_far_calls(ppc, m68k):
    """Name the far calls (`jsr $X.l`). X is an entry of a table the
    startup builds, so it cannot be read from the segments; it is learnt
    from the routines named on both sides instead: where their call
    lists are as long, the n-th 68k far call goes where the n-th PPC call
    goes. An X whose votes all name one routine is named in every 68k
    routine (an unnamed PPC one by its FUN_ name)."""
    ppc_by_lower = {n.lower(): r for n, r in ppc.items() if not n.startswith("FUN_")}
    votes = {}
    for name, (_, _, _, tokens) in m68k.items():
        if name.lower() not in ppc_by_lower:
            continue
        m_calls = [t for kind, t in tokens if kind == "call"]
        p_calls = [t for kind, t in ppc_by_lower[name.lower()][2] if kind == "call"]
        if len(m_calls) != len(p_calls):
            continue
        for m_call, p_call in zip(m_calls, p_calls):
            if m_call.startswith("?far"):
                votes.setdefault(m_call, []).append(p_call)
    table = {}
    for far, names in votes.items():
        if len(set(names)) == 1:
            table[far] = names[0].upper() if names[0].upper() in m68k else names[0]
    by_lower = {n.lower(): n for n in m68k}
    for name, (seg, start, size, tokens) in m68k.items():
        m68k[name] = (seg, start, size, [(kind, by_lower.get(table[t].lower(), table[t]) if kind == "call" and t in table else t)
                                         for kind, t in tokens])
    print(f"far calls: {len(table)} of {len(votes)} table entries named")
    # the PPC routines a table entry leads to: a call to one of them is
    # the same call on both sides, named or not
    return {n for n in table.values() if n.startswith("FUN_")}


def callers(ppc, m68k, found):
    """Who calls each matched routine on each side, by name: a match whose
    callers agree is safe, one with no caller in common needs a look.
    -> {ppc name: (callers in common, PPC callers, 68k callers)}"""
    known = {n: n for n in ppc if not n.startswith("FUN_")}
    known.update(found)
    ppc_callers, m68k_callers = {}, {}
    for caller, (_, _, tokens) in ppc.items():
        for kind, callee in tokens:
            if kind == "call" and caller in known:
                ppc_callers.setdefault(callee, set()).add(known[caller].lower())
    for caller, (_, _, _, tokens) in m68k.items():
        for kind, callee in tokens:
            if kind == "call":
                m68k_callers.setdefault(callee, set()).add(caller.lower())
    result = {}
    for p, m in found.items():
        ppc_side = ppc_callers.get(p, set())
        # a far call the table leads to the PPC routine counts as well
        m68k_side = m68k_callers.get(m, set()) | m68k_callers.get(p, set())
        result[p] = (ppc_side & m68k_side, ppc_side, m68k_side)
    return result


def by_place(ppc, m68k, found, sure):
    """Both builds keep each source file's routines in source order. Between
    two anchors (routines named on both sides) that follow each other in
    one 68k segment, as many unnamed PPC routines as 68k routines between
    them are the same ones, in order. A match not in `sure` that fits the
    order of neither neighbour is dropped. Repeated until nothing
    changes."""
    place = {name.lower(): (seg, start) for name, (seg, start, _, _) in m68k.items()}
    in_68k_order = sorted(place.values())
    name_at = {(seg, start): name for name, (seg, start, _, _) in m68k.items()}
    in_ppc_order = sorted(ppc, key=lambda n: ppc[n][0])
    while True:
        changed = False
        anchors = []
        for i, n in enumerate(in_ppc_order):
            m = found.get(n, None if n.startswith("FUN_") else n)
            if m and m.lower() in place:
                anchors.append((i, n, place[m.lower()]))
        def fits(a, b):
            """b comes after a in the same segment, with about as many
            routines between them on both sides"""
            if a[2][0] != b[2][0] or a[2][1] >= b[2][1]:
                return False
            m68k_gap = in_68k_order.index(b[2]) - in_68k_order.index(a[2])
            return abs(m68k_gap - (b[0] - a[0])) <= 2
        def follows(a, b):
            return a[2][0] == b[2][0] and a[2][1] < b[2][1]
        for before, this, after in zip(anchors, anchors[1:], anchors[2:]):
            if this[1] in found and this[1] not in sure and not fits(before, this) and not fits(this, after):
                print(f"{ppc[this[1]][0]:08x} {this[1]:16} - {found.pop(this[1]):28} (out of place)")
                changed = True
        if changed:
            continue
        taken = set(m.lower() for m in found.values())
        for before, after in zip(anchors, anchors[1:]):
            if not follows(before, after):
                continue
            ppc_between = in_ppc_order[before[0] + 1:after[0]]
            first, last = in_68k_order.index(before[2]), in_68k_order.index(after[2])
            m68k_between = [name_at[p] for p in in_68k_order[first + 1:last]]
            if not ppc_between or len(ppc_between) != len(m68k_between):
                continue
            for n, m in zip(ppc_between, m68k_between):
                if n.startswith("FUN_") and n not in found and m.lower() not in taken:
                    found[n] = m
                    sure.add(n)
                    taken.add(m.lower())
                    changed = True
                    print(f"{ppc[n][0]:08x} {n:16} = {m:28} (its place between {before[1]} and {after[1]})")
        if not changed:
            return


def words(tokens, known, linked):
    """The tokens to compare: traps by name, calls by name if the routine is
    named on both sides (or an unnamed one both sides reach through the far
    table), else as a bare call."""
    def call(target):
        name = known.get(target, target)
        if name.startswith("?") or (name.startswith("FUN_") and name not in linked):
            return "c:?"
        return f"c:{name.lower()}"
    return [f"t:{t}" if kind == "trap" else call(t) for kind, t in tokens]


def main():
    args = sys.argv[1:]
    minimum, out = 0.6, None
    if "--min" in args:
        i = args.index("--min")
        minimum = float(args[i + 1])
        del args[i:i + 2]
    if "--out" in args:
        i = args.index("--out")
        out = Path(args[i + 1])
        del args[i:i + 2]
    # --keep SEG:START-END: segment SEG's names go only to PPC routines in
    # that address range, and the range takes no other names (a library
    # linked as one block, like SAT)
    keeps = []
    while "--keep" in args:
        i = args.index("--keep")
        seg_text, span = args[i + 1].split(":")
        start, end = (int(x, 16) for x in span.split("-"))
        keeps.append((int(seg_text), start, end))
        del args[i:i + 2]
    ppc_dir, work = Path(args[0]), Path(args[1])
    ppc = ppc_routines(ppc_dir)
    m68k = m68k_routines(work)
    linked = resolve_far_calls(ppc, m68k)
    named = {n.lower() for n in ppc if not n.startswith("FUN_")}
    candidates = {n: r for n, r in m68k.items() if n.lower() not in named}
    # a PPC routine's name as the 68k side spells it: itself, or the
    # match found (FUN_... -> 68k name)
    found, scores = {}, {}
    unsure = set()
    while True:
        known = {n: n for n in ppc if not n.startswith("FUN_")}
        known.update(found)
        open_ppc = [n for n in ppc if n.startswith("FUN_") and n not in found]
        open_68k = [n for n in candidates if n not in found.values()]
        scored = []
        for p in open_ppc:
            _, p_size, p_tokens = ppc[p]
            pw = words(p_tokens, known, linked)
            if not any(w.startswith("t:") or w != "c:?" for w in pw):
                continue
            for m in open_68k:
                m_seg, _, m_size, m_tokens = candidates[m]
                if any((m_seg == seg) != (start <= ppc[p][0] < end) for seg, start, end in keeps):
                    continue
                mw = words(m_tokens, found, linked)
                if not mw:
                    continue
                ratio = difflib.SequenceMatcher(None, pw, mw, autojunk=False).ratio()
                # PPC code is about 1.2-2 times the 68k's
                size = min(p_size, m_size * 1.6) / max(p_size, m_size * 1.6)
                scored.append((ratio * 0.8 + size * 0.2, p, m))
        scored.sort(reverse=True)
        best_p, best_m = {}, {}
        for score, p, m in scored:
            best_p.setdefault(p, []).append((score, m))
            best_m.setdefault(m, []).append((score, p))
        new = 0
        taken_p, taken_m = set(), set()
        for score, p, m in scored:
            if score < minimum or p in taken_p or m in taken_m or p in unsure:
                continue
            # another candidate nearly as good on either side: not named
            # (e.g. two copies of one routine); reported once
            rivals = [x for sc, x in best_p[p] if x != m and x not in taken_m and sc >= score - AMBIGUOUS]
            rivals += [x for sc, x in best_m[m] if x != p and x not in taken_p and sc >= score - AMBIGUOUS]
            if rivals:
                unsure.add(p)
                print(f"{ppc[p][0]:08x} {p:16} ? {m:28} {score:.2f}  as good: {', '.join(rivals[:4])}")
                continue
            taken_p.add(p)
            taken_m.add(m)
            found[p] = m
            scores[p] = score
            new += 1
            print(f"{ppc[p][0]:08x} {p:16} = {m:28} {score:.2f}  ppc {ppc[p][1]} / 68k {candidates[m][2]}")
        # leaves by their place in a matched caller's call list: only when
        # both lists are as long and every call named on both sides agrees
        known = {n: n for n in ppc if not n.startswith("FUN_")}
        known.update(found)
        for p, m in list(found.items()):
            p_calls = [t for kind, t in ppc[p][2] if kind == "call"]
            m_calls = [t for kind, t in candidates[m][3] if kind == "call"]
            if len(p_calls) != len(m_calls):
                continue
            pairs = list(zip(p_calls, m_calls))
            if any(pc_name in known and known[pc_name].lower() != mc_name.lower() for pc_name, mc_name in pairs):
                continue
            for pc_name, mc_name in pairs:
                if pc_name not in known and pc_name not in found and mc_name in candidates and mc_name not in found.values():
                    found[pc_name] = mc_name
                    known[pc_name] = mc_name
                    new += 1
                    print(f"{ppc[pc_name][0]:08x} {pc_name:16} = {mc_name:28} (its place in {m}'s calls)")
        if not new:
            break
    sure = {p for p, (common, ppc_side, _) in callers(ppc, m68k, found).items()
            if scores.get(p, 0) >= 0.9 or (common and len(common) * 2 >= len(ppc_side))}
    by_place(ppc, m68k, found, sure)
    print("callers in common / PPC callers named / 68k callers:")
    for p, (common, ppc_side, m68k_side) in sorted(callers(ppc, m68k, found).items(), key=lambda pc: ppc[pc[0]][0]):
        print(f"  {ppc[p][0]:08x} {found[p]:28} {len(common)} / {len(ppc_side)} / {len(m68k_side)}"
              f"  {', '.join(sorted(ppc_side - m68k_side)[:3])}")
    if out:
        with open(out, "w") as f:
            for p, m in sorted(found.items(), key=lambda pm: ppc[pm[0]][0]):
                f.write(f"{ppc[p][0]:08x} {ppc[p][1]} {m}\n")
    print(f"{len(found)} of {sum(n.startswith('FUN_') for n in ppc)} unnamed routines matched")


if __name__ == "__main__":
    main()
