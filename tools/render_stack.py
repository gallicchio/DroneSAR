#!/usr/bin/env python3
"""Pictures of the three boards on each other, and of the pod: python3 tools/render_stack.py [quick] [stack|pod ...]

    docs/images/stack_above.png    the head on the digitizer on the Raspberry Pi, from above
    docs/images/stack_below.png    the same from underneath, where the digitizer's and the Raspberry Pi's parts are
    docs/images/stack_apart.png    from underneath, drawn apart
    docs/images/pod_front.png      the pod: the stack, the two antenna panels, the leads, from the side that is looked at
    docs/images/pod_back.png       the same from behind
    docs/images/pod_flying.png     the pod under a sketch of a hexacopter, with the two beams
    docs/images/pod_x6_front.png   the pod hung from a Tarot X6's rails: four arms, a plate, the battery above it; pod_x6_back.png: from behind
    docs/images/panel_front.png    one antenna panel drawn apart, from the front: patches, air, the ground plane with its slots
    docs/images/panel_back.png     the same from behind: the two feed networks and the jacks

The head is its board file. The digitizer is its board file when there is one (digitizer/hardware/DroneSAR-D.kicad_pcb), and until then the stand-in of
tools/stack_sketch.py: its real parts in places nobody has routed. The Raspberry Pi and all the hardware are the solids of mech/pod.py, which is run first.
quick: rough, in head/build/render/ only."""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import render as R

HERE, ROOT, WORK, OUT = R.HERE, R.ROOT, R.WORK, R.OUT
DIGI = os.path.join(ROOT, "digitizer", "hardware", "DroneSAR-D.kicad_pcb")
SKETCH = os.path.join(WORK, "sketch.kicad_pcb")
# scene -> its pictures: view, file, size
PICTURES = {"stack": (("above", "stack_above", 1800, 1350), ("below", "stack_below", 1800, 1350), ("apart", "stack_apart", 1500, 1800)), "pod": (("pod", "pod_front", 1800, 1200), ("podback", "pod_back", 1800, 1200)),
            "flying": (("flying", "pod_flying", 1800, 1200),),
            "x6": (("x6", "pod_x6_front", 1800, 1350), ("x6back", "pod_x6_back", 1800, 1350)),
            "panel": (("panel", "panel_front", 1500, 1300), ("panelback", "panel_back", 1500, 1300))}
SLIDES, BIG = os.path.join(R.ROOT, "docs", "slides"), 1          # slides: the same pictures twice as large, for a projector
OURS = ("RJ45", "HR911130A", "XT60")                                    # bodies mech/pod.py draws from the makers' drawings


def fresh(glb, pcb):
    return os.path.exists(glb) and os.path.getmtime(glb) > os.path.getmtime(pcb)


def ready(blender, pcb, stem, known):
    """The board as Blender's own file, made again when the board or the scripts are newer."""
    glb, ink, blend = (os.path.join(WORK, stem + n) for n in ("board.glb", "print.glb", "board.blend"))
    if not (fresh(glb, pcb) and fresh(ink, pcb)):
        R.scene(pcb, stem, known)
    if not (fresh(blend, glb) and fresh(blend, os.path.join(HERE, "render_scene.py"))):
        log = open(blend[:-6] + ".blend.log", "w")
        subprocess.run([blender, "-b", "-t", "4", "--python-exit-code", "1", "--python", os.path.join(HERE, "stack_scene.py"), "--", "board", glb, ink, blend],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    return blend


def main():
    quick, slides = "quick" in sys.argv, "slides" in sys.argv
    global BIG
    BIG = 2 if slides else 1
    os.makedirs(SLIDES, exist_ok=True)
    which = [w for w in PICTURES if w in sys.argv] or ["stack"]
    blender = shutil.which("blender") or sys.exit("blender is not installed (5.0 was used)")
    digi = DIGI if os.path.exists(DIGI) else SKETCH
    print("the digitizer: %s" % ("its board file" if digi == DIGI else "a stand-in, not a layout"))
    with ThreadPoolExecutor(2) as pool:
        head, d = pool.submit(ready, blender, R.BI.PCB, "", ()), pool.submit(ready, blender, digi, "digitizer_", OURS)
        blends = head.result(), d.result()
    runs = []
    for w in which:
        folder = os.path.join(WORK, "scene_" + w)                       # a copy: mech/build.py may write its own again while Blender reads
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(os.path.join(ROOT, "mech", "build", w), folder)
        for view, name, x, y in PICTURES[w]:
            raw = os.path.join(WORK, name + ".png")
            if os.path.exists(raw):
                os.remove(raw)
            size, samples = ("%dx%d" % (x // 2, y // 2), "16") if quick else ("%dx%d" % (x * BIG, y * BIG), "128")
            log = open(os.path.join(WORK, name + ".log"), "w")
            runs.append((name, raw, subprocess.Popen(["nice", "-n", "19", blender, "-b", "-t", "5", "--python-exit-code", "1", "--python", os.path.join(HERE, "stack_scene.py"), "--",
                                                      folder, *blends, samples, "%s=%s@%s" % (view, raw, size)], stdout=log, stderr=subprocess.STDOUT)))
    from PIL import Image
    for name, raw, p in runs:
        if p.wait() or not os.path.exists(raw):
            raise SystemExit("Blender failed on %s: see its log in %s" % (name, WORK))
        im = Image.open(raw)
        im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
        if not quick:
            wide = 2400 if slides else 1400
            im = im.resize((wide, round(im.height * wide / im.width)), Image.LANCZOS).point(lambda v: min(255, (v + 3) // 6 * 6))
        out = os.path.join(WORK if quick else SLIDES if slides else OUT, name + (".quick.png" if quick else ".png"))
        im.save(out, optimize=True)
        print("%-12s %d x %d, %.1f MB" % (name, im.width, im.height, os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    main()
