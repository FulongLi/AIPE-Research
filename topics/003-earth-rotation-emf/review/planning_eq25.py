"""Check by the planning session, saved as received. Numpy only. Steady streaming equation in the
wall, net current zero, both surfaces matched; prints (mean B_x minus beta_1) * v * l."""
import numpy as np
mu0=1.257e-6
def solve(mur=9500.,s=2.07,v=354.,b=.01,ratio=.61,B=45e-6,l=.279,N=28,M=14):
    a=ratio*b; k2=mu0*mur*s*v
    x=np.cos(np.pi*np.arange(N+1)/N); c=np.r_[2,np.ones(N-1),2]*(-1)**np.arange(N+1); X=np.tile(x,(N+1,1)).T
    D=np.outer(c,1/c)/(X-X.T+np.eye(N+1)); D-=np.diag(D.sum(1)); r=a+(x+1)*(b-a)/2; D=D*2/(b-a); D2=D@D; I=np.eye(N+1); R=np.diag(1/r)
    ms=list(range(-M,M+1)); n=N+1; T=len(ms)*n+1; A=np.zeros((T,T),complex); f=np.zeros(T,complex); idx={m:i*n for i,m in enumerate(ms)}
    for m in ms:
        i=idx[m]; A[i:i+n,i:i+n]+=D2+R@D-m*m*R@R
        if m+1 in idx: j=idx[m+1]; A[j:j+n,i:i+n]-=k2*(D/2j+1j*m*R/2)
        if m-1 in idx: j=idx[m-1]; A[j:j+n,i:i+n]-=k2*(-D/2j+1j*m*R/2)
    A[idx[0]:idx[0]+n,-1]=k2            # unknown axial field E/v = e
    for m in ms:
        i=idx[m]; o,ii=i,i+n-1          # r[0]=b, r[-1]=a
        A[o,:]=0;f[o]=0;A[ii,:]=0;f[ii]=0
        A[ii,i:i+n]=D[-1]; A[ii,ii]-=mur*abs(m)/a
        A[o,i:i+n]=D[0]; A[o,o]+=mur*abs(m)/b
        if abs(m)==1: f[o]=mur*2*(B/2j*(1 if m==1 else -1))
    A[-1,idx[0]]=1                      # gauge; Neumann at both faces of m=0: zero net current fixes e
    u=np.linalg.solve(A,f); e=u[-1].real
    beta1=2*B*mur*(mur+1)/((mur+1)**2-ratio**2*(mur-1)**2)
    return beta1,e,(e-beta1)*v*l*1e6    # uV; sign as eq. (25) after a minus
for N,M in ((20,10),(28,14),(36,18)):
    b1,e,d=solve(N=N,M=M); print(N,M,'%.3e uV'%(-d))
for mur in (2.,10.,100.,9500.):
    b1,e,d=solve(mur=mur,s=2.07*9500/mur); print('mu_r',mur,'%.4e uV'%(-d))
