#!/usr/bin/env python3
"""Pictures of the panel's two boards as KiCad has them: python3 antenna/gen/pictures.py   (a minute)

    docs/images/antenna_feed_back.png    the feed board from behind: both networks, both jacks
    docs/images/antenna_feed_front.png   its front: the ground plane, the slots, the jacks' lines
    docs/images/antenna_patch_back.png   the patch board from behind: the side with the patches

The assembled panel is drawn elsewhere (tools/render_stack.py)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kienv                                            # noqa: E402

OUT, HW, TMP = os.path.join(ROOT, "docs", "images"), os.path.join(ROOT, "antenna", "hardware"), os.path.join(ROOT, "antenna", "build")
VIEWS = [("antenna_feed_back", "feed", "bottom", "0,0,0"), ("antenna_feed_front", "feed", "top", "0,0,0"), ("antenna_patch_back", "patch", "bottom", "0,0,0")]


def main():
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)
    for name, board, side, turn in VIEWS:
        raw = os.path.join(TMP, name + ".png")
        said = kienv.run_cli(["pcb", "render", "-o", raw, "--side", side, "--rotate", turn, "-w", "1600", "--height", "1600", "--quality", "high",
                              "--background", "transparent", "--zoom", "1", os.path.join(HW, "DroneSAR-A_%s.kicad_pcb" % board)])
        if not os.path.exists(raw):
            raise SystemExit(said)
        im = Image.open(raw).convert("RGBA")
        im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()).resize((900, 900), Image.LANCZOS)
        cut = Image.new("L", im.size, 0)                                # KiCad's floor shows round the corners: cut along the board's own outline
        ImageDraw.Draw(cut).rounded_rectangle((8, 9, 891, 891), 30, fill=255)
        paper = Image.new("RGB", im.size, "white")
        paper.paste(im.convert("RGB"), mask=cut)
        paper.convert("P", palette=Image.ADAPTIVE, colors=96).save(os.path.join(OUT, name + ".png"), optimize=True)
        print("%-20s %d x %d, %.0f kB" % (name, *paper.size, os.path.getsize(os.path.join(OUT, name + ".png")) / 1e3))


if __name__ == "__main__":
    main()
