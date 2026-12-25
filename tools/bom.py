#!/usr/bin/env python3
"""The head's bill of materials from its model, with JLCPCB's stock and price today, as Markdown.

    python3 tools/bom.py [boards]          (default 2 assembled boards) -> head/docs/BOM.md; exit 1 if a line cannot be bought

Prices are the parts alone, at the quantity the boards need: no attrition, no feeder fees, no assembly. A part in lib.CONSIGN is bought
elsewhere and sent to them: its price here is the one found by hand on the date in BOUGHT.
"""
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "head", "gen"), os.path.join(ROOT, "tools")]
import board_info as BI                                                 # noqa: E402
import circuit                                                          # noqa: E402
import lib                                                              # noqa: E402
import parts_survey as S                                                # noqa: E402

# parts bought elsewhere: USD each, where, when
BOUGHT = {"HMC431LP4ETR": (30.0, "DigiKey 29.99, Newark about 25 to 31, 2026-12-23"), "ADL5380ACPZ-R7": (17.96, "DigiKey 17.96, 2026-12-24"),
          "HHM1907B1": (0.22, "DigiKey 0.22 from ten, 2026-12-24")}
# soldered by hand: frame and cover together, USD, from listings a web search showed on 2026-12-24 (DigiKey, element14): to check when ordering
HAND_NOTE = "DigiKey's list, thousands in stock; single frames up to 2.5 elsewhere; 2026-12-24"
HAND_USD = {"BMI-S-203-F": (1.35 + 0.72, HAND_NOTE), "BMI-S-205-F": (1.24 + 0.66, HAND_NOTE),
            "132322": (None, "the price is LCSC's, where 1 was in stock on 2026-12-23: buy at a distributor, not priced there yet")}


def price_at(p, n):
    rows = sorted((r.get("startNumber") or 1, r.get("productPrice")) for r in p.get("componentPrices") or [])
    best = rows[0][1] if rows else None
    for start, usd in rows:
        if n >= start:
            best = usd
    return best


def main():
    boards = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    c = circuit.build()
    lines = collections.OrderedDict()
    for ref, inst in c.parts.items():
        if inst.type.prefix == "TP" or inst.dnp:
            continue
        lines.setdefault((inst.type.value, inst.type.mpn, inst.type.lcsc), []).append(ref)
    codes = sorted({k[2] for k in lines if k[2]})       # a public shop's part codes: nothing of the design goes out
    got = S.fetch(codes, page=5)
    rows, total, bad, ext = [], 0.0, [], 0
    for (value, mpn, code), refs in lines.items():
        need = boards * len(refs)
        p = next((q for q in got.get(code, []) if q["componentCode"] == code), None)
        stock = (p or {}).get("stockCount") or 0
        usd = price_at(p, need) if p else None
        where = ""
        if mpn in lib.HAND:
            usd = HAND_USD[mpn][0] or usd or 0.0
            total += usd * len(refs)
            rows.append((usd * len(refs), "| %s | %s | none | %d | %.2f | %.2f | | **buy, solder by hand**: %s; %s |" % (
                value, mpn, len(refs), usd, usd * len(refs), lib.HAND[mpn], HAND_USD[mpn][1])))
            continue
        if mpn in lib.CONSIGN:
            other, note = BOUGHT[mpn]
            usd = other or usd
            where = "**buy and consign**: %s; %s" % (lib.CONSIGN[mpn], note)
        elif p is None or stock < 5 * need:
            where = "**not enough at JLCPCB**"
            bad.append(mpn)
        base = p is not None and p.get("componentLibraryType") == "base"
        ext += not base
        if usd:
            total += usd * len(refs)
        rows.append((usd * len(refs) if usd else 0, "| %s | %s | %s | %d | %s | %s | %s | %s |" % (
            value, mpn, code, len(refs), "%.3f" % usd if usd else "?", "%.2f" % (usd * len(refs)) if usd else "?", stock, where or ("basic" if base else ""))))
    rows.sort(key=lambda r: -r[0])
    out = ["# DroneSAR-C: bill of materials", "", "Written by `python3 tools/bom.py %d` on %s from the model and JLCPCB's stock and prices that day; do not edit." % (boards, BI.DATE),
           "USD, parts alone: no attrition, feeder fees or assembly.", "",
           "**%d parts in %d lines, %d of them not in JLCPCB's basic set; $%.0f a board in parts.**" % (
               sum(len(r) for r in lines.values()), len(lines), ext, total), "",
           "| value | part | JLCPCB | a board | each | a board, USD | stock | |", "|---|---|---|---|---|---|---|---|"] + [r[1] for r in rows]
    os.makedirs(os.path.join(BI.ROOT, "docs"), exist_ok=True)
    open(os.path.join(BI.ROOT, "docs", "BOM.md"), "w").write("\n".join(out) + "\n")
    print(out[5])
    print("\n".join(out[7:27]))
    print("cannot be bought in quantity: %s" % (", ".join(bad) or "none"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
