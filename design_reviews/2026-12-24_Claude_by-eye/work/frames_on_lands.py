"""Do the frames' feet stand on the board's lands? Feet from Laird's catalogue (Standard Design Shields, pages 9 and 11), lands from the board file."""
import sys, os, math
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),*['..']*3)); sys.path[:0]=[R+'/tools',R+'/head/gen']
import board_info as BI
from sexp import parse,kids,kid,val
FR={'BMI-S-203':((26.21,2.61),(26.21,2.61)),'BMI-S-205':((38.10,2.55),(25.40,2.20))}   # (length, corner foot) of the two sides; then 3.00 notch, 3.00 foot, ...
def feet(L,c):
    out,x=[(0,c)],c
    while x+6+c<=L+0.05: out.append((x+3,x+6)); x+=6
    assert abs(x+3+c-L)<0.03,(L,x); return [(a-L/2,b-L/2) for a,b in out+[(L-c,L)]]
def union(iv):
    m=[]
    for a,b in sorted(iv):
        if m and a<=m[-1][1]+1e-6: m[-1][1]=max(b,m[-1][1])
        else: m.append([a,b])
    return m
d=parse(open(BI.PCB,encoding='utf-8').read())[0]; f=lambda n,i:float(val(n,i)); box={}
for fp in kids(d,'footprint'):
    ref=next((val(p,2) for p in kids(fp,'property') if val(p)=='Reference'),'')
    if not ref.startswith('SH'): continue
    k=next(k for k in FR if k in val(fp,1)); at=kid(fp,'at'); rot=f(at,3) if len(at)>3 else 0
    P=[(f(kid(p,'at'),1),f(kid(p,'at'),2),f(kid(p,'size'),1),f(kid(p,'size'),2)) for p in kids(fp,'pad')]
    worst=9; across=9
    for axis,(L,c) in enumerate(FR[k]):
        other=FR[k][1-axis][0]/2
        for side in (-1,1):
            row=[(p[axis]-p[2+axis]/2,p[axis]+p[2+axis]/2) for p in P if abs(p[1-axis]-side*other)<p[3-axis]/2]
            inn=min(p[3-axis]/2-abs(p[1-axis]-side*(other-0.1)) for p in P if abs(p[1-axis]-side*other)<p[3-axis]/2); across=min(across,inn-0.1)
            for a,b in feet(L,c):
                g=[min(a-x,y-b) for x,y in union(row) if x<b and y>a]; worst=min(worst,max(g) if g else -9)
    w,h=FR[k][0][0],FR[k][1][0]
    if round(rot)%180: w,h=h,w
    box[ref]=(f(at,1)-w/2,f(at,1)+w/2,f(at,2)-h/2,f(at,2)+h/2)
    print(ref,k,'turned',rot,'| every foot on its land, least overlap along the wall %.2f mm, across it %.2f mm'%(worst,across),'| frame x %.2f..%.2f y %.2f..%.2f'%box[ref])
c=(26.67-26.21)/2
print('frames apart %.2f and %.2f mm; covers on %.2f and %.2f mm'%(box['SH2'][0]-box['SH1'][1],box['SH3'][0]-box['SH2'][1],box['SH2'][0]-box['SH1'][1]-2*c,box['SH3'][0]-box['SH2'][1]-2*c))
