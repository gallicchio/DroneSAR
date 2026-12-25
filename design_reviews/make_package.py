#!/usr/bin/env python3
"""Make the folder that a reviewer of the ORDER'S FILES works in: what would be uploaded, the board it was plotted from, the
netlist, JLCPCB's own drawings of the parts, pictures of the layers, the interface's pin table and the data sheets. Nothing of
the design's history: no chat log, no plan, no earlier review, no git, and no names of people or of other projects.

    python3 design_reviews/make_package.py <new folder, outside this repository> [brief, default ORDER_REVIEW_PROMPT.md]

After ECP5-white-rabbit's design_reviews/make_package.py of 2026-12-24. Text files are copied with names replaced and no line
moved, so a finding's file and line are the repository's. It refuses to finish if a name is left.
"""
import hashlib
import os
import re
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Longest first where one name contains another.
NAMES = [
    (r"/home/[a-z]+/(mnt/[\w/.-]*?/)?pcbs/DroneSAR", "PROJECT"), (r"/home/[a-z]+/mnt/[\w/.-]*?/pcbs", "~/pcbs"), (r"/home/[a-z]+", "~"),
    (r"(?i)ECP5-2ADC-2DAC", "sibling-ECP5-ADC-board"), (r"CostasLink-FMC", "sibling-FMC-board"), (r"CostasLink", "sibling-link-board"),
    (r"DroneChirp-TXR", "sibling-GNSS-board"), (r"DroneChirp(-ECP5)?", "sibling-radio"), (r"BenchRF", "sibling-RF-bench-board"),
    (r"BenchPower", "sibling-supply-board"), (r"GPiBridge", "sibling-bridge-board"), (r"GPSDO-PYNQ-Z2", "sibling-GPSDO"),
    (r"Icepi ?Zero", "an-earlier-board"), (r"wireless-white-rabbit|RabbitEars|ECP5-white-rabbit", "sibling-timing-board"),
    (r"Jason Gallicchio", "the owner"), (r"(?i)gallicchio", "owner"), (r"Jason's", "the owner's"), (r"Jason", "the owner"),
    (r"mudd/", "work/"),
]
FORBIDDEN = re.compile(r"jason|gallicchio|hmc\.edu|harvey|mudd|dronechirp|costaslink|benchrf|rabbit|/home/|[\w.]+@[\w-]+\.edu", re.I)
TEXT = (".md", ".py", ".txt", ".csv", ".json", ".net", ".kicad_pcb", ".kicad_dru", ".gbr", ".drl", ".gbrjob", "")


def clean(text):
    for a, b in NAMES:
        text = re.sub(a, b, text)
    return text


def put(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.splitext(src)[1] in TEXT:
        with open(src, errors="replace", newline="") as f, open(dst, "w", newline="") as g:      # line ends as they are: the upload
            g.write(clean(f.read()))                                                            # files end theirs with CR LF
    else:
        shutil.copy(src, dst)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = os.path.abspath(sys.argv[1])
    brief = sys.argv[2] if len(sys.argv) > 2 else "ORDER_REVIEW_PROMPT.md"
    if out.startswith(os.path.realpath(ROOT) + os.sep) or out.startswith(ROOT + os.sep):
        sys.exit("choose a folder outside the repository")
    if os.path.exists(out):
        sys.exit(out + " exists")
    rel = os.path.join(ROOT, "head", "mfg", "release")
    board = os.path.join(ROOT, "head", "hardware", "DroneSAR-C.kicad_pcb")
    made = open(os.path.join(rel, "made_from.txt")).read().split()[0]
    if hashlib.sha256(open(board, "rb").read()).hexdigest() != made:
        sys.exit("head/mfg/release was not made from this board file: run head/mfg/make_release.py first")
    put(os.path.join(ROOT, "design_reviews", brief), os.path.join(out, "DESIGN_REVIEW_PROMPT.md"))
    n = 0
    listing = ["Every file of the release. This copy has the text ones; the archive and the drawings are binary and are left out of it.",
               "Sizes and hashes are of the files AS THEY ARE IN THIS COPY, where the owner's and other boards' names were replaced in",
               "text files: they differ from the owner's originals for that reason alone. made_from.txt holds the hash of the owner's",
               "board file, not of board/DroneSAR-C.kicad_pcb here, which had the same replacement.", ""]
    for name in sorted(os.listdir(rel)):
        p = os.path.join(rel, name)
        if os.path.isdir(p):
            for g in sorted(os.listdir(p)):
                put(os.path.join(p, g), os.path.join(out, "order", name, g)); n += 1
            continue
        text = name.endswith((".txt", ".csv"))
        if text:
            put(p, os.path.join(out, "order", name)); n += 1
            p = os.path.join(out, "order", name)
        listing.append("%-44s %9d bytes  sha256 %s%s" % (name, os.path.getsize(p), hashlib.sha256(open(p, "rb").read()).hexdigest()[:16],
                                                         "" if text else "   (not in this copy)"))
        if name.endswith(".zip"):
            listing += ["    %-40s %9d bytes" % (i.filename, i.file_size) for i in zipfile.ZipFile(p).infolist()]
    with open(os.path.join(out, "order", "RELEASE_FILES.txt"), "w") as g:
        g.write("\n".join(listing) + "\n")
    for src, dst in (("head/hardware/DroneSAR-C.kicad_pcb", "board/DroneSAR-C.kicad_pcb"), ("head/hardware/DroneSAR-C.kicad_dru", "board/DroneSAR-C.kicad_dru"),
                     ("head/hardware/checks/netlist.net", "board/netlist.net"), ("head/hardware/checks/drc.json", "board/drc.json"),
                     ("head/gen/stack.py", "board/stack.py"), ("head/mfg/jlc_footprint_cache.json", "jlc/jlc_footprint_cache.json"),
                     ("head/mfg/jlc_rotation.py", "jlc/jlc_rotation.py"), ("docs/HEAD_INTERFACE.md", "interface/HEAD_INTERFACE.md")):
        put(os.path.join(ROOT, src), os.path.join(out, dst)); n += 1
    pics = os.path.join(ROOT, "head", "build", "pdf")
    for name in sorted(os.listdir(pics)):
        if name.endswith(".png"):
            if os.path.getmtime(os.path.join(pics, name)) < os.path.getmtime(board):
                sys.exit("head/build/pdf/%s is older than the board: run tools/plot_layers.py" % name)
            put(os.path.join(pics, name), os.path.join(out, "pictures", name)); n += 1
    bad = []
    for base, _dirs, names in os.walk(out):
        for name in names:
            p = os.path.join(base, name)
            if os.path.splitext(p)[1] not in TEXT:
                continue
            for i, line in enumerate(open(p, errors="replace"), 1):
                if FORBIDDEN.search(line):
                    bad.append("%s:%d: %s" % (os.path.relpath(p, out), i, line.strip()[:120]))
    if bad:
        shutil.rmtree(out)
        sys.exit("names left in the package (nothing was kept):\n" + "\n".join(bad[:40]))
    shutil.copytree(os.path.join(ROOT, "datasheets"), os.path.join(out, "datasheets"))
    print("%d files and %d data sheets in %s" % (n, len(os.listdir(os.path.join(out, "datasheets"))), out))


if __name__ == "__main__":
    main()
