#!/usr/bin/env python3
"""Plants faults in the pads of the head's hand-soldered parts, in memory, and asks that check_lands.py finds each: python3 tools/prove_lands.py (a second)

The header end for end against the digitizer's socket is tools/mate_check.py's to find.
"""
import json, os, sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import check_lands as C
feet=C.read(R+"/head/hardware/DroneSAR-C.kicad_pcb"); T=json.load(open(R+"/head/gen/lands.json"))
def ask(key,change):
    out=[]
    for name,ref,back,pads in feet:
        if name.startswith(key): out+=C.faults(T[name],[change(p) for p in pads],back)
    return out
turn=lambda p:(*p[:6],p[7],p[6],*p[8:])
quarter=lambda p:(p[0],p[1],p[2],-p[4],p[3],p[5]+90,*p[6:])
move=lambda d:lambda p:(*p[:3],p[3]+d,*p[4:])
swap=lambda p:(*p[:3],2.54-p[3],*p[4:])
endfor=lambda p:(str(41-int(p[0])),*p[1:])
bad=0
for what,key,ch in [("205 as it is","Laird_BMI-S-205",lambda p:p),("205, pads' sides exchanged","Laird_BMI-S-205",turn),("205, the whole turned a quarter","Laird_BMI-S-205",quarter),("205 moved 0.6","Laird_BMI-S-205",move(.6)),
   ("203 as it is","Laird_BMI-S-203",lambda p:p),("203, pads' sides exchanged","Laird_BMI-S-203",turn),("203 moved 0.6","Laird_BMI-S-203",move(.6)),
   ("jack as it is","SMA_",lambda p:p),("jack, pads turned","SMA_",turn),("jack 0.5 further in","SMA_",move(-.5)),
   ("jack, lower pads missing","SMA_",lambda p:p if "F" in p[10] else ("",*p[1:7],0,*p[8:])),("jack, centre pad on the back","SMA_",lambda p:(*p[:10],"B") if p[0]=="1" else p),
   ("header as it is","PinHeader",lambda p:p),("header moved 0.2","PinHeader",move(.2)),("header, rows exchanged","PinHeader",swap),("header, numbered from the other end","PinHeader",endfor)]:
    f=ask(key,ch); bad+=bool(f)==what.endswith("as it is"); print("%-36s %s"%(what,"FOUND: "+f[0][:90] if f else "no fault"))
print("%d wrong"%bad); sys.exit(1 if bad else 0)
