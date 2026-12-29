"""Plants faults in the standing carrier of head_ctrl.v and sees that tb_key.v finds each: python3 gateware/test/prove_key.py (half a minute, side by side)"""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

GW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RTL = open(os.path.join(GW, "rtl", "head_ctrl.v")).read()
PLANTED = [
    ("the limit does not hold for a carrier", None, ": att_eff;      // where", ": att;      // where"),
    ("the load's own limit is forgotten", None, "(key_ant == 2'b00 && att_eff < att_load) ? att_load : att_eff;", "att_eff;"),
    ("LOCK does not take a standing carrier off at once", None, "wire kill = (ramp_flag | holding) & ~lock;", "wire kill = ramp_flag & ~lock;"),
    ("half-decibel steps", None, "key_att <= (att_now > att_key) ? att_now - 7'd1 : att_now + 7'd1;\n                        spi_word <= att_word((att_now > att_key) ? att_now - 7'd1 : att_now + 7'd1);",
     "key_att <= (att_now > att_key) ? att_now - 7'd2 : att_now + 7'd1;\n                        spi_word <= att_word((att_now > att_key) ? att_now - 7'd2 : att_now + 7'd1);"),
    ("words as fast as the wires allow", None, "spi_start <= 1'b1; key_div <= KEY_STEP;", "spi_start <= 1'b1; key_div <= 11'd0;"),
    ("the switch may move again at once", None, "sel_hold <= US; sel_gap <= KEY_STEP;", "sel_hold <= US; sel_gap <= 11'd0;"),
    ("the amplifier goes off without the walk home", None, "end else if (key_left == 0) begin holding <= 1'b0; cnt <= QUIET; state <= P_BLANK_WAIT; end", "end\n                    if (key_left == 0) begin holding <= 1'b0; cnt <= QUIET; state <= P_BLANK_WAIT; end"),
    ("the spare throw is allowed", None, "bus_wdata[15:14] == 2'b11 || spi_busy", "spi_busy"),
    ("any word is a key", None, "if (bus_wdata[31:16] != KEY_KEY || running", "if (running"),
    ("a carrier while sweeps run", None, "KEY_KEY || running || run || fault != 0", "KEY_KEY || fault != 0"),
    ("a carrier without LOCK", None, "fault != 0 || !lock_ok || bus_wdata[15:14]", "fault != 0 || bus_wdata[15:14]"),
    ("CTRL does not end it", None, "                else key_left <= 24'd0;\n", ""),
    ("a sweep under a carrier goes unseen", None, "if (flag_s) begin fault[2] <= 1'b1; holding", "if (1'b0) begin fault[2] <= 1'b1; holding"),
    ("the time does not run", None, "key_left <= key_left - 24'd1;", "key_left <= key_left;"),
]


def run(name, text):
    with tempfile.TemporaryDirectory() as d:
        v = os.path.join(d, "head_ctrl.v"); open(v, "w").write(text)
        c = subprocess.run(["iverilog", "-g2005", "-o", os.path.join(d, "t"), os.path.join(GW, "test", "tb_key.v"), os.path.join(GW, "rtl", "head_spi.v"), v], capture_output=True, text=True)
        if c.returncode:
            return name, "does not compile: " + c.stderr[:300]
        try:
            return name, subprocess.run(["nice", "-n", "15", "vvp", "-n", os.path.join(d, "t")], capture_output=True, text=True, timeout=400).stdout
        except subprocess.TimeoutExpired:
            return name, "FAIL it never ended"


def main():
    jobs = [("nothing planted", RTL)]
    for name, _, a, b in PLANTED:
        if RTL.count(a) != 1:
            print("cannot plant %r: its text stands %d times" % (name, RTL.count(a))); return 1
        jobs.append((name, RTL.replace(a, b)))
    bad = 0
    with ThreadPoolExecutor(8) as ex:
        for name, out in ex.map(lambda j: run(*j), jobs):
            clean, first = "all ok" in out, next((l for l in out.splitlines() if l.startswith("FAIL")), out[-200:])
            good = clean if name == "nothing planted" else (not clean and "FAIL" in out)
            bad += not good
            print("%-5s %-52s %s" % ("ok" if good else "BAD", name, "passes" if clean else first[:100]))
    print("prove_key: all ok, %d planted faults found" % len(PLANTED) if not bad else "prove_key: %d wrong" % bad)
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
