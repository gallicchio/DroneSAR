# front end: head leg 50R+3n3, 536R at head -> digitizer; gain, phase, noise, mismatch I vs Q. Values from the netlist.
import numpy as np
f=np.array([85e3,150e3,500e3,1e6,2e6,3.6e6,5e6,10e6,25e6,46.4e6]); w=2*np.pi*f; j=1j
def H(L=2.2e-6,C=82e-12,Cadc=6e-12,R=47,Rdcr=0.2,Cf=5.1e-12,Rf=2490,Rg=10e3,Cl=8e-12,GBW=95e6):
    # one leg (half circuit): source 50 + 3n3, 536 to gnd before the C? taken: C 3n3 then 536 to gnd is the head's; load Rg||Cl
    Zs=50+0*w
    Zc=1/(j*w*3.3e-9); Zl=1/(1/536+1/Rg+j*w*Cl)
    hp=Zl/(Zl+Zs+Zc)
    zf=1/(1/Rf+j*w*Cf); ideal=zf/Rg; beta=Rg/(Rg+zf); amp=ideal/(1+1/(beta*GBW/(j*f)))
    Zz=1/(j*w*2*(C+Cadc/2)); lp=Zz/(Zz+R+Rdcr+j*w*L)
    return hp*amp*lp
h=H()
for a,b in zip(f,h): print('%8.0f kHz gain %.4f  %.2f dB  phase %.1f'%(a/1e3,abs(b),20*np.log10(abs(b)/abs(H()[3])),np.degrees(np.angle(b))))
def mm(name,**k):
    r=H(**k)/h; print('%-34s'%name,'at .15/1/3.6 MHz: dB',np.round(20*np.log10(abs(r[[1,3,5]])),4),'deg',np.round(np.degrees(np.angle(r[[1,3,5]])),4))
mm('L +10 % (5 % parts, worst pair)',L=2.42e-6); mm('C82 +2 % (1 % parts)',C=83.6e-12); mm('Cf 5.1p +0.5p',Cf=5.6e-12); mm('Cin +0.9 pF (7.5 mm more line)',Cl=8.9e-12)
mm('Rg +2 % ',Rg=10200); mm('Rf +2 %',Rf=2540); mm('GBW +20 %',GBW=114e6); mm('Cadc +1p',Cadc=7e-12)
k=1.38e-23*300*4
n=np.sqrt(k*20e3*.249**2+k*4980+(4.6e-9*1.249)**2+k*94); print('driver output noise nV/rtHz %.1f'%(n*1e9))
