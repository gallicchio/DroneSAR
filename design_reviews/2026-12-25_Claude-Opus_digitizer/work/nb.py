# neighbours and reference copper of the quiet and fast lines
from shp import *
import sys
from collections import defaultdict
GN={l:copper('GND',l) for l in ('F.Cu','In1.Cu','In4.Cu','B.Cu')}
def segs(n,l=None): return [s for s in SEG if s['net']==n and (l is None or s['layer']==l) and (s['x1'],s['y1'])!=(s['x2'],s['y2'])]
REF={'F.Cu':'In1.Cu','B.Cu':'In4.Cu'}
def ref(n):
    bad=0;tot=0;where=[]
    for s in segs(n):
        if s['layer'] not in REF: continue
        L=LineString([(s['x1'],s['y1']),(s['x2'],s['y2'])]); k=max(2,int(L.length/.1)); g=GN[REF[s['layer']]]
        for i in range(k):
            p=L.interpolate((i+.5)/k,normalized=True); tot+=L.length/k
            if not g.contains(p.buffer(s['w']/2)): bad+=L.length/k; where.append((round(p.x,1),round(p.y,1)))
    return tot,bad,where[:1]+where[-1:]
def neigh(n,own,maxd=.8):
    d=defaultdict(lambda:[9,0])
    for s in segs(n):
        L=LineString([(s['x1'],s['y1']),(s['x2'],s['y2'])]); k=max(2,int(L.length/.1))
        for t in SEG:
            if t['layer']!=s['layer'] or t['net'] in own or t['net']=='GND' or (t['x1'],t['y1'])==(t['x2'],t['y2']): continue
            M=LineString([(t['x1'],t['y1']),(t['x2'],t['y2'])])
            g0=L.distance(M)-(s['w']+t['w'])/2
            if g0>maxd: continue
            d[t['net']][0]=min(d[t['net']][0],round(g0,2))
            d[t['net']][1]+=sum(L.length/k for i in range(k) if L.interpolate((i+.5)/k,normalized=True).distance(M)-(s['w']+t['w'])/2<maxd)
    return sorted([(v[0],k2,round(v[1],1)) for k2,v in d.items() if v[1]>.3])
groups=[('I1P','I1N'),('Q1P','Q1N'),('I2P','I2N'),('Q2P','Q2N'),('CKA_P','CKA_N'),('CKB_P','CKB_N'),('CLK50P','CLK50N'),('CLKP','CLKN'),('ADA_DCO',),('ADB_DCO',),('ETH_RXC',),('PHY_TXC',),('ETH_TXC',),('MDI0P','MDI0N'),('MDI1P','MDI1N'),('MDI2P','MDI2N'),('MDI3P','MDI3N'),('USB_DP','USB_DM')]+[(f'{c}_{a}P',f'{c}_{a}N') for c in('I1','Q1','I2','Q2') for a in 'OX']+[(f'{c}_AP',f'{c}_AN') for c in('I1','Q1','I2','Q2')]
for g in groups:
    for n in g:
        t,b,w=ref(n); print(n,'len %.1f without ground beneath %.1f'%(t,b),w if b else '','| neighbours <0.8:',neigh(n,g)[:7])
