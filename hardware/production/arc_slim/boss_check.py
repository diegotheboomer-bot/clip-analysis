"""Sample actual tub, insert pockets and captive metal foot. All lengths calc mm."""
import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
import json
m=np.load('mesh.npz')
params=json.load(open('parameters.json'))
H,Z=params['H'],params['Z']
theta=np.arange(128)*np.pi/64
def center(k):
    v=m[k+'_v']
    if k.startswith('BoardBolt'):v=v[v[:,2]>Z+1.6]
    return ((v.min(0)+v.max(0))/2)[:2]
def body(k):
    global scene,mesh
    scene=rtcore_scene.EmbreeScene()
    mesh=TriangleMesh(scene,np.ascontiguousarray(m[k+'_v'][m[k+'_f']],dtype='f'))
def hit(p,d):
    t=scene.run(p,d,query='DISTANCE')
    assert ((t>0)&(t<500)).all()
    return t
def check(label,xy,z,rad):
    q=np.array([[x,y,h] for x,y in xy for h in z],dtype='f')
    p=np.repeat(q,len(theta),axis=0)
    d=np.tile(np.c_[np.cos(theta),np.sin(theta),theta*0],(len(q),1)).astype('f')
    inside=hit(p,d)
    assert np.abs(inside-rad).max()<.01,label
    wall=hit(p+d*(inside+.01)[:,None],d)+.01
    print('calc',label,'samples',len(p),'min radial wall mm',round(float(wall.min()),3))
    assert wall.min()>=1.5,label
def roof(label,x,y,z,sign):
    t=hit(np.array([[x,y,z]],'f'),np.array([[0,0,sign]],'f'))[0]+.01
    print('calc',label,'axial wall mm',round(float(t),3))
    assert t>=1.5
xy=[center(k) for k in json.load(open('materials.json'))['colors'] if k.startswith('Bolt')]
d=params;foot=[(x,y) for x in (d['MOUNT_X']-17,d['MOUNT_X']+17) for y in (d['MOUNT_Y']-12,d['MOUNT_Y']+12)]
body('Tub')
check('bottom counterbores',xy,[.05,1,2.9,3.49],3.2)
check('sleeves incl skirt',xy,np.r_[np.arange(3.52,H,.5),H-3.01,H-2.99,H-.02],1.7)
for i in range(4):
    level=Z-8 if i in (0,3) else Z
    check('PCB'+str(i),[center('BoardBolt'+str(i))],level-np.arange(.1,7,.25),1.3)
check('carrier bosses',[center('Anchor'+str(i)) for i in (-1,1)],np.arange(4.1,10,.25),1.3)
check('mount through',foot,[8.1,9.5],1.7)
check('mount recess',foot,[9.7,10.5],3.2)
roof('mount shoulder',d['MOUNT_X']+19.5,d['MOUNT_Y']+12,9.59,-1)
roof('floor above tripod thread',d['MOUNT_X'],d['MOUNT_Y'],8.01,1)
body('Foot')
check('metal threads',foot,np.arange(2.1,8,.25),1.4)
body('Lid')
check('blind insert pockets',xy,H+np.arange(.05,3.4,.15),2.2)
for x,y in xy:
    roof('insert cap',x,y,H+3.41,1)
