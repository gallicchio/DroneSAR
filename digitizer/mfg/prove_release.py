#!/usr/bin/env python3
"""Does make_release.py stop on a fault? Plants one at a time, in copies, and asks that the release stops and names it.

    python3 digitizer/mfg/prove_release.py              all of them, in five parts side by side (3 min); exit 1 if one gets through
    python3 digitizer/mfg/prove_release.py WORD         those with WORD in their name
    python3 digitizer/mfg/prove_release.py --part K     one part of the five, 0 to 4, in a folder of its own

Nothing here touches the board, digitizer/mfg/release or the head's: the releases are made in digitizer/build/mfg/prove. JLCPCB is asked only for what the day's
cache has not. KiCad's rules, the slowest step, run only where the board is the thing that is wrong.
"""
import csv
import os
import re
import shutil
import subprocess
import sys
import types
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_release as R                                                # noqa: E402

WORK = os.path.join(R.SIDE, "prove")
UP, BOM, ZIP = R.NAME + "_cpl_jlcpcb_upload.csv", R.NAME + "_bom.csv", R.NAME + "_gerbers.zip"


def at(stage, fn):
    return lambda now, out, smt: fn(out, smt) if now == stage else None


def rows_of(name, change):
    """Rewrites a csv of the release: change(row) gives the new row, or None to drop it."""
    def do(out, smt):
        p = os.path.join(out, name)
        got = list(csv.reader(open(p, encoding="utf-8")))
        new = [got[0]] + [n for n in (change(list(r)) for r in got[1:]) if n]
        assert new != got, "the fault was not planted"
        csv.writer(open(p, "w", newline="", encoding="utf-8")).writerows(new)
    return do


def turn(ref, by):
    return at("files", rows_of(UP, lambda r: r[:4] + ["%g" % ((float(r[4]) + by) % 360)] if r[0] == ref else r))


def unmoved(ref):
    """The placement where KiCad has it: what the file would say if nobody knew of JLCPCB's zero."""
    def do(out, smt):
        k = next(r for r in smt if r["ref"] == ref)
        rows_of(UP, lambda r: [r[0], "%.3fmm" % k["x"], "%.3fmm" % k["y"]] + r[3:] if r[0] == ref else r)(out, smt)
    return at("files", do)


def code(ref, c):
    def do(out, rows):
        r = next(r for r in rows if r["ref"] == ref)
        assert r["lcsc"] != c
        r["lcsc"] = c
    return at("parts", do)


def rezip(keep):
    def do(out, smt):
        p = os.path.join(out, ZIP)
        with zipfile.ZipFile(p) as z:
            got = {n: z.read(n) for n in z.namelist()}
        assert not all(keep(n) for n in got)
        with zipfile.ZipFile(p, "w") as z:
            for n in got:
                if keep(n):
                    z.writestr(n, got[n])
    return at("notes", do)


def notes(a, b):
    def do(out, smt):
        p = os.path.join(out, "FABRICATION_NOTES.txt")
        t = open(p, encoding="utf-8").read()
        assert len(re.findall(a, t)) == 1
        open(p, "w", encoding="utf-8").write(re.sub(a, b, t))
    return at("notes", do)


def copy(name, change=lambda t: t, src=None):
    """In a folder of its own, under the board's own name: the plots are named after it, and a copy must differ in its fault alone."""
    p = os.path.join(WORK, name, os.path.basename(src or R.BI.PCB))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = open(src or R.BI.PCB, encoding="utf-8").read()
    new = change(t)
    open(p, "w", encoding="utf-8").write(new)
    return p


def old_board():
    """The board as first routed (8bc5203, 2026-12-24): the Ethernet chip's crystal still stood the other way."""
    p = os.path.join(WORK, "old", os.path.basename(R.BI.PCB))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(subprocess.run(["git", "-C", R.REPO, "show", "8bc5203:digitizer/hardware/%s.kicad_pcb" % R.NAME], capture_output=True, check=True).stdout)
    return p


def once(t, a, b):
    assert t.count(a) == 1, "%d times in the board: %s" % (t.count(a), a)
    return t.replace(a, b)


def pad_net(ref, pad, net):
    """The board's text with one pad on another net."""
    def do(t):
        i = t.index('(property "Reference" "%s"' % ref)
        j = t.index('(pad "%s" ' % pad, i)
        m = re.compile(r'\(net "([^"]*)"\)').search(t, j)
        assert m.group(1) != net
        return t[:m.start(1)] + net + t[m.end(1):]
    return do


def netlist_code(ref, c):
    def do(t):
        i = t.index('(ref "%s")' % ref)
        m = re.compile(r'\(name "LCSC"\)\s*"(C\d+)"|\(name "LCSC"\) "(C\d+)"').search(t, i)
        g = 1 if m.group(1) else 2
        return t[:m.start(g)] + c + t[m.end(g):]
    return do


def one_via_less(t):
    """The board without the via at the end of GNSS_MARK's way under the USB connector. KiCad's rules are not run on this copy: only the plots can tell."""
    m = [m for m in re.finditer(r"\n\t\(via\b.*?\n\t\)", t, re.S) if '"GNSS_MARK"' in m.group(0) and "(at 186.2 154.05)" in m.group(0)]
    assert len(m) == 1
    return t[:m[0].start()] + t[m[0].end():]


def during(out, smt):
    open(os.path.join(WORK, "same", os.path.basename(R.BI.PCB)), "a").write("\n")


def patched(obj, name, new):
    """For the time of one case."""
    def put():
        was = getattr(obj, name)
        setattr(obj, name, new(was))
        return lambda: setattr(obj, name, was)
    return put


def shelf(c, free):
    def new(was):
        def by_code(q, refresh=False):
            p, ts = was(q)
            return (dict(p, canPresaleNumber=free) if q == c else p), ts
        return by_code
    return new


LANDS = lambda c: lambda was: lambda q, refresh=False: (None, "") if q == c else was(q, refresh)                       # noqa: E731
OTHER = [("", "", t) for t in (0.035, 0.2104, 0.0152, 0.55, 0.0152, 0.1088, 0.0152, 0.55, 0.0152, 0.2104, 0.035)]
# (what, what the release must say, how)
CASES = [
    ("nothing wrong", None, dict(plots=True)),
    ("a via left out, which only a tester would find", r"the plotted files against the circuit", dict(pcb=lambda: copy("open", one_via_less), plots=True)),
    ("the Ethernet chip turned a quarter", r"U40 \(C187932\): a pad of JLCPCB's drawing lies nowhere", dict(plant=turn("U40", 90))),
    ("a regulator turned as its package was read on another board", r"U4 \(C963430\)", dict(plant=turn("U4", -90))),
    ("a capacitor of the bottom turned a quarter", r"C1023 \(C1525\)", dict(plant=turn("C1023", 90))),
    ("the big capacitor the wrong way round", r"C101 .*BACKWARDS", dict(plant=turn("C101", 180))),
    ("the red lamp turned as its pad numbers say", r"D14 .*BACKWARDS", dict(plant=turn("D14", 180))),
    ("the battery's plug backwards", r"J1 \(C98732\)", dict(plant=turn("J1", 180))),
    ("the Ethernet jack at KiCad's zero", r"J3 \(C54408\)", dict(plant=unmoved("J3"))),
    ("Q1 at KiCad's zero", r"Q1 \(C3281500\)", dict(plant=unmoved("Q1"))),
    ("a part on the other face", r"U51 is on the board's other face", dict(plant=at("files", rows_of(UP, lambda r: r[:3] + ["Bottom"] + r[4:] if r[0] == "U51" else r)))),
    ("a part missing from the placements", r"R701 is on the board and not in the placement file", dict(plant=at("files", rows_of(UP, lambda r: None if r[0] == "R701" else r)))),
    ("a code of another package, same value", r"C2002|C14663", dict(plant=code("C2002", "C14663"))),
    ("a code of another part, same package", r"U61 \(C49851\): the circuit says ADS1115IDGSR", dict(plant=code("U61", "C49851"))),
    ("a code of another value, same package", r"R701 .*the schematic asks", dict(plant=code("R701", "C25744"))),
    ("a part of which JLCPCB has no drawing", r"no drawing of C187932", dict(patch=patched(R.FC, "land_pattern", LANDS("C187932")))),
    ("a part sold ahead of its stock", r"not enough to be had: C653380", dict(patch=patched(R.jlc_api, "by_code", shelf("C653380", 1)))),
    ("an old board file", r"not the committed one", dict(pcb=old_board, rules=True)),
    ("a date from before the board's last change", r"prints 2026-12-01", dict(pcb=lambda: copy("old_date", lambda t: once(t, '(date "%s")' % R.BI.DATE, '(date "2026-12-01")')))),
    ("two nets exchanged on a pad", r"U8 pad 4 is on GND", dict(pcb=lambda: copy("net", pad_net("U8", "4", "GND")))),
    ("a board without its pours", r"no filled zones", dict(pcb=lambda: copy("bare", lambda t: re.sub(r"\(filled_polygon.*?\n\t\t\)", "", t, flags=re.S)))),
    ("a track drawn across another", r"KiCad's rules", dict(pcb=lambda: copy("short", lambda t: t.rstrip()[:-1] + '\t(segment (start 160 110) (end 240 140) (width 0.15) (layer "F.Cu") (net "GND"))\n)\n'), rules=True)),
    ("the mask opened round the balls as KiCad's footprint has it", r"the solder mask: .*FAIL", dict(pcb=lambda: copy("mask", lambda t: once(t, "(solder_mask_margin 0.04)", "(solder_mask_margin 0.075)")), mask=True)),
    ("the board saved again during the run", r"changed while the release was made", dict(pcb=lambda: copy("same"), plant=at("notes", during))),
    ("a netlist with another code", r"C101 has the code C1525", dict(netlist=lambda: copy("code", netlist_code("C101", "C1525"), R.BI.NETLIST))),
    ("the head's stack-up", r"job file says stack-up", dict(patch=patched(sys.modules["stack"], "STACKUP", lambda was: OTHER))),
    ("no impedance table in the zip", r"no impedance table", dict(plant=rezip(lambda n: "IMPEDANCE" not in n))),
    ("a copper layer missing from the zip", r"lacks DroneSAR-D-In3_Cu", dict(plant=rezip(lambda n: "In3_Cu" not in n))),
    ("a remark of more than 200 characters", r"PCB Remark has 2\d\d characters", dict(plant=notes(r'(PCB Remark \.+ "Fill)', r"\1 " + "x" * 60))),
    ("vias ordered plugged", r"Via Covering is not Epoxy Filled & Capped", dict(plant=notes(r"(Via Covering \.+ )Epoxy Filled & Capped", r"\1Plugged"))),
    ("the remark without the kind of fill", r'does not say "IPC-4761 type VII"', dict(plant=notes(r"(mm vias), IPC-4761 type VII", r"\1"))),
    ("a line of the form left out", r"Via Covering is missing", dict(plant=notes(r"\n[^\n]*Via Covering \.[^\n]*", ""))),
]


PARTS = 8


def together():
    """The parts side by side. What each asks JLCPCB for is asked first, here, by one: the parts then find it in the day's cache. The slow cases (KiCad's rules, the plots) go
    one to a part before the quick ones."""
    odd = sorted({"C14663", "C49851", "C25744", "C1525"} | {p.type.lcsc for p in R.CI.build().parts.values() if p.type.lcsc})
    R.ask(odd)
    for c in odd:
        R.FC.land_pattern(c)
    run = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "--part", str(k)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for k in range(PARTS)]
    said = [p.communicate()[0] for p in run]
    n = 0
    for k, (p, s) in enumerate(zip(run, said)):
        done = len(re.findall(r"^(?:ok|MISSED) ", s, re.M))
        n += done
        print("".join("%d  %s\n" % (k, l) for l in s.splitlines()[:done if p.returncode == 0 else None]), end="")
    lost = [k for k, p in enumerate(run) if p.returncode]
    if n != len(CASES):
        lost.append("%d of %d cases ran" % (n, len(CASES)))
    print("not every planted fault stopped the release: part %s" % ", ".join(map(str, lost)) if lost else "every planted fault stopped the release (%d cases)" % n)
    return 1 if lost else 0


def part(k):
    slow = [c for c in CASES if c[2].get("rules") or c[2].get("plots")]
    return slow[k::PARTS] + [c for c in CASES if c not in slow][PARTS - 1 - k::PARTS]


def main(argv):
    global WORK, CASES
    if not argv:
        return together()
    if argv[0] == "--part":
        k = int(argv[1])
        WORK, CASES, argv = "%s%d" % (WORK, k), part(k), []
    bad, rules, plots, mask, blind = 0, R.rules, R.H.plotted, R.H.mask, R.PC.blind
    before = {p: R.hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (R.BI.PCB, R.BI.NETLIST)}
    for what, want, how in CASES:
        if argv and argv[0] not in what:
            continue
        given = {k: how[k]() for k in ("pcb", "netlist") if k in how}
        undo = how["patch"]() if "patch" in how else lambda: None
        R.rules = rules if how.get("rules") else lambda B: ([], "not run here")
        R.H.plotted = plots if how.get("plots") else lambda zpath, board: "not run here"      # it plants 14 faults of its own in every release,
        R.H.mask = mask if how.get("plots") or how.get("mask") else lambda zpath: "not run here"                               # the mask's check 4,
        R.PC.blind = blind if how.get("plots") else lambda *a: ([], 0)                                                         # and the placements' 1337: once here is enough
        try:
            R.build(out=os.path.join(WORK, "release"), plant=how.get("plant"), quiet=True, **given)
            said = None
        except SystemExit as e:
            said = str(e)
        finally:
            undo()
        ok = said is None if want is None else bool(said and re.search(want, said))
        bad += not ok
        faults = [l.strip() for l in (said or "").splitlines()[1:]]
        hit = next((f for f in faults if want and re.search(want, f)), faults[0] if faults else "")
        print("%-7s %-62s %s" % ("ok" if ok else "MISSED", what, "passes" if said is None else "%s%s" % (hit[:150], " (+%d)" % (len(faults) - 1) if len(faults) > 1 else "")), flush=True)
    assert before == {p: R.hashlib.sha256(open(p, "rb").read()).hexdigest() for p in before}, "the board or the netlist was changed"
    shutil.rmtree(WORK, ignore_errors=True)
    print("%d of the planted faults got through" % bad if bad else "every planted fault stopped the release")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
