#!/usr/bin/env python3
"""Which parts must Jason still buy and send to JLCPCB for this project? Asked of the circuit and of JLCPCB's shelf, now.

    python3 tools/consign.py             one line a part: NEEDED, CHECK, NOT NEEDED or shelf ok, and why (half a minute, network)
    python3 tools/consign.py --offline   the same without JLCPCB's stock (1 s)
    python3 tools/consign.py --lab       the parts that Jason solders himself and has sent to the lab: STILL TO BUY (exit 3) or NOTHING TO BUY (0); no network
    python3 tools/consign.py --test      can each answer come out? (no network)

~/pcbs/CONSIGNMENT.md, which gathers the parts of all of Jason's boards, sends its readers here: that file can go stale, this cannot, but for the
things no program can see. They are written below by hand, by whoever learns of them: ORDERED, STATE and LAB_BOUGHT. `--lab` is what ~/pcbs/BUY_FOR_LAB.md points at.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "head", "gen"), os.path.join(ROOT, "tools")]

BOARDS = 2                                              # assembled boards in the order
ORDERED = ""                                            # the day the head was ordered from JLCPCB, as 2027-01-31: from then on nothing here is needed
# mpn -> how many (the boards' and the spares), and how far it is: "to buy", "pre-ordered ...", "bought ...", "sent", "at JLCPCB". Jason bought on 2026-12-30, about 10:35 (~/pcbs/GLOBAL_SOURCING.md).
# JLCPCB confirms a pre-order within 48 hours. When it has, write "bought" here and in head/gen/lib.py CONSIGN; if it refunds one, "to buy"
STATE = {"HMC431LP4ETR": (2, "bought on 2026-12-30"), "LMX2491RTWR": (3, "bought on 2026-12-30"), "ADL5380ACPZ-R7": (5, "pre-ordered on 2026-12-30, not confirmed yet"),
         "HHM1907B1": (80, "pre-ordered on 2026-12-30; JLCPCB buys them once the difference to its final price is paid, by 2027-01-18")}
# what Jason solders himself: number -> how many to buy, spares among them. The covers go with their frames, one each.
LAB = {"132322": 10, "BMI-S-205-F": 6, "BMI-S-205-C": 6, "BMI-S-203-F": 3, "BMI-S-203-C": 3, "PZ254V-12-40P": 3}
LAB_BOUGHT = {}                                         # number -> how many were bought, as {"132322": 10}
FEW = 1000                                              # fewer free than this: shown
ORDERED_D = ""                                          # the same for the digitizer. Its one part that is bought ahead, the FPGA since 2026-12-31, is AHEAD in digitizer/gen/dlib.py; that and its thin parts are printed by its own release script
THIN = {"LFCN-6000+": 3}                # on JLCPCB's shelf, but few: how many must be free there, one spare among them, or they are sent in too


def verdict(used, marked, buy, state, stock, ordered):
    """used: how many the boards take; marked: does the design say consign; stock: free on JLCPCB's
    shelf, that is less what other orders hold; None if not asked."""
    if ordered:
        return "NOT NEEDED", "the head was ordered on %s" % ordered
    if not used:
        return "NOT NEEDED", "the circuit no longer has this part"
    if not marked:
        return "NOT NEEDED", "the design no longer consigns it (CONSIGN in head/gen/lib.py)"
    if not buy:
        return "CHECK", "the design consigns it, and tools/consign.py does not say how many to buy"
    if buy < used:
        return "CHECK", "%d to buy are fewer than the %d the boards take" % (buy, used)
    if state != "to buy":
        return "CHECK", "%d %s (the boards take %d): do not buy it again" % (buy, state, used)
    if stock is not None and stock >= buy:
        return "CHECK", "JLCPCB has %d free today and %d are wanted: buying there may be simpler; JLCPCB does not mix the two sources for one part" % (stock, buy)
    return "NEEDED", "buy %d (the boards take %d); free at JLCPCB: %s" % (buy, used, "not asked" if stock is None else "%d" % stock)


def lab(used, hand, bought):
    """used: number -> how many the boards take; hand: the numbers that are soldered by hand; bought: LAB_BOUGHT. The lines, and whether something is still to buy."""
    out, open_ = [], False
    for mpn in sorted(set(LAB) | set(hand)):
        need = used.get(mpn, 0)
        buy = LAB.get(mpn, 0) if need else 0
        left = max(0, buy - bought.get(mpn, 0))
        if need and buy < need:
            out.append("CHECK          %-14s the boards take %d, and LAB in tools/consign.py says %d" % (mpn, need, buy))
            open_ = True
            continue
        out.append("%-14s %-14s %s" % ("STILL TO BUY" if left else "NOTHING TO BUY", mpn, "%d (the boards take %d; bought: %d)" % (left, need, bought.get(mpn, 0)) if need else "the circuit no longer has it"))
        open_ |= bool(left)
    return out, open_


def by_hand():
    """What the boards take of the parts soldered by hand, asked of the circuit: (number -> pieces, the numbers)."""
    import circuit
    import lib
    used = {}
    for i in circuit.build().parts.values():
        if not i.dnp and (i.type.mpn in lib.HAND or i.type.mpn in LAB):
            used[i.type.mpn] = used.get(i.type.mpn, 0) + BOARDS
    for mpn in list(used):
        if mpn.startswith("BMI-S-") and mpn.endswith("-F"):
            used[mpn[:-1] + "C"] = used[mpn]
    return used, set(lib.HAND) | {m[:-1] + "C" for m in lib.HAND if m.startswith("BMI-S-")}


def test():
    for want, used, bought in ((True, {"132322": 8}, {}), (False, {"132322": 8}, {"132322": 10}), (True, {"132322": 8}, {"132322": 9}), (True, {"132322": 12}, {"132322": 10}),
                               (False, {}, {}), (True, {"NEW-1": 2}, {})):
        got = lab(used, set(used), bought)[1]
        print("%-4s to buy: %-5s %s %s" % ("ok" if got == want else "BAD", got, used, bought))
        if got != want:
            sys.exit(1)
    for want, a in (("NEEDED", (2, True, 3, "to buy", 2, "")), ("NEEDED", (2, True, 3, "to buy", None, "")), ("NOT NEEDED", (2, True, 3, "to buy", 2, "2027-01-31")),
                    ("NOT NEEDED", (0, True, 3, "to buy", 2, "")), ("NOT NEEDED", (2, False, 3, "to buy", 2, "")), ("CHECK", (2, True, 0, "", 2, "")),
                    ("CHECK", (4, True, 3, "to buy", 2, "")), ("CHECK", (2, True, 3, "at JLCPCB", 2, "")), ("CHECK", (2, True, 3, "to buy", 3, ""))):
        got = verdict(*a)[0]
        print("%-4s %-10s %s" % ("ok" if got == want else "BAD", got, a))
        if got != want:
            sys.exit(1)


def free(code):
    import jlc_api
    p = jlc_api.by_code(code, refresh=True)[0] or {}
    return max(0, min(p.get("stockCount") or 0, p.get("canPresaleNumber") if p.get("canPresaleNumber") is not None else 10 ** 9))


def main():
    if "--test" in sys.argv:
        return test()
    if "--lab" in sys.argv:
        out, more = lab(*by_hand(), LAB_BOUGHT)
        print("\n".join(out))
        sys.exit(3 if more else 0)
    import circuit
    import lib
    parts = [i.type for i in circuit.build().parts.values() if not i.dnp]
    for mpn in sorted(set(lib.CONSIGN) | set(STATE)):
        each = sum(t.mpn == mpn for t in parts)
        code = next((t.lcsc for t in parts if t.mpn == mpn), None)
        stock = None
        if code and "--offline" not in sys.argv:
            stock = free(code)
        buy, state = STATE.get(mpn, (0, ""))
        word, why = verdict(each * BOARDS, mpn in lib.CONSIGN, buy, state, stock, ORDERED)
        print("%-10s %-15s %-8s %s" % (word, mpn, code or "", why))
    for mpn, want in THIN.items():
        code = next((t.lcsc for t in parts if t.mpn == mpn), None)
        if ORDERED or not code or "--offline" in sys.argv:
            continue
        n = free(code)
        print("%-10s %-15s %-8s %s" % ("shelf ok" if n >= want else "NEEDED", mpn, code, "%d free at JLCPCB, %d wanted%s" % (n, want, "" if n >= want else ": the shelf no longer covers it")))

    if "--offline" not in sys.argv and not ORDERED:                             # and every other line of the head: a part of which there were 11,605 was gone two days later (2026-12-28)
        import parts_survey
        count = {}
        for t in parts:
            if t.lcsc and t.mpn not in lib.CONSIGN and t.mpn not in lib.HAND and t.mpn not in THIN:
                count[t.lcsc] = count.get(t.lcsc, 0) + 1
        parts_survey.fresh(count)
        for code, n in sorted(count.items()):
            p, _, left, take = parts_survey.supply(code, n, BOARDS)
            if left < max(FEW, 20 * take):
                print("%-10s %-15s %-8s %d free at JLCPCB, %d to buy%s" % ("shelf ok" if left >= take else "NEEDED", p.get("componentModelEn"), code, left, take, "" if left >= take else ". Buy and send it, or change it"))

    if "--offline" not in sys.argv:
        print("the digitizer (digitizer/mfg/make_release.py --shelf):" + (" ordered on %s, nothing is needed" % ORDERED_D if ORDERED_D else ""), flush=True)
        if not ORDERED_D:                                               # another process: its modules have the head's names
            subprocess.run([sys.executable, os.path.join(ROOT, "digitizer", "mfg", "make_release.py"), "--shelf"])


if __name__ == "__main__":
    main()
