"""The other end of gateware/test/models/wire_pipe.v: a simulated design's Ethernet cable, and the laboratory's network on it, played from Python. Its Ethernet,
IP and UDP are written here from the standards and share nothing with the Verilog that they test."""
import binascii
import os
import socket
import struct
import subprocess
import tempfile

ME = bytes.fromhex("0a5e11000001")
MY_IP = bytes([10, 0, 0, 1])


def fcs(b):
    return struct.pack("<I", binascii.crc32(b) & 0xFFFFFFFF)


def ones(b):
    """The Internet check sum."""
    b += b"\0" * (len(b) & 1)
    s = sum(struct.unpack(">%dH" % (len(b) // 2), b))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return s ^ 0xFFFF


def ether(to, typ, body, frm=ME, bad=False):
    f = to + frm + struct.pack(">H", typ) + body
    f += b"\0" * (60 - len(f))
    c = fcs(f)
    return f + (bytes([c[0] ^ 1]) + c[1:] if bad else c)


def ip(to, proto, body, frm=MY_IP, frag=0x4000, ident=0x1234, opts=b""):
    h = struct.pack(">BBHHHBBH", 0x45 + len(opts) // 4, 0, 20 + len(opts) + len(body), ident, frag, 64, proto, 0) + frm + to + opts
    return h[:10] + struct.pack(">H", ones(h)) + h[12:] + body


def udp(to, sport, dport, data, frm=MY_IP):
    u = struct.pack(">HHHH", sport, dport, 8 + len(data), 0) + data
    c = ones(frm + to + struct.pack(">BBH", 0, 17, len(u)) + u) or 0xFFFF
    return u[:6] + struct.pack(">H", c) + data


def arp(op, smac, sip, tmac, tip):
    return struct.pack(">HHBBH", 1, 0x0800, 6, 4, op) + smac + sip + tmac + tip


class Frame:
    """One frame from the design, taken apart; `ok` is False if any check sum or length in it is wrong."""

    def __init__(self, t, raw, bad):
        self.t, self.raw = t, raw
        self.ok = not bad and len(raw) >= 64 and fcs(raw[:-4]) == raw[-4:]
        self.to, self.frm, self.type, b = raw[:6], raw[6:12], struct.unpack(">H", raw[12:14])[0], raw[14:-4]
        self.body, self.kind, self.data = b, None, b""
        if self.type == 0x0806:
            self.kind = "arp"
        elif self.type == 0x0800:
            n = struct.unpack(">H", b[2:4])[0]
            self.ok = self.ok and b[0] == 0x45 and ones(b[:20]) == 0 and n <= len(b)
            self.sip, self.dip, p, d = b[12:16], b[16:20], b[9], b[20:n]
            if p == 1:
                self.kind, self.data = "ping", d
                self.ok = self.ok and ones(d) == 0
            elif p == 17:
                self.kind = "udp"
                self.sport, self.dport, m, c = struct.unpack(">HHHH", d[:8])
                self.data = d[8:]
                self.ok = self.ok and m == len(d) and c == 0


class Wire:
    """vvp_file: what iverilog made, or a program that Verilator made."""

    def __init__(self, vvp_file, log=None, args=()):
        self.dir = tempfile.mkdtemp(prefix="wire", dir=os.environ.get("TMPDIR"))
        cmd, ans = os.path.join(self.dir, "cmd"), os.path.join(self.dir, "ans")
        os.mkfifo(cmd)
        os.mkfifo(ans)
        self.log = open(log, "w") if log else subprocess.DEVNULL
        self.p = subprocess.Popen(["nice", "-n", "15"] + (["vvp", "-n", vvp_file] if vvp_file.endswith(".vvp") else [vvp_file]) + ["+cmd=" + cmd, "+ans=" + ans] + list(args), stdout=self.log, stderr=subprocess.STDOUT)
        self.w, self.r = open(cmd, "w"), open(ans, "r")
        self.got = []                                               # frames not yet looked at

    def _ask(self, line):
        self.w.write(line + "\n")
        self.w.flush()
        out = None
        while True:
            a = self.r.readline()
            if not a:
                raise RuntimeError("the simulation ended at %r" % line[:60])
            a = a.strip()
            if a == ".":
                return out
            if a[:2] in ("F ", "E "):
                k, t, h = (a.split() + [""])[:3]
                self.got.append(Frame(int(t) * 1e-9, bytes.fromhex(h), k == "E"))
            else:
                out = int(a)

    def frame(self, f, times=1):
        self._ask("F " + f.hex() if times == 1 else "G %d %s" % (times, f.hex()))

    def wait(self, seconds):
        self._ask("W %d" % round(seconds * 1e9))

    def until(self, seconds):
        """Until a frame has gone out, or so long."""
        self._ask("U %d" % round(seconds * 1e9))

    def x(self, a, b=0):
        return self._ask("X %d %d" % (a, b))

    def take(self, kind=None, port=None):
        """The frames that came since, of one kind or all, and to one port or all; the others stay."""
        out = [f for f in self.got if kind in (None, f.kind) and port in (None, getattr(f, "dport", None))]
        self.got = [f for f in self.got if f not in out]
        return out

    def close(self):
        try:
            self.w.write("Q\n")
            self.w.flush()
            self.p.wait(timeout=20)
        except Exception:
            self.p.kill()
        self.w.close()
        self.r.close()
        for n in ("cmd", "ans"):
            os.unlink(os.path.join(self.dir, n))
        os.rmdir(self.dir)


class Sock:
    """What UdpBus and the recorder ask of a UDP socket, with the simulated cable behind it. drop: a function that says of each packet ("out" or "in") whether
    it is lost on the way."""

    def __init__(self, wire, mac, port=40000, drop=None, frm=MY_IP):
        self.frm = frm
        self.w, self.mac, self.port, self.drop, self.t = wire, mac, port, drop or (lambda way: False), 1.0
        self.q = []

    def settimeout(self, t):
        self.t = t

    def sendto(self, data, to):
        if not self.drop("out"):
            a = socket.inet_aton(to[0])
            self.w.frame(ether(self.mac, 0x0800, ip(a, 17, udp(a, self.port, to[1], data, frm=self.frm), frm=self.frm)))

    def recvfrom(self, n):
        waited = 0.0
        while True:
            for f in self.w.take("udp", self.port):
                if f.dip == self.frm and f.to == ME:
                    if not f.ok:
                        raise RuntimeError("a packet with a wrong check sum or length: " + f.raw.hex())
                    if not self.drop("in"):
                        self.q.append((f.data, (socket.inet_ntoa(f.sip), f.sport)))
                else:
                    raise RuntimeError("a packet to somebody else: " + f.raw.hex())
            if self.q:
                return self.q.pop(0)
            if waited >= self.t:
                raise socket.timeout()
            t = min(50e-6, self.t)
            self.w.until(t)
            waited += t
