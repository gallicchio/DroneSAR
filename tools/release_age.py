"""Is a release folder still what its scripts would write? Its made_from.txt has two lines: the board file's sha256, and one over the scripts and tables that turn
the board into the order's files. The board alone was not enough: the head's files of 2026-12-24, 15:19, lacked the request for the rails that its script had
been given that evening, and the check said that the release was of this board. Used by both make_release.py and by head/build.py.
"""
import glob
import hashlib
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOTH = ["tools/check_order_notes.py", "tools/check_lands.py", "tools/mask_dams.py", "tools/plotted.py", "tools/under_metal.py", "digitizer/mfg/placement_check.py", "head/mfg/*.py", "head/gen/circuit.py", "head/gen/lib.py", "head/gen/model.py", "head/gen/stack.py", "head/gen/lands.json"]
SOURCES = {"head": BOTH, "digitizer": BOTH + ["digitizer/mfg/*.py", "digitizer/gen/circuit.py", "digitizer/gen/dlib.py", "digitizer/gen/dstack.py", "digitizer/gen/lands.json"]}   # it uses the head's


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def sources(board, root=ROOT):
    files = sorted({f for p in SOURCES[board] for f in glob.glob(os.path.join(root, p)) if not os.path.basename(f).startswith("prove")})
    return hashlib.sha256("\n".join("%s %s" % (os.path.relpath(f, root), sha(f)) for f in files).encode()).hexdigest()


def stamp(board, pcb_sha, root=ROOT):
    return "%s\n%s\n" % (pcb_sha, sources(board, root))


def old(board, folder, pcb, root=ROOT):
    """"" when the folder is as new as its board and its scripts, else what is older. No folder: None."""
    path = os.path.join(folder, "made_from.txt")
    if not os.path.exists(path):
        return None
    was = open(path).read().split()
    if not was or was[0] != sha(pcb):
        return "it is of another board than the file is now"
    if len(was) < 2 or was[1] != sources(board, root):
        return "it is of this board, but the scripts or the circuit's lists behind it have changed since"
    return ""


if __name__ == "__main__":
    bad = 0
    for b, f in (("head", "DroneSAR-C"), ("digitizer", "DroneSAR-D")):
        o = old(b, os.path.join(ROOT, b, "mfg", "release"), os.path.join(ROOT, b, "hardware", f + ".kicad_pcb"))
        bad |= bool(o)
        print("%-10s %s" % (b, "no release" if o is None else "MAKE IT AGAIN before it is ordered: " + o if o else "as new as its board and its scripts"))
    raise SystemExit(1 if bad else 0)
