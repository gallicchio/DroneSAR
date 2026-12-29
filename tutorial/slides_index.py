#!/usr/bin/env python3
"""docs/SLIDES.md: every picture and film of the three tutorials with the one thing it is there to say, for somebody who builds a talk from them.

    python3 tutorial/slides_index.py          writes the page; ends with an error if a file it names is missing (1 s)

A picture's row is written here, by hand; its sizes and which forms of it exist (PNG, SVG, MP4) are read from the folders."""
import os
import re
import subprocess
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
# (file under docs/images without its ending, what it says)
TALK = [
    "**A path through them for a first talk of half an hour**, by the names in the tables below: `three` (what this has to do with your own instruments: shown quickly here, and once more at the end, when its words have been explained), `hero` (what it makes), `whole` (one sweep through the whole radar),",
    "`air`, `first`, `mixer`, `delay`, `chord`, `arrow` (the ideas in the order the signal meets them), `phase`, `walk`, `pair`, `slits` (the sum that makes the picture), `twice` (the same sum as in a sweep) and `voxels` (sixteen flights, one above the other, give height), `selfcal` (the path, found in the echoes),",
    "`five` (what the method asks, and which part of the board answers), `lock`, `bits`, `packet`, `fold`, `twin` (the whole chain on a model: it works on paper), `journey`, `line_wave` and `walk_in` (the same as copper), `pod_front` (the thing itself).",
    "For a short one: `hero`, `delay`, `phase`, `walk`, `slits`, `selfcal`, `five`, `journey`, `pod_front`. The rest are for the questions afterwards, and [the likeliest questions have answers](QUESTIONS.md). Some tell one thing twice, once as a film and once as a still: show `journey` or else `tour` and `path`, `ring` or else `cans`, `back` or else `opening`. The levels are all drawn for 100 mW; only `heat` speaks of 250.",
    "**For an audience that builds receivers and qubit readouts rather than radars**, the electronics by itself, each a thing that any such board meets: `three` (the same blocks in three instruments), `first` (amplify first), `arms` and `wander` (one oscillator in both arms: its noise cancels), `lock` (an oscillator held to a clock), "
    "`fold` (filter, then sample), `sum` (averaging arrows and averaging powers), `streak` and `strangers` (interference, found and taken out), `line_wave`, `back` and `load` (what copper does at 5.8 GHz), `ring` and `threshold` (a shield is a cavity, and an amplifier in a cavity is a laser's recipe), `walk_in` (all of it at once, on the real copper), `gates` (a program draws the board, and the main checks have first caught planted faults)."]
PARTS = [
    ("1. The method: how a flight becomes an image", "README.md#how-a-flight-becomes-an-image", [
        ("sar/hero", "The whole idea in ten seconds: fly 40 m past a farm, and the picture sharpens as the echoes are added with their phases."),
        ("sar/patch", "An antenna patch is a resonator that leaks: the field under two patches through one period, solved from the panel's own copper."),
        ("sar/leaving", "The wave leaves the panel as a broad beam, for H and for V. The antenna alone cannot tell one direction from another; the flight will."),
        ("sar/bounce", "Why anything comes back: smooth ground sends the wave onward, rough ground scatters a little home, a wall on the ground sends much."),
        ("sar/echo", "One sweep over the farm: the echoes return in the order of their distances, 2 \u00b5s for 300 m."),
        ("sar/sweep", "The trick of a sweeping radar: multiply the echo by what is being sent, and delay becomes pitch. An FFT then sorts by distance, to 0.57 m."),
        ("sar/phase", "Fly past one reflector: the echo's size hardly notices, and its phase turns four times. The direction is in the phase."),
        ("sar/matrix", "What the recorder holds after a flight: stripes by distance, and in their phase the place along the track."),
        ("sar/walk", "Feynman's arrows: undo the phase that a guessed spot would have made, and lay the echoes head to tail. For the right spot they run straight; for a wrong one they curl up."),
        ("sar/pair", "Two reflectors at the same distance, 5 m apart along the track: one peak in every sweep, and two in the sum. Turned back for the place of one, its arrows line up and the other's curl up."),
        ("sar/slits", "For everyone who knows Young's two slits: one place on the track lights a broad patch, two give stripes, forty a grating, and with the gaps filled one stripe is left. Why the flight must be long, and why echoes must be taken close together."),
        ("sar/twice", "The hinge between the two halves of the method: a sweep of 265 MHz makes the picture sharp in distance and a flight of 40 m makes it sharp along the track, by one and the same sum of turned arrows. Show it after `slits`, or when somebody asks why the resolution has two formulas."),
        ("sar/selfcal", "The drone's path, found in the echoes. A satellite receiver's error bends one reflector's row of arrows and smears its spot; read off the brightest echoes and taken away, the row straightens. For radio astronomers: self-calibration."),
        ("sar/tracks", "The same echoes focused with three beliefs about the path, before and after self-calibration: the line the drone was told to fly, a satellite receiver alone, a receiver with its base station and the motion sensor."),
        ("sar/rings", "The same as a picture: each sweep paints rings on the ground, and the rings agree only where something stands."),
        ("sar/compare", "The same samples added without phase, with phase, and with the track wrong by 1 cm: why the drone's place must be known to millimetres."),
        ("sar/pol_turns", "Two polarizations are sent by turns, and both receivers always listen: four images from one flight."),
        ("sar/pol_kinds", "What four kinds of things do to H and to V: three plates send both back alike, two turn one over, the same two at 45\u00b0 exchange them, a twig answers only along itself."),
        ("sar/pol_images", "The farm in HH, VV and HV, and their sums and differences as colours: the image now says what kind of thing reflects, not only how strongly."),
        ("sar/layover", "One pass gives a flat picture: a high thing near by and a low thing further off are the same to it. The barn's eave lands in front of its own wall."),
        ("sar/fringes", "Fly the line again 2.4 m higher: the phase between the two images draws height as rings, one turn for each 3.2 m."),
        ("sar/voxels", "Sixteen passes are a synthetic antenna 9 m high: the same sum once more, upward, and the farm in three dimensions."),
    ]),
    ("From the method to the board, on one page", "README.md#three-tutorials", [
        ("board/five", "Five things the method asks, the block that answers each, and where that block stands on the board. The hinge of the talk."),
    ]),
    ("2a. The circuit's eight ideas in films, for a first meeting", "README.md#the-ideas-before-any-detail", [
        ("circuit/whole", "The one to show first: one sweep followed through the whole radar in thirteen steps, from the clock's tick to the picture of the ground, with what the signal is and how large at each."),
        ("circuit/air", "Idea 1. The air is a delay line: a piece of the sweep keeps its frequency while the oscillator climbs on, and it spreads twice on the way."),
        ("circuit/first", "Idea 2. Amplify first: every stage adds noise, and behind gain it hardly shows. With the amplifier first the receiver loses 2.9 dB of the gap between echo and noise; without it, 17.5."),
        ("circuit/mixer", "Idea 3. A mixer multiplies, and the product of two tones holds their difference: 5.8 GHz comes down to half a megahertz."),
        ("circuit/delay", "Idea 4. One distance, one pitch: move the reflector away and its tone climbs, while the transmitter's own tone stays where it is, under the filter."),
        ("circuit/arrow", "Idea 5. Mixed twice, an echo becomes an arrow: its length is the echo's strength, its angle the phase, its rate of turning the distance."),
        ("circuit/lock", "Idea 6. A phase-locked loop: count the oscillator's waves against a clock and correct; step the count, and that is the sweep."),
        ("circuit/bits", "Idea 7. From volts to numbers: sample, filter, and keep the one measurement in fifteen that says it all."),
        ("circuit/packet", "Idea 7, and then: what goes down the wire. Four numbers at every instant, 160 instants to a packet, and a head that says which sweep, when, and which antenna. A lost packet is a known gap."),
        ("circuit/fold", "Idea 7, why the filter comes first: 47 MHz and 3 MHz give the same measurements, like a coach wheel in a film."),
        ("circuit/chord", "Idea 8. A chord taken apart: a Fourier transform turns the sum of many tones into a list of distances, in cells of 0.57 m that the sweep's width sets."),
    ]),
    ("2b. The circuit as a design: how the method becomes electronics", "README.md#the-same-as-a-design", [
        ("circuit/wander", "For the picture of the two arms, as a film: an oscillator's wandering phase, the same wander a delay ago, and their difference. After the leakage's 5 ns nearly nothing is left (30 dB down at 1 MHz); after an echo's 2 microseconds, all of it."),
        ("circuit/chain", "The whole radar on one page: one oscillator feeds the transmitter and both mixers; two receivers, each I and Q; one clock."),
        ("circuit/loop", "The sweep is a straight line because a loop holds it to the clock, not because the oscillator is straight."),
        ("circuit/levels", "A ladder of powers: 1.6 mW becomes 100 mW on the way out, and 0.13 pW becomes 2 mV on the way back, with the leakage 62 dB over the echo in the same chain."),
        ("circuit/band", "The radar hears its own transmitter 62 dB louder than the echo, but at a pitch 400 times lower: a filter that sorts by pitch has sorted by distance."),
        ("circuit/arms", "The radar is an interferometer with unequal arms and one oscillator: its phase noise cancels on the short arm, and that sets how good the antennas' isolation must be."),
        ("circuit/timing", "One 50 MHz clock steps the sweep, takes the samples and stamps the time, so phase can be compared from sweep to sweep."),
        ("circuit/thin", "The FPGA keeps the one band that can hold an echo: 350 MB/s become 25.7."),
    ]),
    ("2c. The whole chain, tried on a model before it is built", "README.md#8-the-whole-chain-tried-before-it-is-built", [
        ("twin", "The first tutorial's farm through a model of the circuit as designed, read back from the recorder's own file: the same image. And why: one sweep at the converter on one axis, with the leakage, the filters, the echoes and the noise each in its place."),
        ("circuit/sum", "Why an echo under the noise in every sample is still seen: added in step, echoes grow as N and noise as the square root of N. 12 million samples, 71 dB; the same data averaged as powers, as a radiometer would, shows a bump of 0.9 %, lost in the scatter of 1.7 %."),
        ("circuit/streak", "Interference in six steps, for a first meeting: the sweep crosses a Wi-Fi channel, the short streak lies over every distance, the next sweep gives it away, a hole is no better, and filling the hole brings the weak echoes back."),
        ("circuit/strangers", "The same with a whole flight. Every line is one sweep with the ground taken away, and what is left are bursts of Wi-Fi and clocks. Cutting them out makes the picture far worse, because a sweep with holes smears; working out what the ground would have said there brings it back."),
        ("twin_cases", "The same farm eight ways: at 300 m and at 1 km, with 100 and 250 mW, with 57 dB between the panels as computed and with only 45: if they leak, more power buys little."),
    ]),
    ("3. The board: how the circuit becomes copper", "README.md#how-the-board-is-made-for-it", [
        ("board/tour", "The board is the block diagram bent once round, with seven reasons for where things stand."),
        ("board/journey", "Follow one sweep round the board's own copper: the clock, the sweep out and across, a sample along the back, the echoes in, the tones away to the digitizer."),
        ("board/line_wave", "What a 50 ohm line is, for a first meeting: a wave runs along a strip over a ground, and where the shape changes part of it turns back. A pad turns back 6 %; with the ground cut away under it, 0.2 %."),
        ("board/back", "For a first meeting with a ground plane: the current comes back through the plane, spread wide at 100 Hz and as a stripe under the line from a few MHz up. A slot under the line makes it go round: 0.23 nH for 2.8 mm, 1.1 nH for a notch from the edge."),
        ("board/path", "Every block of the diagram, where it stands: to put beside the circuit's page."),
        ("board/line", "A 50 \u03a9 line is a strip 0.32 mm wide over a ground 0.2 mm below; the wave travels in the glass between."),
        ("board/load", "Where a line ends: at 5.8 GHz two resistors that make 50 ohms send half of the power back, and a ladder of five does not."),
        ("board/ring", "Why three small shields and not one lid: a lid makes a box, a box rings, and one over everything would carry the transmitter's leak to the receivers."),
        ("board/threshold", "For quantum physicists above all: an amplifier in a box that rings is a laser's recipe. What is left of a wave after each trip round, for this board's amplifier under its lid: two thirds between matched ends, one and a half times as much in the cold, and more still once the filter behind the amplifier sends its part back: past the threshold it grows. Nearly nothing is left once there is absorber."),
        ("board/walk_in", "An echo walks in: its wave on the board's own copper, solved in 3D, through the filter, the first amplifier and the balun to the mixer. For a first meeting with what each part does, and with a signal that is a wave."),
        ("board/opening", "Where a part sits in a line, the ground under it is cut away: 0.3 dB of every echo won back, found by a 3D field solve."),
        ("board/cans", "A shield is a cavity: three small ones, each too small to resonate in the band, and not one large one."),
        ("board/heat", "8.4 W on a board the size of a playing card: an aluminium plate on the back keeps the amplifier 26 \u00b0C cooler."),
        ("board/gates", "Nobody drew the board: Python writes it, checks stand under every step, and the main ones have first caught planted faults."),
    ]),
    ("For an audience that builds instruments", "docs/XBAND.md#the-coupon", [
        ("xband/coupon", "What you cannot know, arrange to cancel: the same jacks on two lengths of one line, and a matrix undone with another leaves the line alone. The same sum takes the wiring out of a cryostat."),
    ]),
    ("For an audience of radio astronomers or quantum physicists", "README.md#for-radio-astronomers-and-for-quantum-physicists", [
        ("circuit/three", "One circuit, three instruments: this radar, a radio telescope of many dishes and the readout of a superconducting qubit are the same blocks in the same order. To open with, or to end on."),
    ]),
    ("The thing itself, rendered from its own files", "README.md#the-radar-as-a-thing", [
        ("head_3d", "The RF head, DroneSAR-C: 100 by 58 mm, six layers, 339 parts."),
        ("head_front", "Its front, the shield frames left off."),
        ("head_back", "Its back: ground, and the connector to the digitizer."),
        ("stack_above", "The head on the digitizer on a Raspberry Pi 5."),
        ("stack_apart", "The same drawn apart, seen from underneath, with the heat plate between."),
        ("pod_front", "The pod: the boards between two antenna panels, one to send and one to receive."),
        ("pod_back", "The pod from behind."),
        ("panel_front", "One antenna panel drawn apart: four patches, and the slots that feed them."),
        ("panel_back", "The panel from behind: one network of lines for each polarization."),
        ("pod_flying", "Under a hexacopter that flies sideways, the beams in blue (a sketch)."),
        ("pod_x6_front", "Under the battery of the first aircraft, hung from its two rails."),
    ]),
    ("The schematics, sheet by sheet", "README.md#a-look-inside", [("sheets/" + n, None) for n in
     ("c_root c_guide c_synthesizer c_oscillator c_transmitter c_receiver_1 c_baseband_1 c_calibration c_connector c_power "
      "d_root d_guide d_battery d_supplies d_clock d_head d_receiver_1 d_fpga d_fpga_supply d_ethernet d_navigation d_usb d_monitor").split()]),
]


def sheet_says(name):
    """What a sheet says of itself: the line at its top, read from the KiCad file."""
    board, sheet = name.split("_", 1)
    folder, whole = {"c": ("head", "DroneSAR-C"), "d": ("digitizer", "DroneSAR-D")}[board]
    text = open(os.path.join(ROOT, folder, "hardware", (whole if sheet == "root" else sheet) + ".kicad_sch"), encoding="utf-8").read()
    texts = re.findall(r'\(text "((?:[^"\\]|\\.)*)"\s*\(exclude_from_sim no\)\s*\(at ([\d.]+) ([\d.]+)', text)
    line = min((float(y), words) for words, x, y in texts if abs(float(x) - 20.32) < 0.01)[1]            # the uppermost at the left margin
    return "%s. %s" % ({"c": "Head", "d": "Digitizer"}[board], line)


def seconds(name):
    """How long a film runs."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(DOCS, "slides", name + ".mp4")], capture_output=True, text=True, check=True)
    return float(r.stdout)


def size(path):
    with Image.open(path) as im:
        return "%d \u00d7 %d" % im.size


def main():
    out = ["# Slides", "",
           "Every picture and film of [the three tutorials](../README.md#three-tutorials), with the one thing each is there to say. They are made to stand alone on a slide: each carries its own",
           "headline, and the small print in a corner says what kind of number it shows. **Nothing here is measured**: no board is built yet, and every figure is computed from the design's own scripts.", "",
           "| form | where | for |", "|---|---|---|",
           "| PNG, 2560 pixels wide (films' stills smaller) | `docs/images/` | any slide; click a picture below for the full size |",
           "| SVG, letters as outlines | `docs/slides/` | diagrams and charts on a large screen or in print, sharp at any size |",
           "| MP4 | `docs/slides/` | the animations, at twice the page's size, the last frame held for two seconds; each caption stands long enough to be read |",
           "| GIF | `docs/images/sar/`, `circuit/` and `board/` | the same animations as the page shows them, where a film cannot be played |", "",
           "The page of the tutorials weighs about 100 MB, most of it films: for a talk take a clone of the repository along, not the browser.", "",
           "`python3 tutorial/make.py` makes all of them again from the design (5 to 15 minutes); `python3 tutorial/slides_index.py` writes this page.", "",]
    long, short = (re.findall(r"`(\w+)`", t) for t in (" ".join(TALK[:3]), TALK[3]))
    build = re.findall(r"`(\w+)`", TALK[4])
    path = long + short + build
    known = {os.path.basename(n) for _, _, rows in PARTS for n, _ in rows}
    minutes = lambda q: sum(seconds(n) for n in q if os.path.exists(os.path.join(DOCS, "slides", n + ".mp4"))) / 60       # noqa: E731
    out += [" ".join(TALK[:4]) + " The films of the long path run %.0f minutes together, those of the short one %.0f." % (minutes(long), minutes(short)), "",
            TALK[4] + " Its films run %.0f minutes." % minutes(build), ""]
    missing = [n + " (in the path for a talk)" for n in path if n not in known]
    for title, link, rows in PARTS:
        out += ["## %s" % title, "", "*The words for these are in [the page](../%s).*" % link, "", "| | says | files |", "|---|---|---|"]
        for name, says in rows:
            base = os.path.basename(name)
            says = says or sheet_says(base)
            still = next((p for p in ("slides/%s.png" % base, "images/%s.png" % name) if os.path.exists(os.path.join(DOCS, p))), None)
            gif = "images/%s.gif" % name if os.path.exists(os.path.join(DOCS, "images", name + ".gif")) else None
            show = gif or still
            if show is None:
                missing.append(name)
                continue
            files = []
            if still:
                files.append("[PNG](%s) %s" % (still, size(os.path.join(DOCS, still))))
            if os.path.exists(os.path.join(DOCS, "slides", base + ".svg")):
                files.append("[SVG](slides/%s.svg)" % base)
            if os.path.exists(os.path.join(DOCS, "slides", base + ".mp4")):
                files.append("[MP4](slides/%s.mp4) %.0f s" % (base, seconds(base)))
            if gif:
                files.append("[GIF](%s) %s" % (gif, size(os.path.join(DOCS, gif))))
            out.append('| <a href="%s"><img src="%s" width="300"></a> | %s | %s |' % (still or show, show, says, "<br>".join(files)))
        out.append("")
    open(os.path.join(DOCS, "SLIDES.md"), "w", encoding="utf-8").write("\n".join(out))
    print("docs/SLIDES.md: %d pictures" % sum(len(r) for _, _, r in PARTS))
    if missing:
        print("MISSING: " + ", ".join(missing))
    bases = [os.path.basename(n) for _, _, rows in PARTS for n, _ in rows]
    twice = sorted({b for b in bases if bases.count(b) > 1})              # docs/slides is one folder: the second of two would have written over the first one's film
    if twice:
        print("ONE NAME FOR TWO PICTURES: " + ", ".join(twice))
    return 1 if missing or twice else 0


if __name__ == "__main__":
    sys.exit(main())
