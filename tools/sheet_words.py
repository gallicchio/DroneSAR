#!/usr/bin/env python3
"""Do the boxes on the sheets speak of parts, values, nets and files that exist? Both boards; a second or two.

    python3 tools/sheet_words.py [head|digitizer]     every text on every sheet of the KiCad files, against KiCad's own netlist of them and the files of this repository
    python3 tools/sheet_words.py prove                     plants wrong words and sees that each is found

What it asks of each text: a reference it names is a part of the board (or of the other one, where it says so: ELSEWHERE); "U41, TPS7A4700" is what U41 is; a resistor, capacitor or coil it gives a value
for is on that sheet with that value; an I2C address is one that the circuit has; a net written in capitals is a net; a file it points to is there.
And of the sheets against the board: the same parts, values and pin-to-net lists.
What it cannot ask: whether the sentence is true. A person reads that (docs/reviews/2026-12-29-comments.md).
"""
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kienv                                                            # noqa: E402

BOARDS = {"head": "DroneSAR-C", "digitizer": "DroneSAR-D"}
REF = re.compile(r"(?<![A-Za-z0-9_/.-])((?:SH|TP|FB|FL|[UQDRCLTJYF])\d{1,4})(?![A-Za-z0-9_/-])")
NUM = r"(\d+(?:\.\d+)?)"
UNIT = {"ohm": ("R", 1.0), "k": ("R", 1e3), "pF": ("C", 1e-12), "nF": ("C", 1e-9), "uF": ("C", 1e-6), "nH": ("L", 1e-9), "uH": ("L", 1e-6)}
VALUE = re.compile(r"(?<![A-Za-z0-9.])" + NUM + r"(?: (?:and|over|with) " + NUM + r")? (ohm|k|pF|nF|uF|nH|uH)(?![A-Za-z])(?! logic)")
NET = re.compile(r"(?<![A-Za-z0-9_/.])([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)(?![A-Za-z0-9_])")
# values that are named and are no part of that sheet, each with its reason. (sheet or *, unit, value): why
SPOKEN = {
    ("*", "ohm", 50.0): "the impedance of a line", ("*", "ohm", 100.0): "the impedance of a pair", ("*", "ohm", 90.0): "USB's pair",
    ("*", "ohm", 25.0): "half the mixer's own 50", ("*", "ohm", 175.0): "150 and the mixer's own 25", ("oscillator", "ohm", 91.0): "R501, on the synthesizer's sheet, which the box says",
    ("digitizer/head", "ohm", 330.0): "on the head", ("digitizer/head", "k", 10.0): "on the head", ("digitizer/monitor", "pF", 50.0): "what the pin allows",
}
# and a reference on another sheet than its own is right when the box says so in words, or here
VISITORS = {("digitizer", "fpga", "U10"): "drawn on twelve sheets", ("digitizer", "usb", "J7"): "a programmer's plug on the FPGA's sheet"}

PINS = {}
ADDRESS = {"head": {0x50, 0x48, 0x49}, "digitizer": {0x40, 0x48, 0x49, 0x50}}              # each read in its data sheet from its address pins (the circuits' own checks)


def sexp(t):
    st = [[]]
    for k in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+', t):
        if k == "(":
            st.append([])
        elif k == ")":
            e = st.pop()
            st[-1].append(e)
        else:
            st[-1].append(json.loads(k) if k[0] == '"' else k)
    return st[0][0]


def one(e, k):
    return next((x for x in e if isinstance(x, list) and x and x[0] == k), None)


def words(board):
    """{sheet: [text]} from the KiCad files themselves."""
    d = os.path.join(ROOT, board, "hardware")
    out = {}
    for f in sorted(os.listdir(d)):
        if f.endswith(".kicad_sch"):
            with open(os.path.join(d, f)) as h:
                out[f[:-10]] = [e[1] for e in sexp(h.read()) if isinstance(e, list) and e[0] in ("text", "text_box")]
    return out


def sheets(board):
    """{reference: (value, sheet, {pin: net})} by KiCad's own netlist."""
    name = BOARDS[board]
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, "n.net")
        kienv.run_cli(["sch", "export", "netlist", "--format", "kicadsexpr", "-o", f, os.path.join(ROOT, board, "hardware", name + ".kicad_sch")])
        with open(f) as h:
            r = sexp(h.read())
    out = {}
    for c in one(r, "components")[1:]:
        sp = one(c, "sheetpath")
        out[one(c, "ref")[1]] = (one(c, "value")[1], one(sp, "names")[1].strip("/") if sp else "", {})
    for n in one(r, "nets")[1:]:
        for e in n:
            if isinstance(e, list) and e[0] == "node":
                out[one(e, "ref")[1]][2][one(e, "pin")[1]] = one(n, "name")[1].split("/")[-1]
                if one(e, "pinfunction"):
                    PINS.setdefault(board, set()).add(one(e, "pinfunction")[1])
    return out


def on_board(board):
    """{reference: (value, {pad: net})} from the board file."""
    with open(os.path.join(ROOT, board, "hardware", BOARDS[board] + ".kicad_pcb")) as h:
        r = sexp(h.read())
    out = {}
    for e in r:
        if isinstance(e, list) and e[0] == "footprint":
            p = {x[1]: x[2] for x in e if isinstance(x, list) and x[0] == "property"}
            pads = {}
            for x in e:
                if isinstance(x, list) and x[0] == "pad" and x[1]:
                    n = one(x, "net")
                    pads.setdefault(x[1], set()).add(n[-1].split("/")[-1] if n else "")
            out[p.get("Reference")] = (p.get("Value"), pads)
    return out


def same(board, S, B):
    bad = []
    for r in sorted(set(S) | set(B)):
        if r not in S:
            if not re.fullmatch(r"H\d", r):                              # the four screws are the board's own
                bad.append("%s is on the board and on no sheet" % r)
            continue
        if r not in B:
            bad.append("%s is on a sheet and not on the board" % r)
            continue
        if S[r][0].replace(" DNP", "") != B[r][0].replace(" DNP", ""):
            bad.append("%s is %s on the sheet and %s on the board" % (r, S[r][0], B[r][0]))
        for k, n in S[r][2].items():
            got = B[r][1].get(k, {""})
            if got != {n} and not (n.startswith("unconnected") and all(g == "" or g.startswith("unconnected") for g in got)):
                bad.append("%s pin %s is on %s on the sheet and on %s on the board" % (r, k, n, sorted(got)))
    return bad


def farads(v):
    """The first token of a value as a number: 5k1, 16R5, 4u7 50V, 10p RF, 0R -> 5100, 16.5, 4.7e-6, 1e-11, 0."""
    m = re.match(r"(\d+)([RkMpnum])(\d*)", v)
    if not m:
        return None
    return float(m.group(1) + "." + (m.group(3) or "0")) * {"R": 1, "k": 1e3, "M": 1e6, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3}[m.group(2)]


def look(board, W, S, other):
    bad, n = [], dict(references=0, names=0, values=0, nets=0, addresses=0, files=0)
    nets = {x for v in S.values() for x in v[2].values()} | {x for v in other.values() for x in v[2].values()}
    nets |= {re.sub(r"_R$", "", x) for x in nets} | {re.sub(r"_?[PN]$", "", x) for x in nets} | PINS.get(board, set())
    by = {}
    for r, (v, sh, _) in S.items():
        k = re.sub(r"\d", "", r)
        if k in "RCL" and farads(v) is not None:
            by.setdefault(sh, {}).setdefault(k, set()).add(farads(v))
    whole = {k: set().union(*(d.get(k, set()) for d in by.values())) for k in "RCL"}
    for sheet, texts in W.items():
        root = sheet == BOARDS[board]
        for raw in texts:
            t = " ".join(raw.split())
            say = lambda s: bad.append("%s/%s: %s: \"%s\"" % (board, sheet, s, t[:110]))   # noqa: E731
            for m in REF.finditer(t):
                r = m.group(1)
                if re.search(r"(?:Antenna|antenna|receiver) $", t[:m.start()]) or t == r and r in ("Q1", "Q2", "I1", "I2"):
                    continue                                            # an antenna's or a signal's name
                n["references"] += 1
                if r not in S and (r not in other or "head" not in t.lower()):
                    say("no part %s" % r)
                elif r in S and not root and sheet != "guide" and S[r][1] != sheet:
                    if S[r][1].replace("_", " ") not in t.lower() and (board, sheet, r) not in VISITORS and "made in" not in t:
                        say("%s is on the sheet %s" % (r, S[r][1]))
                m2 = re.match(r"(?:, | \()([A-Z][A-Z0-9-]{4,})(?=[,.: )]|$)", t[m.end():])
                if m2 and r in S:
                    n["names"] += 1
                    a, b = m2.group(1).replace("-", ""), re.sub(r"[-_ ]", "", S[r][0])
                    if not (b.startswith(a) or a.startswith(b)):
                        say("%s is a %s" % (r, S[r][0]))
            for m in VALUE.finditer(t):
                kind, scale = UNIT[m.group(3)]
                for g in (m.group(1), m.group(2)):
                    if not g:
                        continue
                    n["values"] += 1
                    v = float(g) * scale
                    keys = [(q, m.group(3), float(g)) for q in ("*", sheet, "%s/%s" % (board, sheet))]
                    here = whole[kind] if root or sheet == "guide" else by.get(sheet, {}).get(kind, set())
                    if not any(abs(v - x) <= 0.006 * max(x, 1e-15) for x in here) and not any(k in SPOKEN for k in keys):
                        say("no %s of %s %s on this sheet" % ({"R": "resistor", "C": "capacitor", "L": "coil"}[kind], g, m.group(3)))
            for m in NET.finditer(t):
                n["nets"] += 1
                if m.group(1) not in nets | {"IN_SEL"}:                  # U20's pin 2 by its data sheet
                    say("no net or pin %s" % m.group(1))
            for a in re.findall(r"0x([0-9A-Fa-f]{2})\b(?! ?\))", t):
                n["addresses"] += 1
                if int(a, 16) not in ADDRESS[board]:
                    say("no chip answers at 0x%s" % a)
            for f in re.findall(r"(?:docs|sim|gen|digitizer|processing|gateware|head)/[A-Za-z0-9_./-]*[a-z]\.(?:md|py|v)|BRINGUP(?:_DIGITIZER)?\.md", t):
                n["files"] += 1
                if not any(os.path.exists(os.path.join(ROOT, p, f)) for p in ("", board, "docs")):
                    say("no file %s" % f)
    return bad, n


def prove():
    """Wrong words planted in copies of the texts, and a wrong pin on a copy of the board."""
    S = {b: sheets(b) for b in BOARDS}
    B = on_board("head")
    W = words("head")
    flaws = [("a part that is not there", "transmitter", "U12, QPA9501", "U19, QPA9501"), ("another part's name", "transmitter", "U12, QPA9501", "U12, QPL9503"),
             ("a resistor's old value", "synthesizer", "91 ohm and", "115 ohm and"), ("a capacitor's wrong value", "baseband_1", "10 nF, 150", "22 nF, 150"),
             ("a net that is none", "transmitter", "RAMP_FLAG falls", "SWEEP_FLAG falls"), ("a wrong address", "connector", "address 0x48", "address 0x4A"),
             ("a file that is not there", "synthesizer", "sim/pll_sweep.py", "sim/pll_loop.py"), ("a part of another sheet", "receiver_1", "U21, QPL9503", "U31, QPL9503")]
    ok = True
    for what, sheet, old, new in flaws:
        V = {k: list(v) for k, v in W.items()}
        k = [i for i, x in enumerate(V[sheet]) if old in " ".join(x.split())]
        assert k, "the box that is to be spoiled is gone: " + old
        for i in k:
            V[sheet][i] = " ".join(V[sheet][i].split()).replace(old, new)
        f, _ = look("head", V, S["head"], S["digitizer"])
        ok &= bool(f)
        print("%-28s %s" % (what, "found: " + f[0][:120] if f else "NOT FOUND"))
    for what, do in (("two pins exchanged", lambda b: b["U13"][1].update({"17": b["U13"][1]["18"], "18": b["U13"][1]["17"]})), ("a value changed on the board", lambda b: b.update(R501=("115R", b["R501"][1])))):
        c = {k: (v[0], dict(v[1])) for k, v in B.items()}
        do(c)
        f = same("head", S["head"], c)
        ok &= bool(f)
        print("%-28s %s" % (what, "found: " + f[0][:120] if f else "NOT FOUND"))
    return 0 if ok else 1


def run(boards):
    S = {b: sheets(b) for b in BOARDS}
    bad = []
    for b in boards:
        W = words(b)
        f, n = look(b, W, S[b], S["digitizer" if b == "head" else "head"])
        f += ["%s: %s" % (b, x) for x in same(b, S[b], on_board(b))]
        print("%-9s %d sheets, %d texts: %s; %d parts the same on the sheets and the board: %d findings" % (b, len(W), sum(map(len, W.values())), ", ".join("%d %s" % (v, k) for k, v in n.items()), len(S[b]), len(f)))
        bad += f
    for x in bad:
        print("  " + x)
    return bad


if __name__ == "__main__":
    a = sys.argv[1:]
    if "prove" in a:
        sys.exit(prove())
    sys.exit(1 if run([x for x in a if x in BOARDS] or list(BOARDS)) else 0)
