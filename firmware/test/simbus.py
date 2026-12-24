"""The simulated design in the place of a serial port: gateware/test/tb_cosim.v under Icarus Verilog, spoken to through two
named pipes with the same lines that dronesar_head.ctrl.UartBus sends. Besides write() and read() it lets time pass and looks at
what the models of the head counted."""
import os
import subprocess
import tempfile


class SimBus:
    def __init__(self, vvp_file, log=None):
        self.dir = tempfile.mkdtemp(prefix="cosim", dir=os.environ.get("TMPDIR"))
        cmd, ans = os.path.join(self.dir, "cmd"), os.path.join(self.dir, "ans")
        os.mkfifo(cmd)
        os.mkfifo(ans)
        self.log = open(log, "w") if log else subprocess.DEVNULL
        self.p = subprocess.Popen(["nice", "-n", "19", "vvp", "-n", vvp_file, "+cmd=" + cmd, "+ans=" + ans],
                                  stdout=self.log, stderr=subprocess.STDOUT)
        self.w = open(cmd, "w")                 # the bench opens them in the same order
        self.r = open(ans, "r")

    def _line(self, s):
        self.w.write(s + "\n")
        self.w.flush()
        a = self.r.readline()
        if not a:
            raise RuntimeError("the simulation ended at %r" % s)
        return a.strip()

    def write(self, addr, value):
        a = self._line("W %02X %08X" % (addr, value))
        if a != "K":
            raise RuntimeError("write of %02X answered %r" % (addr, a))

    def read(self, addr):
        return int(self._line("R %02X" % addr), 16)

    def raw(self, text):
        """A line as a person might type it, answer and all."""
        return self._line(text)

    def wait(self, seconds):
        self._line("!wait %d" % round(seconds * 1e9))

    def drop_lock(self, seconds):
        self._line("!droplock %d" % round(seconds * 1e9))

    def power(self, on):
        self._line("!power %d" % (1 if on else 0))

    def violations(self):
        """(the total, {rule number: count}) of the rules the models of the head saw broken."""
        v = [int(x) for x in self._line("!viol").split()]
        return v[0], {k: n for k, n in enumerate(v[1:], 1) if n}

    def peek(self):
        a = [int(x) for x in self._line("!peek").split()]
        return dict(att_qdb=a[0], tx_throw=a[1], pa_on=a[2], lock=a[3], chops=a[4], alive=a[5], mhz=a[6] / 1000.0)

    def close(self):
        try:
            self.w.write("!quit\n")
            self.w.flush()
            self.p.wait(timeout=20)
        except Exception:
            self.p.kill()
        for f in (self.w, self.r):
            f.close()
        for n in ("cmd", "ans"):
            os.unlink(os.path.join(self.dir, n))
        os.rmdir(self.dir)
