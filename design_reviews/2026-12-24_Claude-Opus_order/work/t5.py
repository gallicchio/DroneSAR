from gbr import *
from collections import Counter
b,f=board();c=cpl()
im={l:ras(load(l)) for l in('F_Cu','In1_Cu','In2_Cu','In3_Cu','In4_Cu','B_Cu')}
def ring(x,y,r,l):
    a=[im[l][px(x+r*math.cos(t*math.pi/180),y+r*math.sin(t*math.pi/180))] for t in range(0,360,2)]; return round(sum(a)/180,2)
for r,rad in (('J20',1.03),):
    for p in f[r]['pads']:
        if p['net'] in('GND','V6'): print(r,p['n'],p['net'],{l:ring(p['x'],p['y'],rad,l) for l in im})
for r in('J5','J7'):
    for p in f[r]['pads'][:3]: print(r,p['n'],p['net'],{l:ring(p['x'],p['y'],.80 if p['n']=='2' else .9,l) for l in im})
def conn(p):   # fraction of perimeter band 0.1 mm outside pad that is copper on F
    a=math.radians(p['a']);w,h=p['w']/2+.1,p['h']/2+.1; k=[];n=40
    for i in range(n):
        t=-1+2*(i+.5)/n
        for u,v in((t*w,h),(t*w,-h),(w,t*h),(-w,t*h)):
            X=p['x']+u*math.cos(a)-v*math.sin(a);Y=p['y']+u*math.sin(a)+v*math.cos(a); q=px(X,Y)
            if 0<=X<=100 and 0<=Y<=58:k.append(im['F_Cu'][q])
    return round(sum(k)/len(k),2)
vh=drills('PTH')
for r in('SH1','SH2','SH3','J1','J2','J3','J4'):
    v=[(p['n'],p['net'],conn(p),sum(1 for h in vh if abs(h[0]-p['x'])<p['w']/2 and abs(h[1]-p['y'])<p['h']/2)) for p in f[r]['pads'] if 'F.Cu' in p['layers']]
    print(r,len(v),'copper around pad F: min/max',min(q[2] for q in v),max(q[2] for q in v), v[:6], 'vias in pads',sum(q[3] for q in v)); print('   zone conn',[ [y for y in p['raw'] if isinstance(y,list) and y[0]in('zone_connect',)] for p in f[r]['pads']][:1],g(f[r]['raw'],'zone_connect'))
# pad count variants
A=[p for r in c for p in f[r]['pads']]
print('pads: with F.Mask',sum('F.Mask' in p['layers'] or '*.Mask' in p['layers'] for p in A),'F.Paste&num',sum('F.Paste' in p['layers'] and bool(p['n']) for p in A), 'smd numbered',sum(p['type']=='smd' and bool(p['n']) for p in A),'all numbered',sum(bool(p['n']) for p in A))
print('uniq (n) + nonjacks',sum(len({p['n'] for p in f[r]['pads'] if p['n']}) for r in c))
print('sum per-part', Counter(type(1) for _ in A))
# courtyards / bodies: placed parts near edges south & west; closest pad to each edge
for nm,k in(('W',lambda p:p['x']),('E',lambda p:100-p['x']),('S',lambda p:p['y']),('N',lambda p:58-p['y'])):
    print(nm,sorted((round(k(p)-max(p['w'],p['h'])/2,2),r) for r in c for p in f[r]['pads'])[:8:2])
# RF line widths by layer
print(Counter((g(s,'layer')[1],g(s,'width')[1]) for s in ga(b,'segment')))
# R4102 paste
print([ (o['C'],round(sum(q[0] for q in o['poly'])/len(o['poly']),3),round(sum(q[1] for q in o['poly'])/len(o['poly']),3)) for o in load('F_Paste') if o['C']=='R4102'], [o['C'] for o in load('F_Mask') if o['C']=='R4102'])
