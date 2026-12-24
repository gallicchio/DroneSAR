#!/usr/bin/env python3
"""The RF head's parts survey: what JLCPCB has in stock for every block, as a table.

    python3 tools/parts_survey.py [--refresh]            all blocks -> docs/PARTS_SURVEY_JLC.md
    python3 tools/parts_survey.py --ask "HMC431" "..."   a few keywords, printed only

Queries run four at a time (their server sees no more than that) and are cached for a day in
tools/jlc_cache.json, which git ignores. "none listed" means these keywords found nothing at
JLCPCB: it is a count, not a finding that the part does not exist.
"""
import concurrent.futures as cf
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import jlc_api as J                                                     # noqa: E402

WORKERS = 4
QTY = 10


def fetch(keywords, refresh=False, page=15):
    """{keyword: [parts]}; the cache is read and written once, not from the threads."""
    out, todo = {}, []
    for k in dict.fromkeys(keywords):
        e = J._cache.get("s:%d:%s" % (page, k))
        if e and not refresh and (time.time() - e["fetched_epoch"]) < J.MAX_AGE_H * 3600:
            out[k] = e["list"]
        else:
            todo.append(k)

    def one(k):
        lst = J._post(k, page)
        time.sleep(0.3)
        return k, lst

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        for f in cf.as_completed([ex.submit(one, k) for k in todo]):
            try:
                k, lst = f.result()
            except Exception as err:                                    # noqa: BLE001
                print("FAILED: %s" % err, file=sys.stderr)
                continue
            now = datetime.datetime.now().astimezone()
            J._cache["s:%d:%s" % (page, k)] = {"list": lst, "fetched": now.isoformat(timespec="seconds"),
                                               "fetched_epoch": time.time()}
            out[k] = lst
    if todo:
        J._save(J._cache)
    missing = [k for k in keywords if k not in out]
    if missing:
        sys.exit("no answer for: %s" % ", ".join(missing))
    return out


def rows(parts, minstock=0):
    r = []
    for p in parts:
        if (p.get("stockCount") or 0) < minstock:
            continue
        r.append((p.get("componentCode"), p.get("componentModelEn") or "", p.get("componentSpecificationEn") or "",
                  p.get("stockCount") or 0, J.unit_price(p, QTY), J.library_type(p), (p.get("describe") or "")))
    return sorted(r, key=lambda x: -x[3])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--ask":
        got = fetch(a[1:])
        for k in a[1:]:
            print("==", k)
            for c, m, s, n, pr, lib, d in rows(got[k])[:9]:
                print("  %-10s %-24s %-18s %6d  $%-8.3f %-9s %s" % (c, m[:24], s[:18], n, pr, lib, d[:110]))
        sys.exit()
    blocks = json.load(open(os.path.join(ROOT, "gen", "survey_blocks.json"), encoding="utf-8"))
    got = fetch([k for b in blocks for k in b["keywords"]], refresh="--refresh" in a)
    when = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    out = ["# What JLCPCB has for the RF head", "",
           "Made by `tools/parts_survey.py` from `gen/survey_blocks.json`; stock and price at %d pieces, asked %s." % (QTY, when),
           "Do not edit. The choices, with reasons, are in [PARTS.md](PARTS.md).", ""]
    for b in blocks:
        out += ["## " + b["block"], "", b.get("note", ""), "",
                "| code | part | package | stock | $ | library | keyword |", "|---|---|---|---|---|---|---|"]
        for k in b["keywords"]:
            rr = [r for r in rows(got[k]) if any(w.lower() in r[1].lower() for w in b.get("match", [k]))] or []
            for c, m, s, n, pr, lib, d in rr[:5]:
                out.append("| %s | %s | %s | %d | %.2f | %s | %s |" % (c, m, s, n, pr, lib, k))
            if not rr:
                out.append("| | none listed | | | | | %s |" % k)
        out.append("")
    open(os.path.join(ROOT, "docs", "PARTS_SURVEY_JLC.md"), "w", encoding="utf-8").write("\n".join(out))
    print("docs/PARTS_SURVEY_JLC.md: %d blocks" % len(blocks))
