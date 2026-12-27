"""A board built again from the same scripts holds the same things, but KiCad may write them in another order, and with the file's hash the release looks old (2026-12-26).
The builders call before() ahead of saving and after() when the file is finished: if the two files hold the same items, the old one stays, byte for byte.

    python3 tools/same_board.py A.kicad_pcb B.kicad_pcb      exit 0: the same things; 1: not, and how many of each kind
"""
import collections
import os
import re
import sys


def items(text):
    """Every top-level item of the file as text, without its own number (uuid), counted."""
    return collections.Counter(re.sub(r'\(uuid "[^"]*"\)', "", q) for q in re.split(r"\n(?=\t\()", text.rstrip().removesuffix(")").rstrip()))


def before(path):
    return open(path, encoding="utf-8").read() if os.path.exists(path) else None


def after(path, old):
    """True if the board is the one that was there; its old file is then put back."""
    if old is None:
        return False
    new = open(path, encoding="utf-8").read()
    if new == old:
        return True
    if items(new) != items(old):
        return False
    with open(path, "w", encoding="utf-8") as f:
        f.write(old)
    return True


if __name__ == "__main__":
    a, b = (items(before(p)) for p in sys.argv[1:3])
    for what, d in (("only in the first", a - b), ("only in the second", b - a)):
        print("%s: %s" % (what, dict(collections.Counter(re.match(r"\s*\(?(\w*)", k).group(1) for k in d.elements())) or "nothing"))
    sys.exit(0 if a == b else 1)
