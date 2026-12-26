"""The digitizer's registers over Ethernet: gateware/rtl/eth_cmd.v's requests, with write(address, value) and read(address) as every bus here has.

    from dronesar_rec.udpbus import UdpBus
    bus = UdpBus("10.0.0.2")
    bus.read(0x0200)
    bus.many([("w", 0x0104, 1), ("r", 0x0108)])      one packet, in this order

UDP may lose a packet, so a request that gets no answer is sent again with the same number, and the board then repeats its answer without doing the thing twice.
"""
import os
import socket
import struct

PORT = 50100
MAX_OPS = 32


class BusError(Exception):
    pass


class UdpBus:
    def __init__(self, host, port=PORT, timeout=0.05, tries=20, sock=None):
        self.to, self.timeout, self.tries = (host, port), timeout, tries
        self.s = sock or socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.n = int.from_bytes(os.urandom(2), "little")            # another program from the same port must not meet this one's last answer
        self.lost = 0                                               # requests that had to be sent again

    def many(self, ops):
        """[("w", address, value) or ("r", address), ...], at most 32: the values, in the same order. An address where nothing answers raises."""
        if not 1 <= len(ops) <= MAX_OPS:
            raise ValueError("1 to %d operations" % MAX_OPS)
        self.n = (self.n + 1) & 0xFFFF
        p = b"DSRQ" + struct.pack("<HBB", self.n, len(ops), 0)
        for o in ops:
            p += struct.pack("<BBHI", o[0] == "w", 0, o[1], (o[2] & 0xFFFFFFFF) if o[0] == "w" else 0)
        self.s.settimeout(self.timeout)
        for k in range(self.tries):
            self.s.sendto(p, self.to)
            while True:
                try:
                    a, _ = self.s.recvfrom(2048)
                except socket.timeout:
                    self.lost += 1
                    break
                if len(a) >= len(p) and a[:4] == b"DSRQ" and a[4:7] == p[4:7] and a[7] == 0x80:
                    out = []
                    for i, o in enumerate(ops):
                        _, bad, addr, v = struct.unpack_from("<BBHI", a, 8 + 8 * i)
                        if addr != o[1]:
                            raise BusError("the answer is about %04X, not %04X" % (addr, o[1]))
                        if bad:
                            raise BusError("nothing answered at %04X" % addr)
                        out.append(v)
                    return out
        raise BusError("no answer from %s:%d after %d tries" % (*self.to, self.tries))

    def write(self, addr, value):
        self.many([("w", addr, value)])

    def read(self, addr):
        return self.many([("r", addr)])[0]
