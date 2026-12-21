"""Calc sampled radial wall checks against the actual exported tub mesh."""
import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
import json
m=np.load('mesh.npz')
scene=rtcore_scene.EmbreeScene()
mesh=TriangleMesh(scene,np.ascontiguousarray(m['Tub_v'][m['Tub_f']],dtype='f'))
centers=[]
for k in json.load(open('materials.json'))['colors']:
    if k.startswith('Bolt'):
        vertices=m[k+'_v']
        centers.append((vertices.min(0)[:2]+vertices.max(0)[:2])/2)
# Assumed 1 mm slices, plus the transitions where the sleeve meets the shoulder.
heights=np.r_[.2,1.5,3.4,3.6,np.arange(4,82),77.95,79.05,81.9]
theta=np.arange(64)*np.pi/32
q=np.array([[x,y,z] for x,y in centers for z in heights],dtype='f')
p=np.repeat(q,len(theta),axis=0)
d=np.tile(np.c_[np.cos(theta),np.sin(theta),theta*0],(len(q),1)).astype('f')
def hit(o):
    t=scene.run(o,d,query='DISTANCE')
    assert ((t>0)&(t<500)).all()
    return t
inside=hit(p)
wall=hit(p+d*(inside+.01)[:,None])+.01
for select,rad in [(p[:,2]<3.5,3.2),(p[:,2]>3.5,1.7)]:
    assert np.abs(inside[select]-rad).max()<.01
    print('calc sampled sleeve min wall mm for bore radius',rad,round(float(wall[select].min()),3))
    # The outer skirt recess starts at z=79 and stays on the wet side.
    sleeve=wall[select&(p[:,2]<79)]
    print("calc min below external skirt",round(float(sleeve.min()),3))
    assert sleeve.min()>1.4 and wall[select].min()>.8
print('calc radial sleeve samples',len(p))
