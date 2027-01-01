# AGENTS.md: notes for coding agents working on DroneSAR

DroneSAR is a synthetic aperture radar for a small drone, built to be taught from: a C-band
(5650 to 5925 MHz) FMCW radar as two boards, an RF head (DroneSAR-C) and a digitizer
(DroneSAR-D), with a Raspberry Pi as recorder. It follows Henrik Forstén's drone SAR in
outline and is a new, open design.

**The RF head (DroneSAR-C) has a checked circuit, a drawn schematic and a routed board that passes every gate (2026-12-24).**
Its parts are chosen, their data sheets read, stock and price surveyed; the release files are generated. Nothing is ordered, built or
measured. **A review from first principles (2026-12-24, [`docs/reviews/`](docs/reviews/2026-12-24-first-principles.md)) found the
architecture sound and four things taken from Forstén without a reason of our own: the amplifier's class, the flying site's Wi-Fi, the
antenna figures and the synthesizer's boundary spurs.** Jason's answers (Prompt 7, the same day): the amplifier stays unless a better
one is in stock at the build, and is marked for a rev B; power comes in on one XT60 from a 4S to 6S battery, so the head's V12 pin now
takes 10.5 to 26 V. **Begun that day: our own antennas (`docs/ANTENNA.md`)
and an X-band head (`docs/XBAND.md`: a plan and candidate parts, no schematic; since 2026-12-29 a trial panel and a coupon of its board material, both with order files).** Jason in Prompt 8: the panel is 2 by 2 on RO4350B; the
X-band receiver chip is taken without an evaluation board; **the 8720ES network analyzer (to 20 GHz) is Jason's until May 2027**, so the
X-band panel and a coupon of that head's stack-up come before its schematic. Its amplifier's data sheet is read (it needs -5 V and an order of supplies); a shared FieldFox to 26.5 GHz may be used for bring-up. **A controller for the head and its host software are written and simulated against models of the head's chips (2026-12-24,
[`gateware/`](gateware/README.md)); on 2026-12-25 the controller ran in a real FPGA without a head and passed (`firmware/test/try_board.py`); it has never met a head.** **How much power a board may send is a number of its own in that controller (2026-12-28): a register with a key, 14 dB down after every reset (`gateware/README.md`).** **An outside review of the head by Kimi K3.1 Pro (2026-12-24,
[`design_reviews/`](design_reviews/README.md)) said "do not order as it is" on four findings; each is answered there, three by proof, rule
or check and none by a changed part. Jason's answer to the one choice it left (Prompt 12): the five lines that must stay low while the head has no power are kept
low by rule, in the controller's logic; a buffer on the head is marked for a rev B.** **The order's own files were then read by two reviewers who had nothing
else (Kimi again, and Claude Opus): both found a regulator a quarter turn off its pads in the placement file. It is mended, with ten more findings, and the head
is ready to submit: what is Jason's to do first is at the end of [`docs/reviews/2026-12-24-before-the-order.md`](docs/reviews/2026-12-24-before-the-order.md).
The four edge jacks are now soldered by hand, like the frames and the header. A walk of every signal path and every pin from the netlist, against the data
sheets' application circuits, found no wiring error and five rules that were missing (the amplifier never on the switch's spare throw; each board's power set
from its own measurement, since the amplifier's gain varies by 6.5 dB).** **A review by eye that evening found nothing that asks for a change of copper; what it found is in the bring-up and on the rev B list ([`design_reviews/`](design_reviews/README.md)).** **The digitizer (DroneSAR-D) has a checked circuit and a drawn schematic (2026-12-25:
13 sheets, KiCad's netlist the same as the model's), and a routed board that passes every gate (`digitizer/gen/`, [`docs/DIGITIZER.md`](docs/DIGITIZER.md)); drawing it found three faults that the
circuit's check had passed. **Two outside reviews (2026-12-25) found no wrong pin or net, and two supplies hanging on a strip and on one via, which every gate had passed: mended, and the gates that see such things are new. Its order files are generated and checked (`digitizer/mfg/`); nothing is ordered.** **Its gateware is written (2026-12-25): the core ran that evening on ECP5-2ADC-2DAC, 25.7 MB/s over real Ethernet with nothing dropped by the board, and
every part that only the digitizer has is simulated against models of its chips ([`gateware/README.md`](gateware/README.md#the-digitizers-gateware)).** The antenna panel has its two boards from a generator and is solved whole, and so is the pair as the pod holds it (`antenna/`,
[`antenna/PANEL_NUMBERS.md`](antenna/PANEL_NUMBERS.md)). The pod that carries everything is drawn and checked for clashes (`mech/`); nothing of it is made.** **A last review from the concept to the pads (2026-12-26, [`docs/reviews/2026-12-26-top-to-bottom.md`](docs/reviews/2026-12-26-top-to-bottom.md)) changed Q1, the 3.3 V plane and one track on the digitizer and laid ink on the head; both releases were made again. A second pass that night walked the head through the shared gates ([`head/docs/GATES.md`](head/docs/GATES.md)): 230 ground vias more, true dates on both boards, and `tools/gates.py`, which runs every gate.** **Every assumption was tried once more on 2026-12-28 and 29, by simulation only ([`docs/reviews/2026-12-29-assumptions.md`](docs/reviews/2026-12-29-assumptions.md) points at the reports): on the head R501, the lands of the harmonic filter and the dummy load changed and its release was made again; the pod's fence is taller, the antenna's patch board bare round its patches; five faults that would have spoiled the first recorded flight are mended.** **At noon on the 29th every comment on the sheets was held against circuit, boards and pages ([`docs/reviews/2026-12-29-comments.md`](docs/reviews/2026-12-29-comments.md)): no wrong pin or net; the head got 10 k at each transmit jack, a capacitor at the clock jack and room round its shield frames, and its release was made again.** **That evening (Prompt 41) what had been left for a second version was gone through before the order: the Ethernet chip's reset (R4037, C4031), an 85 V battery meter, a dummy load of half a watt, warnings on the head's top; both releases are new.** **On 2026-12-30 the receive jacks' ESD diode became Littelfuse's SP3522-01ETG on the same lands (3 of Infineon's were left): no copper moved, both releases made again.** **On 2026-12-31 the digitizer's FPGA became the LFE5U-45F on the same pads (Jason's wish): no copper moved; JLCPCB has none, so it is bought ahead, and the board with the 25F is the git tag `digitizer-25F`.** What it must do is in
`docs/HEAD_INTERFACE.md`. What Jason decided is in section 2 of
[`PLAN.md`](PLAN.md), what is open in section 14, what comes next in section 15. The first
session was planning by Claude Fable; the design is by Claude Opus, with Jason going through
each step himself.

## Read first

| file | what it is |
|---|---|
| [`PLAN.md`](PLAN.md) | The plan: decisions, architecture, numbers, stages, risks, open questions |
| [`docs/SYSTEM.md`](docs/SYSTEM.md) | The computed numbers and the choices they settled |
| [`docs/LAYOUT.md`](docs/LAYOUT.md) | The head's layout, choice by choice, with what checks it |
| [`docs/HEAD_INTERFACE.md`](docs/HEAD_INTERFACE.md) | What crosses between head and digitizer, pin by pin; the bench use |
| [`docs/DIGITIZER.md`](docs/DIGITIZER.md) | The second board: each choice with its trade-off, how its circuit was checked, the rules for its FPGA |
| [`gateware/README.md`](gateware/README.md) | The head's controller and the digitizer's gateware in Verilog, the host's drivers in Python, the models they are tested against, what a real board showed and what the tests found |
| [`docs/BRINGUP.md`](docs/BRINGUP.md) | The first head on the bench: ten steps, what each should show, what it means if it does not |
| [`docs/BRINGUP_DIGITIZER.md`](docs/BRINGUP_DIGITIZER.md) | The first digitizer on the bench: five ways to break it, eleven steps |
| [`docs/FIRST_FLIGHT.md`](docs/FIRST_FLIGHT.md) | From the finished bench to a picture on a map: what comes before anything radiates, six outings and why in that order, the commands on the aircraft and at the desk, what to look at if there is no picture |
| [`docs/MECHANICS.md`](docs/MECHANICS.md) | The pod: the three boards on each other, the head's heat plate, where the antenna panels stand, every lead, the weight, what is not known |
| [`docs/ANTENNA.md`](docs/ANTENNA.md) | The antennas: what is asked, how many patches, how they are fed, what the field solver says so far |
| [`docs/XBAND.md`](docs/XBAND.md) | The X-band head's plan: what changes at 10 GHz, which parts, what is not known. [`docs/reference/XBAND_PARTS.md`](docs/reference/XBAND_PARTS.md) and [`XBAND_RULES.md`](docs/reference/XBAND_RULES.md) are the surveys under it |
| [`head/docs/GATES.md`](head/docs/GATES.md), [`digitizer/docs/GATES.md`](digitizer/docs/GATES.md) | Each board against the shared guide's numbered gates, one by one: which script asks, or why it does not apply |
| [`docs/reviews/`](docs/reviews/) | What reviews found, and what was done about each. **[`2026-12-29-comments.md`](docs/reviews/2026-12-29-comments.md)**: the newest, every comment on the sheets against circuit, boards and pages. **[`2026-12-29-assumptions.md`](docs/reviews/2026-12-29-assumptions.md)**: with the reports on circuit, chain, field, antenna and tutorials under it. **[`2026-12-26-top-to-bottom.md`](docs/reviews/2026-12-26-top-to-bottom.md)**: the last one, both boards and the pod from the concept to the pads. **`2026-12-24-before-the-order.md`**: every gate with what it cannot see, the likeliest ways the first board fails, and the steps before paying |
| [`design_reviews/`](design_reviews/README.md) | Reviews by other models, each run alone in its own directory: the brief, how one is started and capped, what each found and what was done. [`2026-12-24_Claude-Fable_paths/PATHS.md`](design_reviews/2026-12-24_Claude-Fable_paths/PATHS.md): every signal path hop by hop and every pin, from the netlist |
| [`docs/PARTS.md`](docs/PARTS.md), [`docs/DATASHEETS.md`](docs/DATASHEETS.md) | Each part and why; what was read. [`head/docs/BOM.md`](head/docs/BOM.md) and [`digitizer/docs/BOM.md`](digitizer/docs/BOM.md) are the priced lists |
| [`docs/reference/FORSTEN_BLOG.md`](docs/reference/FORSTEN_BLOG.md) | His 14 radar posts, digested: what he built, measured and got wrong; and the parts his schematic names |
| [`docs/reference/PRIOR_ART.md`](docs/reference/PRIOR_ART.md) | Other drone SARs, software, data and courses, each marked with how far it was checked |
| [`docs/reference/REGULATORY.md`](docs/reference/REGULATORY.md) | What may be transmitted, under which rule, and the point still to confirm |
| [`docs/SLIDES.md`](docs/SLIDES.md), [`docs/QUESTIONS.md`](docs/QUESTIONS.md) | For Jason's talks: every picture and film with what it says and two paths through them; what people ask afterwards, answered in a few lines each |
| [`docs/TO_FETCH.md`](docs/TO_FETCH.md) | What only a person can fetch or settle |
| [`CLAUDE_CODE_CHAT.md`](CLAUDE_CODE_CHAT.md) | Every prompt and response |

## Commands

    python3 head/build.py            the head, everything in order, each step with its check (1 to 2 min); --checks: without drawing and routing (20 s)
    python3 head/gen/board.py        the board alone: placement, copper, routing, silkscreen (30 to 60 s)
    python3 tools/gates.py           every gate of both boards, side by side (30 s); --prove: with the planted faults (1 min); head|digitizer. **Run it at the end of a session that touched a board**
    python3 tools/pcb_check.py -v    KiCad's rules on the board, each finding with its place
    python3 tools/plot_layers.py     every layer as a picture: head/build/pdf/*.png; x0 y0 x1 y1 dpi for a closer look
    python3 head/mfg/make_release.py what JLCPCB is sent, with today's stock and cost (network; orders nothing)
    python3 digitizer/mfg/make_release.py    the same for the digitizer (half a minute; --stale: is the release of this board?); prove_release.py: 31 planted faults, each must stop it, in eight parts side by side (2 min)
    $EM tools/plotted.py head|digitizer    the order's own Gerbers and drill file against the circuit, as a tester sees them (20 s; --planted: its proof). Both releases stop on it
    python3 tools/under_metal.py     does anything but ground run bare below a connector's grounded body? Both boards, with planted faults (2 s)
    python3 sim/plug_in.py           a flight pack pushed on to the XT60: the surge through Q1, the fuse's share, the voltage behind (1 s)
    $EM tools/rf_gates.py            the head's exposed pads, detours, bypass distances, stitching, quiet lines (5 s; --planted: its proof)
    python3 tools/sheet_words.py [prove]    does what the sheets' boxes name exist (parts, values, nets, addresses, files), and are the sheets the board, pin for pin? Both boards (3 s). **It cannot read whether a sentence is true**
    python3 tools/fit_pdf.py check FILE.pdf    does the drawing fill its page? Both releases fit their assembly drawings with it
    python3 tools/release_age.py     (and does each board print a date as new as its last change?) are the order's files as new as their board and their scripts? Both boards; the digitizer's --stale and head/build.py ask the same
    python3 tools/check_order_notes.py head/mfg/release/FABRICATION_NOTES.txt    the notes against JLCPCB's order form, line by line; the release stops on a fault. --form: its fields
    python3 head/gen/draw.py --only power        one sheet, as a picture to look at: head/build/sch_preview/power.png
    python3 sim/system_budget.py     the plan's numbers (standard library only)
    python3 sim/level_plan.py        levels, noise, leakage (standard library only)
    python3 sim/if_stability.py      do the baseband amplifiers oscillate? (standard library only)
    EM=~/.local/micromamba/envs/em/bin/python            numpy, scipy, shapely, openEMS; for the next lines
    $EM tools/ground_check.py; $EM tools/etch_check.py; $EM sim/supply_drop.py; $EM sim/as_laid.py; $EM sim/thermal.py
    $EM sim/boundary_spurs.py        the spurs where the sweep crosses 5700, 5800, 5900 MHz, and the start frequencies that hide them (7 s)
    $EM tools/mask_check.py -v       the strip of mask between neighbouring pads, and paste where no part is placed
    $EM tools/prove_checks.py        plants faults in copies of the board and sees that the checks find them
    python3 tools/prove_circuit.py   plants faults in the circuit and sees that its check finds them (20 s)
    design_reviews/start_order_review.sh FOLDER MODEL NAME EFFORT CAP    one outside reviewer on a made copy of the order's files, outside the repository
    $EM sim/field/groups.py show     small pieces of the RF copper solved in 3D (run NAME: ten minutes and more each)
    python sim/pll_sweep.py --plot   the sweeping loop (numpy, scipy, matplotlib)
    python3 sim/system_budget.py x   the same numbers for the X-band head
    $EM xband/gen/board.py           the 10 GHz coupon: four lines and seven jacks on the head's six layers, from xband/gen/coupon.py's numbers; KiCad's rules, the plotted copper against the solver's (10 s); prove: seven planted faults
    $EM xband/mfg/make_release.py    its order files, read back (15 s); prove; --stale. xband/sim/launch.py: its jack solved in 3D (a few minutes a case); xband/sim/rungs.py: the four lines solved whole, a rehearsal of the measurement (an hour); then tutorial/fig_coupon.py
    $EM xband/measure/trl.py FOLDER  what the coupon's measurement says: the line's permittivity and loss, the jacks taken out; test: on made-up jacks (2 s)
    python3 sim/antenna_plan.py      how many patches, what beam and gain, what the feed lines lose, where to point; x: for X-band (15 s)
    nice -n 19 $EM antenna/sim/element.py run NAME [key=value ...]   one dual-polarized patch solved in 3D (15 min on two threads; drive=2: its other port); show: the cases solved; draw F.png: its copper
    $EM antenna/gen/panel.py [draw FILE.png] [band=x]    the panel's copper checked against itself; band=x: the 10 GHz trial panel's (62 mm square), which solve_panel.py takes too
    $EM antenna/gen/boards.py        the panel's two boards from panel.py's numbers, KiCad's rules, the plotted copper and mask held against them (15 s); prove: seven planted faults; band=x: the 10 GHz trial panel's two boards
    $EM antenna/mfg/make_release.py [band=x]    the order's files for the antenna panels, two bare boards each: zips read back against the solved shapes, notes after JLCPCB's form (10 s); prove: nine planted faults; --stale. **After a change of panel.py or boards.py make both again**
    nice -n 19 $EM antenna/sim/solve_panel.py whole NAME [drive=2]     the panel solved whole (20 min on two threads; its top lists the smaller pieces); couple.py: from panel to panel;
                                     join.py: what tolerances do; anchor.py: the solver against a measured antenna. **After a change of the panel run mech/build.py too**
    nice -n 10 $EM sim/field/can.py run tx|rx|syn    a whole shield with its cover on: does the amplifier under it hear itself, at the box's own ring? (an hour or two on eight threads); show NAME; test (1 s)
    $EM sim/field/stretches.py list  the head's RF copper as laid, in windows, each pad a port (show NAME: what is solved; EM_THREADS=4 ... run NAME PORT: one drive, ten minutes and more; a port that falls between mesh lines stops it);
                                     results.py: the tables from what is stored in sim/em_lib/data/em3d; ref_land.py: a land against the maker's own test board; cascade.py: the harmonic filter joined to its copper.
                                     **After a change of a pad on an RF net solve its window again**; the report is docs/reviews/2026-12-28-field.md
    nice -n 19 $EM antenna/sim/tol_solve.py pair|whole|patch|feed NAME key=value ...    the panel with what stands by it: the pod's plastic, boards and leads, the aircraft, a tolerance (its top lists the keys; a pair an
                                     hour and more). talk_data.py pairs|added CASE ...: panel to panel, and what a case adds to the bare pair. The report is docs/reviews/2026-12-28-antenna.md
    python sim/image.py              raw data and the image it makes (numpy, matplotlib; 15 s)
    python3 processing/test_roundtrip.py    stage 4b: the tutorial's farm through a model of the whole chain as designed, written as the recorder writes, read back and focused; seven planted faults (1 min)
    python3 processing/checks.py     its assumptions one by one: stop-and-go, the high-passes' phase, the filter's droop, I/Q error, lost packets, jitter, the slope (4 min); chain.py: the chain's numbers, each from its own script
    python3 processing/compare.py    the farm eight ways (300 m and 1 km, 100 and 250 mW, panels 57 and 45 dB apart; 25 min, kept in processing/build); table: the table again; fig_twin.py [cases]: docs/images/twin.png, twin_cases.png.
                                     **Run compare.py and fig_twin.py after a change of a level, a filter, the sweep or the leakage's delay (sim/level_plan.py TAU_LEAK)**; focus.py RECORDING TRACK: a real recording into an image
    python3 processing/quicklook.py RECORDING    is the ground in it? By distance and time, the noise against the computed one, how far off square the antennas looked: seconds, no track needed. test (10 s): spoiled recordings
    python3 processing/reflectors.py PROFILES.npz FIXES LAT,LON,HEIGHT ...    corner reflectors: place, width, strength against the radar equation (profiles= of focus.py first); test_reflectors.py: planted faults (half a minute)
    python3 processing/interference.py [table|test|look REC [between=SEC,SEC]]    other people's transmitters: found in the sweeps and weighed out of them, simulated with a suburb's and a campus's Wi-Fi and with our own clocks' tones (table: half an
                                     hour, kept in processing/build; test: half a minute, planted faults); look: a recording made with nothing sent, who is in the band and what that costs. focus.py ... clean: a recording cleaned before it is focused
    python3 processing/flight.py     a flight in wind, what the receiver and the motion sensor write of it, and the track made of that: how far off (20 s; prove: planted faults)
    python3 processing/selfcal.py [test|table|bare WHAT|TRACK ...]    the track mended by the echoes (autofocus): the farm with nine tracks (3 min, its top says how to split it). Then tutorial/fig_track.py and anim_method.py selfcal
    python3 processing/flown.py      a flight in wind from the air to the picture, with nothing handed over but the recording and the fixes (2.5 min; again: the recording made again); test_motion.py: the motion sensor from its place on
                                     the board to the track, with planted faults (7 s). **Run both after a change of the packets, the reader, the sensor's settings or place, or the pod's antennas**; track.py RECORDING FIXES OUT.track: a real one's track
    python3 processing/fixes.py SOLUTION.pos RECORDING look=350 [pass=1 OUT.fixes]    RTKLIB's answer into those FIXES: its time (GPS or UTC, 18 s apart), its axes, one pass out of a flight; map: the picture for Google Earth. test_fixes.py (5 s)
    cd firmware && python3 -m dronesar_rec.fly ADDRESS FILE --seconds 60     a recording from switch-on to switch-off, into the dummy load unless told otherwise; check FILE: is all in it that a picture needs?
                                     Over the air only with --call: the call sign goes out in Morse at both ends (dronesar_head/morse.py). **A call sign is typed, never written into a file here**; N0CALL in tests
    python3 firmware/test/test_morse.py [prove]; python3 gateware/test/prove_key.py    the Morse heard by another decoder (1 s); fourteen faults planted in the controller's standing carrier (3 min). sim/key_click.py: how far beside the carrier it reaches
                                     headboard ADDRESS: the head's own label, temperature, detector; label number=1 mw100=.. mw250=..: written once, after step 7 of the bring-up; fly.py --mw 100 goes by it, and stops at 85 C
                                     gnss RECORDING OUT.ubx: the receiver's raw file; python3 firmware/test/test_gnss.py: its set-up against a model (1 s). The motion sensor's settings and axes: motion.py
    python3 sim/propellers.py        the drone's own blades in front of its radar: how strong, at what frequency (5 s)
    python sim/torchbp_check.py      the same data through torchbp and its autofocus (its top says how to install it; 20 s)
    gateware/run_tests.sh            the head's controller, the host's drivers and the digitizer's gateware, simulated (7 to 10 min, numpy, scipy and Verilator for the digitizer's; all: the driver against the chips' models, 2 to 15 min more)
    $EM firmware/test/test_digi.py   the whole digitizer among models of its chips (2 min; prove: planted faults); test_core.py, test_net.py fast, gateware/test/test_ddc.py: its pieces, each with prove
    gateware/build.sh digi_top       the digitizer's bit file, its pins from digitizer/gen/fpga.py (6 min); bench_a: its core for ECP5-2ADC-2DAC. THREADS=4: faster
    python3 firmware/test/try_stream.py --port PORT --ip ADDRESS     that core on the real board: stream, echoes through the converters, clock lost, log (a minute; --long 60: more; sim: simulated first, 4 min)
    python3 firmware/test/try_recorder.py FOLDER     can this computer record the stream? No board needed (4 min). A Raspberry Pi 5 can, to its card, with no drive (2026-12-25); **try each card before it flies**; test_record.py: the recorder's own test (20 s); stand_in.py: plays the digitizer; try_heat.py, try_power_cut.py: for the Raspberry Pi
    cd firmware && python3 -m dronesar_rec.record ADDRESS FILE --seconds 60     a recording, with memory between the network and a disk that pauses
    cd firmware && python3 -m dronesar_rec.digitizer ADDRESS     the digitizer's rails, current and temperature; dronesar_rec.stream FILE: what is in a recording
    gateware/build.sh                the bench bitstream for ECP5-2ADC-2DAC (1 min; yosys, nextpnr-ecp5, ecppack); selfclk, selfclk_lock: the ones that need no head
    python3 firmware/test/try_board.py PORT      the controller on the real board without a head (half a minute; sim: the same steps simulated, 2 min). **The board is another project's: ask its session first**
    cd firmware && python3 -m dronesar_head.lmx2491     the synthesizer's registers for the sweep, and the quiet start frequencies
    python3 tools/render.py          the README's pictures of the board as it is now, by KiCad's export and Blender (minutes; quick: rough ones in head/build/render; sheets: the schematic's)
    python3 mech/build.py            the pod: solids from the boards' own files and mech/settings.json, clashes at three leans, metal before and behind the panels, anything but air on a feed line, leads, weight, the parts to print (1 min)
    python3 mech/prove.py            plants 17 faults in the pod and sees that the check finds them (1 min)
    $EM sim/x6_plate.py              does the plate that hangs the pod from the Tarot X6 shake at the propellers' rate? (5 s, after mech/build.py)
    python3 tools/render_stack.py    pictures of the stack, the pod, a panel (stack, pod, flying, x6, panel; quick: rough, in head/build/render). Run mech/build.py first
    $EM sim/plate.py                 the heat plate as drawn: the amplifier's temperature in the stack (2 s; head/build.py runs it)
    python3 digitizer/gen/circuit.py the digitizer's circuit: checks, power tree (1 s)
    python3 tools/prove_digitizer.py plants faults in it (5 s); sweep: exchanges every two neighbouring pins (15 s)
    python3 digitizer/gen/draw.py    the digitizer's sheets, KiCad's netlist against the model, ERC, texts that overlap (10 s); --only NAME: one sheet as a picture. **Then tools/render.py sheets and tutorial/slides_index.py: the two PDFs, and every sheet as a picture for a slide (docs/images/sheets)**
    python3 digitizer/gen/prove_draw.py   plants ten faults in the drawing and sees that they are found
    python3 digitizer/gen/dboard.py  the digitizer's board from its plans: dstack.py (layers), dplace.py (places), dcopper.py (planned copper), droute.py (what the router does)
    python3 tools/pcb_check_d.py     KiCad's rules on it and the board against the sheets; tools/net_lengths_d.py; $EM tools/ground_check_d.py; $EM sim/digitizer_supply_drop.py; tools/plot_layers_d.py
    python3 gateware/digitizer_pins.py prove     every FPGA ball tried with yosys and nextpnr, six planted faults (20 s)
    $EM tools/neck_check.py [BOARD]  the narrowest place of every supply region, both boards (30 s); and the widest strip on each current's way; prove: with planted faults. The supply-drop scripts give the fullest via as well
    python3 tools/check_lands.py BOARD TABLE --report FOOTPRINT_CHECK.txt    has every footprint been compared with its part? Tables: head/gen, digitizer/gen, antenna/gen/lands.json, from the makers' outlines. The
                                     releases and the antenna's build stop on it; **a new footprint that JLCPCB has no drawing of needs its row**. A copy of ai-pcb-design's; prove_lands.py: planted faults
    $EM tools/mask_dams.py ZIP       the solder mask as plotted: strips between openings, and copper beside an opening (5 s; --planted: its proof). Both releases stop on it; KiCad's rules see half of it
    $EM tools/balance_check.py       copper balance by quarters, and net classes that bind nothing, both boards (10 s)
    python3 tools/mate_check.py      the digitizer's socket on the head's pins: places, nets, holes; with three planted faults
    $EM sim/digitizer_frontend.py    the digitizer from the head's pair to the converter (10 s); search: other values
    $EM sim/digitizer_thermal.py     how warm it gets, on the bench and under the head's plate (3 s)
    python3 sim/digitizer_power.py   its supplies: ripple, stability, heat (1 s)
    python3 tools/pick_passives.py   (or with: digitizer) a JLCPCB code for every resistor, capacitor and inductor (network)
    python3 tools/consign.py         which parts Jason must still buy and send to JLCPCB, asked of the circuit and of their shelf, and every other line of both boards of which few are left (half a minute, network). **When one is applied for, bought,
                                     sent, or the head is ordered, say so at its top (STATE, ORDERED)**: ~/pcbs/CONSIGNMENT.md, for all his boards, points here. --lab: what he solders himself and has sent to the lab
                                     (LAB_BOUGHT at its top; ~/pcbs/BUY_FOR_LAB.md): **keep both lists true in the session that changes a part, a number or a decision**
    python3 tools/bom.py             the bill of materials with today's stock and price (network)

    python3 tutorial/make.py         everything the README's three tutorials show, made again: samples, images, waves, pictures, films, the page of slides (5 to 15 min; from=STEP: from there on;
                                     from=circuit: the second and third tutorials' alone, a minute; TUTORIAL_K=1: at half the pixels)
    python3 tutorial/fig_circuit.py [three chain band levels arms loop timing thin]    the second tutorial's pictures, each from the circuit's own scripts (docs/images/circuit; SVG in docs/slides)
    python3 tutorial/anim_circuit.py [whole air first mixer delay arrow wander lock bits packet fold chord sum streak]    its fourteen films: the whole radar in thirteen steps, one for each idea a first-time reader needs, why noise that both arms share cancels, why adding in step lifts an echo out of the noise, and what a stranger's transmitter is in a sweep (docs/images/circuit/NAME.gif, docs/slides/NAME.mp4; a minute each).
                                     **Jason, 2026-12-28: explanations for people who meet these techniques for the first time come before detailed simulated results; the board gives them numbers and a destination**
    python3 tutorial/anim_method.py [pair slits selfcal]    the first tutorial's films drawn in the second's style: two things at one distance, told apart by the flight; from one echo by way of two slits to a lens; the drone's path found in the echoes (docs/images/sar/NAME.gif; two and six minutes)
    python3 tutorial/fig_strangers.py    sweeps among Wi-Fi and clocks, and the farm as recorded, cut and weighed (docs/images/circuit/strangers.png, from what processing/interference.py keeps)
    python3 tutorial/fig_track.py    the farm with three beliefs about the path, before and after autofocus (docs/images/sar/tracks.png)
    $EM tutorial/board_shapes.py     the head's copper read from its KiCad file, by what each net carries. **Run it after the head's board changes**, then:
    python3 tutorial/fig_board.py [tour path five]; python3 tutorial/fig_layout.py [line opening cans heat gates]    the third tutorial's pictures (docs/images/board)
    python3 tutorial/anim_board.py [journey line back walk_in load ring threshold]    its films: one sweep's way round the board's own copper, lit in the order of its distance along the copper (docs/images/board/journey.gif, docs/slides/journey.mp4; two minutes);
                                     what a 50 ohm line is and what a pad on it does (line_wave.gif; a minute); where the current comes back in the plane and what a slot costs (back.gif, from
                                     python3 tutorial/return_current.py: a line over a piece of In1 solved from 100 Hz to 10 MHz, 2 min; test: its checks);
                                     two dummy loads while the frequency climbs, from the stored solves (load.gif); one lid over everything, which rings, and three small ones, which do not in the band (ring.gif); an amplifier in a box that rings, trip by trip (threshold.gif);
                                     an echo's wave on receiver 1's copper from the jack to the mixer (walk_in.gif, three minutes; its field from $EM tutorial/echo_field.py, which needs
                                     sim/em_lib/data/em3d/anim_rx1.npz, 6 MB and not in git: `$EM sim/field/results.py anim rx` makes it from the stored solves). **Films share one folder,
                                     docs/slides: two may not have one name** (slides_index.py asks)
    python3 tutorial/slides_index.py docs/SLIDES.md: every picture and film with what it is there to say. **A new picture needs its row there**
    python3 tutorial/radar.py test   the simulated radar against a direct sum and the radar equation (5 s). Without test: the farm's samples and image; passes: sixteen heights
    python3 tutorial/check_numbers.py    every number the three tutorials and docs/QUESTIONS.md give, computed, and whether the pages still say so (10 s). **Run it after a change of the sweep, the antennas, the flight, a level
                                     in the circuit, or the head's board**

**There are three tutorials in `README.md`** (the method: "How a flight becomes an image"; the circuit: "How the circuit does it"; the board: "How the board is made for it") **and their scripts are in `tutorial/`**: `radar.py` (the farm, the samples, the focusing), `bounce.py` (waves on the ground, FDTD, checked
against Fresnel), `scene_farm.py` and `stills.py` (Blender, from the same farm), `fig_*.py` (the pictures, to `docs/images/sar/`, `circuit/` and `board/`), `panel_field.py` (the panel's near field, half an hour of openEMS),
`diagram.py` (boxes and arrows in the pictures' style), `circuit_numbers.py` and `board_numbers.py` (the sums that the second and third tutorials' pictures and words share, each taken from the design's own script).
**They are made for slides** (Jason, 2026-12-28: "The diagrams and renderings will go directly into my presentation"): every picture has its own headline and says in a corner what kind of number it shows, stills are 2560 pixels wide,
each animation is also a film and each diagram an SVG in `docs/slides/`, and `docs/SLIDES.md` lists them all. **A film's captions are paced by the saver** (`draw.gif` counts the words of the orange line and holds the picture at three and a half words a second: a scene in which something runs is given frames enough instead), **and a text that runs off the picture stops both savers** (`draw.outside`). The headlines of the first tutorial's pictures are one table, `HEADLINES` in `draw.py`. Look at a picture after making it: a label on a curve passes every check.
Everything in them is simulated or computed, and they say so. What is made on the way lies in `tutorial/build/`, which git ignores.
**The pod is `mech/`**: `settings.json` holds every choice, `parts.py` the bought bodies (each number says where it is from), `x6.py` what hangs it from the Tarot X6 (its rails are measured, the rest of the aircraft estimated), `pod.py` the frame, the leads and the
check; the pictures are drawn from the same solids, so they show what was checked. When a board's edge, holes or tall parts change, run `mech/build.py`.
**The digitizer is `digitizer/gen/`**: `circuit.py`, `dlib.py` (parts), `fpga.py` (balls), `wires.py` (the connections again, by pin number); it uses the head's `model.py` and `lib.py`,
so a change to those is a change to both boards: run both circuits. **The head's circuit is `head/gen/circuit.py`** (parts in `lib.py`, their pins from the data sheets); the KiCad files are written
from it and are never edited by hand. **The sheets speak one language** (Jason, 2026-12-29: "annotated with helpful boxes about what each section does and why this is the correct way", after GPSDO-PYNQ-Z2): `section()` draws a frame with a name,
`why()` blue, `note()` yellow, `sig()` green (what is on the wire), `warn()` red, each with its first line in capitals (`head/gen/sch.py`); `sch_words.py` writes under each title which signals come and go, read off the labels;
`sch_guide.py` makes the page to read first; the head's levels and tones in the boxes come from `sch_numbers.py`, so they follow the design. **A box states a fact: look it up before writing it.** On 2026-12-29 four old notes were wrong, and every check of the netlist had passed them.
The sheet scripts are not among a release's sources: redrawing asks for no new release. **The layout is three plans**: `place.py` (where parts stand), `rfplan.py` (every 50 ohm line), `copper.py` (the rest,
and what the router is told). `gen/route_first.json` holds the nets the router had to take first: delete it when the placement changes much. `gen/model.py` and `gen/sch.py` are BenchRF's, with the changes noted in them.

## Ground rules

- **The lessons shared by Jason's boards** are in
  [ai-pcb-design](https://github.com/gallicchio/ai-pcb-design) (`../ai-pcb-design` when it
  is cloned beside this repository). Start at its `AGENTS.md`, read what its table lists for
  the stage you are at, and add new lessons there as its `MAINTAINING.md` says, in the
  session that teaches them.
- **Log every prompt** verbatim in [`CLAUDE_CODE_CHAT.md`](CLAUDE_CODE_CHAT.md), followed by
  your response with the real time range of the work. The response in chat and the one in
  the log should be as nearly the same as is reasonable.
- **This is a teaching project and Jason is going through it himself.** Explain each
  choice as it is made, with its trade-off, in the chat and in `docs/`. A block that works
  but that he could not explain to a student is not finished.
- **Every number has its source** or is marked as an estimate. Computed is not measured:
  say which. The plan's numbers come from `sim/system_budget.py`; change the script, not
  the table.
- **The order notes follow JLCPCB's form line by line, and a remark has 200 characters at most** (Jason, 2026-12-24: "Make both of these pass criteria").
  The head's are written by `head/mfg/order_form.py`; the digitizer's release, when it has one, calls the same check. The checker is a copy of
  ai-pcb-design's `tools/order_form/`: when the form changes, change it there first.
- **Remake a release without asking whenever it is out of date** (Jason, 2026-12-26: "Yes, always remake the release."). `python3 tools/release_age.py` says whether it is: run it at the end of a session that touched a board, its circuit's lists or
  the release scripts. Then make it, compare it with the old one, and tell Jason what changed: the old files may be open in the order form.
- **Before a board is called finished, go through the shared guide's gates one by one and write down which script asks each** (`digitizer/docs/GATES.md` is the pattern). On 2026-12-25 a reviewer found
  a fault on the digitizer that the guide had named the evening before: nobody had held the board against the list.
- **Read the data sheet of every part before designing its block**, and look at the drawing
  before writing a footprint: a listing's "SMD" was an edge connector. Data sheets go in `datasheets/`, which git ignores; list each in `docs/DATASHEETS.md` with
  what was read in it.
- **Survey stock and price with a script before the schematic names a part**
  (`~/pcbs/DroneChirp-TXR/tools/jlc_api.py` and `find_part.py` are the tools to copy).
- **Simulate before drawing**: the system (raw data into an image), the sweeping PLL, the
  level and noise cascade, and each RF structure in the real stack-up.
- **One cut and no more.** Two boards, stacked on one board-to-board connector with no
  cable between them, joined by a written interface (`docs/HEAD_INTERFACE.md`). Jason's words: "The more it's broken up, the more likely
  things are to cause problems on the drone". Section 3 of the plan has the reasons for the
  one cut; do not add a board, a cable or a connector without one as good.
- **Nothing else on the airframe transmits in 5650 to 5925 MHz during a radar flight**: no
  5.8 GHz video, no 5 GHz Wi-Fi.
- **Nothing the aircraft needs to fly passes through the payload.** One power lead and a
  listen-only serial line.
- **Nothing radiates until section 9 of the plan is settled.** Bench work goes into cables,
  attenuators and loads. Never put a call sign, a site or a person's details in the source:
  they are settings.
- **A number or a part that came from Forstén is marked as his until it has a reason of its own.** The review of 2026-12-24 found six
  that had none (10 dBi, 50 dB, 110 m, 5 m/s, the quarter-wavelength rule, a 1 W linear amplifier). Ask of each: what would the
  requirement alone have chosen?
- **Forstén's hardware is not open.** Learn from the schematic; do not copy his drawing or
  layout. **His PDF has no licence, and a sheet-by-sheet transcription is a copy too**: it was taken out of the whole history on 2026-12-25 (Prompt 23) and lives in
  `reference/forsten/`, which git ignores. Before anything made from another person's work is committed, find its licence; none found means facts in our own words and a link. torchbp and `fmcw3` are licensed for reuse (MIT, Apache-2.0); `ckflight/FMCW3` is
  GPL: read, do not copy.
- **What an agent reports is filed the same hour**, with its sources and how far each was
  checked, as `docs/reference/PRIOR_ART.md` is.

## Other repositories

- **Every other board in `~/pcbs` is read-only.** Copy from them; never edit them. The ones
  this design draws on:
  - `ECP5-2ADC-2DAC`: the ECP5, dual ADC, gigabit Ethernet and clock blocks, working on
    rev A; also the first bench back end for the RF head.
  - `CostasLink-FMC`: the ADL5380 I/Q demodulator at 5 GHz, its part definition and layout.
  - `BenchRF`: 6 GHz switches, step attenuator, detector, the field-solved line and end
    launch, the build and check scripts' pattern, and the newest version of every tool.
  - `DroneChirp-TXR`: ZED-F9P with its time pulse into an FPGA; the JLCPCB survey tools.
  - A newer private board of Jason's (December 2026) that joins LVDS converters to an ECP5
    and is generated from ECP5-2ADC-2DAC's generator as a base. Its lessons may be used;
    its name, its purpose and whose project it is may not be written in this repository or
    in ai-pcb-design. Cite it as "a private RF-and-FPGA board, 2026-12". Ask Jason where it
    is if your own notes do not say.
- **`~/pcbs/ai-pcb-design` is public.** Its `MAINTAINING.md` has the privacy rules.

## Git

- This is its own repository. Its remote is `git@github.com:gallicchio/DroneSAR.git` (set and first pushed 2026-12-24), **which is public**. Commit
  often. Push only when Jason asks or at a milestone.
- **A push publishes.** Before each one check for vendors' files (`datasheets/` and
  `reference/` are ignored: keep them so), and for anything that names a place on one
  machine: `git grep -I -n -E '/home/|/Users/|/tmp/|/mnt/'`. Paths outside this repository
  are written from the home directory (`~/pcbs/BenchRF/...`).
- Licences: CERN-OHL-P-2.0 for the hardware, MIT for the software (`LICENSE`).
