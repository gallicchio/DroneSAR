#!/usr/bin/env python3
import sys,os,re,json,math,csv,collections,hashlib
sys.path.insert(0,'work');import parse_review as p;import check_gerbers as g
G='project/order/gerbers/'

def extents(path):
    xs=[];ys=[];fmt='';units='';func='';regions=0;flashes=draws=0;tools=[]
    for line in open(path,errors='replace'):
        if line.startswith('%FS'):fmt=line.strip()
        if line.startswith('%MO'):units=line.strip()
        if line.startswith('%TF.FileFunction'):func=line.strip()
        if line.strip()=='G36*':regions+=1
        scale=1e5 if 'X45' in fmt else 1e6
        if re.search(r'D0[123]\*$',line.strip()):
            for m in re.finditer(r'X(-?\d+)',line):xs.append(int(m.group(1))/scale)
            for m in re.finditer(r'Y(-?\d+)',line):ys.append(int(m.group(1))/scale)
        if re.search(r'D03\*',line):flashes+=1
        if re.search(r'D01\*',line):draws+=1
    return dict(file=os.path.basename(path),function=func,format=fmt,units=units,xmin=min(xs) if xs else None,xmax=max(xs) if xs else None,ymin=min(ys) if ys else None,ymax=max(ys) if ys else None,regions=regions,flashes=flashes,draws=draws)

def drills(path):
    tools={};cur=None;hits=[];slots=[];metric=False
    for ln,line in enumerate(open(path),1):
        s=line.strip()
        if s=='METRIC':metric=True
        m=re.match(r'T(\d+)C([\d.]+)',s)
        if m:
            cur=m.group(1);tools[cur]=float(m.group(2));continue
        m=re.match(r'T(\d+)$',s)
        if m:cur=m.group(1);continue
        m=re.match(r'X(-?[\d.]+)Y(-?[\d.]+)(?:G85X(-?[\d.]+)Y(-?[\d.]+))?',s)
        if m and cur:
            a=tuple(float(m.group(i)) for i in [1,2]);hits.append((cur,*a))
            if m.group(3):slots.append((cur,*a,float(m.group(3)),float(m.group(4))))
    return tools,hits,slots

def poly_pad(q):
    sx,sy=q['size'];shape=q['shape'];a=q['angle']
    if shape=='circle':return [(q['x']+sx/2*math.cos(2*math.pi*i/32),q['y']+sx/2*math.sin(2*math.pi*i/32)) for i in range(32)]
    pts=[]
    for x,y in [(-sx/2,-sy/2),(sx/2,-sy/2),(sx/2,sy/2),(-sx/2,sy/2)]:
        dx,dy=p.krot(x,y,a);pts.append((q['x']+dx,q['y']+dy))
    return pts

def point_in(pt,poly):
    x,y=pt;inside=False
    for i in range(len(poly)):
        x1,y1=poly[i];x2,y2=poly[(i+1)%len(poly)]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1:inside=not inside
    return inside

def segdist(a,b,c,d):
    def pd(p,a,b):
        dx=b[0]-a[0];dy=b[1]-a[1]
        if dx==dy==0:return math.hypot(p[0]-a[0],p[1]-a[1])
        t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
        return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
    return min(pd(a,c,d),pd(b,c,d),pd(c,a,b),pd(d,a,b))
def polydist(a,b):
    if point_in(a[0],b) or point_in(b[0],a):return 0
    return min(segdist(a[i],a[(i+1)%len(a)],b[j],b[(j+1)%len(b)]) for i in range(len(a)) for j in range(len(b)))

def mask_gaps(b):
    rows=[]
    for side,layer in [('Top','F.Mask'),('Bottom','B.Mask')]:
        pads=[]
        for ref,f in b['fps'].items():
            for q in f['pads']:
                if not q['number']:continue
                raw=next(x for x in f['raw'] if isinstance(x,list) and x[0]=='pad' and len(x)>3 and x[1]==q['number'] and p.num(p.kid(x,'at')[1])==q['lx'] and p.num(p.kid(x,'at')[2])==q['ly'])
                lays=p.kid(raw,'layers')[1:]
                if layer not in lays and not any(x.endswith('.Mask') and x.startswith('*') for x in lays):continue
                pads.append(dict(ref=ref,num=q['number'],x=q['x'],y=q['y'],poly=poly_pad(q)))
        best=[]
        for i,a in enumerate(pads):
            for j in range(i+1,len(pads)):
                b2=pads[j]
                if a['ref']==b2['ref'] and a['num']==b2['num']:continue
                if math.hypot(a['x']-b2['x'],a['y']-b2['y'])>4:continue
                d=polydist(a['poly'],b2['poly'])
                if d>.005:best.append((d,a['ref'],a['num'],b2['ref'],b2['num']))
        best.sort()
        rows.append((side,best))
    return rows

if __name__=='__main__':
    b=p.load_board();files=[]
    for fn in sorted(os.listdir(G)):
        if fn.endswith('.gbr'):
            row=extents(G+fn);files.append(row)
    w=csv.DictWriter(open('work/t3_gerber_files.csv','w',newline=''),fieldnames=list(files[0]));w.writeheader();w.writerows(files)
    for r in files:print(r)
    print('\nDRILLS')
    allhits=[]
    for fn in ['DroneSAR-C-PTH.drl','DroneSAR-C-NPTH.drl']:
        tools,hits,slots=drills(G+fn);print(fn,'tools',tools,'counts',collections.Counter(t for t,x,y in hits),'slots',slots)
        for t,x,y in hits:allhits.append(dict(file=fn,tool=t,diameter=tools[t],x=x,y=y))
    # Compare every drill to board vias and pad holes in the Gerber coordinate frame.
    expected=[]
    for v in b['vias']:expected.append(dict(kind='via',ref='',x=v['x']-150,y=158-v['y'],diameter=v['drill']))
    for h in b['holes']:expected.append(dict(kind='pad',ref=h['ref'],x=h['x']-150,y=158-h['y'],diameter=h['drill'][0]))
    unmatched=[]
    for h in allhits:
        candidates=[e for e in expected if abs(e['diameter']-h['diameter'])<.0001 and abs(e['x']-h['x'])<=.000501 and abs(e['y']-h['y'])<=.000501]
        if not candidates:unmatched.append(h)
    missing=[]
    for e in expected:
        if not any(abs(e['diameter']-h['diameter'])<.0001 and abs(e['x']-h['x'])<=.000501 and abs(e['y']-h['y'])<=.000501 for h in allhits):missing.append(e)
    print('expected holes',len(expected),'actual',len(allhits),'unmatched actual',unmatched,'missing expected',missing)
    json.dump(allhits,open('work/t3_drills.json','w'))
    print('\nMASK GAPS')
    gaps=mask_gaps(b)
    for side,best in gaps:
        print(side,best[:20])
        with open('work/t3_mask_gaps_'+side+'.csv','w',newline='') as f:
            w=csv.writer(f);w.writerow(['gap_mm','ref1','pad1','ref2','pad2']);w.writerows(best)
    print('\nEDGE PADS')
    for ref,f in b['fps'].items():
        for q in f['pads']:
            poly=poly_pad(q)
            if min(x for x,y in poly)<=150.001 or max(x for x,y in poly)>=249.999 or min(y for x,y in poly)<=100.001 or max(y for x,y in poly)>=157.999:
                print(ref,q['number'],q['net'],'bounds',min(x for x,y in poly),max(x for x,y in poly),min(y for x,y in poly),max(y for x,y in poly))
    print('\nRELEASE HASHES')
    for line in open('project/order/RELEASE_FILES.txt'):
        m=re.match(r'(\S+)\s+(\d+) bytes\s+sha256 ([0-9a-f]{16})$',line.strip())
        if not m:continue
        fn,size,sha=m.group(1),int(m.group(2)),m.group(3);path='project/order/'+fn
        if not os.path.exists(path):print('MISSING',fn);continue
        data=open(path,'rb').read();actual=hashlib.sha256(data).hexdigest()[:16]
        print(fn,'PASS' if len(data)==size and actual==sha else ('FAIL',len(data),actual))
