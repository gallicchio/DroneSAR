"""The board's identity and paths, in one place: the title blocks, the silkscreen, the checks and the release read it."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # head/
REPO = os.path.dirname(ROOT)
TOOLS = os.path.join(REPO, "tools")
NAME = "DroneSAR-C"
TITLE = "DroneSAR-C"
TAGLINE = "RF head of a drone synthetic aperture radar: 5655 to 5920 MHz, one transmitter (H or V), two I/Q receivers"
REV = "A"
DATE = "2026-12-30"
AUTHORS = "Jason Gallicchio and Claude"
DESIGNER = "Jason Gallicchio"
URL = "github.com/gallicchio/DroneSAR"
LICENCE = "Hardware CERN-OHL-P-2.0, software MIT"
HW = os.path.join(ROOT, "hardware")
PCB = os.path.join(HW, NAME + ".kicad_pcb")
SCH = os.path.join(HW, NAME + ".kicad_sch")
CHECKS = os.path.join(HW, "checks")
NETLIST = os.path.join(CHECKS, "netlist.net")     # KiCad's netlist of the drawn schematic (gen/draw.py)
RELEASE = os.path.join(ROOT, "mfg", "release")

import stack as _ST                                                     # noqa: E402
STACKUP = _ST.NAME
