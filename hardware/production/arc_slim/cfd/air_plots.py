"""Pictures from air_post.py output. usage: air_plots.py CASE_DIR MESH_DIR OUT_PNG"""
import json,sys
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.interpolate import NearestNDInterpolator as N
import trimesh
from matplotlib.path import Path
from matplotlib.patches import PathPatch
d=np.load(sys.argv[1]+'/cells.npz');C,U,T=d['C'],d['U'],d['T'];m=np.load(sys.argv[2]+'/mesh.npz');P=json.load(open(sys.argv[2]+'/parameters.json'))
fig,ax=plt.subplots(1,2,figsize=(16,6.2),layout='constrained')
parts=['Tub','Lid','Battery','T6','RK','GapPad','Heatsink','SSD','Wifi','NVMeSink','Bracket','Fan','DC','HDMI1','LAN0','Foot','DuctFoam','USB3','LidFoam']
parts=[k for k in parts if k+'_v' in m.files]
for q,cut,at,lim,ti in ((ax[0],1,P['FAN_Y'],(-150,150,-60,120),'Across, through the slits and the fan'),(ax[1],0,P['FAN_X'],(-150,150,-90,120),'Front to back, through the fan')):
    o=[k for k in range(3) if k!=cut];s=abs(C[:,cut]-at)<9
    u=np.linspace(lim[0],lim[1],700);v=np.linspace(lim[2],lim[3],420);A,B=np.meshgrid(u,v)
    w=np.array([1,1,1.]);w[cut]=.6
    pt=np.zeros((A.size,3));pt[:,o[0]]=A.ravel();pt[:,o[1]]=B.ravel();pt[:,cut]=at
    i=N(C[s]*w,np.where(s)[0])(pt*w).astype(int)
    sp=np.linalg.norm(U[i],axis=1).reshape(A.shape)
    im=q.pcolormesh(u,v,sp,cmap='viridis',vmin=0,vmax=2.5,shading='nearest')
    q.streamplot(u,v,U[i,o[0]].reshape(A.shape),U[i,o[1]].reshape(A.shape),density=2.2,color='white',linewidth=.6,arrowsize=.8)
    for k in parts:
        t=trimesh.Trimesh(m[k+'_v'],m[k+'_f']);n=np.zeros(3);n[cut]=1;p=np.zeros(3);p[cut]=at
        r=t.section(plane_normal=n,plane_origin=p)
        if r is None:continue
        f=r.to_2D()[0] if hasattr(r,'to_2D') else r.to_planar()[0]
        M=(r.to_2D()[1] if hasattr(r,'to_2D') else r.to_planar()[1])
        for g in f.polygons_full:
            vs,cs=[],[]
            for ring in [g.exterior,*g.interiors]:      # one path with holes, so the inside stays visible
                e=np.array(ring.coords);h=np.c_[e,np.zeros(len(e)),np.ones(len(e))]@M.T
                vs.append(h[:,o]);cs+=[Path.MOVETO]+[Path.LINETO]*(len(e)-2)+[Path.CLOSEPOLY]
            q.add_patch(PathPatch(Path(np.concatenate(vs),cs),fc='#e9ecee' if k=='Tub' else '#9aa5ad' if k=='Lid' else '#5c666e',ec='k',lw=.4,zorder=3))
    q.set_aspect('equal');q.set_xlim(lim[:2]);q.set_ylim(lim[2:]);q.set_title(ti);q.set_xlabel('mm');q.set_ylabel('mm')
fig.colorbar(im,ax=ax,label='Air speed m/s',shrink=.6);fig.suptitle('Simulated air movement, not measured. Fan set to %g CFM'%json.load(open(sys.argv[1]+'/args.json'))['cfm'])
fig.savefig(sys.argv[3],dpi=110,bbox_inches='tight')
