# What was run (2026-12-24, 13:07 to the time in REPORT.md; each script under a minute, single thread)
All as `python3 -I -c "import sys;sys.path.insert(0,'.');exec(open('X.py').read())"` from `work/`.
1. `t1.py` (lib.py): JLCPCB's drawings laid down by the upload's numbers -> t1_full.txt
2. `marks.py`: marks and pad numbers in the drawings beside the board's nets
3. pdftoppm / pdftotext on the data sheets -> img/
4. `t2.py`, `t2b.py`, `t2c.py` (gbr.py): paste, mask, drills, silkscreen -> t2_out.txt, t2b_out.txt, t2c_out.txt
5. `t3.py`, `t3b.py`: Gerbers against the board -> t3_out.txt
6. `t4.py`: lists against netlist and board -> t4_out.txt
7. `t5.py`: thermal connections, pad counts, edges -> t5_out.txt
8. `t1_table.py` -> T1_table.md
9. `t2d.py`: holes and paste pieces under exposed pads -> t2d_out.txt
