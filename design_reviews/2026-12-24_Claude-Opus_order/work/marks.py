from lib import *
b,f=board(); c=cpl(); code={}
for l in bom():
    for r in l['Designator'].split(','): code[r]=l['LCSC Part #']
seen=set()
for r in ['D1','D2','D20','FL1','FL2','T20','U45','U44','U6','Y1','U14','U1','U2','U3','U4','U7','U11','U12','U13','U15','U22','U23','U41','U43','U51','U52','U53','J5']:
    j=jlc(code[r]); F=f[r]; print('\n##',r,code[r],F['prop'].get('Value'),re.search('package`([^`]*)',j['para']).group(1))
    if len(j['pads'])<=10: print(' jlc pads',[(p['n'],round(p['x'],2),round(p['y'],2)) for p in j['pads']])
    else: print(' jlc pads 1,2 last',[(p['n'],round(p['x'],2),round(p['y'],2)) for p in sorted(j['pads'],key=lambda p:int(p['n']))[:2]])
    for m in re.finditer(r'<(circle|ellipse|polyline|path|polygon|rect)[^>]*layerid="(3|12|13|101)"[^>]*>',j['body']):
        t=m.group(0)
        if 'c_padid' in t: continue
        A=dict(re.findall(r'([\w-]+)="([^"]*)"',t))
        if 'cx' in A: print('  L%s circle (%.2f,%.2f) r%s'%(A['layerid'],(float(A['cx'])-j['o'][0])*.254,-(float(A['cy'])-j['o'][1])*.254,A.get('r') or A.get('rx')))
        else:
            q=[float(v) for v in re.findall(r'-?\d+\.?\d*',A.get('points') or A.get('d') or '')]
            print('  L%s %s'%(A['layerid'],m.group(1)),[(round((q[i]-j['o'][0])*.254,2),round(-(q[i+1]-j['o'][1])*.254,2)) for i in range(0,min(len(q)-1,12),2)])
    print(' board',[(p['n'],p['pf'],p['net'],round(p['lx'],2),round(-p['ly'],2)) for p in F['pads'] if p['n']!='' ][:30])
