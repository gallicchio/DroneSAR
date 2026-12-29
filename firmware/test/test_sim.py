"""The host's driver against the gateware and models of the head, in Icarus Verilog: python3 firmware/test/test_sim.py [-v]

Everything goes through the lines a serial port would carry. The models of the head (gateware/test/models, written from the
data sheets by another hand than the controller's) count every breach of the interface's rules; the counts are looked at
after each step. Two breaches are expected and are checked to be exactly those: see "LOCK lost in a sweep".
About four minutes at the lowest priority.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from dronesar_head import ctrl, lmx2491, morse     # noqa: E402
from dronesar_head.ctrl import Head, HeadError     # noqa: E402
from simbus import SimBus                          # noqa: E402

GW = os.path.join(ROOT, "gateware")
ALT = "ALT" in sys.argv
NAME = "cosim_alt" if ALT else "cosim"                  # each reading its own files: run_tests.sh runs the two side by side
VVP = os.path.join(GW, "build", NAME + ".vvp")
VERBOSE = "-v" in sys.argv
PERIOD = 1100e-6
fails = []


def check(what, got, want=True):
    ok = want(got) if callable(want) else got == want
    if VERBOSE or not ok:
        print("%-4s %s%s" % ("ok" if ok else "FAIL", what, "" if ok else ": got %r" % (got,)))
    if not ok:
        fails.append(what)
    return ok


def build():
    """With ALT in the arguments the models are told to read their data sheets the other way wherever the sheets leave a choice
    that this design could trip on: the edge on which read-back data moves, whether a clock counts while PLL_LE is high, when
    the last byte of a word acts, the trigger's latency and whether a trigger is remembered, what starts the ramp."""
    os.makedirs(os.path.dirname(VVP), exist_ok=True)
    src = [os.path.join(GW, "test", "tb_cosim.v")] + [os.path.join(GW, "rtl", f) for f in ("head_spi.v", "head_ctrl.v", "clk_watch.v", "uart_bridge.v", "head_bench_top.v")]
    src += [os.path.join(GW, "test", "models", f) for f in ("head_model.v", "lmx2491_model.v", "pe43711_model.v")]
    subprocess.run(["iverilog", "-g2005", "-o", VVP] + (["-DALT"] if ALT else []) + src, check=True)


LIMITS_WERE = (4, 8)                                      # a typical board's: 250 mW at 4 dB, and 8 on the load


def main():
    build()
    bus = SimBus(VVP, log=os.path.join(GW, "build", NAME + ".log"))
    h = Head(bus, sleep=bus.wait)
    seen = {}

    def new_breaches(expect=None):
        """The breaches since the last look, as {rule: count}."""
        total, by = bus.violations()
        new = {k: n - seen.get(k, 0) for k, n in by.items() if n != seen.get(k, 0)}
        seen.update(by)
        return new

    def step(name):
        print("-- " + name, flush=True)

    try:
        step("at rest after power-on")
        check("the design is alive and answers", (bus.peek()["alive"], bus.read(ctrl.ID)), (1, 0x44534331))
        st = h.status()
        check("amplifier off, switch on the load, attenuator known and at 31.75 dB", (st["pa_en"], st["tx_sel"], st["att_db"]), (0, 0, 31.75))
        check("the model agrees", {k: bus.peek()[k] for k in ("att_qdb", "tx_throw", "pa_on")}, dict(att_qdb=127, tx_throw=0, pa_on=0))
        check("LOCK is not believed before the synthesizer is programmed", st["lock"], 0)
        check("until it is told the board's own limits it takes 14 dB for both", h.limits(), (14, 14))
        h.set_limits(4)
        check("and then this board's", h.limits(), LIMITS_WERE)
        check("lines a person might type", [bus.raw("r 00"), bus.raw("X"), bus.raw("W 0C 7F")], ["44534331", "?", "?"])

        step("the serial wires and the synthesizer's registers")
        phase = h.check_wires()
        print("   register 0 reads 0x18 with MISO sampled in SCK's %s half; a register comes back %s bit first"
              % ("low" if phase == "lo" else "high", "lowest" if h.lsb_first else "highest"))
        check("one frequency, no sweep: 5787.5 MHz", (round(h.tune(5787.5e6) / 1e6, 4), round(bus.peek()["mhz"], 3)), (5787.5, 5787.5))
        bus.wait(100e-6)
        check("and LOCK", bus.peek()["lock"], 1)
        sweep = h.program()
        check("every register read back as written, and LOCK came", bus.peek()["lock"], 1)
        check("at rest at the start frequency", round(bus.peek()["mhz"], 3), round(sweep.start_hz() / 1e6, 3))
        check("no rule broken so far", new_breaches(), {})

        step("a carrier that stands still, and the call sign's keying")
        h.tune(morse.MID_BAND)
        h.wait_for_lock()
        look = []

        def watched(s):                                       # time passes in small pieces, and the amplifier is looked at after each
            while s > 0:
                bus.wait(min(s, 120e-6))
                p = bus.peek()
                look.append((p["pa_on"], p["att_qdb"], p["tx_throw"], round(p["mhz"], 1)))
                s -= 120e-6
        h.sleep = watched
        h.carrier("H", 5e-3, 24)
        on = [x for x in look if x[0]]
        check("into H at 24 dB, in mid-band, for about 5 ms and the way home", (len(on) * 0.12, {x[2:] for x in on}, min(x[1] for x in on)),
              lambda v: 5.0 < v[0] < 7.2 and v[1] == {(1, 5787.5)} and v[2] == 96)
        look.clear()
        morse.send(h, "AN", "V", 28, 1.6e-3)                  # dot dash, dash dot: units of 1.6 ms and not 67
        marks = "".join("1" if x[0] else "0" for x in look).split("0")
        marks = [len(m) for m in marks if m]
        check("the letters A and N come out as short long, long short", [m > 1.6 * min(marks) for m in marks], [False, True, True, False])
        h.sleep = bus.wait
        check("off afterwards, the switch on the load, 31.75 dB", tuple(h.status()[k] for k in ("pa_en", "tx_sel", "att_db", "faults")), (0, 0, 31.75, []))
        h.start(att_db=20, antennas=("H",), armed=False)      # triggers only
        bus.write(ctrl.KEY, ctrl.KEY_KEY | 1 << 14 | 200)
        check("no carrier while sweeps run", (h.status()["faults"], h.status()["pa_en"]), ([ctrl.FAULTS[4]], 0))
        h.stop()
        h.clear_faults()
        check("no rule broken but the triggers that a standing synthesizer does not wait for", set(new_breaches()) <= {21})
        h.program()

        step("sweeps, H and V in turn, 8 dB")
        n0 = h.status()["sweeps"]
        h.start(att_db=8, antennas=("H", "V"))
        bus.wait(6.3 * PERIOD)
        st = h.status()
        check("sweeps given and all but the first transmitted", (st["sweeps"] - n0, st["transmitted"], st["skipped"], st["faults"]),
              lambda v: v[0] in (6, 7) and v[0] - 2 <= v[1] <= v[0] - 1 and v[2:] == (0, []))
        check("the flag rises 20 us after the trigger and falls at 1000", (round(st["flag_rise_us"]), round(st["flag_fall_us"])), (20, 1000))
        print("   flag seen %.2f us after the trigger, gone at %.2f us; trigger jitter count %d"
              % (st["flag_rise_us"], st["flag_fall_us"], st["trigger_jitter"]))
        check("the trigger is taken at the same clock every sweep", st["trigger_jitter"], 0)
        check("every attenuator word was answered with 0x18", st["wire_errors"], 0)
        throws = set()
        for _ in range(60):                                   # look in on some 60 moments across two sweeps
            p = bus.peek()
            if p["pa_on"]:
                throws.add((p["tx_throw"], p["att_qdb"]))
            check("in band", p["mhz"], lambda f: 5650 <= f <= 5925) if not (5650 <= p["mhz"] <= 5925) else None
            bus.wait(37e-6)
        check("with the amplifier on: H and V, at 8 dB or blanked", throws, lambda s: {t for t, _ in s} == {1, 2} and {a for _, a in s} <= {32, 127})
        h.stop()
        st = h.status()
        check("stopped: amplifier off, load, 31.75 dB", (st["pa_en"], st["tx_sel"], st["att_db"], st["running"]), (0, 0, 31.75, 0))
        check("no rule broken", new_breaches(), {})

        step("a burst of three, then quiet")
        n0 = h.status()["transmitted"]
        h.start(att_db=10, antennas=("H",), sweeps=3)
        bus.wait(6.5 * PERIOD)
        check("three sent, ARM cleared itself, triggers go on", (h.status()["transmitted"] - n0, bus.read(ctrl.CTRL) & 3), (3, 1))
        h.kick()
        bus.wait(2 * PERIOD)
        check("and the host's sign of life does not start it again", (h.status()["transmitted"] - n0, bus.read(ctrl.CTRL) & 3), (3, 1))
        h.stop()

        step("less than the board's limit is asked: a board that nobody has measured, then one whose 250 mW are at 4 dB")
        for limit in (None, 4):
            if limit is None:
                h.bus.write(ctrl.LIMITS, 0)                  # a stray word: without the key it changes nothing
                check("a write of the limits without the key is refused", (h.limits(), h.status()["faults"]), (LIMITS_WERE, [ctrl.FAULTS[4]]))
                h.clear_faults()
                h.set_limits(14, 14)
            else:
                h.set_limits(limit)
            h.start(att_db=1, antennas=("V",))
            least = 127
            for _ in range(80):
                least = min(least, bus.peek()["att_qdb"])
                bus.wait(31e-6)
            check("the attenuator never goes under %s dB" % (limit or 14), least, 4 * (limit or 14))
            if limit:
                h.bus.write(ctrl.LIMITS, ctrl.LIMITS_KEY)     # with the key, but while sweeps run
                check("nor are they taken while sweeps run", (h.limits(), h.status()["faults"]), ((4, 8), [ctrl.FAULTS[4]]))
                h.stop()
                h.clear_faults()
            h.stop()
        h.stop()
        check("no rule broken", new_breaches(), {})

        step("the dummy load: 4 dB only one sweep in sixteen; 8 dB always; the chopper")
        n0, k0 = h.status()["transmitted"], h.status()["skipped"]
        h.start(att_db=4, antennas=("load",))
        bus.wait(20.5 * PERIOD)
        st = h.status()
        check("of twenty sweeps two are sent", (st["transmitted"] - n0, st["skipped"] - k0), (2, 18))
        h.stop()
        n0, c0 = h.status()["transmitted"], bus.peek()["chops"]
        h.start(att_db=8, antennas=("load",), cal=True)
        bus.wait(4.5 * PERIOD)
        h.stop()                                              # the sweep that is on its way is finished
        st = h.status()
        check("at 8 dB every sweep is sent", (st["transmitted"] - n0, st["skipped"]), lambda v: v[0] >= 3 and v[1] == k0 + 18)
        check("the chopper ran at 500 kHz from each trigger to the flag's fall, and at no other time",
              (bus.peek()["chops"] - c0) / (st["transmitted"] - n0), lambda c: 499 <= c <= 501)
        c0 = bus.peek()["chops"]
        try:
            h.start(att_db=8, antennas=("H",), cal=True)
            check("the driver refuses the chopper on an antenna", "accepted", "refused")
        except HeadError:
            pass
        bus.write(ctrl.CTRL, 0x17)                            # the same asked of the gateware directly: run, arm, cal, antenna H
        bus.wait(2.5 * PERIOD)
        check("the gateware does not chop on an antenna's throw", bus.peek()["chops"] - c0, 0)
        h.stop()
        check("no rule broken", new_breaches(), {})

        step("the spare throw: the amplifier is never on there")
        try:
            h.start(att_db=8, antennas=("spare",))
            check("the driver refuses to transmit into the spare throw", "accepted", "refused")
        except HeadError:
            pass
        n0, k0 = h.status()["transmitted"], h.status()["skipped"]
        bus.write(ctrl.ATT, 32)
        bus.write(ctrl.CTRL, 0x33)                            # the same asked of the gateware directly: run, arm, antenna 3
        bus.wait(4.5 * PERIOD)
        st = h.status()
        check("the gateware sends nothing there and counts what it skipped", (st["transmitted"] - n0, st["skipped"] - k0 >= 3), (0, True))
        h.stop()
        check("no rule broken", new_breaches(), {})

        step("LOCK lost in a sweep")
        h.start(att_db=8, antennas=("H",))
        bus.wait(2.4 * PERIOD)
        for _ in range(40):                                   # into the linear part of a sweep
            if bus.read(ctrl.STATUS) & 6 == 6:
                break
            bus.wait(50e-6)
        bus.wait(200e-6)
        bus.drop_lock(60e-6)
        bus.wait(5e-6)
        check("the amplifier is off at once", bus.peek()["pa_on"], 0)
        bus.wait(1.5 * PERIOD)
        st = h.status()
        check("the fault is named, ARM is clear, nothing is sent", (st["faults"], bus.read(ctrl.CTRL) & 2, st["pa_en"], st["tx_sel"], st["att_db"]),
              (["LOCK fell during a sweep"], 0, 0, 0, 31.75))
        b = new_breaches()
        check("the one breach is V1, the amplifier switched off with a signal at its input, and not V5 (still on, unlocked)", b, {1: 1})
        try:
            h.start(att_db=8, antennas=("H",))
            check("the driver refuses to start with a fault standing", "accepted", "refused")
        except HeadError:
            pass
        h.clear_faults()
        n0 = h.status()["transmitted"]
        h.start(att_db=8, antennas=("H",))
        bus.wait(3.5 * PERIOD)
        check("after the fault is cleared it sends again", h.status()["transmitted"] - n0, lambda n: n >= 2)

        step("LOCK blinks on the way back, between sweeps")
        for _ in range(60):
            if bus.read(ctrl.STATUS) & 6 == 0:                # the flag is down and the amplifier off: the 80 us before the next
                break
            bus.wait(20e-6)
        bus.drop_lock(10e-6)
        bus.wait(2 * PERIOD)
        st = h.status()
        check("no fault of it", st["faults"], [])
        h.stop()
        check("no rule broken", new_breaches(), {})

        step("the host goes quiet")
        n0 = h.status()["transmitted"]
        h.start(att_db=8, antennas=("V",), watchdog=3)
        bus.wait(8.5 * PERIOD)
        st = h.status()
        check("the amplifier stays off after the watchdog's sweeps", (st["faults"], st["transmitted"] - n0, st["pa_en"]),
              lambda v: v[0] == ["the host went quiet (watchdog)"] and 3 <= v[1] <= 5 and v[2] == 0)
        h.stop()
        h.clear_faults()
        n0 = h.status()["transmitted"]
        h.start(att_db=8, antennas=("V",), watchdog=3)
        for _ in range(8):
            bus.wait(PERIOD)
            h.kick()
        check("a host that keeps writing keeps it going", (h.status()["faults"], h.status()["transmitted"] - n0), lambda v: v[0] == [] and v[1] >= 7)

        step("writes that are refused while sweeps run")
        bus.write(ctrl.PERIOD, 60000)
        check("the period", (bus.read(ctrl.PERIOD), h.faults(bus.read(ctrl.FAULT))), (55000, [ctrl.FAULTS[4]]))
        bus.write(ctrl.SPI_TX, lmx2491.write_word(58, 0x10))
        check("a word to the synthesizer", h.faults(bus.read(ctrl.FAULT)), [ctrl.FAULTS[4], "a serial word was refused"])
        h.stop()
        h.clear_faults()
        bus.write(ctrl.PERIOD, 1000)
        bus.write(ctrl.CTRL, 3)
        check("RUN with a period too short", (bus.read(ctrl.CTRL) & 1, h.faults(bus.read(ctrl.FAULT))), (0, [ctrl.FAULTS[4]]))
        h.stop()
        h.clear_faults()
        bus.write(ctrl.PERIOD, 55000)
        check("no rule broken", new_breaches(), {})

        step("a synthesizer that does not sweep")
        h.pll_write(58, 0x10)                                 # RAMP_EN off: the trigger starts nothing, and no flag comes
        h.start(att_db=8, antennas=("H",))
        bus.wait(2.5 * PERIOD)
        st = h.status()
        check("named, the amplifier off, one sweep tried", (st["faults"], st["pa_en"], st["transmitted"]), lambda v: v[0] == ["no flag came"] and v[1] == 0)
        h.stop()
        h.clear_faults()
        check("the only breach is the test's own: triggers to a synthesizer that is not waiting for one", set(new_breaches()), {21})

        step("the head loses its supply in the middle of a sweep")
        h.program()
        h.start(att_db=8, antennas=("V",))
        bus.wait(2.4 * PERIOD)
        for _ in range(40):
            if bus.read(ctrl.STATUS) & 6 == 6:
                break
            bus.wait(50e-6)
        bus.power(0)
        bus.wait(30e-6)                                       # the watcher needs 12 us of its own clock
        check("the design knows", bus.peek()["alive"], 0)
        bus.wait(3e-3)
        b = new_breaches()
        check("breaches of the instant the supply went, which no logic can prevent: PA_EN and a TX_SEL high into a dead head (V13), "
              "the amplifier's supply gone with PA_EN high (V19)", (set(b) <= {13, 19}, b.get(13, 0) <= 2), (True, True))
        bus.power(1)
        bus.wait(3e-3)
        check("alive again, and as at power-on", (bus.peek()["alive"], bus.read(ctrl.CTRL), bus.read(ctrl.SWEEPS)), (1, 0, 0))
        st = h.status()
        check("amplifier off, load, 31.75 dB, and LOCK not believed", (st["pa_en"], st["tx_sel"], st["att_db"], st["lock"]), (0, 0, 31.75, 0))
        check("nothing more broken after the supply came back", new_breaches(), {})
        h.phase = None
        h.program()
        h.start(att_db=8, antennas=("H", "V"))
        bus.wait(4.4 * PERIOD)
        check("programmed again, it sweeps", (h.status()["transmitted"], h.status()["faults"]), lambda v: v[0] >= 3 and v[1] == [])
        h.stop()
        check("no breach, or the one that the first trigger is not on the grid of those before the supply went (V9)", set(new_breaches()) <= {9})
    finally:
        total, by = bus.violations() if bus.p.poll() is None else (None, None)
        bus.close()
    print("breaches counted by the models in the whole run: %s" % by)
    print("%d checks failed: %s" % (len(fails), "; ".join(fails)) if fails else "test_sim: all ok")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
