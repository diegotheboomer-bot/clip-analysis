"""Conservative full diagonal cone, opaque mesh including adjacent lens."""
import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from scipy.spatial.transform import Rotation
from itertools import product
import json
D=json.load(open('parameters.json'))
M=np.load('mesh.npz')
def scene_for(side):
    tri=np.vstack([M[k+'_v'][M[k+'_f']] for k in json.load(open('materials.json'))['colors']
                   if k not in ('Glass'+side,'Lens'+side)])
    scene=rtcore_scene.EmbreeScene()
    return scene,TriangleMesh(scene,np.ascontiguousarray(tri,dtype='f'))
from window import samples, radius, LAND
rays,pupils=samples()
r=radius(D["YAW"],D["TILT"])
print('calc worst front plane radius',r,'minimum glass diameter',2*(r+LAND))
for diameter in (D["GLASS"]-.1,D["GLASS"]):
    print('calc sampled lip clearance',round(diameter,1),'mm glass',diameter/2-LAND-r)
assert D["GLASS"]-.1<2*(r+LAND)<=D["GLASS"]
print('calc overlap horizontal spec minus separation',106.9-2*D['YAW'],'baseline mm',2*D['EYE'])
for s,k in [(-1,'L'),(1,'R')]:
    scene,mesh=scene_for(k)
    for tolerance in (False,True):
        blocked=total=0
        for dx,dy,dz,tilt,yaw in (product([-1,1],repeat=5) if tolerance else [[0]*5]):
            mat=Rotation.from_euler('xz',[D['TILT']+tilt,s*D['YAW']+yaw],degrees=True)
            origins=mat.apply(pupils)+[s*D['EYE']+.5*dx,D['EY']+.5*dy,D['EZ']+.5*dz]
            hits=scene.run(np.repeat(origins,len(rays),axis=0).astype('f'),np.tile(mat.apply(rays),(len(origins),1)).astype('f'))
            blocked+=int((hits>=0).sum());total+=len(hits)
        print(k,'calc','tolerance' if tolerance else 'nominal',blocked,'blocked /',total)
        assert blocked==0
