"""A test bench built with Verilator: many times faster than iverilog, and blind to unknown and floating values. What it cannot take is changed in copies:

- "always @(a or b) ..." it takes for combinational logic, whatever the body does; "initial forever @(a or b) ..." waits for a change, as Icarus does with both. Found on
  2026-12-25: the synthesizer's model never woke at its trigger, and counters of the pins' timing faults stayed at zero because they were never asked;
- a question whether a pin floats (none does in these benches), and a function that returns "floating", which it takes for a zero that drives."""
import os
import re
import subprocess


def _head(s):
    return re.sub(r"\((\w+(?:\[\d\])?)\s*=== 1'bz\) \? 1'b0 : ", "", s).replace("assign (weak1, weak0) trig1_pin", "assign trig1_pin")


def _lmx(s):
    s = re.sub(r"assign (TRIG2|MOD|MUXout)(\s*)= pin_drive\(pwr, (r3\d)\[2:0\], (sigv\[mux_\w\w\])\);",
               r"assign \1 = (pwr && (\3[2:0] == 3'd2 || \3[2:0] == 3'd6 || \3[2:0] == 3'd4)) ? ((\3[2:0] == 3'd4) ? 1'b0 : \4 ^ (\3[2:0] == 3'd6)) : 1'bz;", s)
    return re.sub(r"assign TRIG1 .*\n", "\n", s)                               # the trigger pin is only an input here


FIT = {"head_model.v": _head, "lmx2491_model.v": _lmx}


def build(top, bench, design, tag, root):
    """bench: files that only play the world (copies are fitted); design: files that become hardware (taken as they are). Returns the program."""
    d = "%s/build/%s_vl" % (root, tag)
    os.makedirs(d, exist_ok=True)
    src = []
    for f in bench:
        s = FIT.get(os.path.basename(f), lambda s: s)(open(f).read())
        s = re.sub(r"\balways @\((?![^)]*edge)([^)*]+)\)", r"initial forever @(\1)", s)
        if s.count("=== 1'bz") + s.count("= pin_drive("):
            raise SystemExit("%s has changed: fit its copy for Verilator again" % f)
        p = "%s/%s" % (d, os.path.basename(f))
        if not os.path.exists(p) or open(p).read() != s:
            open(p, "w").write(s)
        src.append(p)
    r = subprocess.run(["nice", "-n", "15", "verilator", "--binary", "--timing", "-O3", "-j", "6", "-MAKEFLAGS", "OPT_FAST=-O3 OPT_GLOBAL=-O2", "-I%s/rtl" % root, "-Wno-lint", "-Wno-style",
                        "-Wno-MULTIDRIVEN", "-Wno-ZERODLY", "--top-module", top, "-Mdir", d, "-o", "V"] + src + design, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-3000:])
    return d + "/V"
