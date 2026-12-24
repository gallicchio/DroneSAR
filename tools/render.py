#!/usr/bin/env python3
"""Pictures of the board for the documents: python3 tools/render.py [quick]   -> docs/images/head_3d.png, head_back.png, head_top.png (a minute or two)

The first two are KiCad's renderer with the parts' 3D models; the shield frames are drawn without their covers. head_top.png is the top copper."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "head", "gen")]
import board_info as BI                                                 # noqa: E402
import kienv                                                            # noqa: E402

OUT = os.path.join(ROOT, "docs", "images")
VIEWS = {"head_3d": ["--side", "top", "--rotate", "-35,0,20", "--zoom", "0.85"], "head_back": ["--side", "bottom", "--zoom", "0.95"]}


def main():
    q = "basic" if "quick" in sys.argv else "high"
    for name, view in VIEWS.items():
        kienv.run_cli(["pcb", "render", "--quality", q, "-w", "1600", "-h", "1100", "--background", "opaque"] + view + ["-o", os.path.join(OUT, name + ".png"), BI.PCB])
        print(name)
    subprocess.run([sys.executable, os.path.join(HERE, "plot_layers.py")], check=True, stdout=subprocess.DEVNULL)
    from PIL import Image
    Image.open(os.path.join(ROOT, "head", "build", "pdf", "f.png")).convert("P", palette=Image.ADAPTIVE, colors=64).save(os.path.join(OUT, "head_top.png"), optimize=True)
    print("head_top")


if __name__ == "__main__":
    main()
