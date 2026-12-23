"""Packs the parts for the 3D page. usage: export.py BREP_DIR OUT_DIR  (BREP_DIR comes from: model.py --quick)
Writes model.json (every part as its own small mesh) and board.json (the flat board drawing)."""
import base64,json,sys
from pathlib import Path
import numpy as np
from cadquery import Shape
from shapely.geometry import MultiPoint
brep,out=map(Path,sys.argv[1:3]);here=Path(__file__).resolve().parent
P=json.load(open(here/'parts.json'))['parts'];C=json.load(open(here.parent/'materials.json'))['colors']
TINT={'Battery':'3f73ad','Board':'2b2e33','Module':'27518a','LTE':'2b6b55','Wifi':'2b6b55','Chip':'0c0d0f','ModuleChips':'0c0d0f','PowerChips':'0c0d0f','Logic':'0c0d0f','Coils':'777c84','LidFoam':'c9ccd0','Foot':'aeb4ba','Bracket':'aeb4ba'}
def smooth(v,f,deg=32):
    """Shared points with soft normals, split where faces meet sharper than deg."""
    v,i=np.unique(np.round(v,3),axis=0,return_inverse=True);f=i.ravel()[f];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    t=v[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-9;f,t,n=f[k],t[k],n[k]/l[k][:,None]
    a=np.empty(f.shape)
    for c in range(3):
        p=t[:,(c+1)%3]-t[:,c];q=t[:,(c+2)%3]-t[:,c];a[:,c]=np.arccos(np.clip((p*q).sum(1)/np.linalg.norm(p,axis=1)/np.linalg.norm(q,axis=1),-1,1))
    vi=f.ravel();fi=np.repeat(np.arange(len(f)),3);w=a.ravel();o=np.argsort(vi,kind='stable');vi,fi,w=vi[o],fi[o],w[o]
    st=np.searchsorted(vi,vi);cnt=np.searchsorted(vi,vi,'right')-st;A=np.repeat(np.arange(len(vi)),cnt);B=np.repeat(st-np.r_[0,np.cumsum(cnt)[:-1]],cnt)+np.arange(cnt.sum())
    ok=(n[fi[A]]*n[fi[B]]).sum(1)>np.cos(np.radians(deg));N=np.zeros((len(vi),3))
    for c in range(3):N[:,c]=np.bincount(A[ok],(n[fi[B[ok]],c]*w[B[ok]]),len(vi))
    N/=np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None];corner=np.empty((len(f)*3,3));corner[o]=N
    u,j=np.unique(np.c_[f.ravel(),np.round(corner*127)].astype(int),axis=0,return_inverse=True)
    return v[u[:,0]],u[:,1:],j.reshape(-1,3)
def owner(n):
    hit=[(len(k),p['id']) for p in P for k in p['m'] if n==k or n.startswith(k)]
    return max(hit)[1] if hit else None
S={f.stem:Shape.importBrep(str(f)) for f in sorted(brep.glob('*.brep')) if f.stem!='FanMesh'}
lost=[n for n in S if not owner(n)];assert not lost,lost
empty=[p['id'] for p in P if not any(owner(n)==p['id'] for n in S)];assert not empty,empty
bag={}
for n,s in S.items():
    big=n in('Tub','Lid','Visor','LidFoam','Heatsink');v,f=s.tessellate(.12 if big else .06,.35 if big else .45)
    kind='glass' if n.startswith('Glass') else 'metal' if n.startswith(('Foot','Heatsink','Key','Bolt','Stud','Fix','Anchor','FanScrew','SinkBolt','BoardBolt','ModuleBolt','UsbC','SimSocket','Bracket','BatteryPlate','BatteryCover','Switch','Spacer')) and n not in('FootTrim','KeySeal') else 'plain'
    c=TINT.get(n,C[n]).replace('c84a08','e25a1f');bag.setdefault((owner(n),c,kind),[]).append(smooth(np.array([q.toTuple() for q in v]),np.array(f)))
allv=np.concatenate([v for L in bag.values() for v,_,_ in L]);lo=allv.min(0);st=(allv.max(0)-lo).max()/65535;e=lambda a:base64.b64encode(a.tobytes()).decode();rows=[];T=0
for (g,c,k),L in bag.items():
    V=np.concatenate([v for v,_,_ in L]);N=np.concatenate([n for _,n,_ in L]);o=np.cumsum([0]+[len(v) for v,_,_ in L]);F=np.concatenate([f+a for (_,_,f),a in zip(L,o)]);T+=len(F);w=len(V)>65535
    rows.append(dict(g=g,c='#'+c,k=k,v=e(np.round((V-lo)/st).astype('<u2')),n=e(N.astype('i1')),i=e(F.astype('<u4' if w else '<u2')),w=w))
json.dump(dict(lo=lo.tolist(),step=st,parts=rows),open(out/'model.json','w'));print(len(rows),'meshes',T,'triangles')
# --- the flat drawing: outline and holes from the board itself, everything else as the outline of its shape seen from above
r=lambda pts:[[round(x,2),round(y,2)] for x,y in pts]
top=max(S['Board'].Faces(),key=lambda f:(round(f.Center().z,2),f.Area()));w=top.outerWire()
D=dict(outline=r([(p.x,p.y) for p in (w.positionAt(i/900) for i in range(900))]),holes=[[round(f.Center().x,2),round(f.Center().y,2),2.7] for f in S['Board'].Faces() if f.geomType()=='CYLINDER' and abs(f.Area()/(1.6*np.pi)-2.7)<.01],cut=[r([(p.x,p.y) for p in (h.positionAt(i/40) for i in range(40))]) for h in top.innerWires() if h.BoundingBox().xlen>5],shapes=[])
UNDER=('Module','Chip','ModuleChips','ModuleSockets','Wifi','LTE','CardSockets','SimSocket','PlugFan','PlugMicR')
for n in UNDER+('Switch','PowerChips','Coils','Logic','Plugs','Lights','UsbC','SocketL','SocketR'):
    for k,s in enumerate(S[n].Solids()):
        v,_=s.tessellate(.05,.3);h=MultiPoint([(p.x,p.y) for p in v]).convex_hull.simplify(.03);g=owner(n)
        if n=='Plugs':g='lead' if s.Center().y>0 else 'mics'
        b=s.BoundingBox();D['shapes'].append(dict(p=g,n=n,u=n in UNDER,z=[round(b.zmin,2),round(b.zmax,2)],o=r(h.exterior.coords[:-1])))
b=S['Battery'].BoundingBox();D['battery']=[b.xmin,b.xmax,b.ymin,b.ymax];json.dump(D,open(out/'board.json','w'));print(len(D['holes']),'holes',len(D['shapes']),'shapes')
