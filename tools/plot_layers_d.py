#!/usr/bin/env python3
"""The digitizer's layers as pictures: digitizer/build/pdf/<layer>.png.

    python3 tools/plot_layers_d.py [--file X] [--layers f,in2,b] [x0 y0 x1 y1 [dpi]]        dplace.py's frame, for a closer look
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(os.path.dirname(HERE), "digitizer")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "gen"))
import board_info as BI                                                 # noqa: E402
import kienv                                                            # noqa: E402

LAYERS = {"f": "F.Cu,Edge.Cuts", "fpads": "F.Cu,F.Mask,F.Fab,Edge.Cuts", "in1": "In1.Cu,Edge.Cuts", "in2": "In2.Cu,Edge.Cuts", "in3": "In3.Cu,Edge.Cuts", "in4": "In4.Cu,Edge.Cuts",
          "b": "B.Cu,Edge.Cuts", "silk": "F.Mask,F.Silkscreen,Edge.Cuts", "bsilk": "B.Mask,B.Silkscreen,Edge.Cuts"}


def main():
    a = sys.argv[1:]
    pcb, names = BI.PCB, list(LAYERS)
    if "--file" in a:
        i = a.index("--file")
        pcb = a[i + 1]
        del a[i:i + 2]
    if "--layers" in a:
        i = a.index("--layers")
        names = a[i + 1].split(",")
        del a[i:i + 2]
    a = [float(v) for v in a]
    x0, y0, x1, y1 = a[:4] if len(a) >= 4 else (-6, -9, 101, 59)
    dpi = int(a[4]) if len(a) > 4 else 300
    out = os.path.join(ROOT, "build", "pdf")
    os.makedirs(out, exist_ok=True)
    k = dpi / 25.4
    for n in names:
        pdf = os.path.join(out, n + ".pdf")
        kienv.run_cli(["pcb", "export", "pdf", "--layers", LAYERS[n], "--mode-single", "-o", pdf, pcb])
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile", "-x", str(int((150 + x0) * k)), "-y", str(int((100 + y0) * k)),
                        "-W", str(int((x1 - x0) * k)), "-H", str(int((y1 - y0) * k)), pdf, os.path.join(out, n)], check=True, timeout=120)


main()
