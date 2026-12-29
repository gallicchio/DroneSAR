#!/usr/bin/env python3
"""Everything the three tutorials in README.md show, made again in order: python3 tutorial/make.py [from=STEP]  (5 to 15 minutes on 6 threads; tutorial/build, docs/images/sar,
docs/images/circuit, docs/images/board, and the films and SVGs in docs/slides). Steps: test farm passes waves stills phase figures pol height field circuit pair track film copper board journey layout numbers slides.
TUTORIAL_K=1 in the environment: every picture at half the pixels, for a quick look (the pages' pictures are made at 2).

Not made here, because it takes half an hour: the antenna panel's near field (tutorial/panel_field.py H, with the openEMS environment). Without it, or without
antenna/sim/out/p_q_*_box.npz (antenna/sim/solve_panel.py), the two pictures of step 1 are left as they are. The drone and the panel are mech/build's: run mech/build.py first."""
import os
import subprocess
import sys
import time

import radar as R

ROOT = os.path.dirname(R.HERE)
have = lambda *p: os.path.exists(os.path.join(ROOT, *p))    # noqa: E731
field = have("tutorial", "build", "panel_H.npz") and have("antenna", "sim", "out", "p_q_H_box.npz")
STEPS = [("test", "radar.py test"), ("farm", "radar.py"), ("passes", "radar.py passes"), ("waves", "bounce.py smooth_H rough_H wall_H wall_V"), ("stills", "stills.py"), ("phase", "fig_phase.py"),
         ("figures", "fig_waves.py"), ("pol", "fig_pol.py"), ("height", "fig_height.py"), ("field", "fig_field.py" if field else ""),
         ("circuit", "fig_circuit.py"), ("pair", "anim_method.py"), ("track", "fig_track.py"), ("strangers", "fig_strangers.py"), ("film", "anim_circuit.py"), ("copper", "$EM board_shapes.py"), ("board", "fig_board.py"), ("return", "return_current.py"), ("field", "$EM echo_field.py"), ("journey", "anim_board.py"), ("layout", "fig_layout.py"), ("numbers", "check_numbers.py"), ("slides", "slides_index.py")]
EM = os.path.expanduser(os.environ.get("EM_PYTHON") or "~/.local/micromamba/envs/em/bin/python")      # numpy and shapely, for the step that reads the board's copper


def main(argv):
    first = next((a[5:] for a in argv if a.startswith("from=")), STEPS[0][0])
    names = [n for n, _ in STEPS]
    for name, cmd in STEPS[names.index(first):]:
        if not cmd:
            print("== %s: left out, no solved field here" % name)
            continue
        t = time.time()
        print("== " + cmd.replace("$EM ", ""), flush=True)
        python, cmd = (EM, cmd[4:]) if cmd.startswith("$EM ") else (sys.executable, cmd)
        if subprocess.run(["nice", "-n", "12", python, os.path.join(R.HERE, cmd.split()[0])] + cmd.split()[1:], cwd=ROOT).returncode:
            raise SystemExit("stopped at %s" % name)
        print("   %.0f s" % (time.time() - t), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
