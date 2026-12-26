#!/usr/bin/env python3
"""The digitizer's network side (gateware/rtl/net.v and what is in it) against a network played by wire.py: python3 firmware/test/test_net.py [fast] [prove]
(standard library, iverilog; one minute; fast: Verilator, 15 s). prove: plants faults in copies of the Verilog and wants each found."""
import concurrent.futures
import os
import random
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(os.path.dirname(os.path.dirname(HERE)), "gateware")
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from dronesar_rec.udpbus import BusError, UdpBus                                # noqa: E402
from wire import ME, MY_IP, Sock, Wire, arp, ether, ip, ones, udp               # noqa: E402

MAC, IP, PORT = bytes.fromhex("024453415201"), bytes([10, 0, 0, 2]), 50100
RTL = ["net", "eth_rx", "eth_cmd", "eth_tx", "eth_tmpl", "pkt_ring", "ram2k"]
ALL = b"\xff" * 6
FAST = "fast" in sys.argv


def build(tag, swap=None):
    os.makedirs(G + "/build", exist_ok=True)
    out = "%s/build/%s.vvp" % (G, tag)
    src = ["%s/rtl/%s.v" % (G, n) for n in RTL]
    if swap:
        src = [swap[1] if s.endswith("/%s.v" % swap[0]) else s for s in src]
    m = [G + "/test/tb_net.v"] + [G + "/test/models/%s.v" % n for n in ("wire_pipe", "rgmii_phy_model", "ecp5_sim_models")]
    if FAST:                                                                      # some twenty times faster, and blind to unknown values
        out = "%s/build/%s_vl/V" % (G, tag)
        r = subprocess.run(["nice", "-n", "15", "verilator", "--binary", "--timing", "-O3", "-j", "2", "-Wno-lint", "-Wno-style", "-Wno-MULTIDRIVEN", "-Wno-ZERODLY", "--top-module", "tb_net",
                            "-Mdir", os.path.dirname(out), "-o", "V"] + m + src, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stderr)
        return out
    r = subprocess.run(["iverilog", "-g2005", "-Wall", "-o", out] + m + src, capture_output=True, text=True)
    if r.returncode or r.stderr.strip():
        raise SystemExit(r.stderr)
    return out


def need(ok, what):
    if not ok:
        raise AssertionError(what)


def one(w, seconds=100e-6):
    """What comes back, and that nothing comes after it."""
    w.until(seconds)
    w.wait(3e-6)
    return w.take()


def part_ping(w, quick):
    rnd = random.Random(3)
    n_ok = 0
    # who has this address?
    for to, src in ((ALL, ME), (MAC, bytes.fromhex("0a5e11aabbcc"))):
        w.frame(ether(to, 0x0806, arp(1, src, MY_IP, b"\0" * 6, IP), frm=src))
        a = one(w)
        need(len(a) == 1 and a[0].ok and a[0].to == src and a[0].frm == MAC and a[0].body[:28] == arp(2, MAC, IP, src, MY_IP), "ARP: %s" % [f.raw.hex() for f in a])
    # pings: the usual one, short and odd ones, and those whose check sum carries
    sizes = [56, 0, 1, 17, 466] + ([] if quick else [rnd.randrange(0, 467) for _ in range(12)])
    for k, n in enumerate(sizes + [32] * 6):
        d = struct.pack(">HH", 7, k) + bytes(rnd.randrange(256) for _ in range(n))
        if k >= len(sizes):                                                      # a check sum chosen: near 0xF800, where the carry runs through both bytes
            want = (0xF7FF, 0xF800, 0xF8FF, 0xFFFF - 0x0800, 0xFFFE, 0xF8FF)[k - len(sizes)]
            free = (ones(b"\x08\0\0\0" + d[:4] + b"\0\0" + d[6:]) - want) % 0xFFFF
            d = d[:4] + struct.pack(">H", free) + d[6:]
        q = b"\x08\0" + struct.pack(">H", ones(b"\x08\0\0\0" + d)) + d
        need(ones(q) == 0, "the test's own ping is wrong")
        w.frame(ether(MAC, 0x0800, ip(IP, 1, q)))
        a = one(w, 200e-6)
        need(len(a) == 1 and a[0].ok and a[0].kind == "ping" and a[0].data[0] == 0 and a[0].data[4:] == d and a[0].sip == IP and a[0].dip == MY_IP,
             "ping of %d bytes: %s" % (n, [f.raw.hex() for f in a]))
        n_ok += 1
    # a flood of requests, faster than they can be answered: some are lost, none is answered wrongly
    f = [ether(MAC, 0x0800, ip(IP, 1, (lambda d: b"\x08\0" + struct.pack(">H", ones(b"\x08\0\0\0" + d)) + d)(struct.pack(">HH", 9, k) + bytes([k]) * 200))) for k in range(24)]
    for x in f:
        w.frame(x)
    w.wait(400e-6)
    a = w.take("ping")
    need(4 <= len(a) < 24 and all(x.ok and x.data[8:] == x.data[8:9] * 200 and x.data[7] == x.data[8] for x in a), "a flood: %d answers, %d of them good" %
         (len(a), sum(x.ok and x.data[8:] == x.data[8:9] * 200 for x in a)))
    return n_ok


def part_silent(w, quick):
    # what must get no answer
    good = struct.pack("<4sHBB", b"DSRQ", 1, 1, 0) + struct.pack("<BBHI", 1, 0, 0x0110, 77)
    u = lambda data=good, to=IP, port=PORT, **k: ip(to, 17, udp(to, 40000, port, data), **k)
    silent = [("another's MAC", ether(bytes.fromhex("024453415202"), 0x0800, u())), ("broadcast UDP", ether(ALL, 0x0800, u())), ("another's IP", ether(MAC, 0x0800, u(to=bytes([10, 0, 0, 3])))),
              ("another port", ether(MAC, 0x0800, u(port=PORT + 1))), ("a wrong check sum", ether(MAC, 0x0800, u(), bad=True)), ("a fragment", ether(MAC, 0x0800, u(frag=0x2000))),
              ("a later fragment", ether(MAC, 0x0800, u(frag=0x0010))), ("IP options", ether(MAC, 0x0800, u(opts=b"\1\1\1\1"))), ("IPv6", ether(MAC, 0x86DD, u())),
              ("not our word", ether(MAC, 0x0800, u(b"DSRX" + good[4:]))), ("no operations", ether(MAC, 0x0800, u(good[:6] + b"\0\0" + good[8:]))),
              ("more operations than bytes", ether(MAC, 0x0800, u(good[:6] + b"\x05\0" + good[8:]))), ("33 operations", ether(MAC, 0x0800, u(good[:6] + b"\x21\0" + good[8:] * 33))),
              ("a long frame", ether(MAC, 0x0800, u(good + b"\0" * 1300))), ("an ARP answer", ether(MAC, 0x0806, arp(2, ME, MY_IP, MAC, IP))),
              ("ARP for another", ether(ALL, 0x0806, arp(1, ME, MY_IP, b"\0" * 6, bytes([10, 0, 0, 9])))), ("a ping's answer", ether(MAC, 0x0800, ip(IP, 1, b"\0\0\xff\xff\0\0\0\0")))]
    for what, f in silent:
        w.frame(f)
        w.wait(35e-6)                                                             # an answer to so short a request leaves after 18 us
        need(not w.take() and w.x(3) == 0, "%s was answered or carried out" % what)
    need(UdpBus("10.0.0.2", sock=Sock(w, MAC), timeout=300e-6).many([("w", 0x0110, 78), ("r", 0x0110)]) == [78, 78], "the right one after them")
    return len(silent)


def part_bus(w, quick):
    # the host's own bus
    rnd, state, n_ok = random.Random(4), {}, 0
    bus = UdpBus("10.0.0.2", sock=Sock(w, MAC), timeout=300e-6)
    need(bus.read(0x0007) == 0xA5000007, "a read")
    for _ in range(3 if quick else 12):
        ops = []
        for _ in range(rnd.choice((1, 2, 5, 32))):
            a = rnd.randrange(0x40, 0x80)
            if rnd.random() < 0.5:
                ops.append(("w", a, rnd.getrandbits(32)))
            else:
                ops.append(("r", a))
        now = {a: 0xA5000000 + a for a in range(256)}
        now.update(state)
        want = []
        for o in ops:
            if o[0] == "w":
                state[o[1]] = now[o[1]] = o[2]
            want.append(now[o[1]])
        got = bus.many(ops)
        need(got == want, "32-bit words differ: %s for %s" % (got, want))
        n_ok += 1
    try:
        bus.read(0xEE00)
        need(False, "an empty address was answered")
    except BusError:
        pass
    return n_ok


def part_loss(w, quick):
    # packets lost on the way there and back: nothing is done twice
    rnd = random.Random(5)
    before, sent = w.x(3), 0
    lossy = UdpBus("10.0.0.2", sock=Sock(w, MAC, port=40001, drop=lambda way: rnd.random() < 0.3), timeout=200e-6)
    for k in range(10 if quick else 40):
        lossy.write(0x0090 + k % 8, k)
        sent += 1
        w.wait(5e-6)
        if k % 5 == 0:                                                          # a ping in between must not cost the answer that stands ready
            w.frame(ether(MAC, 0x0800, ip(IP, 1, b"\x08\0\xf7\xff\0\0\0\0")))
            need(len([x for x in one(w) if x.kind == "ping"]) == 1, "the ping between two requests")
    need(w.x(3) - before == sent and lossy.lost > 3, "%d writes for %d asked, %d lost" % (w.x(3) - before, sent, lossy.lost))
    return sent


def part_stream(w, quick):
    u = ip(IP, 17, udp(IP, 40000, PORT, b"nothing"))
    bus = UdpBus("10.0.0.2", sock=Sock(w, MAC), timeout=300e-6)
    # the stream: nothing before it is asked for, then whole packets in order from both rings, answers in between
    w.x(1, 12)
    w.x(2, 9)
    w.wait(100e-6)
    need(not w.take(), "packets before anybody asked")
    s = Sock(w, MAC, port=41000)
    sb = UdpBus("10.0.0.2", sock=s, timeout=300e-6)
    sb.write(0x0204, 1)
    base = (w.x(1, 0), w.x(2, 0))
    w.x(1, 60 if not quick else 20)
    w.x(2, 25 if not quick else 10)
    asked, last, count, times = 0, [base[0] - 1, base[1] - 1], [0, 0], []
    for _ in range(100 if not quick else 40):
        if asked < 10:
            need(bus.read(0x0007) == 0xA5000007, "a read while the stream runs")
            asked += 1
        w.wait(20e-6)
        for x in w.take("udp"):
            need(x.ok and x.dport == 41000 and x.dip == MY_IP and x.to == ME and x.frm == MAC and x.sip == IP and x.sport == PORT and len(x.data) == 1344, "a packet's addresses, length or check sum")
            v = struct.unpack("<168Q", x.data)
            r = 0 if (v[0] >> 16) & 0xFF == 0xAA else 1
            p = v[0] >> 32
            need(all(q == (p << 32 | k << 24 | (0xAA, 0xBB)[r] << 16 | (~p & 0xFFFF)) for k, q in enumerate(v)), "a packet's contents")
            need(p == last[r] + 1, "packet %d of ring %d after %d" % (p, r, last[r]))
            last[r], count[r] = p, count[r] + 1
            times.append(x.t)
    need(count == ([60, 25] if not quick else [20, 10]), "%s packets came" % count)
    # other hosts take the stream over: every address must be right, and the IP check sum when it carries once, twice, or not at all
    twice = 0xFFFF - (sum(struct.unpack(">10H", ip(IP, 17, b"\0" * 1352, frm=IP)[:10] + b"\0\0" + IP + b"\xc0\xa8\0\0")) & 0xFFFF)
    for k, a in enumerate([bytes([192, 168, 200, 1]), bytes([255, 255, 255, 254]), b"\xc0\xa8" + struct.pack(">H", twice), bytes([10, 0, 0, 7])]):
        UdpBus("10.0.0.2", sock=Sock(w, MAC, port=42000 + k, frm=a), timeout=300e-6).write(0x0204, 1)
        w.wait(8e-6)                                                             # the new addresses are written 2.5 us after the order
        w.take()
        w.x(1, 2)
        w.wait(40e-6)
        x = w.take("udp")
        need(len(x) == 2 and all(y.ok and y.dip == a and y.dport == 42000 + k for y in x), "the stream to %d.%d.%d.%d" % tuple(a))
    sb.write(0x0204, 1)
    w.wait(8e-6)
    # the pace: with the ring always full, one packet each 1414 byte times
    d = min(b - a for a, b in zip(times, times[1:]))
    need(11.2e-6 < d < 11.5e-6, "a packet every %.2f us" % (d * 1e6))
    # at the pace of two receivers nothing is dropped, though other traffic comes in between
    p0 = w.x(5, 60 if not quick else 15)
    for _ in range(40 if not quick else 12):
        w.frame(ether(ALL, 0x0800, u), times=3)
        w.wait(20e-6)
    seen = [struct.unpack("<Q", x.data[:8])[0] >> 32 for x in w.take("udp")]
    need(seen == list(range(p0, p0 + len(seen))) and len(seen) == (60 if not quick else 15), "at the real pace: %d packets, %s" % (len(seen), seen[:3]))
    sb.write(0x0204, 0)
    w.wait(50e-6)
    w.take()
    w.x(1, 10)
    w.wait(100e-6)
    need(not w.take(), "packets after the stream was stopped")
    return count[0] + count[1]


PARTS = {"ping": part_ping, "silent": part_silent, "bus": part_bus, "loss": part_loss, "stream": part_stream}


def job(vvp, parts, quick):
    """The parts named, each on a fresh simulation: what went wrong, or how much was tried."""
    n = 0
    for p in parts:
        w = Wire(vvp, log=os.path.splitext(vvp)[0] + "." + p + ".log")
        try:
            w.wait(2e-6)
            n += PARTS[p](w, quick)
            need(w.x(4) == 0, "%d edges at the pins came at the wrong moment, or preambles were wrong" % w.x(4))
        except (AssertionError, RuntimeError, BusError) as e:
            return "%s: %s" % (p, str(e)[:150])
        finally:
            w.close()
    return n

FAULTS = [("eth_rx", "ping", "a frame written over the one being read", "take <= ~full;", "take <= 1'b1;"), ("eth_rx", "silent", "broken frames let through", "end2_good <= res & ~end1_err", "end2_good <= 1'b1"),
          ("eth_rx", "silent", "fragments let through", "if (c[5:0] != 6'd0) ok_ip <= 1'b0;", ""), ("eth_rx", "silent", "every port taken", "11'd36, 11'd37: if (c != my) ok_port <= 1'b0;", ""),
          ("eth_cmd", "ping", "the carry of a ping's check sum lost", "fix <= carry & (rdata == 8'hFF);", "fix <= 1'b0;"), ("eth_cmd", "loss", "a repeated request carried out again", "last_ok && key == last_key", "1'b0"),
          ("eth_cmd", "loss", "a ping spoils the answer kept", ".waddr({1'b0, ans_udp, out_a})", ".waddr({1'b0, 1'b0 & ans_udp, out_a})"), ("eth_tx", "ping", "the check sum begun late", "K_PRE, K_SFD: begin txb <= d4; crc", "K_PRE: begin txb <= d4; crc"),
          ("eth_tx", "stream", "packets sent with nobody asking", "if (son2) begin who <= 2'd1;", "if (1'b1) begin who <= 2'd1;"),
          ("eth_tmpl", "stream", "the IP check sum's carry forgotten", "3'd2: begin sum <= {4'd0, sum[15:0]} + {16'd0, sum[19:16]};", "3'd2: begin sum <= {4'd0, sum[15:0]};"),
          ("pkt_ring", "stream", "a full ring written on", "assign room = (wg != {~rg2[3:2], rg2[1:0]});", "assign room = 1'b1;"), ("pkt_ring", "stream", "a slot number one bit short", ".raddr({rp[2:0], raddr[10:3]})", ".raddr({1'b0, rp[1:0], raddr[10:3]})")]


def main():
    v = build("tb_net")
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(6) as pool:                       # the work is in the simulators, each a process of its own
        got = list(pool.map(lambda p: job(v, [p], False), PARTS))
        for p, g in zip(PARTS, got):
            bad += isinstance(g, str)
            print("%-7s %s" % (p, g if isinstance(g, str) else "%d good" % g))
        if "prove" in sys.argv and not bad:
            jobs = []
            for k, (f, part, what, a, b) in enumerate(FAULTS):
                s = open("%s/rtl/%s.v" % (G, f)).read()
                if s.count(a) != 1:
                    raise SystemExit("the fault %r cannot be planted (%d places)" % (what, s.count(a)))
                p = "%s/build/net_fault%d.v" % (G, k)
                open(p, "w").write(s.replace(a, b))
                jobs.append((f, what, pool.submit(lambda k, f, p, part: job(build("tb_net_fault%d" % k, (f, p)), [part], True), k, f, p, part)))
            for f, what, j in jobs:
                r = j.result()
                bad += not isinstance(r, str)
                print("%-6s %s: %s: %s" % ("found" if isinstance(r, str) else "MISSED", f, what, r))
    print("the network side, %d things tried: %s" % (sum(g for g in got if not isinstance(g, str)), "all ok" if not bad else "FAIL"))
    return bad


if __name__ == "__main__":
    sys.exit(main())
