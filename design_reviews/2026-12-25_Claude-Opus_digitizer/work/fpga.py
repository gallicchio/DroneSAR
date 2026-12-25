from kp import *
import csv
c,n,p=netlist()
rows=list(csv.reader(open(B+'../datasheets/FPGA-SC-02033-2-0-ECP5U-25-Pinout.csv')))
for i,r in enumerate(rows[:12]): print(i,r)
print()
hdr=rows[8]
bi=hdr.index('CABGA256')
at={}
for r in rows[9:]:
    if len(r)>bi and r[bi] not in('-',''):
        at.setdefault(r[bi],[]).append(r)
exec(open(B+'../gen/fpga.py').read().split('def problems')[0])
byb={}
for (r,q),(nm,f) in p.items():
    if r=='U10': byb[q]=(nm,f)
print(len(at),len(byb), set(at)-set(byb), set(byb)-set(at))
inv={v[0]:(k,v[1]) for k,v in USE.items()}
for b in sorted(at,key=lambda s:(s[0],int(s[1:]))):
    r=at[b]
    nm,f=byb.get(b,('??',''))
    u=inv.get(b)
    flag=''
    if u and u[0]!=nm: flag='*** net differs from fpga.py '+u[0]
    print(b,'|'.join(x[1] for x in r),'bank',r[0][2],r[0][3],r[0][4],'->',nm if not nm.startswith('unconn') else 'nc',f,flag)
