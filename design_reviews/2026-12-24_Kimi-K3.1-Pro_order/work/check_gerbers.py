#!/usr/bin/env python3
import sys,re,math,csv,json,collections
sys.path.insert(0,'work')
import parse_review as p
G='project/order/gerbers/'

def gerber_objects(path):
    objs=[];ref='';pad='';ap='';region=False
    apertures={};macros={}
    for ln,line in enumerate(open(path),1):
        s=line.strip()
        m=re.match(r'%ADD(\d+)([^,*]+)(?:,([^*]+))?\*%',s)
        if m:apertures[m.group(1)]=(m.group(2),m.group(3) or '')
        m=re.match(r'%TO.C,([^*]+)\*%',s)
        if m:ref=m.group(1)
        m=re.match(r'%TO.P,([^,*]+),([^,*]+)',s)
        if m:ref,pad=m.group(1),m.group(2)
        if s=='%TD*%':ref=pad=''
        m=re.match(r'D(\d+)\*',s)
        if m and int(m.group(1))>=10:ap=m.group(1)
        if s=='G36*':region=True
        if s=='G37*':region=False
        m=re.match(r'(?:G0[123]\*?)?X(-?\d+)Y(-?\d+)D0([123])\*',s)
        if m:
            x=int(m.group(1))/1e6;y=int(m.group(2))/1e6;d=int(m.group(3))
            objs.append(dict(line=ln,ref=ref,pad=pad,ap=ap,x=x,y=y,d=d,region=region,aperture=apertures.get(ap)))
        elif re.search(r'D0[123]\*$',s) and ('X' in s or 'Y' in s):
            # Arcs and modal coordinates retained for extents separately if needed.
            pass
    return objs,apertures

def local_pt(f,x,y):
    # Gerber -> board -> footprint-local coordinates.
    bx=x+150;by=158-y
    return p.krot(bx-f['x'],by-f['y'],-f['angle'])

def inside_pad(pt,pad,tol=.06):
    x,y=local_pt(pt,pad[0],pad[1]) if False else (0,0)

def paste_analysis(b):
    objs,aps=gerber_objects(G+'DroneSAR-C-F_Paste.gbr')
    bobjs,baps=gerber_objects(G+'DroneSAR-C-B_Paste.gbr')
    byref=collections.defaultdict(list)
    for o in objs+bobjs:
        if o['d']==3 and o['ref']:byref[o['ref']].append(o)
    rows=[]
    for ref,f in b['fps'].items():
        expected=[q for q in f['pads'] if q['type']=='smd']
        obs=byref.get(ref,[])
        missing=[];counts={}
        for q in expected:
            # A paste-window centre must lie inside the board pad rectangle (0.06 mm tolerance).
            n=0
            for o in obs:
                lx,ly=local_pt(f,o['x'],o['y']);px,py=q['lx'],q['ly'];sx,sy=q['size']
                if abs(lx-px)<=sx/2+.06 and abs(ly-py)<=sy/2+.06:n+=1
            counts[q['number']]=counts.get(q['number'],0)+n
            if n==0:missing.append(q['number'])
        rows.append(dict(ref=ref,value=f['value'],side=f['side'],smd_pads=len(expected),paste_objects=len(obs),missing_pads=','.join(missing),
                         status='NO SMD PADS' if not expected else ('PASS' if not missing and obs else ('NO PASTE' if not obs else 'MISSING'))))
    return rows,objs+bobjs,byref

def mask_analysis(b):
    out={}
    for side,fn in [('Top','DroneSAR-C-F_Mask.gbr'),('Bottom','DroneSAR-C-B_Mask.gbr')]:
        objs,aps=gerber_objects(G+fn);flashes=[o for o in objs if o['d']==3]
        byref=collections.defaultdict(list)
        for o in flashes:
            if o['ref']:byref[o['ref']].append(o)
        rows=[]
        for ref,f in b['fps'].items():
            if side=='Top' and f['side']!='Top':continue
            obs=byref.get(ref,[]);missing=[]
            groups=collections.defaultdict(list)
            expected=[]
            for q in f['pads']:
                lays=p.kid(q['raw'],'layers')[1:]
                if ('F.Mask' if side=='Top' else 'B.Mask') in lays or '*.Mask' in lays:expected.append(q)
            for q in expected:
                if q['number']:groups[q['number']].append(q)
            for number,qs in groups.items():
                found=False
                for q in qs:
                    for o in obs:
                        lx,ly=local_pt(f,o['x'],o['y']);sx,sy=q['size']
                        if abs(lx-q['lx'])<=sx/2+.07 and abs(ly-q['ly'])<=sy/2+.07:found=True;break
                    if found:break
                if not found:missing.append(number)
            rows.append(dict(ref=ref,pads=len(expected),mask_objects=len(obs),missing=','.join(missing),status=('PASS' if not missing else 'MISSING') if expected else 'NO '+side.upper()+' PADS'))
        # Exact via-centre openings, within 0.011 mm of the source coordinates.
        via_open=[]
        for v in b['vias']:
            vx,vy=v['x']-150,158-v['y']
            near=[o for o in flashes if not o['ref'] and math.hypot(o['x']-vx,o['y']-vy)<.011]
            if near:via_open.append((vx,vy,near))
        out[side]=(rows,objs,aps,via_open)
    return out

def silk_analysis(b):
    texts=[];marks=[]
    for ref,f in b['fps'].items():
        for pr in p.kids(f['raw'],'property'):
            if p.val(pr,'layer') in ['F.SilkS','B.SilkS'] and not p.kid(pr,'hide'):
                font=p.kid(p.kid(pr,'effects'),'font');size=p.kid(font,'size');th=p.num(p.val(font,'thickness'))
                at=p.kid(pr,'at');dx,dy=p.krot(p.num(at[1]),p.num(at[2]),f['angle'])
                texts.append(dict(ref=ref,text=pr[2],kind=pr[1],side=f['side'],x=f['x']+dx-150,y=158-(f['y']+dy),height=p.num(size[2]),width=p.num(size[1]),stroke=th))
        for typ in ['fp_text','gr_text']:
            for g in p.kids(f['raw'],typ):
                if p.val(g,'layer') not in ['F.SilkS','B.SilkS'] or p.kid(g,'hide'):continue
                font=p.kid(p.kid(g,'effects'),'font');size=p.kid(font,'size')
                texts.append(dict(ref=ref,text=g[2],kind=typ,side=f['side'],height=p.num(size[2]),width=p.num(size[1]),stroke=p.num(p.val(font,'thickness'))))
        silk=[]
        for typ in ['fp_line','fp_arc','fp_circle','fp_rect','fp_poly']:
            for g in p.kids(f['raw'],typ):
                if p.val(g,'layer') in ['F.SilkS','B.SilkS']:silk.append((typ,g))
        marks.append(dict(ref=ref,silk_graphics=len(silk),types=','.join(sorted(set(x[0] for x in silk)))))
    for typ,g in b['graphics']:
        if typ=='gr_text' and p.val(g,'layer') in ['F.SilkS','B.SilkS']:
            font=p.kid(p.kid(g,'effects'),'font');size=p.kid(font,'size');at=p.kid(g,'at')
            texts.append(dict(ref='',text=g[1],kind=typ,side='Top' if p.val(g,'layer')=='F.SilkS' else 'Bottom',x=p.num(at[1])-150,y=158-p.num(at[2]),height=p.num(size[2]),width=p.num(size[1]),stroke=p.num(p.val(font,'thickness'))))
    return texts,marks

if __name__=='__main__':
    b=p.load_board()
    rows,paste,byref=paste_analysis(b)
    w=csv.DictWriter(open('work/t2_paste.csv','w',newline=''),fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('PASTE',collections.Counter(r['status'] for r in rows))
    for r in rows:
        if r['status'] not in ['PASS','NO SMD PADS'] or r['ref'] in ['R4102','SH1','SH2','SH3','J20','J1','J2','J3','J4']:
            print(r)
    print('Paste on hand/DNP',[(r['ref'],r['paste_objects']) for r in rows if r['ref'] in ['R4102','SH1','SH2','SH3','J20']])
    masks=mask_analysis(b)
    for side,(mr,objs,aps,vo) in masks.items():
        w=csv.DictWriter(open('work/t2_mask_'+side+'.csv','w',newline=''),fieldnames=list(mr[0]));w.writeheader();w.writerows(mr)
        print('MASK',side,collections.Counter(r['status'] for r in mr),'objects',len(objs),'flashes',sum(o['d']==3 for o in objs),'via openings',len(vo))
        for r in mr:
            if r['status']!='PASS':print(r)
        print('via open sample',vo[:5])
    texts,marks=silk_analysis(b)
    w=csv.DictWriter(open('work/t2_silk_text.csv','w',newline=''),fieldnames=['ref','text','kind','side','x','y','height','width','stroke']);w.writeheader();w.writerows(texts)
    w=csv.DictWriter(open('work/t2_silk_marks.csv','w',newline=''),fieldnames=list(marks[0]));w.writeheader();w.writerows(marks)
    print('SILK text count',len(texts),'minimum height',min((t['height'] for t in texts),default=None),'minimum stroke',min((t['stroke'] for t in texts),default=None))
    print('Jack labels',[(r,[t['text'] for t in texts if t['ref']==r]) for r in ['J1','J2','J3','J4','J5','J6','J7','J8','J9','J10','J20']])
    print('TP labels',[(r,[t['text'] for t in texts if t['ref']==r]) for r in ['TP1','TP2','TP3','TP4','TP5','TP6','TP7','TP8','TP9']])
    t1=list(csv.DictReader(open('work/t1_all.csv')))
    print('orientation critical with no silk graphics',[(x['ref'],x['value']) for x in t1 if x['required']=='True' and next(m for m in marks if m['ref']==x['ref'])['silk_graphics']==0])
    print('all with no silk graphics',[(m['ref'],b['fps'][m['ref']]['value']) for m in marks if m['silk_graphics']==0])
