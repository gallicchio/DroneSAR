# The host's side of the head

`dronesar_head/lmx2491.py` turns a sweep's description into the synthesizer's registers and finds the start frequencies that keep
its boundary spurs still; `dronesar_head/ctrl.py` drives the controller in [`../gateware/`](../gateware/README.md) over a serial
port. Python's standard library and, for a real port, pyserial. The tests are in `test/`; `../gateware/run_tests.sh` runs them
with the gateware's own. Simulated, never yet run with a board.
