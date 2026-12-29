#!/usr/bin/env python3
"""Pictures of the board as it is now, for the README: python3 tools/render.py [quick]

    docs/images/head_3d.png     from above and to one side, the shield frames on
    docs/images/head_front.png  straight from above, the frames left off: every part
    docs/images/head_back.png   from below
    docs/images/head_top.png    the top copper, from the plots
    docs/DroneSAR-C_schematic.pdf, docs/DroneSAR-D_schematic.pdf, docs/images/sheets/*.png    the schematics of both boards, and each sheet as a picture for a slide; these alone: render.py sheets

KiCad exports the copper, the mask, the print and the parts' bodies as one scene; Blender lights it and traces the light (tools/render_scene.py). Three
Blenders run at once on 7 threads each, niced: 2 to 5 minutes, by what else the machine is doing. quick: rough pictures in head/build/render/ only, half a minute to one. The board file is
read and never written: the bodies are exchanged in a copy. A part without a body stops the script, or it would be a bare pad in the picture and
nobody would notice (four were, until 2026-12-24)."""
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "head", "gen")]
import board_info as BI                                                 # noqa: E402
import kienv                                                            # noqa: E402

OUT = os.path.join(ROOT, "docs", "images")
SLIDES, BIG = os.path.join(ROOT, "docs", "slides"), 1          # slides: the same pictures twice as large, for a projector
WORK = os.path.join(ROOT, "head", "build", "render")
STOCK, OURS = "${KICAD10_3DMODEL_DIR}/", "${KIPRJMOD}/lib/DroneSAR-C.3dshapes/"
# bodies the footprints name and KiCad's library does not have -> one of the same outline and pin pitch (only the pad underneath differs)
INSTEAD = {
    STOCK + "Package_DFN_QFN.3dshapes/TQFN-24-1EP_4x4mm_P0.5mm_EP2.1x2.1mm.step": STOCK + "Package_DFN_QFN.3dshapes/QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm.step",
    STOCK + "Package_DFN_QFN.3dshapes/VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm.step": STOCK + "Package_DFN_QFN.3dshapes/WQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm.step",
    STOCK + "Package_SO.3dshapes/HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm.step": STOCK + "Package_SO.3dshapes/MSOP-8-1EP_3x3mm_P0.65mm_EP1.68x1.88mm.step",
    STOCK + "Package_DFN_QFN.3dshapes/Texas_RPU0010A_VQFN-HR-10_2x2mm_P0.5mm.step": STOCK + "Package_DFN_QFN.3dshapes/Texas_RUN0010A_WQFN-10_2x2mm_P0.5mm.step",
    STOCK + "Package_SO.3dshapes/HTSOP-8-1EP_3.9x4.9mm_Pitch1.27mm.step": STOCK + "Package_SO.3dshapes/HTSOP-8-1EP_3.9x4.9mm_P1.27mm.step",
    STOCK + "Oscillator.3dshapes/Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm.step": OURS + "OSC_3.2x2.5.wrl",
}
VIEWS = {"angle": ("head_3d", 1800, 1200), "top": ("head_front", 1800, 1140), "bottom": ("head_back", 1800, 1140)}


def without_vias(s):
    """The board file without its vias, for the print (tools/render_scene.py says why)."""
    out, inside = [], False
    for line in s.split("\n"):                                          # KiCad writes one item to a tab's depth: "\t(via" to "\t)"
        if line == "\t(via":
            inside = True
        if not inside:
            out.append(line)
        if line == "\t)":
            inside = False
    if len(out) > len(s.split("\n")) - 9:
        raise SystemExit("no via found in the board file: has its format changed?")
    return "\n".join(out)


def scene(pcb=BI.PCB, stem="", known=()):
    """The copy with every body in place, exported, and the print by itself from a copy without vias. Returns the two paths. known: bodies left out, because the
    caller has its own (tools/render_stack.py draws the digitizer's two large connectors)."""
    os.makedirs(WORK, exist_ok=True)
    s = open(pcb, encoding="utf-8").read()
    for a, b in INSTEAD.items():
        s = s.replace(a, b)
    s = s.replace(OURS, os.path.join(os.path.dirname(BI.PCB), "lib", "DroneSAR-C.3dshapes") + "/").replace("${KIPRJMOD}", os.path.dirname(pcb))
    stock = os.path.join(kienv.share(), "3dmodels") + "/"
    s = re.sub(r'\(model "([^"]+)"(?:[^()]|\([^()]*(?:\([^()]*\)[^()]*)*\))*\)', lambda m: "" if any(k in m.group(1) for k in known) else m.group(0), s)
    missing = sorted({m for m in re.findall(r'\(model "([^"]+)"', s) if not os.path.exists(m.replace(STOCK, stock))})
    if missing:
        raise SystemExit("no such body, so the part would be missing from the picture:\n  " + "\n  ".join(missing))
    copy, glb = os.path.join(WORK, stem + "board.kicad_pcb"), os.path.join(WORK, stem + "board.glb")
    open(copy, "w", encoding="utf-8").write(s)
    bare, ink = os.path.join(WORK, stem + "novias.kicad_pcb"), os.path.join(WORK, stem + "print.glb")
    open(bare, "w", encoding="utf-8").write(without_vias(s) if "\n\t(via\n" in s else s)
    jobs = [["-o", ink, "--include-silkscreen", "--no-components", "--no-board-body", bare],
            ["-o", glb, "--include-tracks", "--include-pads", "--include-zones", "--include-silkscreen", "--include-soldermask", "--fill-all-vias", copy]]
    with ThreadPoolExecutor(2) as pool:
        said = "".join(pool.map(lambda j: kienv.run_cli(["pcb", "export", "glb", "-f"] + j), jobs))
    if not known and ("Could not add" in said or "not found" in said):
        raise SystemExit(said)
    return glb, ink


SHEETS = {"c": ("head/hardware", "DroneSAR-C guide synthesizer oscillator transmitter receiver_1 baseband_1 calibration connector power"),
          "d": ("digitizer/hardware", "DroneSAR-D guide battery supplies clock head receiver_1 fpga fpga_supply ethernet navigation usb monitor")}


def sheet(job):
    """One sheet as a picture for a slide, cut to what is drawn on it (the second receiver's are the first's again)."""
    from PIL import Image
    board, folder, name = job
    to = "%s_%s" % (board, "root" if name.startswith("DroneSAR") else name)
    one = os.path.join(WORK, "sheet_" + to)
    kienv.run_cli(["sch", "export", "pdf", "--exclude-drawing-sheet"] + (["--pages", "1"] if to.endswith("root") else []) + ["-o", one + ".pdf", os.path.join(ROOT, folder, name + ".kicad_sch")])
    subprocess.run(["pdftoppm", "-r", "170", "-png", "-singlefile", one + ".pdf", one], check=True)
    im = Image.open(one + ".png").convert("RGB")
    back = sum(im.getpixel((2, 2))) // 3
    ink = im.convert("L").point(lambda v: 255 if abs(v - back) > 24 else 0).getbbox()
    im = im.crop((max(ink[0] - 34, 0), max(ink[1] - 34, 0), min(ink[2] + 34, im.width), min(ink[3] + 34, im.height)))
    im.convert("P", palette=Image.ADAPTIVE, colors=48).save(os.path.join(OUT, "sheets", to + ".png"), optimize=True)
    return "%s %d x %d" % ((to,) + im.size)


def sheets():
    """Both schematics as PDFs, and their sheets as pictures."""
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(os.path.join(OUT, "sheets"), exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        whole = [pool.submit(kienv.run_cli, ["sch", "export", "pdf", "-o", os.path.join(ROOT, "docs", b + "_schematic.pdf"), os.path.join(ROOT, d, b + ".kicad_sch")])
                 for b, d in (("DroneSAR-C", "head/hardware"), ("DroneSAR-D", "digitizer/hardware"))]
        print("\n".join(pool.map(sheet, [(b, d, n) for b, (d, names) in SHEETS.items() for n in names.split()])))
        for w in whole:
            w.result()


def main():
    if "sheets" in sys.argv:
        return sheets()
    quick, slides = "quick" in sys.argv, "slides" in sys.argv
    global BIG
    BIG = 2 if slides else 1
    os.makedirs(SLIDES, exist_ok=True)
    blender = shutil.which("blender") or sys.exit("blender is not installed (5.0 was used)")
    (glb, ink), runs = scene(), []
    for view, (name, w, h) in VIEWS.items():
        raw = os.path.join(WORK, name + ".png")
        if os.path.exists(raw):
            os.remove(raw)
        size, samples = ("%dx%d" % (w // 2, h // 2), "24") if quick else ("%dx%d" % (w * BIG, h * BIG), "128")
        log = open(os.path.join(WORK, view + ".log"), "w")
        runs.append((name, raw, subprocess.Popen(["nice", "-n", "19", blender, "-b", "-t", "7", "--python-exit-code", "1", "--python", os.path.join(HERE, "render_scene.py"), "--",
                                                  glb, ink, samples, "%s=%s@%s" % (view, raw, size)], stdout=log, stderr=subprocess.STDOUT)))
    from PIL import Image
    for name, raw, p in runs:
        if p.wait() or not os.path.exists(raw):
            raise SystemExit("Blender failed on %s: see %s/*.log" % (name, WORK))
        im = Image.open(raw)
        im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
        if not quick:                                                   # smaller, and the last bits of the noise rounded off: a quarter of the bytes, the same picture
            wide = 2400 if slides else 1400
            im = im.resize((wide, round(im.height * wide / im.width)), Image.LANCZOS).point(lambda v: min(255, (v + 3) // 6 * 6))
        out = os.path.join(WORK if quick else SLIDES if slides else OUT, name + (".quick.png" if quick else ".png"))
        im.save(out, optimize=True)
        print("%-10s %d x %d, %.1f MB" % (name, im.width, im.height, os.path.getsize(out) / 1e6))
    notes = [line for v in VIEWS for line in open(os.path.join(WORK, v + ".log")) if line.startswith("NOTE")]
    print("".join(sorted(set(notes))), end="")
    if quick:
        return
    subprocess.run([sys.executable, os.path.join(HERE, "plot_layers.py")], check=True, stdout=subprocess.DEVNULL)
    Image.open(os.path.join(ROOT, "head", "build", "pdf", "f.png")).convert("P", palette=Image.ADAPTIVE, colors=64).save(os.path.join(OUT, "head_top.png"), optimize=True)
    print("head_top")
    sheets()


if __name__ == "__main__":
    main()
