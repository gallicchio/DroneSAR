#!/usr/bin/env python3
"""What JLCPCB is sent for the 10 GHz coupon: a bare six-layer board. Orders nothing.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY xband/mfg/make_release.py            the zip, read back against the solved shapes, and the notes after JLCPCB's form (15 s)
    $PY xband/mfg/make_release.py prove      planted faults
    $PY xband/mfg/make_release.py --stale    is release/ of today's board and scripts?

The form is filled in as the head's is (head/mfg/order_form.py), on purpose: a coupon made by another process would measure another line.
"""
import json
import os
import re
import sys
import tempfile
import zipfile
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "release")
for d in ("head/mfg", "tools", "antenna/mfg", "xband/gen"):
    sys.path.insert(0, os.path.join(ROOT, d))
import board as B                                       # noqa: E402
import coupon as C                                      # noqa: E402
import stack                                            # noqa: E402

SOURCES = ["xband/gen/coupon.py", "xband/gen/board.py", "xband/gen/lands.json", "xband/mfg/make_release.py", "head/gen/stack.py", "tools/check_order_notes.py"]
LAYERS = tuple(q.replace("_", ".") for q in B.LAYERS) + ("F.Mask", "B.Mask", "F.Silkscreen", "B.Silkscreen", "Edge.Cuts")
ZIP = os.path.join(OUT, C.NAME + "_gerbers.zip")
QTY = 5
REMARK = "Bare test coupon, 7 SMA edge jacks fitted by us. The outline has two steps: rout it as drawn. Do not add tabs or marks at the lines' ends, and do not change any line's width or gap without asking."


def stamp():
    out = []
    for f in ["xband/hardware/%s.kicad_pcb" % C.NAME] + SOURCES:
        t = open(os.path.join(ROOT, f), encoding="utf-8").read()
        if f.endswith("kicad_pcb"):
            t = "\n".join(sorted(re.sub(r'\(uuid "[^"]*"\)', "", t).split("\n")))
        out.append("%s %s" % (f, hashlib.sha256(t.encode()).hexdigest()))
    return "\n".join(out) + "\n"


def stale():
    p = os.path.join(OUT, C.NAME + "_made_from.txt")
    if not os.path.exists(p):
        print("%-17s no release" % C.NAME)
        return 0
    old = [a.split()[0] for a, b in zip(stamp().split("\n"), open(p).read().split("\n")) if a != b and a]
    print("%-17s %s" % (C.NAME, "MAKE IT AGAIN before it is ordered: changed since: " + ", ".join(old) if old else "as new as its board and its scripts"))
    return int(bool(old))


def holes_wrong(got):
    want = [(x, y, B.VIA) for x, y in B.vias()] + [(x, y, d) for x, y, d, _ in B.legs()]
    near = lambda a, b: abs(a[0] - b[0]) < 0.01 and abs(a[1] - b[1]) < 0.01 and abs(a[2] - b[2]) < 0.001      # noqa: E731
    return (["a plated hole of %g mm is asked at x %.2f, y %.2f and is not in the drill file" % (w[2], w[0], w[1]) for w in want if not any(near(w, g) for g in got)]
            + ["a hole of %g mm that nobody asked for at x %.2f, y %.2f" % (g[2], g[0], g[1]) for g in got if not any(near(w, g) for w in want)])


def read_back(path):
    """The zip as the factory gets it: (faults, the plated holes)."""
    import make_release as AM                           # the antenna's, for its reader of drill files; this file is __main__ or is loaded under another name
    with tempfile.TemporaryDirectory() as t:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            z.extractall(t)
        bad = ["%s is not in the zip" % n for n in [C.NAME + "-" + l.replace(".", "_") + ".gbr" for l in LAYERS] + [C.NAME + "-PTH.drl", "IMPEDANCE_TABLE.txt"] if n not in names]
        if bad:
            return bad, []
        th = AM.drill(os.path.join(t, C.NAME + "-PTH.drl"))
        nth = os.path.join(t, C.NAME + "-NPTH.drl")
        bad = holes_wrong(th) + (["a bare hole, and this board has none"] if os.path.exists(nth) and AM.drill(nth) else [])
        return bad + B.compare(B.plots(t)), th


def form(least):
    import order_form as OF
    no = lambda *f: [(x, "No", None, "") for x in f]    # noqa: E731
    return [
        ("PCB", [
            ("Base Material", "FR-4", None, ""),
            ("Layers", "6", "2", "in the row High Precision PCB"),
            ("Dimensions", "%g x %g mm" % (B.W["LONG"], B.TOP), None, "the form reads it from the zip: check it"),
            ("PCB Qty", "%d" % QTY, None, "one is measured; a second one says how far two boards differ"),
            ("Product Type", "Industrial/Consumer electronics", None, "")]),
        ("PCB Specifications", [
            ("Different Design", "1", None, ""),
            ("Delivery Format", "Single PCB", None, ""),
            ("PCB Thickness", "1.6mm", None, "as the head"),
            ("PCB Color", "Green", None, "as the head: the mask over the line is part of the line"),
            ("Silkscreen", "White", None, ""),
            ("Material Type", "FR4 TG135", None, "as the head; if the form changes it to TG155 by itself, leave that"),
            ("Surface Finish", "ENIG", "OSP", ""),
            ("Gold Thickness", '1 U"', None, "")]),
        ("High-spec Options", [
            ("Outer Copper Weight", "1 oz", None, ""),
            ("Inner Copper Weight", "0.5 oz", None, ""),
            ("Specify Layer Sequence", "No", None, ""),
            ("Specify Stackup", "Yes", "No", ""),
            ("Layer Stackup", stack.NAME, "No requirement", "its reminder \"actual thickness is %.4f mm, not 1.6\": answer Yes. THIS STACK-UP IS WHAT THE COUPON MEASURES" % stack.THICKNESS),
            ("Impedance Control", "+-10%", "No requirement", "as the head; the table it asks for is IMPEDANCE_TABLE.txt, in the zip"),
            ("Impedance Test Report", "No", None, ""),
            ("Via Covering", "Epoxy Filled & Capped", None, "check it: vias stand in the jacks' lands. Free on six layers"),
            ("Via Plating Method (only if the form shows it)", "Not Specified", None, "a row of the four-layer form"),
            ("Min via hole size/diameter", OF.via_option(least), "0.3mm/(0.4/0.45mm)", "ours are %g mm in %g mm" % (B.VIA, B.PAD)),
            ("Board Outline Tolerance", "+-0.2mm (Regular)", None, ""),
            ("Confirm Production file", "Yes", "No", "look there at the line's width: 0.32 mm, or what they made of it"),
            ("Mark on PCB", "Remove Mark", None, ""),
            ("Electrical Test", "Flying Probe Fully Test", None, "")]
            + no("Gold Fingers", "Castellated Holes", "Press-Fit Hole", "Edge Plating", "Blind Slots", "UL Marking", "Backdrill", "Humidity Indicator Card") + [
            ("PCB Remark", '"%s"' % REMARK, "empty", "%d of 200 characters: paste what stands between the quotes" % len(REMARK))]),
        ("PCB Assembly", [("PCB Assembly", "Off", None, "the jacks are soldered by hand")]),
        ("Stencil", [("Stencil", "Off", None, "")]),
    ]


def table():
    import order_form as OF
    mm = sum(B.W.values()) - C.HALF - 7 * C.P["start"]
    return "\n".join(q for q in OF.impedance_table(dict(name=C.NAME, rev=C.REV, stackup=stack.NAME, line_w=C.P["w"], line_gap=C.P["gap"], rf={"F.Cu": mm, "B.Cu": 0.0})) if "B.Cu" not in q
                     ).replace("the lines also carry matched parts", "the lines are what this board is made to measure").replace("; short necks at pads are not controlled", "")


def notes(th, names):
    import order_form as OF
    tools = {}
    for h in th:
        tools[h[2]] = tools.get(h[2], 0) + 1
    T = ["%s rev %s: ORDER NOTES (design date %s)" % (C.NAME, C.REV, C.DATE), "",
         "Four lines on the X-band head's own six layers, with a jack at each end, for the 8720ES network analyzer (here until May 2027). It answers what nobody has",
         "published: what a 50 ohm line on this stack-up loses at 10 GHz, and how slow a wave runs on it. docs/XBAND.md, \"The coupon\". Computed, never built.", "",
         "THE ORDER FORM, line by line", ""]
    T += OF.lines(dict(zip=os.path.basename(ZIP)), form(min(tools)))
    T += ["3. The production file, when it comes: four straight lines on the top, none touching the ground beside it; no opening in any inner layer under a line.", "",
          "  Holes by tool, mm: " + ", ".join("plated %g x %d" % q for q in sorted(tools.items())) + ".", "",
          "WHEN IT COMES",
          "  1. Seven jacks a board: Amphenol RF 901-10510-2 (LCSC C3172623, $6.22 and 1709 on the shelf when last asked, 2026-12-24), pushed against the edge, the shelves flat on the gold,",
          "     the pin in the middle of its line. Solder the shelves' edges and the pin from above and the four legs from below. A warm plate under the board helps: it is six layers of copper.",
          "  2. Look at each pin through a lens: it reaches 0.5 to 1.0 mm on to its line (its maker's tolerance; computed, that changes nothing).",
          "  3. Calibrate the analyzer at the cables' ends (3.5 mm kit, torque wrench), then measure THRU, THRU + 4.1, THRU + 60 with both ports, OPEN with port 1 and then with port 2.",
          "  4. xband/measure/trl.py FOLDER takes the jacks out and prints permittivity and loss.", "",
          "Checked in the zip itself, against the shapes the field solver had: copper of all six layers to 0.05 mm, the mask on lines and lands, every hole. KiCad's rules: 0 findings.",
          "Files: " + ", ".join(names), ""]
    return "\n".join(T)


def make():
    import make_release as AM
    import check_order_notes as CN
    import kienv
    if B.rules():
        raise SystemExit("FAILED: the board itself is not clean: run xband/gen/board.py")
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        kienv.run_cli(["pcb", "export", "gerbers", "-o", t, "--layers", ",".join(LAYERS), "--no-protel-ext", "--no-netlist", "--no-x2", B.PCB])
        kienv.run_cli(["pcb", "export", "drill", "-o", t + os.sep, "--format", "excellon", "--drill-origin", "absolute", "--excellon-units", "mm", "--excellon-separate-th", B.PCB])
        AM.pack(t, ZIP)
    with zipfile.ZipFile(ZIP, "a", zipfile.ZIP_DEFLATED) as z:
        i = zipfile.ZipInfo("IMPEDANCE_TABLE.txt", (2026, 1, 1, 0, 0, 0))
        i.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(i, table() + "\n")
    bad, th = read_back(ZIP)
    if bad:
        raise SystemExit("FAILED: what is in the zip is not what was solved:\n  " + "\n  ".join(bad[:20]))
    names = sorted(zipfile.ZipFile(ZIP).namelist())
    t = notes(th, names)
    faults, _ = CN.check(t, names)
    if faults:
        raise SystemExit("FAILED: the notes against JLCPCB's form:\n  " + "\n  ".join(faults))
    open(os.path.join(OUT, C.NAME + "_ORDER.txt"), "w", encoding="utf-8").write(t)
    open(os.path.join(OUT, C.NAME + "_made_from.txt"), "w").write(stamp())
    print("%s: %d files, %d plated holes, read back: the solved copper to 0.05 mm on six layers, the mask, every hole; the notes follow the form" % (os.path.basename(ZIP), len(names), len(th)))
    return 0


def prove():
    import check_order_notes as CN
    ok = True

    def tried(what, bad):
        nonlocal ok
        ok &= bool(bad)
        print("%-44s %s" % (what, "found: " + bad[0][:110] if bad else "NOT FOUND"))

    def changed(member, f):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "x.zip")
            with zipfile.ZipFile(ZIP) as a, zipfile.ZipFile(p, "w") as b:
                for n in a.namelist():
                    s = a.read(n).decode()
                    if n == C.NAME + "-" + member or n == member:
                        q = f(s)
                        if q is None:
                            continue
                        assert q != s, "planted on nothing"
                        s = q
                    b.writestr(n, s)
            return read_back(p)[0]
    assert not read_back(ZIP)[0], "not clean to begin with"
    other = lambda n: zipfile.ZipFile(ZIP).read(C.NAME + "-" + n).decode()      # noqa: E731
    tried("the impedance table left out", changed("IMPEDANCE_TABLE.txt", lambda s: None))
    tried("the back's copper sent as the front's", changed("F_Cu.gbr", lambda s: other("B_Cu.gbr")))
    tried("a leg's hole 0.2 mm too small", changed("PTH.drl", lambda s: s.replace("C1.140", "C0.940")))
    tried("one via not drilled", changed("PTH.drl", lambda s: re.sub(r"\nX[^\n]*", "", s, count=1)))
    tried("the back's mask sent as the front's", changed("F_Mask.gbr", lambda s: other("B_Mask.gbr")))
    names = zipfile.ZipFile(ZIP).namelist()
    t = open(os.path.join(OUT, C.NAME + "_ORDER.txt"), encoding="utf-8").read()
    tried("the stack-up's line forgotten", CN.check("\n".join(q for q in t.split("\n") if "Layer Stackup .." not in q), names)[0])
    tried("a remark too long for its box", CN.check(t.replace(REMARK, REMARK + " And one more thing."), names)[0])
    return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(stale() if a == ["--stale"] else prove() if a == ["prove"] else make())
