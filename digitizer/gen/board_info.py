"""The digitizer's identity and paths, in one place, with the names head/gen/board_info.py gives them: the head's drawing and layout code reads
`board_info`, so whatever imports this one first uses that code for this board."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # digitizer/
REPO = os.path.dirname(ROOT)
TOOLS = os.path.join(REPO, "tools")
HEAD_GEN = os.path.join(REPO, "head", "gen")
NAME = "DroneSAR-D"
TITLE = "DroneSAR-D"
TAGLINE = "Digitizer of a drone synthetic aperture radar: four channels, 14 bits, 50 MS/s, ECP5, gigabit Ethernet"
REV = "A"
DATE = "2026-12-28"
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
