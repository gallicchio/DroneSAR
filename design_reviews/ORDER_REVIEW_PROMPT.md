# Review of an order's files: DroneSAR-C rev A, to JLCPCB

You are asked to review **the files of an order**, not a design. A radar's RF board is about to be sent to JLCPCB for
fabrication and assembly. Its circuit and layout have been reviewed by others. Nobody has yet read what would be uploaded
with fresh eyes, and the last two faults that would have cost another board's order were both there. You are given the
order's files, the board file they were plotted from, the netlist, JLCPCB's own drawings of the parts, and the data sheets.
You are deliberately given nothing of the design's history and none of its reasoning.

## 1. Where you work

- Your working directory is the only place you can write. Write `REPORT.md`, `RUN.md` (what you ran, in order, with times) and
  a `work/` folder for your scripts and their output. Never write inside `project/`.
- No network. Nobody will answer questions: make a reasonable choice and record it.
- **Write each table row and each finding into `REPORT.md` as soon as it is verified.** The run may be stopped at any moment
  by a spending limit; what is not in `REPORT.md` then is lost.
- Cite a data sheet by file, page and table or figure. Never paste its text or a crop of it. Write paths relative to `project/`.
- `python3` (standard library; try `import numpy`), `pdftotext`, `pdftoppm` and perhaps `kicad-cli` are on the machine. Keep
  to one or two threads and `nice` anything long: the machine is shared.

## 2. What is in `project/`

| path | what it is |
|---|---|
| `order/DroneSAR-C_bom.csv`, `order/DroneSAR-C_cpl_jlcpcb_upload.csv` | The two lists that are uploaded for assembly |
| `order/DroneSAR-C_cpl_kicad_native.csv` | The placements as KiCad has them, before they are turned and moved for JLCPCB: not uploaded |
| `order/gerbers/` | The Gerber and drill files exactly as they are in the archive that is uploaded |
| `order/FABRICATION_NOTES.txt` | JLCPCB's order form line by line with what is to be chosen, the remark to paste (200 characters at most), the estimate |
| `order/PLACEMENT_CHECKS.txt`, `order/FOOTPRINT_CHECK.txt`, `order/hand_solder.csv`, `order/cost_estimate.csv` | The release script's own lists |
| `order/RELEASE_FILES.txt` | Every file of the release with size and hash, as it is in your copy; the archive and the PDF drawings are not in your copy |
| `board/DroneSAR-C.kicad_pcb` | The board the Gerbers were plotted from (KiCad 10, text). `board/netlist.net`: its circuit. `board/DroneSAR-C.kicad_dru`, `board/drc.json`: the rules and the rule check's result. `board/stack.py`: the stack-up as the generator has it |
| `jlc/jlc_footprint_cache.json` | JLCPCB's own drawing of each part, by its code, as fetched from their library: pads with numbers and positions. `jlc/jlc_rotation.py`: the rules by which the upload's rotations were made |
| `pictures/` | Each layer as a small picture. Plot closer ones yourself if you can |
| `interface/HEAD_INTERFACE.md` | The board's connector, pin by pin, as the board that plugs onto it will expect it |
| `datasheets/` | The makers' data sheets (`.pdf`, and `.txt` where text could be extracted) |

## 3. The board, in a few lines

100 x 58 mm, six layers, 1.6 mm, stack-up JLC06161H-7628, ENIG, vias 0.45 mm with 0.25 mm holes, some of them in pads. 333
parts. JLCPCB fits 315 of them on the top (Standard PCBA). Four SMA jacks that clamp the board's edge, a 2 x 20 pin header on
the **back** and three shield frames on the top are soldered by hand afterwards. Two of five boards are assembled. Some parts
are bought elsewhere and sent to JLCPCB (consigned).

Ways these files have been misread before, so that you do not spend your time on them:
- The silkscreen Gerbers hold every mask opening as a flash **in clear polarity** (after `%LPC*%`): that takes ink away over the
  pads, it does not print there. Read each object's polarity before you call it ink.
- In the pictures the pads are drawn behind the silkscreen for reference. They are not on that layer.
- KiCad writes a text's size as `(size height width)`. Narrow letters are not low letters.
- Sizes and hashes in `order/RELEASE_FILES.txt` are of the files as they are in your copy; `order/made_from.txt` is the hash
  of the owner's board file before names were replaced in the copy you have.

## 4. The claim to break

> If these files are uploaded as they are, and the order form is filled as `order/FABRICATION_NOTES.txt` says, the boards that
> come back are the boards that `board/DroneSAR-C.kicad_pcb` describes: every part the right part, on its own pads, the right
> way round, soldered, and nothing that had to be asked for left unasked.

## 5. What to do: five tables, in this order

Fill each table completely before looking for anything else. A table to complete finds more than "look for problems". Do them
with scripts of your own from the files, not from the release script's own verdicts: `PLACEMENT_CHECKS.txt` and
`FOOTPRINT_CHECK.txt` are claims to test, and `jlc_rotation.py` is the thing under test, not the authority.

**T1. Which way round, part by part.** For every part with more than two pads, and every part with a polarity (ICs, diodes,
the oscillator, baluns, filters, switches, regulators, jacks, any polarized capacitor): from the board file, where pad 1 is
(x, y, side) and the part's own rotation; from the data sheet, where pin 1 is on the package and what marks it; from
`jlc/jlc_footprint_cache.json`, where pad 1 is in JLCPCB's drawing; from the upload file, the position and rotation given.
Then lay JLCPCB's drawing down by the upload's numbers and say whether its every pad lands on the board's pad of the same
number, and by how much the centres differ. A symmetric part can pass a pin-number fit and still face the wrong way: say how
you know for each such part. Parts with no drawing in the cache: list them, and say what else decides.

**T2. Paste, mask and silkscreen, from the Gerbers.** For every placed part: is there paste on each of its pads, and none
where it must not be? None on the pads of the header and the shield frames, which go on by hand after the oven; none on a
part that is not fitted; none printed onto a hole, unless the notes' remark names those holes. Under each chip with an
exposed pad: how the paste is divided, and whether vias stand in it. Mask: an opening for every pad, the narrowest strip of
mask between two openings, any pad left covered, any via that should be covered and is open. Silkscreen: anything printed
on a pad or over a hole, the smallest text height and stroke, a mark for pin 1 or polarity at every part that needs one,
every jack and test point named.

**T3. Gerbers and drill files as a set.** Each file: its layer, its units and format, its extents against the outline, and
whether it holds what its name says. The drill files: hits by tool against the board file's vias and holes, plated or not,
slots. The outline: closed, its size, cut-outs, the smallest inside radius. Copper to the edge, layer by layer, and where it
is meant to reach it. The job file's stack-up against `board/stack.py` and against the notes. Zones: filled in the file that
was plotted.

**T4. The two lists against the board and the data sheets.** Every line of the BOM: its code and description against the
netlist's value and footprint for each of its designators, and against the data sheet's package. Each capacitor's rated
voltage against the highest voltage of the net it is on (the notes give the rails; the netlist names them). Every part of
the netlist that is in neither list and not in `hand_solder.csv`: why. Every designator in a list that is not on the board.
Every placement on the back. The count of placements, of codes, of pads.

**T5. The order form.** Each line of `FABRICATION_NOTES.txt` against the board file: does the sentence follow from the
board? Then against what you know of JLCPCB's limits for six layers (track and gap, via hole and pad, ring, hole to hole,
copper to edge, mask strip, which via sizes can be filled and capped, slots, the smallest board for Standard PCBA, where
rails can go when jacks overhang two edges, hole count). You have no network: where their present rule decides and you
cannot know it, say exactly what to look up. Is anything the board needs missing from the notes?

## 6. Rules that have cost boards before, as checks

1. JLCPCB places its own drawing's origin, not the footprint's: a part whose two origins differ needs its position moved.
2. Rotation corrections read on the top do not cover the back; a generated board may store its back side the other way round.
3. A renamed copy of a footprint loses every correction keyed on its name.
4. "Capacitor" in a footprint's name does not mean not polarized; a LED's polarity mark decides, never its pad numbers.
5. A wrong package with the right pin order passes a pin-number fit.
6. A part marked not fitted still has paste in KiCad 10's Gerbers unless it was taken out.
7. A via hole in a pad is ordered epoxy filled and capped, never plugged.
8. A plated slot should be at least twice as long as it is wide; no unplated slot under 1.0 mm.
9. A hole under another part's body has its ring tented on that side.
10. What stands off the board's edges is compared with where the notes put the rails.
11. Every sentence of the notes that describes the board comes from the board file: counts, sizes, tools.
12. The Gerber job file states a stack-up and a finish, and a generated board may state KiCad's defaults instead of the order's.
13. A dual-row header on the back is mirrored against the same header on the front: pin 1 is checked from the placed pads, as seen from the side the mating board comes from.
14. A release script that skips parts with no code silently drops consigned parts.
15. A hand-soldered jack or frame whose ground legs join six layers of copper solidly cannot be soldered with an iron.

## 7. The report, in this order

1. **Verdict**, one of: "can be uploaded as it is", "upload after these changes to the files", "do not upload". Then the
   three likeliest reasons, from the order's files alone, that the boards come back unusable.
2. **Findings**: a table (ID, severity blocker/major/minor/note, confidence verified/likely/guess, table, title, smallest fix),
   then each finding with its place (file and line, or designator and coordinates), the evidence (the script and its output),
   the consequence and the smallest fix.
3. **T1 to T5**, complete. Where a table is long, put it whole in `work/` and its summary and every failing row in the report.
4. **What you did not reach**, by table.
5. The date and time you finished, your model's name as you were told it, and the reasoning effort.
