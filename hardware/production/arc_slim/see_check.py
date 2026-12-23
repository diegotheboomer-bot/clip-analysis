"""Can you see inside from below? Straight lines from outside up through the slits and the fan outlet, from every direction;
which part does each one hit first? Usage: see_check.py [folder with mesh.npz and parameters.json]"""
import json,sys
from pathlib import Path
import numpy as np,trimesh
from shapely import contains_xy
from shapely.geometry import MultiPolygon,Polygon
D=Path(sys.argv[1] if len(sys.argv)>1 else '.');m=np.load(D/'mesh.npz');P=json.load(open(D/'parameters.json'))
names=[k[:-2] for k in m.files if k.endswith('_v') and not k.startswith(('Visor','Brand','Cord'))]
T=[trimesh.Trimesh(m[k+'_v'],m[k+'_f'],process=False) for k in names];own=np.repeat(np.arange(len(T)),[len(t.faces) for t in T])
s=trimesh.util.concatenate(T);rng=np.random.default_rng(1);n=20000
SL=MultiPolygon([Polygon(g) for g in P['SLITS']]);x0,y0,x1,y1=SL.bounds;c=np.c_[rng.uniform(x0,x1,60*n),rng.uniform(y0,y1,60*n)];c=c[contains_xy(SL,c[:,0],c[:,1])][:n]
r=P['FAN_R']*np.sqrt(rng.random(n));a=rng.uniform(0,2*np.pi,n);f=np.c_[P['FAN_X']+r*np.cos(a),P['FAN_Y']+r*np.sin(a)]
z=rng.uniform(.17,1,n);b=rng.uniform(0,2*np.pi,n);h=np.sqrt(1-z*z);d=np.c_[h*np.cos(b),h*np.sin(b),z]      # from 10 degrees above level to straight up
for label,q in (('slits',c),('fan outlet',f)):
    t,_=s.ray.intersects_id(np.c_[q,np.full(n,.05)],d,multiple_hits=False)
    k=np.array(names)[own[t]];u,w=np.unique(k,return_counts=True);v=sorted(zip(w/n*100,u))[::-1]
    print(label,'| first thing seen, % of all lines:',', '.join('%s %.1f'%(b_,a_) for a_,b_ in v),'| straight past %.1f'%(100-len(t)/n*100))
