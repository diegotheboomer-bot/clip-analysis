"""Sample actual tub, insert pockets and tripod insert sleeve. All lengths calc mm."""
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
d=params;
body('Tub')
check('bottom counterbores',xy,[.05,1,2.4,4,6,7.99],3.2)
check('sleeves incl skirt',xy,np.r_[np.arange(8.02,H,.5),H-3.01,H-2.99,H-.02],1.7)
for i in range(4):
    level=Z-8 if i in (0,3) else Z
    check('PCB'+str(i),[center('BoardBolt'+str(i))],level-np.arange(.1,7,.25),1.05)
check('carrier bosses',[center('Anchor'+str(i)) for i in (-1,1)],np.arange(4.1,10,.25),1.3)
M=[(d['MOUNT_X'],d['MOUNT_Y'])]
check('tripod insert sleeve',M,np.arange(1.0,13.4,.4),4.0)
check('ledge under the insert',M,[.2,.4,.6],3.4)
body('Lid')
check('blind insert pockets',xy,H+np.arange(.05,3.4,.15),2.0)
for x,y in xy:
    roof('insert cap',x,y,H+3.41,1)
