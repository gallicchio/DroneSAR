from lib import *
b,f=board(); c=cpl(); code={}
for l in bom():
    for r in l['Designator'].split(','): code[r]=(l['LCSC Part #'],l['Comment'],l['Footprint'])
def fit(j,x,y,a,brd):
    res=[];un=[]
    for p in j['pads']:
        dx,dy=p['x'],p['y']; t=math.radians(a)
        X=x+dx*math.cos(t)-dy*math.sin(t);Y=y+dx*math.sin(t)+dy*math.cos(t)
        cand=[q for q in brd if q['n']==p['n']]
        near=min(brd,key=lambda q:math.hypot(q['x']-X,q['y']-Y))
        if cand:
            q=min(cand,key=lambda q:math.hypot(q['x']-X,q['y']-Y)); d=math.hypot(q['x']-X,q['y']-Y)
        else: d=None
        res.append((p['n'],d,near['n'],math.hypot(near['x']-X,near['y']-Y)))
    return res
if __name__=='__main__':
    print(len(f),'footprints',len(c),'cpl',len(code),'bom')
    out=open('t1_full.txt','w')
    bad=[]
    for r in sorted(c,key=lambda s:(re.sub(r'\d','',s),int(re.sub(r'\D','',s)))):
        x,y,s,a=c[r]; cd=code[r][0]; j=jlc(cd); F=f[r]
        brd=[p for p in F['pads'] if p['n']!='' and ('F.Cu' in p['layers'] or '*.Cu' in p['layers'])]
        p1=next((p for p in brd if p['n']=='1'),None)
        base='%-6s %-9s %-14s kicad(%.3f,%.3f,%g) up(%.3f,%.3f,%g) pad1(%.3f,%.3f)'%(r,cd,code[r][1][:14],F['x'],F['y'],F['rot'],x,y,a,p1['x'],p1['y'])
        if not j: print(base,'NO DRAWING',file=out); bad.append(base+' NO DRAWING'); continue
        R=fit(j,x,y,a,brd)
        miss=[q for q in R if q[1] is None]; w=max((q for q in R if q[1] is not None),key=lambda q:q[1]); cross=[q for q in R if q[2]!=q[0]]
        # mean offset
        others=[round(max((q[1] if q[1] is not None else 9) for q in fit(j,x,y,a+k,brd)),2) for k in(90,180,270)]
        line='%s worst %.3f@%s npads j%d/b%d nearest-wrong %s unmatched %s | worst at +90/180/270 %s | %s | orig-shift %.3f'%(base,w[1],w[0],len(j['pads']),len(brd),[(q[0],q[2],round(q[3],2)) for q in cross],[q[0] for q in miss],others,re.search('package`([^`]*)',j['para']).group(1),math.hypot(F['x']-x,F['y']-y))
        print(line,file=out)
        if r[0] not in 'RC' or w[1]>.12 or cross: print(line)
    print('\n'.join(bad))
