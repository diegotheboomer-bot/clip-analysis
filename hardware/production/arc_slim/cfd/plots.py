"""Pictures from heat.py results. usage: plots.py CASE_DIR OUT_PNG"""
import json,sys
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from post import load
c,g,T,U,m=load(sys.argv[1]);a=json.load(open(c/'args.json'))
X,Y,Z=g['x'],g['y'],g['z'];tag=g['tag'];ids=g['ids'];keep=tag>=0
xc,yc,zc=[(e[1:]+e[:-1])/2 for e in (X,Y,Z)]
F=np.full(tag.shape,np.nan);F[keep]=T
V=np.zeros(tag.shape+(3,));V[keep]=U
fig,ax=plt.subplots(2,2,figsize=(15,10.5),gridspec_kw=dict(height_ratios=[1,2.6]));fig.patch.set_facecolor('white')
top=np.nanmax(F)
def draw(q,cut,at):
    e=[X,Y,Z];cc=[xc,yc,zc];i=np.argmin(abs(cc[cut]-at));o=[k for k in range(3) if k!=cut]
    f=np.take(F,i,cut).T;t=np.take(tag,i,cut).T;v=np.take(V,i,cut)
    im=q.pcolormesh(e[o[0]],e[o[1]],f,cmap='turbo',vmin=40,vmax=top)
    # Even arrow grid. Length grows with the square root of speed so slow air stays visible.
    u0=np.arange(-100,101,6) if cut!=0 else np.arange(-140,76,6);u1=np.arange(4,58,4) if cut!=2 else np.arange(-140,76,6)
    I=np.clip(np.searchsorted(e[o[0]],u0)-1,0,len(cc[o[0]])-1);J=np.clip(np.searchsorted(e[o[1]],u1)-1,0,len(cc[o[1]])-1)
    A,B=np.meshgrid(I,J,indexing='ij');s=v[A,B];ok=np.take(tag,i,cut)[A,B]==0
    p=s[...,o[0]],s[...,o[1]];n=np.hypot(*p);ok&=n>.01;k=1/np.sqrt(np.maximum(n,1e-6))
    q.quiver(cc[o[0]][A][ok],cc[o[1]][B][ok],(p[0]*k)[ok],(p[1]*k)[ok],color='white',angles='xy',scale=16,width=.0022,headwidth=4)
    q.contour(cc[o[0]],cc[o[1]],(t>0).astype(float),[.5],colors='k',linewidths=.5)
    q.set_aspect('equal');q.set_xlabel('xyz'[o[0]]+' mm');q.set_ylabel('xyz'[o[1]]+' mm');return im
im=draw(ax[0,0],1,-11);ax[0,0].set_title('Across the case through the chip: air in at both sides')
draw(ax[0,1],0,37.3);ax[0,1].set_title('Front to back through the chip side: air out through the floor fan')
draw(ax[1,0],2,49);ax[1,0].set_title('From above, under the lid')
draw(ax[1,1],2,30);ax[1,1].set_title('From above, under the board (SSD level)')
fig.colorbar(im,ax=ax,label='Temperature C',shrink=.7)
fig.suptitle(f"Simulated, not measured. {a['cfm']:g} CFM, {a['watts']} W electronics, 40 C outside, {'full sun' if a['sun'] else 'shade'}")
fig.savefig(sys.argv[2],dpi=110,bbox_inches='tight')
