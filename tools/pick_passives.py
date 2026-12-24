#!/usr/bin/env python3
"""Choose a JLCPCB code for every resistor, capacitor and inductor of the head: the best-stocked row that is what is asked.

    python3 tools/pick_passives.py      -> head/gen/passive_codes.json, and a table; exit 1 if any is missing or thin

A key is kind|value|package as head/gen/circuit.py writes it. Basic parts are taken first, because they cost no feeder.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import parts_survey as S                                                # noqa: E402

BY_NUMBER = {       # where the dielectric, the Q or the voltage matters, the maker's number is the search
    "C|0p2 RF|0402": "GJM1555C1HR20WB01D", "C|0p4 RF|0402": "GJM1555C1HR40WB01D", "C|1p5 RF|0402": "GJM1555C1H1R5WB01D",
    "C|5p6 RF|0402": "GJM1555C1H5R6BB01D", "C|10p RF|0402": "GJM1555C1H100FB01D",
    "C|82p|0402": "0402CG820J500NT", "C|100p|0402": "0402CG101J500NT", "C|220p|0402": "GRM1555C1H221JA01D",
    "C|330p|0402": "GRM1555C1H331JA01D", "C|3n3 C0G|0603": "GRM1885C1H332JA01D", "C|4n7 C0G|0603": "GRM1885C1H472JA01D",
    "C|10n C0G|0603": "GRM1885C1H103JA01D", "C|10n|0402": "CL05B103KB5NNNC", "C|100n|0402": "CL05B104KO5NNNC",
    "C|1u|0402": "CL05A105KA5NQNC", "C|4u7|0402": "CL05A475MP5NRNC", "C|1u 25V|0603": "CL10B105KA8NNNC",
    "C|10u 16V|0805": "CL21B106KOQNNNE", "C|10u 25V|0805": "CL21A106KAYNNNE", "C|22u 10V|0805": "CL21A226MPQNNNE",
    "C|22u 16V|1206": "CL31A226KOHNNNE", "L|18n|0402": "LQW15AN18NJ00D",
    "C|4u7 50V|0805": "GRM21BZ71H475KE15L", "C|2u2 50V|0603": "CL10A225KB8NNNC"}     # on the battery: 25.2 V of a 6S pack, X7R where there is one


def words(value):
    m = re.fullmatch(r"(\d+)([Rk])(\d*)", value)
    v = m.group(1) + ("." + m.group(3) if m.group(3) else "")
    return v + ("kΩ" if m.group(2) == "k" else "Ω")


def main():
    model = json.load(open(os.path.join(ROOT, "head", "build", "model.json")))
    count = {}
    for ref, p in model["parts"].items():
        if ref[0] in "RCL":
            k = "%s|%s|%s" % (ref[0], p["value"], p["footprint"].split(":")[-1])
            count[k] = count.get(k, 0) + 1
    ask = {k: BY_NUMBER.get(k) or "%s %s 1%%" % (words(k.split("|")[1]), k.split("|")[2]) for k in count}
    got = S.fetch(list(ask.values()), page=40)
    out, bad = {}, 0
    print("| part | a board | code | maker's number | stock | |\n|---|---|---|---|---|---|")
    for k in sorted(ask):
        kind, val, size = k.split("|")
        good = []
        for p in got[ask[k]]:
            d = p.get("describe") or ""
            if k in BY_NUMBER:
                ok = (p.get("componentModelEn") or "") == BY_NUMBER[k]
            else:
                w = words(val)
                ok = (p.get("componentSpecificationEn") or "") == size and re.search(r"(?<![\d.])" + re.escape(w) + r"(?![\w])", d) \
                    and "±1%" in d and "Thick" in d
            if ok:
                good.append((p.get("componentLibraryType") == "base", p.get("stockCount") or 0, p))
        good.sort(key=lambda g: (g[0] and g[1] > 2000, g[1]), reverse=True)
        if not good or good[0][1] < 20 * count[k]:
            print("| %s | %d | **%s** | | %s | |" % (k, count[k], "NOTHING" if not good else "THIN", good[0][1] if good else 0))
            bad += 1
            if not good:
                continue
        base, stock, p = good[0]
        out[k] = [p["componentCode"], p["componentModelEn"]]
        print("| %s | %d | %s | %s | %d | %s |" % (k, count[k], p["componentCode"], p["componentModelEn"], stock, "basic" if base else ""))
    json.dump(out, open(os.path.join(ROOT, "head", "gen", "passive_codes.json"), "w"), indent=1, sort_keys=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
