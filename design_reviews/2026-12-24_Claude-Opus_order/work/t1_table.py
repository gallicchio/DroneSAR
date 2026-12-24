from lib import *
exec(open('t1.py').read().split("if __name__")[0])
src={'U1':'lmx2491 p4 pin table','U2':'hmc431 p3 outline: dot, pin 1 top left','U3':'opa1611 (JLC dot at 1)','U4':'qpl9503 p5-6: terminal 1 mark','U6':'sn65lvds1','U7':'ti/sn74lvc1g17','U11':'pe43711 p28-29: dot','U12':'qpa9501 p6: reference mark','U13':'pe42442 p10: dot','U14':'sky13351 p1-2, p7 fig 12-13','U15':'ti/sn74lvc2g04','U22':'adl5380 table 3, p34 fig 104','U23':'ths4541 p3','U41':'tps7a47','U43':'tps7a49','U44':'lp5907','U51':'24aa025e48','U52':'tmp1075','U53':'ads1115','Y1':'ot2el p2-3: #1 lower left, #1 tri-state','D1':'smaj7a p1: band = cathode; JLC bar at pad 1; pad 1 = V6','D2':'smaj26a p1,p5: band = cathode; JLC bar at pad 1; pad 1 = V12F','D20':'bidirectional part: turn harmless','FL1':'dea165538-2263 p2: mark at (1)','FL2':'lfcn-6000 p1: 1 in, 3 out; reciprocal','T20':'hhm1907b1 p2: mark at (1), 1 = unbalanced','J5':'bwmmcx-ke p6: four-fold symmetric; JLC numbers centre 5','J1':'no drawing; footprint only fits threaded end off the edge','L401':'unpolarized'}
alias={'U21':'U4','U31':'U4','U32':'U22','U24':'U23','U33':'U23','U34':'U23','U42':'U41','U45':'U44','U46':'U44','D30':'D20','FL20':'FL1','FL30':'FL1','T21':'T20','T30':'T20','T31':'T20','L2101':'L401','L3101':'L401',**{'J%d'%i:'J5' for i in range(6,11)},**{'J%d'%i:'J1' for i in(2,3,4)}}
rows=[];bad=0
for r in sorted((k for k in c if k[0] not in 'RC'),key=lambda s:(re.sub(r'\d','',s),int(re.sub(r'\D','',s)))):
    x,y,s,a=c[r];F=f[r];j=jlc(code[r][0]);brd=[p for p in F['pads'] if p['n'] and p['type']!='x' and ('F.Cu' in p['layers'] or '*.Cu' in p['layers'])]
    p1=next(p for p in brd if p['n']=='1')
    if j:
        R=fit(j,x,y,a,brd); pos=max(q[3] for q in R); w=max((q[1] for q in R if q[1] is not None)); 
        J1=next(p for p in j['pads'] if p['n']=='1'); jp='(%.2f, %.2f)'%(J1['x'],J1['y'])
        if r[0]=='J': res='yes by position (%.2f mm); names differ'%pos
        else: res='yes' if not any(q[2]!=q[0] for q in R) else '**NO**'
        ws='%.2f'%w if r[0]!='J' else '%.2f'%pos
    else: jp,res,ws='none','no drawing','-'
    if 'NO' in res: bad+=1
    rows.append('| %s | %s | (%.2f, %.2f) | %g | %s | %g | %s | %s | %s |'%(r,code[r][0],p1['x'],p1['y'],F['rot']%360,jp,a,res,ws,src[alias.get(r,r)]))
open('T1_table.md','w').write('| part | code | board pad 1 (top) | board rot | pad 1 in JLC drawing | upload rot | every pad on its number | worst mm | data sheet pin 1 / how known |\n|---|---|---|---|---|---|---|---|---|\n'+'\n'.join(rows)+'\n')
print(len(rows),bad)
rc=[k for k in c if k[0] in 'RC']; w=[]
for r in rc:
    j=jlc(code[r][0])
    if j: x,y,s,a=c[r]; w.append(max(q[1] for q in fit(j,x,y,a,[p for p in f[r]['pads'] if p['n']])))
print(len(rc),len(w),max(w)); nat=cpl('kicad_native'); print('moved',[r for r in c if c[r][:2]!=nat[r][:2]],'native vs board',max(abs(nat[r][0]-f[r]['x'])+abs(nat[r][1]-f[r]['y']) for r in c),[r for r in c if (nat[r][3]-f[r]['rot'])%360])
