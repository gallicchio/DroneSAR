from geo import *
import sys
def d(a,b): return math.hypot(a['x']-b['x'],a['y']-b['y'])
for r in sys.argv[1:]:
    f=FP[r]; print('##',r,f['x'],f['y'])
    done=set()
    for q in f['pads']:
        if not q['net'] or q['net'].startswith('unconn') or (q['num'],round(q['x'],2)) in done or not q['num']: continue
        done.add((q['num'],round(q['x'],2)))
        vs=sorted([(round(d(q,v),2),v['d']) for v in VIA if v['net']==q['net']])[:3]
        n=sum(1 for v in VIA if v['net']==q['net'] and abs(v['x']-q['x'])<max(q['w'],q['h'])/2+.05 and abs(v['y']-q['y'])<max(q['w'],q['h'])/2+.05)
        cs=sorted([(round(d(q,p),2),rr) for rr,g in FP.items() if rr[0]=='C' for p in g['pads'] if p['net']==q['net'] and q['net']!='GND'])[:3]
        print('  ',q['num'],q['net'],(round(q['x'],2),round(q['y'],2)),'vias near',vs,'in pad',n,'caps',cs)
