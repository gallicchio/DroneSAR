#!/usr/bin/env python3
"""What JLCPCB is sent for the antenna panel's two bare boards: one zip and one page of order notes each. Orders nothing.

    PY=~/.local/micromamba/envs/em/bin/python
    $PY antenna/mfg/make_release.py              DroneSAR-A, 5650 to 5925 MHz
    $PY antenna/mfg/make_release.py band=x       the trial panel at 10.0 to 10.5 GHz (docs/XBAND.md)
    $PY antenna/mfg/make_release.py --stale      are the files in release/ those of today's boards and scripts? Both panels
    $PY antenna/mfg/make_release.py prove        planted faults in the zips and the notes (band=x: that panel's)

A board of these is an antenna or its feed: a line 0.1 mm wider, a slot that a helpful hand has filled or a missing window in the solder mask passes every electrical
test and spoils it. So the files that are IN THE ZIP are read back and held against the shapes the field solver had (gen/boards.py's compare(), the copper, the mask and
the drilling), after KiCad's rules on the boards. The notes follow JLCPCB's form line by line (tools/check_order_notes.py stops the release on a fault)."""
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ANT = os.path.dirname(HERE)
ROOT = os.path.dirname(ANT)
OUT = os.path.join(HERE, "release")
for d in ("head/mfg", "tools", "antenna/gen"):
    sys.path.insert(0, os.path.join(ROOT, d))
import boards as B                                      # noqa: E402    (it reads band=x off the command line itself)
import check_order_notes as CN                          # noqa: E402
import kienv                                            # noqa: E402
import order_form as OF                                 # noqa: E402

LAYERS = ("F.Cu", "B.Cu", "F.Mask", "B.Mask", "F.Silkscreen", "B.Silkscreen", "Edge.Cuts")
QTY = 5                                                 # JLCPCB's usual least number; two panels are one radar, and the rest are for shaving
SOURCES = ["antenna/gen/panel.py", "antenna/gen/boards.py", "antenna/gen/lands.json", "antenna/mfg/make_release.py", "tools/check_order_notes.py"]
PAGE = "jlcpcb.com/capabilities/pcb-capabilities, read 2026-12-29"


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def stamp(name):
    """One line for each file a zip was made from. gen/boards.py writes the same board with new random ids each time, so the boards count without those."""
    out = []
    for f in ["antenna/hardware/%s_%s.kicad_pcb" % (name, k) for k in ("feed", "patch")] + SOURCES:
        t = open(os.path.join(ROOT, f), encoding="utf-8").read()
        if f.endswith("kicad_pcb"):
            t = "\n".join(sorted(re.sub(r'\(uuid "[^"]*"\)', "", t).split("\n")))
        out.append("%s %s" % (f, hashlib.sha256(t.encode()).hexdigest()))
    return "\n".join(out) + "\n"


def stale():
    bad = 0
    for name in ("DroneSAR-A", "DroneSAR-X_trial"):
        p = os.path.join(OUT, name + "_made_from.txt")
        if not os.path.exists(p):
            print("%-17s no release" % name)
            continue
        was, now = open(p).read().split("\n"), stamp(name).split("\n")
        old = [a.split()[0] for a, b in zip(now, was) if a != b and a]
        bad |= bool(old)
        print("%-17s %s" % (name, "MAKE IT AGAIN before it is ordered: changed since: " + ", ".join(old) if old else "as new as its boards and its scripts"))
    return bad


# ---------------------------------------------------------------------------------------------- the files
def drill(path):
    """[(x, y, hole)] of one of KiCad's Excellon files in mm, about the panel's centre."""
    tools, cur, out = {}, None, []
    for ln in open(path):
        m = re.match(r"T(\d+)C([\d.]+)", ln)
        if m:
            tools[m[1]] = float(m[2])
            continue
        m = re.match(r"T(\d+)\s*$", ln)
        if m:
            cur = tools.get(m[1])
            continue
        if "G85" in ln or "G00" in ln:
            raise SystemExit("FAILED: a slot in the drill file, and this panel has none: " + ln.strip())
        m = re.match(r"X(-?[\d.]+)Y(-?[\d.]+)", ln)
        if m:
            out.append((float(m[1]) - B.ORIGIN[0], float(m[2]) + B.ORIGIN[1], cur))
    return out


def holes(g, kind):
    """What panel.py asks: {(plated, x, y): hole}."""
    p, out = g["p"], {}
    if kind == "feed":
        for x, y in g["jacks"].values():
            out[True, x, y] = p["pin_drill"]
            for i in (-1, 1):
                for j in (-1, 1):
                    out[True, x + i * p["leg"], y + j * p["leg"]] = p["leg_drill"]
        for x, y in g["sig_vias"]:
            out[True, x, y] = p["via_drill"]
        for x, y in list(g["gnd_vias"]):
            out[True, x, y] = p["gv_drill"]
    for x, y, d in g["holes"]:
        out[kind == "feed", x, y] = d
    for x, y, d in g["posts"]:
        out[False, x, y] = d
    return out


def holes_wrong(g, kind, plated, bare):
    want, bad = holes(g, kind), []
    got = [(True,) + h for h in plated] + [(False,) + h for h in bare]
    for (pl, x, y), d in want.items():
        hit = [h for h in got if h[0] == pl and abs(h[1] - x) < 0.01 and abs(h[2] - y) < 0.01]
        if len(hit) != 1 or abs(hit[0][3] - d) > 0.001:
            bad.append("%s board: a %s hole of %g mm is asked at x %+.2f, y %+.2f and the drill file has %s" % (
                kind, "plated" if pl else "bare", d, x, y, "none" if not hit else "%d, of %g mm" % (len(hit), hit[0][3])))
    for pl, x, y, d in got:
        if not any(k[0] == pl and abs(k[1] - x) < 0.01 and abs(k[2] - y) < 0.01 for k in want):
            bad.append("%s board: a hole of %g mm that nobody asked for at x %+.2f, y %+.2f" % (kind, d, x, y))
    return bad


def export(board, folder):
    kienv.run_cli(["pcb", "export", "gerbers", "-o", folder, "--layers", ",".join(LAYERS), "--no-protel-ext", "--no-netlist", "--no-x2", board])
    kienv.run_cli(["pcb", "export", "drill", "-o", folder + os.sep, "--format", "excellon", "--drill-origin", "absolute", "--excellon-units", "mm", "--excellon-separate-th", board])


def pack(folder, path):
    """The same zip from the same files: no clock in it."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(folder)):
            if f.endswith((".gbr", ".drl")):
                i = zipfile.ZipInfo(f, (2026, 1, 1, 0, 0, 0))
                i.compress_type = zipfile.ZIP_DEFLATED
                t = open(os.path.join(folder, f), encoding="utf-8").read()
                z.writestr(i, re.sub(r"(CreationDate,|Created by KiCad \([^)]*\) date |DRILL file \{?KiCad[^}\n]*\}? date )[^*\n]*", lambda m: m[1] + "2026", t))


def read_back(g, zips):
    """The zips unpacked, as the factory gets them, against the solved shapes. Returns (faults, number of holes by board)."""
    with tempfile.TemporaryDirectory() as t:
        for z in zips.values():
            zipfile.ZipFile(z).extractall(t)
        f = {k: os.path.join(t, "%s_%s" % (B.NAME, k)) for k in zips}
        bad = []
        for k in zips:
            for s in [s.replace(".", "_") + ".gbr" for s in LAYERS] + ["PTH.drl", "NPTH.drl"]:
                if not os.path.exists(f[k] + "-" + s):
                    bad.append("%s board: %s is not in the zip" % (k, s))
        if bad:
            return bad, {}
        q = {n: B.gerber(f[k] + "-%s.gbr" % s) for n, k, s in (("F", "feed", "F_Cu"), ("B", "feed", "B_Cu"), ("P", "patch", "B_Cu"), ("MF", "patch", "F_Mask"), ("MB", "patch", "B_Mask"))}
        bad += B.compare(g, q)
        if not B.gerber(f["patch"] + "-F_Cu.gbr").is_empty:
            bad.append("patch board: copper on the front, where there may be none")
        n = {}
        for k in zips:
            th, nth = drill(f[k] + "-PTH.drl"), drill(f[k] + "-NPTH.drl")
            bad += holes_wrong(g, k, th, nth)
            n[k] = (th, nth)
        return bad, n


# ---------------------------------------------------------------------------------------------- the notes
REMARK = {"feed": "Microwave antenna feed: please change NO copper. The 8 H-shaped slots in the top copper are intended, and so are lines with an open end. Add no copper (thieving), no test marks.",
          "patch": "Antenna. Top copper is EMPTY on purpose. The 4 square windows in the solder mask, on BOTH sides, are intended: bare laminate and copper there. Add no copper (thieving), no marks."}


def form(kind, p, least):
    no = lambda *f: [(x, "No", None, "") for x in f]                    # noqa: E731
    rog, t = kind == "feed", "0.51mm" if kind == "feed" else "%gmm" % p["tp"]
    r = REMARK[kind]
    return [
        ("PCB", [
            ("Base Material", "Rogers" if rog else "FR-4", "FR-4" if rog else None, "it opens the rows for the laminate" if rog else ""),
            ("Layers", "2", None, ""),
            ("Dimensions", "%g x %g mm" % (p["size"], p["size"]), None, "the form reads it from the zip: check it"),
            ("PCB Qty", "%d" % QTY, None, "one radar takes two panels"),
            ("Product Type", "Industrial/Consumer electronics", None, "")]),
        ("PCB Specifications", [
            ("Different Design", "1", None, ""),
            ("Delivery Format", "Single PCB", None, ""),
            ("PCB Thickness", t, "1.6mm", "the laminate; finished it is about 0.6 mm by their page of 2023" if rog else "the thickness is part of the antenna"),
            ("PCB Color", "Green", None, "the only one their page names for Rogers" if rog else ""),
            ("Silkscreen", "White", None, ""),
            ("Material Type", "RO4350B (Dk=3.48)", "any other", "the row may be called PCB Laminates. Theirs is the 3.48 of the data sheet's process value; the design uses the same sheet's 3.66") if rog else
            ("Material Type", "FR4 TG135", None, "if the form changes it to TG155 by itself, leave that"),
            ("Surface Finish", "ENIG", "HASL", "they make no HASL on high-frequency boards" if rog else "HASL is uneven, and at 0.4 mm they do not offer it" if p["tp"] <= 0.4 else "HASL is uneven, and the patches are bare"),
            ("Gold Thickness", '1 U"', None, "")]),
        ("High-spec Options", [
            ("Outer Copper Weight", "1 oz", None, ""),
            ("Via Covering", "Tented", None, "" if rog else "this board has no via"),
            ("Min via hole size/diameter", OF.via_option(least) if rog else "0.3mm/(0.4/0.45mm)", None, "ours are %g mm in %g mm" % (p["gv_drill"], p["gv_pad"]) if rog else "no via: leave the default"),
            ("Board Outline Tolerance", "+-0.2mm (Regular)", None, ""),
            ("Confirm Production file", "Yes", "No", "look there for the slots, step 3" if rog else "look there for the windows in the mask, step 3"),
            ("Mark on PCB", "Remove Mark", None, "ink and copper marks do not belong on an antenna"),
            ("Electrical Test", "Flying Probe Fully Test", None, "")]
            + no("Gold Fingers", "Castellated Holes", "Press-Fit Hole", "Edge Plating") + [
            ("PCB Remark", '"%s"' % r, "empty", "%d of 200 characters: paste what stands between the quotes" % len(r))]),
        ("PCB Assembly", [("PCB Assembly", "Off", None, "the two jacks are soldered by hand" if rog else "it carries no part")]),
        ("Stencil", [("Stencil", "Off", None, "")]),
    ]


def shims(p):
    """[(thickness read, air to set, dB of return loss at the worst of the band or None)]. A thinner board makes the patch's frequency rise, more air makes it fall: 2.5 times as much air as board is missing. A thicker
    board is left at the drawn air: less air brings the frequency back and spoils the match by as much. Solved for the C-band panel (sim/tol_join.py, both jacks, the worse one); the X-band panel is it but for the size."""
    db = {} if B.XB else {-0.15: 12.6, -0.1: 13.6, 0.0: 16.4, 0.1: 13.4}
    return [(p["tp"] + d, p["gap"] - 2.5 * min(d, 0.0), db.get(d)) for d in ((-0.1, -0.05, 0.0, 0.05, 0.1) if B.XB else (-0.15, -0.1, -0.05, 0.0, 0.05, 0.1))]


def notes(kind, p, zipname, n):
    th, nth = n[kind]
    tools = {}
    for pl, hs in (("plated", th), ("bare", nth)):
        for h in hs:
            tools[pl, h[2]] = tools.get((pl, h[2]), 0) + 1
    least = min([h[2] for h in th] or [0.3])
    name = "%s_%s" % (B.NAME, kind)
    b = dict(zip=zipname)
    band = "%g to %g GHz" % (p["flo"], p["fhi"])
    T = ["%s rev %s: ORDER NOTES (design date %s)" % (name, B.REV, B.DATE), "",
         "%s. A panel is two bare boards, %.2g mm of air apart: this one and its %s." % (
             "The feed board of the antenna panel, " + band if kind == "feed" else "The patch board of the antenna panel, " + band, p["gap"], "patch board" if kind == "feed" else "feed board"),
         "Computed and never built: the first two panels are a trial (docs/ANTENNA.md, \"How far to trust the frequency\").",
         "Not known: the price. JLCPCB's page of 2023 said from $99.50 for five Rogers boards of 100 x 100 mm, and prices changed in June 2026: read it in the cart." if kind == "feed" else
         "Order it with the feed board: one parcel.", "",
         "THE ORDER FORM, line by line", ""]
    T += OF.lines(b, form(kind, p, least))
    if kind == "feed":
        T += ["3. The production file, when it comes: eight slots shaped like an H lying or standing in the top copper, none filled; the lines on the back with their open ends;",
              "   and by each jack a round opening in the copper with one pad in its middle.", "",
              "IF JLCPCB ASKS",
              "  A pad joined to ground copper on one side and to a line on the other: meant, twice. It drains static, and at the panel's frequency it is not there.",
              "  Lines that end in nothing, under the slots: meant."]
    else:
        T += ["3. The production file, when it comes: on both sides four square windows without solder mask, %.1f mm on an edge, and copper on the back alone." % (g_window(p)), "",
              "IF JLCPCB ASKS", "  No copper on the top, no net, no via: right. It is a piece of laminate that holds four squares of copper."]
        if p["tp"] < 0.6:
            T += ["  Their page has boards under 0.6 mm looked at by hand first (%s)." % PAGE]
    T += ["  Holes by tool, mm: " + ", ".join("%s %g x %d" % (pl, d, k) for (pl, d), k in sorted(tools.items())) + ".", "", "WHEN IT COMES"]
    if kind == "feed":
        T += ["  1. Two jacks a board, Samtec SMA-J-P-H-ST-TH1, stand on the back (the side with H and V beside their places) and are soldered from the front.",
              "  2. Cut the pin and the legs to %.1f mm in front: as delivered they reach 3.4 mm out, and the patch board is at %.2g mm." % (0.8 if p["gap"] > 2 else 0.5, p["gap"]),
              "  3. A meter from each jack's pin to its body reads a short: right. That is the drain for static."]
    else:
        T += ["  1. MEASURE ITS THICKNESS with a micrometer, on the laminate in a window, before anything is put together. JLCPCB holds +-0.1 mm on a board this thin",
              "     (%s), and that is more of the antenna's frequency than anything else in it." % PAGE,
              "     Expect less than %g there: their figure is for the finished board, with copper and mask on both sides, and the antenna was computed with %g of laminate." % (p["tp"], p["tp"]),
              "  2. Set the air between the boards by it, with shims at all eight spacers (computed):", "",
              "        the board measures, mm   " + "  ".join("%.2f" % q[0] for q in shims(p)),
              "        the air to set, mm       " + "  ".join("%.2f" % q[1] for q in shims(p))]
        if not B.XB:
            T += ["        return loss then, dB     " + "  ".join("%4s" % (q[2] or "") for q in shims(p)) + "    (the worst of the band and of both jacks; 10 still works)"]
        T += ["",
              "     Steel shim rings of 3 x 6 mm (DIN 988: 0.1, 0.2, 0.3, 0.5, 1.0 mm) stack to any of these on the four corner screws; the four inner screws are nylon, with printed rings.",
              "  3. The copper faces the feed board (it is printed there), the arrow and TOP the same way on both.",
              "  4. Then the network analyzer decides, and docs/ANTENNA.md has the table: too high or too low, what to do."]
    T += ["", "Checked in the zip itself, against the shapes the field solver had: copper to 0.05 mm, slots, solder mask, every hole's place and size. KiCad's rules: 0 errors.",
          "Files: " + ", ".join(sorted(zipfile.ZipFile(os.path.join(OUT, zipname)).namelist())), ""]
    return "\n".join(T)


def g_window(p):
    return max(p["L"], p["Ly"]) + 2 * B.BARE


def make():
    p, g, js = B.numbers()
    r = kienv_python("--rules")
    if r:
        raise SystemExit("FAILED: the boards themselves are not clean: run gen/boards.py")
    os.makedirs(OUT, exist_ok=True)
    zips = {}
    for kind, board in (("feed", B.FEED), ("patch", B.PATCH)):
        with tempfile.TemporaryDirectory() as t:
            export(board, t)
            zips[kind] = os.path.join(OUT, "%s_%s_gerbers.zip" % (B.NAME, kind))
            pack(t, zips[kind])
    bad, n = read_back(g, zips)
    if bad:
        raise SystemExit("FAILED: what is in the zip is not what was solved:\n  " + "\n  ".join(bad[:20]))
    for kind in zips:
        t = notes(kind, p, os.path.basename(zips[kind]), n)
        path = os.path.join(OUT, "%s_%s_ORDER.txt" % (B.NAME, kind))
        open(path, "w", encoding="utf-8").write(t)
        faults, _ = CN.check(t, zipfile.ZipFile(zips[kind]).namelist())
        if faults:
            raise SystemExit("FAILED: the notes against JLCPCB's form:\n  " + "\n  ".join(faults))
        print("%-42s %d plated holes, %d bare; the notes follow the form" % (os.path.relpath(path, ROOT), len(n[kind][0]), len(n[kind][1])))
    open(os.path.join(OUT, B.NAME + "_made_from.txt"), "w").write(stamp(B.NAME))
    print("the zips read back: the solved copper to 0.05 mm, the windows in the mask, every hole")
    return 0


def kienv_python(what):
    """KiCad's rules on the two boards as they are on disk, and the lands: 0 when clean."""
    import subprocess
    n = B.rules()
    return n + subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_lands.py"), B.FEED, os.path.join(ANT, "gen", "lands.json")], stdout=subprocess.DEVNULL).returncode


# ---------------------------------------------------------------------------------------------- the proof
def prove():
    p, g, js = B.numbers()
    zips = {k: os.path.join(OUT, "%s_%s_gerbers.zip" % (B.NAME, k)) for k in ("feed", "patch")}
    bad, n = read_back(g, zips)
    assert not bad, bad[:3]
    ok = True

    def tried(what, got):
        nonlocal ok
        ok &= bool(got)
        print("%-58s %s" % (what, "found: " + got[0][:110] if got else "NOT FOUND"))

    def changed(kind, member, f):
        with tempfile.TemporaryDirectory() as t:
            new = dict(zips, **{kind: os.path.join(t, "x.zip")})
            hit = False
            with zipfile.ZipFile(new[kind], "w") as z:
                for i in zipfile.ZipFile(zips[kind]).namelist():
                    s = zipfile.ZipFile(zips[kind]).read(i).decode()
                    if i.endswith(member):
                        was, s = s, f(s)
                        hit = s != was
                        if s is None:
                            continue
                    z.writestr(i, s)
            assert hit, "planted on nothing: " + member
            return read_back(g, new)[0]

    tried("the drill file of plated holes left out", changed("feed", "-PTH.drl", lambda s: None))
    tried("one ground via not drilled", changed("feed", "-PTH.drl", lambda s: re.sub(r"\nX[-\d.]+Y[-\d.]+", "", s, count=1)))
    tried("the jacks' legs drilled 0.1 mm too small", changed("feed", "-PTH.drl", lambda s: s.replace("C%.3f" % p["leg_drill"], "C%.3f" % (p["leg_drill"] - 0.1))))
    tried("a spacer's hole 1 mm to one side", changed("patch", "-NPTH.drl", lambda s: re.sub(r"\nX([\d.]+)Y", lambda m: "\nX%.3fY" % (float(m[1]) + 1), s, count=1)))
    tried("the back's copper sent as the front's", changed("feed", "-F_Cu.gbr", lambda s: zipfile.ZipFile(zips["feed"]).read(B.NAME + "_feed-B_Cu.gbr").decode()))
    tried("the front's mask of another board", changed("patch", "-F_Mask.gbr", lambda s: zipfile.ZipFile(zips["feed"]).read(B.NAME + "_feed-F_Mask.gbr").decode()))
    tried("copper on the patch board's front", changed("patch", "-F_Cu.gbr", lambda s: zipfile.ZipFile(zips["patch"]).read(B.NAME + "_patch-B_Cu.gbr").decode()))
    t = notes("patch", p, os.path.basename(zips["patch"]), n)
    names = zipfile.ZipFile(zips["patch"]).namelist()
    assert not CN.check(t, names)[0]
    tried("a line of the form forgotten", CN.check(re.sub(r"\n[^\n]*Surface Finish[^\n]*", "", t), names)[0])
    tried("a remark too long for its box", CN.check(t.replace("no marks.\"", "no marks. " + "x" * 40 + "\""), names)[0])
    return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    raise SystemExit(stale() if "--stale" in a else prove() if "prove" in a else make())
