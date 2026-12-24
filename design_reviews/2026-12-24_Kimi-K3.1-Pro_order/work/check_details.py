#!/usr/bin/env python3
import sys,math,csv,collections,json
sys.path.insert(0,'work');import parse_review as p;import check_gerbers as g;import check_set as s

b=p.load_board();br=p.bom();refs={r['ref'] for r in br}
print('EXPOSED PADS / PASTE WINDOWS / VIAS')
paste,pobjs,byref=g.paste_analysis(b);holes=json.load(open('work/t3_drills.json'))
eps={'U1':'25','U2':'25','U4':'9','U11':'25','U12':'21','U13':'25','U21':'9','U22':'25','U23':'17','U24':'17','U31':'9','U32':'25','U33':'17','U34':'17','U41':'21','U42':'21','U43':'9'}
rows=[]
for ref,num in eps.items():
 f=b['fps'][ref];qs=[q for q in f['pads'] if q['number']==num]
 # Paste windows associated with the component whose centres lie in any EP source rectangle.
 wins=[]
 for o in byref[ref]:
  for q in qs:
   lx,ly=g.local_pt(f,o['x'],o['y'])
   if abs(lx-q['lx'])<=q['size'][0]/2+.06 and abs(ly-q['ly'])<=q['size'][1]/2+.06:wins.append(o);break
 vias=[]
 for h in holes:
  if h['diameter']!=.25:continue
  vx=h['x']+150;vy=158-h['y']
  for q in qs:
   # Global approximate bounding box is sufficient for the axis-aligned EP arrays (90-degree rotations).
   poly=s.poly_pad(q)
   if min(x for x,y in poly)-.01<=vx<=max(x for x,y in poly)+.01 and min(y for x,y in poly)-.01<=vy<=max(y for x,y in poly)+.01:
    vias.append(h);break
 row=dict(ref=ref,ep=num,source_features=len(qs),paste_windows=len(wins),vias=len(vias),via_drills=','.join(sorted(set(str(v['diameter']) for v in vias))),window_centres=';'.join(f"{o['x']:.4f},{o['y']:.4f}" for o in wins))
 rows.append(row);print(row)
w=csv.DictWriter(open('work/t2_exposed_pads.csv','w',newline=''),fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

print('\nPASTE AT NON-VIA HOLES')
nonvia=[h for h in b['holes'] if not (h['ref'].startswith('U') or h['ref']=='FL2')]
hits=[]
for o in pobjs:
 for h in nonvia:
  hx=h['x']-150;hy=158-h['y']
  if math.hypot(o['x']-hx,o['y']-hy)<.3:hits.append((o['ref'],o['x'],o['y'],h['ref'],h['pad'],h['drill']))
print(hits)

print('\nHOLE TO HOLE')
hs=json.load(open('work/t3_drills.json'));best=[]
for i,a in enumerate(hs):
 for c in hs[i+1:]:
  d=math.hypot(a['x']-c['x'],a['y']-c['y'])-(a['diameter']+c['diameter'])/2
  best.append((d,a,c))
best.sort(key=lambda x:x[0])
for d,a,c in best[:10]:print(d,a,c)

print('\nCOPPER TO EDGE (source vertices/endpoints, rounded corners excluded from corner candidates)')
for layer in ['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']:
 vals=[]
 for z in b['zones']:
  lays=[z['layer']] if z['layer'] else (z['layers'][1:] if z['layers'] else [])
  if layer in lays:
   for poly in z['polygons']:
    for x,y in poly:
     d=min(x-150,250-x,y-100,158-y)
     if min(x-150,250-x)>.5 and min(y-100,158-y)>.5:vals.append((d,'zone',x,y))
 for seg in p.kids(b['root'],'segment'):
  if p.val(seg,'layer')!=layer:continue
  for ep in ['start','end']:
   q=p.kid(seg,ep);x,y=p.num(q[1]),p.num(q[2]);d=min(x-150,250-x,y-100,158-y)
   if min(x-150,250-x)>.5 and min(y-100,158-y)>.5:vals.append((d,'track '+str(p.val(seg,'width')),x,y))
 for ref,f in b['fps'].items():
  if ref in ['J1','J2','J3','J4']:continue
  for q in f['pads']:
   raw=next(x for x in f['raw'] if isinstance(x,list) and x[0]=='pad' and x[1]==q['number'] and p.num(p.kid(x,'at')[1])==q['lx'] and p.num(p.kid(x,'at')[2])==q['ly'])
   lays=p.kid(raw,'layers')[1:]
   if layer not in lays and '*.Cu' not in lays:continue
   for x,y in s.poly_pad(q):
    d=min(x-150,250-x,y-100,158-y)
    if min(x-150,250-x)>.5 and min(y-100,158-y)>.5:vals.append((d,'pad '+ref+'/'+q['number'],x,y))
 vals.sort();print(layer,vals[:5])

print('\nHEADER PIN 1')
f=b['fps']['J20'];print('pin1',f['pads'][0],'pin2',f['pads'][1],'east distance',250-f['pads'][0]['x'],'south distance',158-f['pads'][0]['y'])

print('\nHAND-SOLDER SOLID-ZONE PADS')
for ref in ['SH1','SH2','SH3','J1','J2','J3','J4','J20']:
 f=b['fps'][ref];zc=collections.Counter()
 for q in f['raw']:
  if isinstance(q,list) and q[0]=='pad' and p.val(q,'net')=='GND':zc[p.val(q,'zone_connect','default')]+=1
 print(ref,zc)
