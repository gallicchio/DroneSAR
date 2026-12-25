from geo import *
import sys
def dump(n):
    print('##',n)
    L=0;by={}
    for s in SEG:
        if s['net']==n: l=math.hypot(s['x1']-s['x2'],s['y1']-s['y2']); by.setdefault(s['layer'],[0,set()]); by[s['layer']][0]+=l; by[s['layer']][1].add(s['w'])
    print('   tracks',{k:(round(v[0],1),sorted(v[1])) for k,v in by.items()},'vias',[(v['x'],v['y']) for v in VIA if v['net']==n])
    print('   pads',[(r+'.'+q['num'],round(q['x'],1),round(q['y'],1)) for r,f in FP.items() for q in f['pads'] if q['net']==n])
if __name__=='__main__':
    for n in sys.argv[1:]: dump(n)
