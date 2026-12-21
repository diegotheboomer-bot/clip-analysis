"""Orthographic studio renders of actual CAD tessellation, using Embree."""
import numpy as np, json, sys
from pathlib import Path
from PIL import Image
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from scipy.ndimage import gaussian_filter
folder=Path(sys.argv[1])
D=json.load(open(folder/'parameters.json'))
from scipy.spatial.transform import Rotation
data=json.loads((folder/'materials.json').read_text())
colors,motion=data['colors'],data['motion']
with np.load(folder/'mesh.npz',allow_pickle=False) as archive:
    meshes={k:(archive[k+'_v'],archive[k+'_f']) for k in colors}
(folder/'renders').mkdir(exist_ok=True)
views={'straight':(.001,-1,.04),'front':(.38,-1,.49),
       'rear':(-.65,1,.62),'side':(1,-.04,.10),'bottom':(-.3,-.6,-1),
       'exploded':(.64,-1,.84),'top':(.001,-.001,1)}
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-10)
def draw(name,W):
    rng=np.random.default_rng(42)
    H=round(W*(.95 if name in ('top','exploded') else .72))
    f=norm(np.array(views[name],dtype=float)); r=norm(np.cross([0,0,1],f)); u=np.cross(f,r)
    tris=[];ns=[];cs=[];glass=[];eyes={}
    for key,(verts,faces) in meshes.items():
        vert=verts.copy()
        if name=='exploded':
            shift=np.array(motion[key],float)
            shift[2]*=1.8
            if key.startswith(('Camera','Bracket','Fix','Lens','Anchor')): shift=np.array([0,-40,78])
            vert+=shift
        if key in ['GlassL','GlassR']:
            sign=-1 if key.endswith('L') else 1
            rot=Rotation.from_euler("xz",[D["TILT"],sign*D["YAW"]],degrees=True)
            normal=rot.apply([0,-1,0])
            axis=rot.apply([1,0,0])
            ctr=(vert.min(0)+vert.max(0))/2
            eyes[sign]=(ctr,axis,normal)
        vs=vert[faces]
        normal=norm(np.cross(vs[:,1]-vs[:,0],vs[:,2]-vs[:,0]))
        vn=np.zeros_like(vert)
        for i in range(3):np.add.at(vn,faces[:,i],normal)
        ns.append(norm(vn)[faces]);tris.append(vs)
        paint=np.tile(list(bytes.fromhex(colors[key])),(len(vs),1))
        if key=="Tub":
            for sign in (-1,1):
                rot=Rotation.from_euler("xz",[D["TILT"],sign*D["YAW"]],degrees=True)
                x,y,z=rot.inv().apply(verts[faces].mean(1)-[sign*D["EYE"],D["EY"],D["EZ"]]).T
                paint[(np.hypot(x,z)<34.1)&(y<22)&(verts[faces,2].min(axis=1)>14.09)&(verts[faces,2].max(axis=1)<69.91)]=[22,27,34]
        cs.extend(paint)
        glass.extend([{'GlassL':-1,'GlassR':1,'Status':2,'ButtonLED':2}.get(key,0)]*len(vs))
    xyz=np.concatenate(tris).astype('f'); ns=np.concatenate(ns).astype('f')
    cs=np.array(cs,'f');glass=np.array(glass)
    scene=rtcore_scene.EmbreeScene()
    model=TriangleMesh(scene,xyz)
    p=xyz.reshape(-1,3)@np.stack([r,u,f]).T
    size=np.ptp(p,axis=0); mid=(p.min(0)+p.max(0))/2
    scale=min(W*.86/size[0],H*.83/size[1])
    def proj(pt):
        return W/2+(np.dot(pt,r)-mid[0])*scale,H/2-(np.dot(pt,u)-mid[1])*scale
    result=np.zeros((H,W,3),'f')
    for start in range(0,H,96):
        yy,xx=np.mgrid[start:min(H,start+96),:W].reshape(2,-1)
        orig=((xx-W/2)/scale+mid[0])[:,None]*r + ((H/2-yy)/scale+mid[1])[:,None]*u+f*400
        rays=np.tile(-f,(len(xx),1)).astype('f')
        hit=scene.run(orig.astype('f'),rays,output=1)
        mask=hit['primID']>=0
        shade=np.exp(-((xx/W-.51)**2*20+(yy/H-.78)**2*73))
        result[yy,xx]=(247-10*yy[:,None]/H-shade[:,None]*42)+[-2,0,2]
        if not mask.any():continue
        idx=hit['primID'][mask]
        b,c=hit['u'][mask,None],hit['v'][mask,None]
        n=norm(((1-b-c)*ns[idx,0]+b*ns[idx,1]+c*ns[idx,2]))
        n[n@f<0]*=-1
        pos=orig[mask]-hit['tfar'][mask,None]*f
        # Cosine-weighted local occlusion
        startp=(pos+.035*n).astype('f')
        oc=np.zeros(len(n),'f')
        for _ in range(6):
            ray=norm(n+norm(rng.normal(size=n.shape).astype('f')))
            oc+=np.maximum(0,1-scene.run(startp,ray.astype('f'),output=1)['tfar']/31)/6
        ao=1-gaussian_filter(np.bincount(np.flatnonzero(mask),weights=oc,minlength=len(mask)).reshape(-1,W),1.6).ravel()[mask]*.64
        light=norm(u*.85-r*.7+f*.42)
        dif=.66+.23*(n@light)+.075*np.maximum(0,n@u)+.09*(n@f)
        spec=np.maximum(0,n@norm(f+light))**42*16+np.maximum(0,n@norm(f+r*1.3+u*.3))**28*21
        col=(cs[idx]*dif[:,None]+spec[:,None]+((1-n@f)**4)[:,None]*34)*ao[:,None]
        # Simulate lens coatings on the outer glass. Internal lens prescription is unknown.
        for sign,(center,axis,normal) in eyes.items():
            g=glass[idx]==sign
            if not g.any():continue
            q=pos[g]-center; d=q@axis; h=q@np.cross(normal,axis)
            rad=np.hypot(d,h)
            gloss=np.exp(-((h-.38*d-6.2)/2.3)**2)
            v=9+np.sin(rad*2.7)*3+np.exp(-((rad-8)/.23)**2)*26+np.exp(-((rad-4)/.2)**2)*20
            col[g]=v[:,None]*[.85,1.05,1.28]+gloss[:,None]*[55,48,68]+np.exp(-((d+2)**2+(h-2)**2)/.85)[:,None]*120
        col[glass[idx]==2]*=1.27
        result[yy[mask],xx[mask]]=col
    img=Image.fromarray(np.uint8(np.clip(result,0,255)))
    img.save(folder/'renders'/(name+'.png'))
    print(name,flush=True)
for name in sys.argv[3:] or views:draw(name,int(sys.argv[2]))
