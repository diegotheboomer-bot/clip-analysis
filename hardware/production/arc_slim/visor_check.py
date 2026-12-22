import numpy as np,json
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
m=np.load("mesh.npz")
keys=list(json.load(open('materials.json'))['colors'])
tris=[m[k+'_v'][m[k+'_f']] for k in keys]
edges=np.cumsum([len(t) for t in tris])
scene=rtcore_scene.EmbreeScene()
mesh=TriangleMesh(scene,np.ascontiguousarray(np.vstack(tris),dtype="f"))
# Orthographic inspection grid aimed at the visor. Glass counts as a closed surface.
x,z=np.mgrid[-78:78:.25,10:46:.25].reshape(2,-1)
D=json.load(open("parameters.json"))
# Aim the full grid at the sloping front panel instead of a fixed Y plane.
y=-D["NOSE"]+np.abs(x)*D["SIDE"]-(z-D["EZ"])*D["SLOPE"]
p=np.array([x,y,z]).T.copy().astype('f')
allowed={'BaseStripe','BezelL','BezelR','GlassL','GlassR','RingL','RingR','Tub','Visor','Lid'}
for slope in (0,-.25,.25):
    v=np.tile(np.array([[0,1,slope]],'f'),(len(p),1))
    idx=scene.run(p-80*v,v)
    hits=np.array(keys)[np.searchsorted(edges,idx,side='right')]
    bad=hits[~np.isin(hits,list(allowed)) | (idx<0)]
    print('calc visor slope',slope,'unexpected first hits',len(bad),'/',len(idx),set(bad))
    assert not len(bad)
