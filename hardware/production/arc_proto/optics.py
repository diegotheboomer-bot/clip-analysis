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
az=np.arange(128)*2*np.pi/128
r=np.tan(np.deg2rad(np.linspace(0,127.9/2,24)))[:,None]
rays=np.column_stack(((r*np.cos(az)).flatten(),-np.ones(r.size*len(az)),(r*np.sin(az)).flatten()))
p=np.arange(12)*np.pi/6
pupils=np.vstack(([0,0,0],D['PUPIL_R']*np.array([np.cos(p),p*0,np.sin(p)]).T))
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
