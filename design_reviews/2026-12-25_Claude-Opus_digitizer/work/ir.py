# DC drop of a net: 2D sheets joined by vias. python ir.py
from shp import *
import numpy as np, shapely
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
RS={'F.Cu':1.72e-8/35e-6,'B.Cu':1.72e-8/35e-6,'In2.Cu':1.72e-8/15.2e-6,'In3.Cu':1.72e-8/15.2e-6}
ZL={'F.Cu':0,'In2.Cu':.68,'In3.Cu':.80,'B.Cu':1.5}
def solve(net,src,sinks,h=0.15):
    lay=[];G={}
    for l in RS:
        g=copper(net,l)
        if not g.is_empty: 
            # keep only layers with more than via pads
            G[l]=g
    b=unary_union(list(G.values())).bounds; nx=int((b[2]-b[0])/h)+3; ny=int((b[3]-b[1])/h)+3
    xs=b[0]-h+h*np.arange(nx); ys=b[1]-h+h*np.arange(ny); X,Y=np.meshgrid(xs,ys)
    idx={};n=0;masks={}
    for l,g in G.items():
        m=shapely.contains_xy(g,X,Y); masks[l]=m; I=-np.ones(m.shape,int); I[m]=np.arange(n,n+m.sum()); n+=m.sum(); idx[l]=I
    r=[];c=[];v=[]
    def add(i,j,g): r.extend([i,j,i,j]);c.extend([i,j,j,i]);v.extend([g,g,-g,-g])
    R=[];C=[];V=[]
    for l,I in idx.items():
        g=1/RS[l]
        for a,b2 in ((I[:,:-1],I[:,1:]),(I[:-1],I[1:])):
            k=(a>=0)&(b2>=0); i=a[k];j=b2[k]; o=np.full(len(i),g)
            R+= [i,j,i,j];C+=[i,j,j,i];V+=[o,o,-o,-o]
    def nodes(l,x0,y0,rad):
        m=((X-x0)**2+(Y-y0)**2<=rad**2)&masks[l]; k=idx[l][m]
        if len(k)==0:
            d=(X-x0)**2+(Y-y0)**2+1e9*(~masks[l]); q=np.unravel_index(np.argmin(d),d.shape); 
            if d[q]<0.3**2: k=np.array([idx[l][q]])
        return k
    viai=[]
    ls=[l for l in ZL if l in idx]
    vv=[(a['x'],a['y'],a['d'],a['h']) for a in VIA if a['net']==net]+[(q['x'],q['y'],q['w'],1.0) for f in FP.values() for q in f['pads'] if q['net']==net and q['type']=='thru_hole']
    for x0,y0,d,hh in vv:
        prev=None
        for l in ls:
            k=nodes(l,x0,y0,d/2)
            if len(k)==0: continue
            # tie the pad nodes hard
            for q in k[1:]: R+=[np.array([k[0]]),np.array([q]),np.array([k[0]]),np.array([q])];C+=[np.array([k[0]]),np.array([q]),np.array([q]),np.array([k[0]])];V+=[np.array([1e5]),np.array([1e5]),np.array([-1e5]),np.array([-1e5])]
            if prev is not None:
                ga=1/(1.72e-8*(abs(ZL[l]-ZL[prev[0]])*1e-3)/(np.pi*hh*1e-3*20e-6))
                R+=[np.array([prev[1]]),np.array([k[0]])]*2;C+=[np.array([prev[1]]),np.array([k[0]]),np.array([k[0]]),np.array([prev[1]])];V+=[np.array([ga]),np.array([ga]),np.array([-ga]),np.array([-ga])]
                viai.append((x0,y0,prev[0],l,prev[1],k[0],ga))
            prev=(l,k[0])
    big=1e6; rhs=np.zeros(n)
    def pn(ref,num):
        out=[]
        for q in pad(ref,num):
            if q['net']!=net: continue
            l='F.Cu' if FP[ref]['layer']=='F.Cu' or q['type']=='thru_hole' else 'B.Cu'
            pp=padpoly(q); m=shapely.contains_xy(pp,X,Y)&masks[l]; k=idx[l][m]
            if len(k)==0: k=nodes(l,q['x'],q['y'],max(q['w'],q['h'])/2)
            out.append(k)
        return np.unique(np.concatenate(out))
    for ref,num in src:
        k=pn(ref,num); R.append(k);C.append(k);V.append(np.full(len(k),big))
    for (ref,num),i in sinks.items():
        k=pn(ref,num); rhs[k]-=i/len(k)
    # floor
    k=np.arange(n);R.append(k);C.append(k);V.append(np.full(n,1e-9))
    A=coo_matrix((np.concatenate(V),(np.concatenate(R),np.concatenate(C))),shape=(n,n)).tocsr()
    u=spsolve(A,rhs)
    print('##',net,'total A',round(sum(sinks.values()),2))
    for (ref,num),i in sinks.items(): print('   %s.%s %.2f A drop %.1f mV'%(ref,num,i,-1e3*u[pn(ref,num)].mean()))
    vi=sorted([(abs((u[a]-u[b3])*g),round(x0,2),round(y0,2),l1,l2) for x0,y0,l1,l2,a,b3,g in viai],reverse=True)[:4]
    print('   busiest vias A:',[(round(t[0],2),)+tuple(t[1:]) for t in vi])
    # current density: worst lineal density A/mm on each layer
    for l,I in idx.items():
        U=np.full(I.shape,np.nan);U[I>=0]=u[I[I>=0]]
        jx=np.nan_to_num(np.diff(U,axis=1))/RS[l]/(h); jy=np.nan_to_num(np.diff(U,axis=0))/RS[l]/h
        j=np.hypot(jx[:-1,:],jy[:,:-1]); q=np.unravel_index(np.argsort(j.ravel())[-1],j.shape); 
        # smooth: 99.9 percentile
        print('   ',l,'max A/mm %.2f at (%.1f,%.1f)'%(j[q],xs[q[1]],ys[q[0]]), '99.5%% %.2f'%np.percentile(j[j>0],99.5) if (j>0).any() else '')
if __name__=='__main__':
    solve('VIN',[('J1','2')],{('F1','1'):2.5})
    solve('VIN_F',[('F1','2')],{('Q1','2'):2.5})
    solve('VIN_P',[('Q1','3')],{('R102','1'):2.5})
    solve('VBAT',[('R102','2')],{('U1','2'):2.5})
    solve('U1_SW',[('U1','8')],{('L1','1'):3.0})
    solve('V6',[('L1','2')],{('FB1','1'):2.0,('U2','6'):0.95,('U3','6'):0.15})
    solve('V6_S',[('FB1','2')],{('U7','5'):2.0})
    solve('V6H',[('U7','6')],{('J2','37'):.67,('J2','38'):.67,('J2','39'):.66})
    solve('U2_SW',[('U2','2')],{('L2','1'):1.6})
    solve('3V3',[('L2','2')],{('U4','1'):.18,('U5','1'):.08,('U6','1'):.1,('FB30','1'):.01,('FB40','1'):.2,('U50','50'):.1,('U40','28'):.05,('U10','F6'):.05,('U10','K11'):.05,('U10','H11'):.1,('U10','L6'):.03,('D6','2'):.15,('U11','8'):.03})
    solve('1V1',[('L3','2')],{('U10','G6'):.1,('U10','G7'):.1,('U10','G9'):.1,('U10','L8'):.1,('U10','L9'):.1,('U10','L10'):.1})
    solve('1V8A',[('U4','5')],{('FB21','1'):.085,('FB22','1'):.085})
    solve('1V8D',[('U5','5')],{('U21','28'):.01,('U22','28'):.01,('U10','H6'):.02,('U10','J6'):.02})
    solve('2V5',[('U6','5')],{('FB20','1'):.09,('U10','G11'):.03,('U10','L7'):.03})
    solve('1V0',[('L40','2')],{('U40','21'):.2,('U40','3'):.05,('U40','8'):.05,('U40','38'):.05})
    solve('3V3_ETH',[('FB40','2')],{('U40','29'):.12,('U40','11'):.04,('U40','40'):.04})
    solve('3V3_DRV',[('FB30','2')],{('U31','3'):.0015,('U34','3'):.0015})
