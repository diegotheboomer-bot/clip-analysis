"""Straight-line rain test on the slots. Drops fall at any angle from straight down to dead level.
Counts drops that pass the slot wall, and of those any that clear the inner baffle in a straight line.
Splash, wind-driven film and spray from below are not covered. Run from the build folder."""
import json,numpy as np,trimesh
P=json.load(open('parameters.json'));m=np.load('mesh.npz')
t=trimesh.Trimesh(m['Tub_v'],m['Tub_f']);l=trimesh.Trimesh(m['Lid_v'],m['Lid_f'])
s=trimesh.util.concatenate([t,l]);rng=np.random.default_rng(0)
from scipy.spatial import Delaunay
# Shell outline shrunk by about 1.5 mm: a hit counts only if the drop really ended up inside.
c=t.bounds.mean(0);inside=Delaunay((t.convex_hull.vertices-c)*.985+c)
h,L,cy,z=P['SLOT'];n=60000
y=rng.uniform(cy-L/2,cy+L/2,n);zz=rng.uniform(z[0]-3,z[-1]+7,n)
for lo,hi,name in ((0,90,'rain'),(-15,0,'spray 15 degrees upwards'),(-30,-15,'spray 15-30 degrees upwards')):
    el=np.radians(rng.uniform(lo,hi,n));az=np.radians(rng.uniform(-70,70,n))
    d=np.c_[-np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),-np.sin(el)]
    o=np.c_[np.full(n,P['W']-2),y,zz]-d*40
    p,r,_=s.ray.intersects_location(o,d,multiple_hits=False)
    q=p-d[r]*.3;x=np.where(inside.find_simplex(q)>=0,q[:,0],999)
    over=x<P['BAFFLE_X']-1
    print(name,'aimed',n,'through the wall',int((x<P['W']-4.5).sum()),'past the baffle',int(over.sum()),*(['where',q[over].min(0).round(),q[over].max(0).round()] if over.any() else []))
    if over.any():print(q[over][:4].round(1).tolist())
