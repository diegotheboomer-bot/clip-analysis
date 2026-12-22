"""Pack the built case into one file for the 3D page. usage: export.py BUILD_DIR OUT_JSON"""
import base64,json,sys
import numpy as np,trimesh
from math import hypot
from shapely.geometry import Point
from shapely.ops import unary_union
b,out=sys.argv[1:3];M=np.load(b+'/mesh.npz');C=json.load(open(b+'/materials.json'))['colors'];P=json.load(open(b+'/parameters.json'))
# Which parts move and get tapped together.
def group(n):
    s=lambda *a:n.startswith(a)
    if s('BoardBolt'):return 'board'
    if s('FootBolt','Foot') and n!='FootTrim':return 'mount'
    if n=='FootTrim':return 'trim'
    if s('Key'):return 'button'
    if s('Stud','Lid','Brand'):return 'lid'
    if s('Wire','Coax','ButtonPlug'):return 'wires'
    if s('Fuse','Splice','Converter','PowerSwitch','ThermalCut'):return 'power'
    if s('Charge'):return 'socket'
    if s('Heatsink','SinkBolt','GapPad'):return 'sink'
    if s('Visor','Ring'):return 'front'
    if s('Bolt'):return 'bolts'
    if s('FanMesh'):return 'mesh'
    if s('FanGuard'):return 'shell'
    if s('Fan'):return 'fan'
    if s('SSD','NVMe') and n!='SSDSlot':return 'ssd'
    if n=='Wifi':return 'wifi'
    if s('Camera','Cable','Lens','Shade','Fix','Bracket','Anchor'):return 'cams'
    if s('Mic'):return 'mics'
    if s('Aerial'):return 'aerials'
    if s('Battery'):return 'battery'
    return {'Cord':'cord','DuctFoam':'foam'}.get(n,'shell' if s('Tub','BaseStripe','Glass','WindowSeal','Frame') else 'board')
def smooth(v,f,deg=32):
    """Shared points with soft normals, split where faces meet sharper than deg."""
    v,i=np.unique(np.round(v,3),axis=0,return_inverse=True);f=i.ravel()[f];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    t=v[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-9;f,t,n=f[k],t[k],n[k]/l[k][:,None]
    a=np.empty(f.shape)
    for c in range(3):
        p=t[:,(c+1)%3]-t[:,c];q=t[:,(c+2)%3]-t[:,c]
        a[:,c]=np.arccos(np.clip((p*q).sum(1)/np.linalg.norm(p,axis=1)/np.linalg.norm(q,axis=1),-1,1))
    vi=f.ravel();fi=np.repeat(np.arange(len(f)),3);w=a.ravel();o=np.argsort(vi,kind='stable');vi,fi,w=vi[o],fi[o],w[o]
    st=np.searchsorted(vi,vi);cnt=np.searchsorted(vi,vi,'right')-st
    A=np.repeat(np.arange(len(vi)),cnt);B=np.repeat(st-np.r_[0,np.cumsum(cnt)[:-1]],cnt)+np.arange(cnt.sum())
    ok=(n[fi[A]]*n[fi[B]]).sum(1)>np.cos(np.radians(deg));N=np.zeros((len(vi),3))
    for c in range(3):N[:,c]=np.bincount(A[ok],(n[fi[B[ok]],c]*w[B[ok]]),len(vi))
    N/=np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None];corner=np.empty((len(f)*3,3));corner[o]=N
    key=np.c_[f.ravel(),np.round(corner*127)].astype(int);u,j=np.unique(key,axis=0,return_inverse=True)
    return v[u[:,0]],u[:,1:],j.reshape(-1,3)
def plate():
    # The real hole pattern from model.py with eight-sided holes: a tenth of the triangles.
    R=float(M['FanMesh_v'][:,0].max())-P['FAN_X'];pts=[(3.8*(i+.5*(j%2)),3.8*.866*j) for j in range(-9,10) for i in range(-9,10)]
    s=Point(0,0).buffer(R,32).difference(unary_union([Point(p).buffer(1.5,2) for p in pts if hypot(*p)<R-2.2]))
    t=trimesh.creation.extrude_polygon(s,.5);z=M['FanMesh_v'][:,2].min();c=(M['FanMesh_v'].min(0)+M['FanMesh_v'].max(0))/2
    return t.vertices+[c[0],c[1],z],t.faces
bag={}
for n in C:
    v,f=plate() if n=='FanMesh' else (M[n+'_v'],M[n+'_f'])
    kind='glass' if n.startswith('Glass') else 'metal' if n in('Foot','NVMeSink','Heatsink','Key','KeyNut','ChargeNut','ThermalCut') or 'Bolt' in n or n.startswith(('Stud','Fix','Anchor','FanScrew','Insert')) else 'plain'
    v,N,f=smooth(np.asarray(v,float),np.asarray(f));bag.setdefault((group(n),C[n],kind),[]).append((v,N,f))
lo=np.min([v.min(0) for L in bag.values() for v,_,_ in L],0);hi=np.max([v.max(0) for L in bag.values() for v,_,_ in L],0);st=(hi-lo).max()/65535
e=lambda a:base64.b64encode(a.tobytes()).decode();rows=[];T=0
for (g,c,k),L in bag.items():
    o=0;V=[];Ns=[];F=[]
    for v,N,f in L:V.append(v);Ns.append(N);F.append(f+o);o+=len(v)
    V=np.concatenate(V);F=np.concatenate(F);T+=len(F)
    # x stays, up is y, and the lenses look along +z.
    q=np.round((V-lo)/st).astype('<u2')
    rows.append(dict(g=g,c='#'+c,k=k,v=e(q),n=e(np.concatenate(Ns).astype('i1')),i=e(F.astype('<u4' if o>65535 else '<u2')),w=o>65535))
json.dump(dict(lo=lo.tolist(),step=st,parts=rows),open(out,'w'))
print(len(rows),'meshes',T,'triangles',{r['g'] for r in rows})
