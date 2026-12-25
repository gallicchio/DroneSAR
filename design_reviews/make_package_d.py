#!/usr/bin/env python3
"""Make the folder that a reviewer of the DIGITIZER works in: the board, the drawn schematic, the netlist, the interface, the data sheets and pictures plotted
from the copy. No history, no chat log, no earlier review, and no names of people or of other projects (make_package.py's list).

    python3 design_reviews/make_package_d.py <new folder, outside this repository>

The author's reasons are in read_last/, which the brief asks to be read after the tables. It refuses to finish if a name is left.
"""
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "tools")]
import kienv                                                            # noqa: E402
from make_package import FORBIDDEN, ROOT, TEXT, clean                   # noqa: E402

N = "DroneSAR-D"
HW = "digitizer/hardware/"
FILES = [("design_reviews/DIGITIZER_REVIEW_PROMPT.md", "DESIGN_REVIEW_PROMPT.md"), (HW + N + ".kicad_pcb", "board/%s.kicad_pcb" % N), (HW + N + ".kicad_dru", "board/%s.kicad_dru" % N),
         (HW + "checks/netlist.net", "board/netlist.net"), (HW + "checks/drc.json", "board/drc.json"), ("digitizer/gen/dstack.py", "board/dstack.py"),
         ("digitizer/gen/fpga.py", "gen/fpga.py"), ("docs/HEAD_INTERFACE.md", "interface/HEAD_INTERFACE.md"),
         ("docs/DIGITIZER.md", "read_last/DIGITIZER.md"), ("sim/digitizer_power.py", "read_last/digitizer_power.py"), ("sim/digitizer_frontend.py", "read_last/digitizer_frontend.py")]
LAYERS = {"1_F.Cu_lower_face": "F.Cu,Edge.Cuts", "2_In1.Cu": "In1.Cu,Edge.Cuts", "3_In2.Cu": "In2.Cu,Edge.Cuts", "4_In3.Cu": "In3.Cu,Edge.Cuts", "5_In4.Cu": "In4.Cu,Edge.Cuts",
          "6_B.Cu_upper_face": "B.Cu,Edge.Cuts", "silk_lower_face": "F.Mask,F.Silkscreen,Edge.Cuts", "silk_upper_face": "B.Mask,B.Silkscreen,Edge.Cuts", "parts_lower_face": "F.Cu,F.Mask,F.Fab,Edge.Cuts"}


def put(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(src, errors="replace", newline="") as f, open(dst, "w", newline="") as g:
        g.write(clean(f.read()))


def names_left(out):
    for base, _dirs, names in os.walk(out):
        for name in names:
            p = os.path.join(base, name)
            if name.endswith(".pdf"):
                lines = subprocess.run(["pdftotext", p, "-"], capture_output=True, text=True, check=True).stdout.split("\n")
            elif os.path.splitext(p)[1] in TEXT + (".kicad_sch",):
                lines = open(p, errors="replace").read().split("\n")
            else:
                continue
            for i, line in enumerate(lines, 1):
                if FORBIDDEN.search(line):
                    yield "%s:%d: %s" % (os.path.relpath(p, out), i, line.strip()[:120])


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = os.path.abspath(sys.argv[1])
    if os.path.realpath(out).startswith(os.path.realpath(ROOT) + os.sep):
        sys.exit("choose a folder outside the repository")
    if os.path.exists(out):
        sys.exit(out + " exists")
    for src, dst in FILES:
        put(os.path.join(ROOT, src), os.path.join(out, dst))
    hw = os.path.join(ROOT, HW)
    for name in sorted(os.listdir(hw)):
        if name.endswith(".kicad_sch"):
            put(os.path.join(hw, name), os.path.join(out, "schematic", name))
    kienv.run_cli(["sch", "export", "pdf", "-o", os.path.join(out, "schematic", N + ".pdf"), os.path.join(out, "schematic", N + ".kicad_sch")])
    os.makedirs(os.path.join(out, "pictures"))
    for name, layers in LAYERS.items():                                 # from the copy: the silkscreen carries the owner's name
        pdf = os.path.join(out, "pictures", name + ".pdf")
        kienv.run_cli(["pcb", "export", "pdf", "--layers", layers, "--mode-single", "-o", pdf, os.path.join(out, "board", N + ".kicad_pcb")])
        k = 400 / 25.4
        subprocess.run(["pdftoppm", "-r", "400", "-png", "-singlefile", "-x", str(int(144 * k)), "-y", str(int(91 * k)), "-W", str(int(107 * k)), "-H", str(int(68 * k)), pdf, pdf[:-4]], check=True)
        os.remove(pdf)
    for d in ("board", "schematic"):                                    # what KiCad leaves beside a file it opened
        for name in os.listdir(os.path.join(out, d)):
            if name.endswith(".kicad_prl") or name.startswith("~"):
                os.remove(os.path.join(out, d, name))
    bad = list(names_left(out))
    if bad:
        shutil.rmtree(out)
        sys.exit("names left in the package (nothing was kept):\n" + "\n".join(bad[:40]))
    shutil.copytree(os.path.join(ROOT, "datasheets"), os.path.join(out, "datasheets"))
    print("%d files, and %d data sheets, in %s" % (sum(len(f) for b, _, f in os.walk(out) if "datasheets" not in b), len(os.listdir(os.path.join(out, "datasheets"))), out))


if __name__ == "__main__":
    main()
