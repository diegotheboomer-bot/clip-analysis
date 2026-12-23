"""Read heat.py results: hottest temperature per part, pressure in the cooling pocket and the heat balance.
usage: post.py CASE_DIR [CASE_DIR ...]"""
import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'arc_slim/cfd'))
from post import load,read,labels
if __name__=='__main__':
    for case in sys.argv[1:]:
        c,g,T,U,m=load(case);a=json.load(open(c/'args.json'));names=[str(k) for k in g['names']];tag=g['tag'];ids=g['ids']
        X,Y,Z=g['x'],g['y'],g['z'];dx,dy,dz=[np.diff(e)/1000 for e in (X,Y,Z)];xc,zc=(X[1:]+X[:-1])/2,(Z[1:]+Z[:-1])/2
        t=max((float(d.name),d) for d in c.iterdir() if d.name.replace('.','').isdigit() and d.name!='0')[1]
        p=np.zeros(len(T));p[labels(c/'constant/air/polyMesh/cellRegionAddressing')]=read(t/'air/p_rgh')
        F=np.zeros(tag.shape);F[tag>=0]=T;Pr=np.zeros(tag.shape);Pr[tag>=0]=p;Ux=np.zeros(tag.shape);Ux[tag>=0]=U[:,0]
        Q=a['cfm']*4.719474e-4;out='';dp=tf=air=share=0
        if Q:
            G=0
            for sg in (1,-1):                          # right outlet after the fins, left outlet after the battery channel
                i=np.searchsorted(X,sg*100.2+1e-6)-(2 if sg>0 else 1);sel=(tag[i]==0)&(tag[i+sg]==-2);w=np.maximum(sg*Ux[i][sel],0)*(dy[:,None]*dz[None])[sel]
                tf+=(w*F[i][sel]).sum();G+=w.sum()
            left,Uy=w.sum(),np.zeros(tag.shape);Uy[tag>=0]=U[:,1]                        # and the back wall
            for nb,V,ar in((np.roll(tag,-1,1),Uy,dx[:,None,None]*dz[None,None]),(np.roll(tag,-1,0),Ux,dy[None,:,None]*dz[None,None])):
                sel=(tag==0)&(nb==-3);w=np.maximum(V[sel],0)*np.broadcast_to(ar,tag.shape)[sel];tf+=(w*F[sel]).sum();G+=w.sum()
            share=left/G;tf/=G;air=Q*101325/287.1/(a['intake']+273.15)*1007*(tf-a['intake'])
            k=np.searchsorted(Z,21+1e-6)-1;top=(tag[:,:,k]==0)&(tag[:,:,k-1]==-2);dp=Pr[:,:,k][top].mean()-101325
        q=0
        for ax in range(3):
            ar=[dy[None,:,None]*dz[None,None],dx[:,None,None]*dz[None,None],dx[:,None,None]*dy[None,:,None]][ax]
            ar=np.broadcast_to(ar,tag.shape);d=np.broadcast_to([dx[:,None,None],dy[None,:,None],dz[None,None]][ax]/2,tag.shape)
            for s in (1,-1):
                nb=np.roll(tag,-s,ax);e=[slice(None)]*3;e[ax]=-1 if s==1 else 0;nb[tuple(e)]=-1;low=(np.arange(tag.shape[2])*0+Z[:-1]<3)[None,None]&(ax==2)
                for part in 'lid','side','floor':
                    sel=(nb==-1)&{'lid':tag==3,'side':(tag>0)&(tag!=3)&~low,'floor':(tag>0)&(tag!=3)&low}[part];h,Ta=dict(lid=(a['hlid'],a['Tlid']),side=(a['htub'],a['Ttub']),floor=(a['htub'],a['Tfloor']))[part]
                    q+=((1/(1/h+d[sel]/.2))*ar[sel]*(F[sel]-Ta)).sum()
        print(f"{c.name:10s} {a['cfm']:g} CFM {a['watts']:.1f} W intake {a['intake']:g} outside {a['ambient']:g} {'sun' if a['sun'] else 'shade'} gas {a['gas']} | "+' '.join(f'{k} {T[m==i].max():.1f}' for i,k in enumerate(names) if k not in('air','gas','pad','tub'))+f" | still air avg {T[m==1].mean():.1f} | air out {tf:.1f}, {100*share:.0f}% under the battery, pocket {dp:.1f} Pa | heat out: air {air:.1f} + shell {q:.1f} of {a['watts']:.1f} W")
