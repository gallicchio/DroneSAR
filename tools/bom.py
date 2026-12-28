#!/usr/bin/env python3
"""The head's bill of materials from its model, with JLCPCB's stock and price today, as Markdown.

    python3 tools/bom.py [boards]          (default 2 assembled boards) -> head/docs/BOM.md; exit 1 if a line cannot be bought
    python3 tools/bom.py digitizer [boards]                             -> digitizer/docs/BOM.md, the same for the second board

Prices are the parts alone, at the quantity the boards need: no attrition, no feeder fees, no assembly. A part in lib.CONSIGN is bought
elsewhere and sent to them: its price here is the one found by hand on the date in BOUGHT.
"""
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIGITIZER = sys.argv[1:2] == ["digitizer"]              # both boards' modules have the same names: one run is of one board
sys.path[:0] = [os.path.join(ROOT, "digitizer" if DIGITIZER else "head", "gen"), os.path.join(ROOT, "tools")]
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
    S.fresh([k[2] for k in lines if k[2]])              # a public shop's part codes: nothing of the design goes out
    count = collections.Counter()
    for (_, _, code), refs in lines.items():
        count[code] += len(refs)
    rows, total, bad, few, asked, ext = [], 0.0, [], [], [], 0
    for (value, mpn, code), refs in lines.items():
        need = boards * len(refs)
        p, ts, free, buy = S.supply(code, count[code], boards) if code else ({}, "", 0, 0)
        p, stock = p or None, p.get("stockCount") or 0
        usd = price_at(p, need) if p else None
        where = ""
        if mpn in lib.HAND:
            usd = HAND_USD[mpn][0] or usd or 0.0
            total += usd * len(refs)
            rows.append((usd * len(refs), "| %s | %s | none | %d | %.2f | %.2f | | | **buy, solder by hand**: %s; %s |" % (
                value, mpn, len(refs), usd, usd * len(refs), lib.HAND[mpn], HAND_USD[mpn][1])))
            continue
        asked.append(ts[:16].replace("T", " "))
        if mpn in lib.CONSIGN:
            other, note = BOUGHT[mpn]
            usd = other or usd
            where = "**buy and consign**: %s; %s" % (lib.CONSIGN[mpn], note)
        elif p is None or free < buy:
            where = "**cannot be ordered today**"
            bad.append(mpn)
        elif free < 100:
            where = "**under 100**"
            few.append(mpn)
        base = p is not None and p.get("componentLibraryType") == "base"
        ext += not base
        if usd:
            total += usd * len(refs)
        rows.append((usd * len(refs) if usd else 0, "| %s | %s | %s | %d | %s | %s | %d | %d | %s |" % (
            value, mpn, code, len(refs), "%.3f" % usd if usd else "?", "%.2f" % (usd * len(refs)) if usd else "?", stock, free, where or ("basic" if base else ""))))
    rows.sort(key=lambda r: -r[0])
    out = ["# DroneSAR-C: bill of materials", "", "Written by `python3 tools/bom.py %d` from the circuit and JLCPCB's records, asked %s to %s; do not edit." % (boards, min(asked), max(asked)),
           "USD, parts alone: no attrition, feeder fees or assembly.",
           "\"Free\" is what a new order can have: the shelf less what other orders hold, below nothing when more is promised than there is.", "",
           "**%d parts in %d lines, %d of them not in JLCPCB's basic set; $%.0f a board in parts.**" % (
               sum(len(r) for r in lines.values()), len(lines), ext, total), "",
           "Cannot be ordered today: %s. Under 100 free: %s." % (", ".join(bad) or "none", ", ".join(few) or "none"), "",
           "| value | part | JLCPCB | a board | each | a board, USD | shelf | free | |", "|---|---|---|---:|---:|---:|---:|---:|---|"] + [r[1] for r in rows]
    os.makedirs(os.path.join(BI.ROOT, "docs"), exist_ok=True)
    open(os.path.join(BI.ROOT, "docs", "BOM.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out[6:29]))
    return 1 if bad else 0


def digitizer(boards):
    """Every line with what is on JLCPCB's shelf and what of that is free to order: the two are not the same, and an order can have only the second."""
    sys.path.insert(0, os.path.join(ROOT, "digitizer", "mfg"))
    import jlc_api
    import make_release as R                                            # its question to the shelf: no answer older than an hour
    c, lines = circuit.build(), collections.OrderedDict()
    for ref, p in c.parts.items():
        if p.type.prefix == "TP" or p.dnp:
            continue
        lines.setdefault((p.type.lcsc, p.type.mpn, p.type.footprint.split(":")[-1]), []).append((ref, p.value))
    R.ask([k[0] for k in lines])
    count = collections.Counter()
    for (code, _, _), who in lines.items():
        count[code] += len(who)
    rows, total, ext, short, few, asked = [], 0.0, 0, [], [], []
    for (code, mpn, fp), who in lines.items():
        p, ts, free, buy = R.supply(code, count[code], boards)
        need, shelf = boards * len(who), p.get("stockCount") or 0
        usd, kind = price_at(p, need) or 0.0, jlc_api.library_type(p)
        asked.append(ts[:16].replace("T", " "))
        ext += kind == "Extended"
        total += usd * len(who)
        note = [] if kind == "Extended" else [kind.lower()]
        if free < buy:
            note.append("**cannot be ordered today**")
            short.append(mpn)
        elif free < 100:
            note.append("**under 100**")
            few.append(mpn)
        refs = [r for r, _ in who]
        rows.append((usd * len(who), "| %s | %s | %s | %s | %d | %s | %.2f | %d | %d | %s |" % (
            "/".join(dict.fromkeys(v for _, v in who)), mpn, code, ", ".join(refs[:6]) + (" and %d more" % (len(refs) - 6) if len(refs) > 6 else ""), len(who), "%.4f" % usd if usd < 0.1 else "%.3f" % usd, usd * len(who), shelf, free, "; ".join(note))))
    rows.sort(key=lambda r: -r[0])
    top = "**%d parts in %d lines, %d of them Extended (JLCPCB asks a feeder's fee for each); $%.0f a board in parts.**" % (sum(map(len, lines.values())), len(lines), ext, total)
    say = "Cannot be ordered today: %s. Under 100 free: %s." % (", ".join(short) or "none", ", ".join(few) or "none")
    out = ["# DroneSAR-D: bill of materials", "", "Written by `python3 tools/bom.py digitizer %d` from the circuit and JLCPCB's records, asked %s to %s; do not edit." % (boards, min(asked), max(asked)),
           "USD at the quantity %d boards need, parts alone: no attrition, feeder fees or assembly (the whole order's cost is in the release's FABRICATION_NOTES.txt)." % boards,
           "\"Free\" is what a new order can have: the shelf less what other orders hold, below nothing when more is promised than there is.", "", top, "", say, "",
           "| value | part | JLCPCB | where | a board | each | a board, USD | shelf | free | |", "|---|---|---|---|---:|---:|---:|---:|---:|---|"] + [r[1] for r in rows]
    os.makedirs(os.path.join(BI.ROOT, "docs"), exist_ok=True)
    open(os.path.join(BI.ROOT, "docs", "BOM.md"), "w").write("\n".join(out) + "\n")
    print("\n".join([top, say] + out[10:26]))
    return 1 if short else 0


if __name__ == "__main__":
    sys.exit(digitizer(int(sys.argv[2]) if len(sys.argv) > 2 else 2) if DIGITIZER else main())
