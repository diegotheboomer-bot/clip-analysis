# SPDX-License-Identifier: MIT
import numpy as np
from mesh import *
def record(tag,t,velocity,m,shape,x,y,z,balance,parts,ok):
    # Extract the data for four scientific plots and the extrema while fields are resident.
    idx=np.arange(len(t)).reshape(shape)
    f=m.reshape(shape)
    xy=np.where(np.any(f>AIR,axis=2))
    sky=idx[xy[0],xy[1],shape[2]-1-np.argmax(f[xy][:,::-1]>AIR,axis=1)]
    roof=np.full(shape[:2],np.nan)
    roof[xy]=t[sky]
    v=np.einsum('i,j,k->ijk',np.diff(x),np.diff(y),np.diff(z)).ravel()
    def mx(*codes):return float(t[np.isin(m,codes)].max())
    def av(code):return float(np.average(t[m==code],weights=v[m==code]))
    peak=-np.inf
    for ax,delta in enumerate((np.diff(x),np.diff(y),np.diff(z))):
        q=np.moveaxis(idx,ax,0).reshape(shape[ax],-1)
        for step in (1,-1):
            u=q[::step]
            a,b=np.where((m[u[:-1]]==BAT)&(m[u[1:]]!=BAT))
            i,j=u[a,b],u[a+1,b]
            ri=delta[::step][a]/K[BAT]
            rj=delta[::step][a+1]/K[m[j]]
            peak=max(peak,((t[i]*rj+t[j]*ri)/(ri+rj)).max())
    stats=np.array([mx(RK),mx(SSD),peak,av(BAT),av(AIR),mx(LID,FIN),mx(TUB,GLASS)])
    a=np.searchsorted(x,-13.74)-1
    b=np.searchsorted(y,-4.26)-1
    cut=idx[a]
    side=tag.startswith('side')
    outside=idx[:,b,:] if side else cut
    np.savez_compressed('work/'+tag+'.npz',x=x,y=y,z=z,stats=stats,ok=ok,parts=parts,balance=balance,
        roof=roof,temp=t[cut],material=m[cut],vin=velocity[1:,cut],ext=m[outside],
        vout=velocity[[0 if side else 1,2]][:,outside])
