#!/usr/bin/env python3
"""Draw the digitizer's circuit as KiCad sheets, read them back through KiCad, and compare with the model.

    python3 digitizer/gen/draw.py                     everything; exit 1 on any difference, ERC error or unexplained warning
    python3 digitizer/gen/draw.py --only head ...     only these sheets, each plotted to digitizer/build/sch_preview/<sheet>.png ("root" too)

The circuit is gen/circuit.py's; the schematic is a view of it. Each sheet is a short program (gen/sheet_*.py) written with the head's toolbox
(head/gen/sch.py) and gen/sch_more.py: it places the model's parts by reference and draws the wires; values, footprints and nets are looked up.
KiCad then takes every file into its newest format, runs its ERC and exports its netlist, and that netlist is compared with the model's, pin by pin and
name by name: a slip of the drawing is an error here and never a fault of the circuit.

Writes hardware/DroneSAR-D.kicad_sch (the root, gen/sch_diagram.py) and a file for each sheet, hardware/lib/DroneSAR-D.kicad_sym,
hardware/sym-lib-table, hardware/checks/erc.json, hardware/checks/netlist.net and docs/SCHEMATIC_CHECKS.md; the project file and the table of
footprint libraries only where there is none yet (the layout's generator owns them). The same circuit gives the same bytes on every run.
After head/gen/draw.py, from which prepare(), compare() and the reports are taken.
"""
import collections
import concurrent.futures
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import board_info as BI                                                 # noqa: E402
import sch_more                                                         # noqa: E402
import circuit                                                          # noqa: E402
import dstack                                                           # noqa: E402
import kienv                                                            # noqa: E402
import kisch                                                            # noqa: E402
import sch                                                              # noqa: E402
import sch_shapes                                                       # noqa: E402,F401  (fills sch.ARR)
import sch_text_check                                                   # noqa: E402
import sexp                                                             # noqa: E402
from model import PWR                                                   # noqa: E402
import sch_diagram                                                      # noqa: E402
import sch_words                                                        # noqa: E402  (the head's, as sch_guide.py)
import sheet_guide_d                                                    # noqa: E402
import sheet_head                                                       # noqa: E402
import sheet_clock                                                      # noqa: E402
import sheet_receiver                                                   # noqa: E402
import sheet_fpga                                                       # noqa: E402
import sheet_fpga_supply                                                # noqa: E402
import sheet_ethernet                                                   # noqa: E402
import sheet_usb                                                        # noqa: E402
import sheet_navigation                                                 # noqa: E402
import sheet_battery                                                    # noqa: E402
import sheet_supplies                                                   # noqa: E402
import sheet_monitor                                                    # noqa: E402
import sheet_loose                                                      # noqa: E402  (the head's: parts without a place)

NAME, HW = BI.NAME, BI.HW
kisch.POWER_LIB = NAME
CREDIT = "Jason Gallicchio with Claude"
Sheet = collections.namedtuple("Sheet", "paper title says module draw")
SHEETS = collections.OrderedDict()
for _n, _m in (("guide", sheet_guide_d), ("head", sheet_head), ("clock", sheet_clock)):
    SHEETS[_n] = Sheet(_m.PAPER, _m.TITLE, _m.SAYS, _m.__name__, _m.draw)
for _k in (1, 2):
    SHEETS["receiver_%d" % _k] = Sheet(sheet_receiver.PAPER, sheet_receiver.TITLE % _k, sheet_receiver.SAYS % _k, "sheet_receiver", lambda c, _k=_k: sheet_receiver.draw(c, _k))
for _n, _m in (("fpga", sheet_fpga), ("fpga_supply", sheet_fpga_supply), ("ethernet", sheet_ethernet), ("usb", sheet_usb), ("navigation", sheet_navigation),
               ("battery", sheet_battery), ("supplies", sheet_supplies), ("monitor", sheet_monitor)):
    SHEETS[_n] = Sheet(_m.PAPER, _m.TITLE, _m.SAYS, _m.__name__, _m.draw)
LOOSE = Sheet(sheet_loose.PAPER, sheet_loose.TITLE, sheet_loose.SAYS, "sheet_loose", sheet_loose.draw)
# the order they are drawn in: the battery first, because ERC's marks for a driven supply stand where it comes from; the guide last, because it lists the others' signals
ORDER = ["battery"] + [n for n in SHEETS if n not in ("battery", "guide")] + [n for n in SHEETS if n == "guide"]
EXPLAINED = {}                                          # ERC warnings that may stand, and why


def new_sheet(name, sh, root=True):
    fn = name + ".kicad_sch"
    return kisch.Sch(NAME, fn, paper=sh.paper, title="%s: %s" % (NAME, sh.title), rev=BI.REV, date=BI.DATE, company=CREDIT,
                     root=kisch.uuid_for(NAME, NAME + ".kicad_sch") if root else None,
                     sheet_box_uuid=kisch.uuid_for(NAME, "sheetbox", fn) if root else None,
                     comments=["Drawn by digitizer/gen/%s.py from the circuit: a view, not the source" % sh.module, BI.LICENCE])


def draw_sheet(c, name, sh, root=True):
    """One sheet drawn and checked: (the page, its problems)."""
    problems = []
    for again in (False, True):
        s = new_sheet(name, sh, root)
        sch.begin(s, c, name)
        sh.draw(c)
        flip = sch.reversed_parts()
        if not flip:
            break
        if again:
            problems.append("%s: drawn turned round and still the other way: %s" % (name, " ".join(sorted(flip))))
            break
        sch.FLIP |= flip
        for r in [r for r, on in sch.DRAWN.items() if on == name]:
            del sch.DRAWN[r]
    sch_more.dots()
    if kisch.text_w(s.title, 2.0) > 88:
        problems.append("%s: its title runs out of the title block" % name)
    problems += sch_more.crossings()
    # the FPGA's other units are on other sheets: main() asks for them all
    return s, problems + [p for p in sch.done() if not re.search(r" U10 pin \S+ \(.*\): its unit \d+ is not drawn", p)]


def draw_root(c, sheets):
    root = kisch.Sch(NAME, NAME + ".kicad_sch", paper=sch_diagram.PAPER, title="%s: the block diagram" % NAME, rev=BI.REV, date=BI.DATE,
                     company=CREDIT, comments=["Drawn by digitizer/gen/sch_diagram.py: a view of the circuit, not the source", BI.LICENCE])
    return root, sch_diagram.draw(root, c, sheets, {b: k + 2 for k, b in enumerate(sheets)})


def prepare(c):
    """KiCad's own symbols, a power symbol for every supply, and which nets ERC needs told are driven."""
    share = kienv.share()
    for k, lid in sch.STOCK_FROM.items():
        node = kisch.SYMS.stock(lid, os.path.join(share, "symbols"))
        kisch.SYMS._sym[sch.STOCK[k]] = (node, kisch._pins_of(node))
    sch.RF = set()
    sch.flag_sym()
    for rail, g in c.regs.items():                       # a linear regulator's or a switch's output pin drives its rail; a converter's is behind a coil
        if g["kind"] in ("ldo", "switch"):
            sch.SOURCES.add((c.parts[g["ref"]].type.value, g["pin"]))
    for n in ["GND"] + list(c.rails) + sorted(sch.FLAG_AS_RAIL):
        kisch.make_power(kisch.power_lib_id(n), n, down=(n == "GND"))
    sourced = {inst.net.get(p.num) for inst in c.parts.values() for p in inst.type.pins if (inst.type.value, p.name) in sch.SOURCES}
    powered = {inst.net.get(p.num) for inst in c.parts.values() for p in inst.type.pins if p.kind == PWR}
    drawn = {n for n in list(c.rails) + sorted(sch.FLAG_AS_RAIL) if c.nets.get(n)}
    sch.NEED = ({"GND"} | drawn | powered) - sourced - {None}
    return share


def kicad_nets(path):
    """{(ref, pin): net name} from a netlist KiCad exported."""
    out = {}
    tree = sexp.parse(open(path).read())[0]
    for nets in sexp.kids(tree, "nets"):
        for net in sexp.kids(nets, "net"):
            name = sexp.val(sexp.kid(net, "name"))
            for node in sexp.kids(net, "node"):
                out[(sexp.val(sexp.kid(node, "ref")), sexp.val(sexp.kid(node, "pin")))] = name
    return out


def kicad_parts(path):
    """{ref: (value, footprint)} from the same netlist."""
    tree = sexp.parse(open(path).read())[0]
    return {sexp.val(sexp.kid(p, "ref")): (sexp.val(sexp.kid(p, "value")), sexp.val(sexp.kid(p, "footprint")) if sexp.kid(p, "footprint") else "")
            for cs in sexp.kids(tree, "components") for p in sexp.kids(cs, "comp")}


def compare(c, got, parts):
    """The model against KiCad's netlist: every net's pins, its name, nothing else on it; every part with its value and footprint, nothing more."""
    bad = []
    group = collections.defaultdict(set)
    for node, name in got.items():
        group[name].add(node)
    model = {(ref, p.num): inst.net.get(p.num) for ref, inst in c.parts.items() for p in inst.type.pins}
    for node in sorted(set(got) - set(model)):
        bad.append("%s pin %s is in KiCad's netlist and not in the model" % node)
    for node in sorted(set(model) - set(got)):
        bad.append("%s pin %s is in the model and not in KiCad's netlist" % node)
    for net, nodes in c.nets.items():
        names = sorted({str(got.get(n)) for n in nodes})
        if not nodes:
            continue
        if len(names) > 1:
            bad.append("%s is in pieces in the drawing: %s" % (net, " ".join(names)))
        elif names[0] != net:
            bad.append("%s is named %r in KiCad's netlist" % (net, names[0]))
        extra = set().union(*(group[n] for n in names)) - set(nodes)
        if extra:
            bad.append("%s is joined in the drawing to %s" % (net, " ".join("%s.%s" % n for n in sorted(extra))))
    for node, net in model.items():                      # a pin the model leaves open is alone on its net
        if net is None and node in got and len(group[got[node]]) > 1:
            bad.append("%s pin %s is open in the model and on %s in the drawing" % (node + (got[node],)))
    for ref, inst in c.parts.items():
        want = (inst.value, sch.foot(inst.type))
        if ref in parts and parts[ref] != want:
            bad.append("%s is %s in KiCad's netlist and %s in the model" % (ref, parts[ref], want))
    return bad


def tidy_reports(net, erc, top):
    """KiCad writes the time and this machine's paths into its reports: out with both."""
    txt = open(net).read()
    txt = re.sub(r'\(source "[^"]*"\)', '(source "%s")' % os.path.relpath(top, os.path.dirname(net)), txt, count=1)
    txt = re.sub(r'\(date "[^"]*"\)', '(date "%s")' % BI.DATE, txt)
    txt = txt.replace(HW + os.sep, "../")
    share = os.path.dirname(kienv.share().rstrip("/"))
    txt = re.sub(r'\(uri "[^"]*/share/kicad/', '(uri "${KICAD10}/', txt).replace(share, "${KICAD10}")
    open(net, "w").write(txt)
    e = json.load(open(erc))
    e["date"], e["source"] = BI.DATE + "T00:00:00", os.path.relpath(top, os.path.dirname(erc))
    json.dump(e, open(erc, "w"), indent=2, sort_keys=True)
    open(erc, "a").write("\n")
    for f in (net, erc):
        hit = re.findall(r'/(?:home|Users|tmp|mnt)/[^"\s]*', open(f).read())
        if hit:
            raise SystemExit("gen/draw.py: %s still names a place on this machine: %s" % (os.path.relpath(f, ROOT), hit[0]))
    return e


def libraries(c, share):
    """The project's symbol library and its table; returns the footprints that no library has."""
    os.makedirs(os.path.join(HW, "lib"), exist_ok=True)
    mine = sorted((lid.split(":", 1)[1], node) for lid, (node, pins) in kisch.SYMS._sym.items() if lid.startswith(NAME + ":"))
    open(os.path.join(HW, "lib", NAME + ".kicad_sym"), "w").write(kisch.library_text(mine))
    open(os.path.join(HW, "sym-lib-table"), "w").write(
        '(sym_lib_table\n\t(version 7)\n\t(lib (name "%s") (type "KiCad") (uri "${KIPRJMOD}/lib/%s.kicad_sym") (options "") '
        '(descr "Every symbol this board uses; written by digitizer/gen/draw.py"))\n)\n' % (NAME, NAME))
    fplibs = sorted({sch.foot(i.type).split(":")[0] for i in c.parts.values() if sch.foot(i.type)})
    table = os.path.join(HW, "fp-lib-table")
    row = '\t(lib (name "%s") (type "KiCad") (uri "%s/%s.pretty") (options "") (descr "%s"))\n'
    if not os.path.exists(table):
        open(table, "w").write("(fp_lib_table\n\t(version 7)\n" + "".join(
            row % (l, "${KIPRJMOD}/lib" if l == NAME else "${KICAD10_FOOTPRINT_DIR}", l, "this board's" if l == NAME else "KiCad's own")
            for l in fplibs) + ")\n")
    has = set(re.findall(r'\(name "([^"]+)"\)', open(table).read()))
    dstack.write(HW)                                      # the project file: KiCad reads a project's own library tables only with this; the board's rules are in it

    def path(f):
        lib_, name = f.split(":")
        base = os.path.join(HW, "lib", NAME + ".pretty") if lib_ == NAME else os.path.join(share, "footprints", lib_ + ".pretty")
        return os.path.join(base, name + ".kicad_mod")
    return ["hardware/fp-lib-table lacks the library " + l for l in fplibs if l not in has] + [
        "%s: footprint %s is not in KiCad's libraries" % (i.ref, sch.foot(i.type)) for i in c.parts.values()
        if not sch.foot(i.type) or not os.path.exists(path(sch.foot(i.type)))]


def by_name():
    """Per sheet: the nets that stand on it in two pieces or more, joined by a name and not by a wire."""
    n = collections.Counter()
    for g in sch.drawn_groups():
        for nm in g["names"]:
            n[nm] += 1
    return sorted(k for k, v in n.items() if v > 1 and not sch.is_supply(k))


def report(got, c, bad, warn, errors, words, overlaps, off, shared, pieces):
    L = ["# The digitizer's drawn schematic, checked", "", "Generated by `digitizer/gen/draw.py`; do not edit.", "",
         "## The drawing against the model", "",
         "KiCad's exported netlist (`hardware/checks/netlist.net`: %d parts, %d nets, %d pins) compared with the circuit of "
         "`gen/circuit.py`, pin by pin and name by name, values and footprints too: %s" % (
             len(c.parts), len(c.nets), len(got), "**the same.**" if not bad else "**%d differences:**" % len(bad)), ""]
    L += ["* " + b for b in bad]
    L += ["", "## KiCad's ERC", "", "`hardware/checks/erc.json`: **%d errors, %d warnings.**" % (len(errors), len(warn)), ""]
    L += ["* error, %s: %s (%s)" % e for e in errors]
    if warn:
        L += ["| warning | count | why it may stand |", "|---|---|---|"]
        for t, n in sorted(collections.Counter(w[0] for w in warn).items()):
            L.append("| %s | %d | %s |" % (t, n, EXPLAINED.get(t, "**not explained**")))
    if off:
        L += ["", "Checks that KiCad leaves off unless a project asks for them, and that were not run: " + "; ".join(off) + ". A label that "
              "stands once is usual here: every net carries one, so that KiCad's name for it is the model's."]
    L += ["", "## What is joined by a name and not by a wire", "",
          "Signals that go from one sheet to another (a label at each end), supplies left out: **%d**." % len(shared), ""]
    L += ["* %s: %s" % (n, ", ".join(on)) for n, on in shared]
    L += ["", "Signals in two pieces on one sheet: %s." % ("; ".join("%s: %s" % (k, " ".join(v)) for k, v in pieces.items() if v) or "none")]
    L += ["", "## Text on the pages", "",
          "%d words on the plotted PDF; pairs that overlap (`tools/sch_text_check.py`): **%d**." % (words, len(overlaps)), ""]
    L += ["* " + o for o in overlaps] + [""]
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    open(os.path.join(ROOT, "docs", "SCHEMATIC_CHECKS.md"), "w").write("\n".join(L).rstrip() + "\n")


def main():
    c = circuit.build()
    os.makedirs(BI.CHECKS, exist_ok=True)
    share = prepare(c)
    problems, pages = [], collections.OrderedDict((n, None) for n in SHEETS)
    on, pieces = collections.defaultdict(list), collections.OrderedDict()
    for name in ORDER:
        pages[name], p = draw_sheet(c, name, SHEETS[name])
        problems += p
        pieces[name] = by_name()
        for n in sorted({nm for x, y, nm in sch.GLABELS}):
            on[n].append(name)
    problems += sch_more.loose_pins()
    missing = [t for t, k in sch_more.UNIT_NO.items() if k not in sch_more.UNIT_SHEET]
    problems += ["the FPGA's unit '%s' is on no sheet" % t for t in missing]
    sheets = dict(SHEETS)
    left = [r for r in c.parts if r not in sch.DRAWN]
    stale = os.path.join(HW, "loose.kicad_sch")
    if left:                                             # parts new in the circuit: drawn plainly, so that the check holds
        print("drawn plainly on the sheet 'loose', no place on a sheet yet: " + " ".join(left))
        sheets["loose"] = LOOSE
        pages["loose"], p = draw_sheet(c, "loose", LOOSE)
        problems += p
    elif os.path.exists(stale):
        os.remove(stale)
    problems += sch_words.intros(pages, sheets)
    root, p = draw_root(c, sheets)
    problems += p
    for s in pages.values():
        s.save(HW, is_root=False)
    top = root.save(HW, is_root=True)
    bad = libraries(c, share) + ["the drawing: " + p for p in problems]
    # each file by itself: KiCad's upgrade of the root leaves the sheets below it in the old format
    with concurrent.futures.ThreadPoolExecutor(2) as two:
        list(two.map(lambda f: kienv.run_cli(["sch", "upgrade", "--force", f]), [top] + [os.path.join(HW, n + ".kicad_sch") for n in pages]))
    erc, net = os.path.join(BI.CHECKS, "erc.json"), BI.NETLIST
    kienv.run_cli(["sch", "erc", "--format", "json", "--severity-all", "--units", "mm", "-o", erc, top], ok=(0, 5))
    kienv.run_cli(["sch", "export", "netlist", "--format", "kicadsexpr", "-o", net, top])
    e = tidy_reports(net, erc, top)
    got = kicad_nets(net)
    bad += compare(c, got, kicad_parts(net))
    items = [(v["type"], v.get("description", "") + ": " + "; ".join(i.get("description", "") for i in v.get("items", [])), sh.get("path", ""), v["severity"])
             for sh in e.get("sheets", []) for v in sh.get("violations", [])]
    errors, warn = [i[:3] for i in items if i[3] == "error"], [i[:3] for i in items if i[3] != "error"]
    words, overlaps = sch_text_check.check(top)
    bad += ["the PDF: " + o for o in overlaps]
    shared = [(n, s) for n, s in sorted(on.items()) if len(s) > 1]
    report(got, c, bad, warn, errors, words, overlaps, sorted(i["description"][0].lower() + i["description"][1:] if not i["description"].startswith("SPICE") else i["description"]
                                                              for i in e.get("ignored_checks", [])), shared, pieces)
    print("drawn %d sheets and the root: %d parts, %d nets, %d pins; KiCad's netlist and the model: %s" % (
        len(pages), len(c.parts), len(c.nets), len(got), "the same" if not bad else "%d DIFFERENCES" % len(bad)))
    for b in bad[:int(os.environ.get("DRAW_DIFFS", "20"))]:
        print("  DIFF  " + b)
    print("ERC: %d errors, %d warnings %s; %d words plotted, %d overlapping pairs; %d signals go from sheet to sheet by name" % (
        len(errors), len(warn), dict(collections.Counter(w[0] for w in warn)), words, len(overlaps), len(shared)))
    for t, d, p in (errors + [w for w in warn if w[0] not in EXPLAINED])[:20]:
        print("  %s: %s (%s)" % (t, d, p))
    return 1 if bad or errors or any(w[0] not in EXPLAINED for w in warn) else 0


def preview(names):
    """The named sheets alone, into build/sch_preview, each plotted to a PNG to look at, and what done() found."""
    c = circuit.build()
    prepare(c)
    out = os.path.join(ROOT, "build", "sch_preview")
    os.makedirs(out, exist_ok=True)
    dpi = os.environ.get("DPI", "110")
    bad, pages, found = 0, collections.OrderedDict(), {}
    for name in ORDER + [n for n in names if n not in SHEETS and n != "root"]:       # all of them: what comes and goes is read off the labels
        pages[name], found[name] = draw_sheet(c, name, SHEETS[name] if name in SHEETS else LOOSE, root=False)
        found[name] += sch_more.loose_pins()
    words = sch_words.intros(pages, dict(SHEETS, loose=LOOSE))
    for name in names:
        if name == "root":
            s, problems = draw_root(c, SHEETS)
        else:
            s, problems = pages[name], found[name] + [w for w in words if w.startswith(name + ":")]
            s.filename = name + ".kicad_sch"
        path = s.save(out, is_root=True)
        pdf = os.path.join(out, name + ".pdf")
        kienv.run_cli(["sch", "export", "pdf", "-o", pdf, path])
        subprocess.check_call(["pdftoppm", "-r", dpi, "-png", "-singlefile", pdf, os.path.join(out, name)])
        for p in problems:
            print("  " + p)
        bad += len(problems)
        print("%s: %d problems; digitizer/build/sch_preview/%s.png" % (name, len(problems), name))
    return 1 if bad else 0


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":           # sets of net names are walked: the same order on every run
        os.execve(sys.executable, [sys.executable] + sys.argv, dict(os.environ, PYTHONHASHSEED="0"))
    if "--only" in sys.argv:
        sys.exit(preview(sys.argv[sys.argv.index("--only") + 1:]))
    sys.exit(main())
