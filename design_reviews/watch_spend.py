#!/usr/bin/env python3
"""Stop an OpenRouter run at a sum: python3 -I watch_spend.py <pid file> <most dollars> [log].  Reads the key's own count of
what was spent (https://openrouter.ai/api/v1/key) every 30 s, and ends when the run does.  It counts everything the key
pays for, so one run at a time.  The run's process group is stopped, and nothing else."""
import json, os, signal, sys, time, urllib.request
KEY = os.path.expanduser("~/.config/openrouter/key")


def spent():
    req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": "Bearer " + open(KEY).read().strip()})
    return json.load(urllib.request.urlopen(req, timeout=20))["data"]["usage"]


def alive(pid):
    try:
        os.kill(pid, 0); return True
    except ProcessLookupError:
        return False


def main(pidfile, most, log=None):
    pid, start, misses, told = int(open(pidfile).read()), spent(), 0, -1.0
    say = lambda s: (print(time.strftime("%H:%M:%S"), s, flush=True), log and open(log, "a").write(time.strftime("%H:%M:%S ") + s + "\n"))
    say("pid %d; the key has spent $%.2f; at most $%.2f more" % (pid, start, most))
    while alive(pid):
        time.sleep(30)
        try:
            d, misses = spent() - start, 0
        except Exception as e:                      # no answer: ten in a row (5 minutes blind) stop the run
            misses += 1; d = told; say("no answer: " + type(e).__name__)
        if d - told >= 0.25:
            told = d; say("$%.2f" % d)
        if d >= most or misses >= 10:
            say("stopping the run at $%.2f" % d)
            os.killpg(os.getpgid(pid), signal.SIGTERM)
            for _ in range(20):
                if not alive(pid): break
                time.sleep(1)
            else:
                os.killpg(os.getpgid(pid), signal.SIGKILL)
    time.sleep(20)                                  # the last calls are booked late
    say("ended: $%.2f in all" % (spent() - start))


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), *sys.argv[3:4])
