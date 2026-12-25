#!/usr/bin/env python3
import json,math
B=json.load(open('work/board.json'));S=B['segments']
def pdist(p,a,b):
 x,y=p;ax,ay=a;bx,by=b;dx=bx-ax;dy=by-ay
 if dx==dy==0:return math.hypot(x-ax,y-ay)
 t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
 return math.hypot(x-ax-t*dx,y-ay-t*dy)
def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def intersect(a,b,c,d):
 o1,o2,o3,o4=orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
 return ((o1>0 and o2<0) or (o1<0 and o2>0)) and ((o3>0 and o4<0) or (o3<0 and o4>0))
def sd(a,b):
 if max(a['start'][0],a['end'][0])+1<min(b['start'][0],b['end'][0]) or max(b['start'][0],b['end'][0])+1<min(a['start'][0],a['end'][0]) or max(a['start'][1],a['end'][1])+1<min(b['start'][1],b['end'][1]) or max(b['start'][1],b['end'][1])+1<min(a['start'][1],a['end'][1]):return 99
 if intersect(a['start'],a['end'],b['start'],b['end']):return 0
 return min(pdist(a['start'],b['start'],b['end']),pdist(a['end'],b['start'],b['end']),pdist(b['start'],a['start'],a['end']),pdist(b['end'],a['start'],a['end']))
nets=sorted(set(s['net'] for s in S if s['net'].startswith(('CLK','CKA','CKB','ADA','ADB','U21_D','U22_D','ETH_','PHY_','MDI','USB_','I1','I2','Q1','Q2'))))
with open('work/signal_neighbors.txt','w') as f:
 for n in nets:
  best=(99,'')
  for a in [s for s in S if s['net']==n]:
   for b in S:
    if b['net']==n or b['layer']!=a['layer']:continue
    d=sd(a,b)-(a['width']+b['width'])/2
    if d<best[0]:best=(d,b['net'])
  f.write(f'{n}: nearest={best[1]} edge-clearance={best[0]:.3f} mm\n')
