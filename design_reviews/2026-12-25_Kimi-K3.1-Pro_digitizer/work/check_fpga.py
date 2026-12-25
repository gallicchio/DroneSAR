#!/usr/bin/env python3
import csv, importlib.util, json, re
from pathlib import Path
D=json.load(open('work/netlist.json'))
spec=importlib.util.spec_from_file_location('fpga','project/gen/fpga.py'); f=importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
balls={}
with open('project/datasheets/FPGA-SC-02033-2-0-ECP5U-25-Pinout.csv') as h:
 rows=list(csv.reader(h))
header=rows[8]; ix=header.index('CABGA256')
for row in rows[9:]:
 if len(row)>ix and row[ix]: balls[row[ix]]={'name':row[1],'bank':row[2],'use':row[3]}
print('gen/fpga.py problems:',f.problems(list(balls.values()) if False and False else [dict(b,ball=k) for k,b in balls.items()]))
byball={p['pin']:p for p in D['components']['U10']['pins']}
for sig,(ball,direction) in f.USE.items():
 p=byball.get(ball); b=balls.get(ball,{})
 print(f"USE {sig:12} {ball:3} {p['net'] if p else 'MISSING':32} sheet={p['pinfunction'] if p else '-':24} pinout={b.get('name')} bank={b.get('bank')} dual={b.get('use')}")
print('\nSUPPLY/CONFIG')
for ball,p in byball.items():
 b=balls.get(ball,{})
 if not b.get('name','').startswith('P') or p['pinfunction'].startswith(('CFG','PROGRAM','INIT','DONE','TCK','TMS','TDI','TDO')):
  print(f"{ball:3} {p['pinfunction']:26} {p['net']:34} pinout={b.get('name')} bank={b.get('bank')}")
missing=set(balls)-set(byball)
print('balls absent from netlist',sorted(missing))
