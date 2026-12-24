# Commands run

All commands were run from the review working directory, without network access.

- 2026-12-24T13:05:46-08:00 — `mkdir -p work`; inventoried all files under `project/` with Python `os.walk` and sizes.
- 2026-12-24T13:06:19-08:00 — read order notes, BOM/CPL samples, release claims, rotation code, header interface, stack-up, job file and drill/Gerber samples; inspected JLC cache schema and checked `kicad-cli` (not installed).
- 2026-12-24T13:07:21-08:00 — wrote and ran `work/parse_review.py`; corrected parser for KiCad 10 named nets, board origin (150,100) and KiCad Y-down rotation convention.
- 2026-12-24T13:08:06-08:00 — independently transformed all 319 JLC drawings onto the CPL and board pads; handled split same-number thermal pads.
- 2026-12-24T13:08:43-08:00 — ran focused U44/U45/U46 four-angle and MMCX geometric checks; output in `work/t1_key_checks.out`; recorded F-01.
- 2026-12-24T13:10:49-08:00 — ran `pdftotext -layout` on the four image-only SMAJ/MMCX/oscillator datasheets into `work/`; located polarity/package pages; inspected the supplied silk picture.
- 2026-12-24T13:11:27-08:00 — checked Python geometry/rendering modules (`numpy`, Pillow available; shapely unavailable) and `gerbv`/`kicad-cli` availability; inspected hand/DNP footprints and Gerber component tags.
- 2026-12-24T13:14:00-08:00 — wrote/ran `work/check_gerbers.py`, independently matching all paste/mask flashes to source pads and extracting all legend text/graphics; refined split-pad, via-tenting and both-side handling through 13:30:17.
- 2026-12-24T13:14:50-08:00 — quantified silk-on-pad contamination (`work/t2_silk_on_pads.out`); recorded F-02 and DNP paste F-03.
- 2026-12-24T13:16:53-08:00 — wrote/ran `work/check_bom.py`: all319 BOM placements against board/netlist, all omissions/back placements, pad totals and152 capacitor voltage checks.
- 2026-12-24T13:18:00-08:00 — wrote/ran `work/check_set.py`:15 Gerbers plus two Excellon drills, tools/hits/slots, mask gaps, edge pads and release hashes; iterated Excellon rounding tolerance to 0.000501 mm/axis.
- 2026-12-24T13:20:03-08:00 — wrote/ran `work/check_details.py`: exposed-pad window/via arrays, paste-at-hole, hole spacing, copper edge, header pin1 and solid-zone hand-solder pads.
- 2026-12-24T13:21:49-08:00 — indexed datasheet package/pin-1 pages (`work/datasheet_pages.out`), checked cache identities for parts lacking exact maker sheets, and completed the T1 evidence table.
- 2026-12-24T13:24:54-08:00 — confirmed1,091/1,091 drill hits with zero missing/unmatched; ran independent non-jack copper-edge analysis (`work/copper_edge_minimum.out`).
- 2026-12-24T13:26:54-08:00 — generated complete81-code `work/t4_codes.csv`; checked library counts, MPN/cost coverage, cost arithmetic, stock-note consistency and orientation silk marks.
- 2026-12-24T13:29:40-08:00 — checked report/artifact completeness; confirmed every mask-identical aperture and centre occurs in the legend layers (`work/silk_mask_shape_compare.out`).
- 2026-12-24T13:30:17-08:00 — completed both-side mask tables, preserving raw pad identity for duplicate top/bottom SMA lands; all1100 expected top numbered/physical pads and82 bottom openings accounted for.
- 2026-12-24T13:33:24-08:00 — ran `python3 -m py_compile work/*.py` and final assertions over every output table: T1 319, T2 337/both masks, T3 15 Gerbers + two drills/1,091 hits, T4 319 BOM/152 capacitors, and no incomplete report sections; all passed. Removed `work/__pycache__`.
