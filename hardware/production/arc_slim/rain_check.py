"""Straight-line rain test. Drops are aimed at the whole case from every direction and height angle.
Counts drops that end up inside. The case has two kinds of openings, both in the floor: the intake slits under the bottom edge and the fan outlet, which blows out.
Not covered: splash, water creeping along the surface, fine mist drawn in by the fan. Run from the build folder."""
import json,numpy as np,trimesh
from scipy.spatial import Delaunay
from shapely import contains_xy
from shapely.geometry import MultiPolygon,Polygon
P=json.load(open('parameters.json'));m=np.load('mesh.npz')
names=['Tub','Lid','Visor','BaseStripe','RingL','RingR','GlassL','GlassR','FrameL','FrameR','WindowSealL','WindowSealR','Brand','Key','KeyNut','Charge','ChargeNut','Cord','Foot','FootTrim',
       'FanGuard','Fan','MicSealL','MicSealR']+[k[:-2] for k in m.files if k.startswith(('Bolt','Stud','FootBolt')) and k.endswith('_v')]
s=trimesh.util.concatenate([trimesh.Trimesh(m[k+'_v'],m[k+'_f']) for k in names])
t=trimesh.Trimesh(m['Tub_v'],m['Tub_f']);rng=np.random.default_rng(0)
# Shell outline shrunk by about 3 mm: a hit counts only if the drop really ended up inside.
v=t.vertices[t.vertices[:,1]<P['R']+.1];c=(v.min(0)+v.max(0))/2;inside=Delaunay((v[::7]-c)*.965+c)   # without the strap loop
SL=[Polygon(g) for g in P['SLITS']];n=30000
bad=0
for lo,hi,name in ((0,90,'rain, straight down to dead level'),(-30,0,'spray up to 30 degrees upwards'),(-90,-30,'spray from below')):
    el=np.radians(rng.uniform(lo,hi,n));az=rng.uniform(0,2*np.pi,n)
    d=np.c_[np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),-np.sin(el)]
    # half aimed at any point of the case, half at the slits themselves
    aim=rng.uniform(t.bounds[0],t.bounds[1],(n,3));k=n//2;x0,y0,x1,y1=MultiPolygon(SL).bounds;c_=np.c_[rng.uniform(x0,x1,60*k),rng.uniform(y0,y1,60*k)]
    aim[:k]=np.c_[c_[contains_xy(MultiPolygon(SL),c_[:,0],c_[:,1])][:k],np.full(k,.8)]
    p,i,f=s.ray.intersects_location(aim-d*400,d,multiple_hits=False)
    into=(p[:,2]>6)&(inside.find_simplex(p)>=0);g=np.arange(n)[i]<k
    stop=into&(f<len(t.faces))&contains_xy(MultiPolygon(SL).buffer(6.2),p[:,0],p[:,1])&(p[:,2]<P['CZ']+2*P['CH']);into&=~stop      # hit the wall of the bend above a slit: runs back out
    print(name,'| aimed',n,'| stopped in the bend above the slits',int(stop.sum()),'| got inside',int(into.sum()),*(['of which aimed at the slits',int((into&g).sum()),'where',p[into][:3].round(1).tolist()] if into.any() else []))
    if lo==0:bad=int(into.sum())
assert bad==0,'rain gets in'
