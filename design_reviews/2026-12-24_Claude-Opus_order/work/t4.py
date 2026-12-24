from lib import *
from collections import defaultdict,Counter
import csv
b,f=board();c=cpl()
n=sx(open(P+"board/netlist.net").read())
comps={}
for k in ga(g(n,'components'),'comp'):
    pr={x[1]:(x[2] if len(x)>2 else '') for x in []}
    fl={}
    for q in ga(k,'property'): fl[g(q,'name')[1]]=(g(q,'value') or ['',''])[1]
    for q in ga(g(k,'fields') or [],'field'): fl[g(q,'name')[1]]=q[-1] if not isinstance(q[-1],list) else ''
    comps[g(k,'ref')[1]]=(g(k,'value')[1],(g(k,'footprint') or ['',''])[1],fl)
nets=defaultdict(dict)
for k in ga(g(n,'nets'),'net'):
    for q in ga(k,'node'): nets[g(q,'ref')[1]][g(q,'pin')[1]]=g(k,'name')[1].lstrip('/')
print('netlist parts',len(comps),'board',len(f),'cpl',len(c))
json.load
D=json.load(open(P+'jlc/jlc_footprint_cache.json'))
cost={l['LCSC']:l['part'] for l in csv.DictReader(open(P+'order/cost_estimate.csv'))}
bm={};seen=Counter()
for l in bom():
    ds=l['Designator'].split(','); cd=l['LCSC Part #']
    para=''
    if cd in D:
        s=next(r for r in D[cd]['result'] if str(r['docType'])=='2')['svg']; pa=re.search(r'c_para="([^"]*)"',s).group(1).split('`'); q=dict(zip(pa[::2],pa[1::2])); para=(q.get('name'),q.get('Manufacturer Part'),q.get('package'),q.get('Supplier Part'),q.get('Value'))
    for r in ds:
        seen[r]+=1; bm[r]=l
        v,fp,fl=comps.get(r,(None,'',{}))
        if v!=l['Comment'] or fp.split(':')[-1]!=l['Footprint'] or f[r]['name'].split(':')[-1]!=l['Footprint'] or fl.get('LCSC')!=cd or f[r]['prop'].get('LCSC')!=cd or f[r]['prop'].get('Value')!=l['Comment']: print('MISMATCH',r,v,fp,fl.get('LCSC'),l,f[r]['prop'].get('Value'),f[r]['prop'].get('LCSC'))
    print('%-9s x%-2d %-14s %-22s cost:%-22s sym:%s'%(cd,len(ds),l['Comment'],l['Footprint'][:22],cost.get(cd),para))
print('dups',[r for r in seen if seen[r]>1],'bom-cpl',set(bm)^set(c),'not on board',set(bm)-set(f))
print('not in lists',{r:(comps[r][0],comps[r][1].split(':')[-1]) for r in comps if r not in bm},'board not netlist',set(f)-set(comps))
print('sides',Counter(v[2] for v in c.values()),'codes',len(bom()))
print('pads placed',sum(len({(p['n'],round(p['x'],2),round(p['y'],2)) for p in f[r]['pads'] if p['n'] and p['type']!='x'}) for r in c), 'unique numbered', sum(len({p['n'] for p in f[r]['pads']if p['n']}) for r in c))
# net pad agreement
bad=[(r,p['n'],p['net'],nets[r].get(p['n'])) for r,F in f.items() if r in comps for p in F['pads'] if p['n'] and p['net'] and p['net'].lstrip('/')!=nets[r].get(p['n'],'')]
print('pad net mismatch',bad[:10],len(bad))
print('--caps')
cc=defaultdict(list)
for r in bm:
    if r[0]=='C': cc[(bm[r]['LCSC Part #'],bm[r]['Comment'])].append((r,nets[r].get('1'),nets[r].get('2')))
for k,v in cc.items(): print(k,cost.get(k[0]),sorted({(a,b) for _,a,b in v},key=str))
print({r:(o['net'] if 0 else [p['net'] for p in o['pads']][:2]) for r,o in f.items() if r.startswith('TP') or r in('J5','J6','J7','J8','J9','J10','U44','U45','U46','U42','U41')})
print([ (r,nets[r]) for r in('R4101','R4102','R4003','D1','D2','C4003','C4001','R4301','R4302')])
