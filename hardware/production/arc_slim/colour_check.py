"""Can the coloured pieces go into the shell? Each one is pulled straight out in 0.25 mm steps and may touch nothing.
Run from the build folder. Needs python-fcl."""
import numpy as np,trimesh
m=np.load('mesh.npz');T=lambda k:trimesh.Trimesh(m[k+'_v'].astype(float),m[k+'_f'])
def out(k,d,fixed):
    c=trimesh.collision.CollisionManager();[c.add_object(q,T(q)) for q in fixed]
    d=np.array(d,float);d/=np.linalg.norm(d);bad=[]
    for t in np.r_[.05,np.arange(.25,8,.25),np.arange(8,60,2)]:
        M=np.eye(4);M[:3,3]=d*t
        if c.in_collision_single(T(k),M):bad.append(round(float(t),2))
    print(k,'comes out' if not bad else 'STUCK at mm '+str(bad[:6]));return not bad
ok=[out('Brand',(0,0,1),['Lid']),out('FanGuard',(0,0,1),['Tub']),out('Visor',(0,-1,0),['Tub','BaseStripe','GlassL','GlassR'])]
for k in 'LR':
    t=T('Glass'+k);f=t.face_normals[np.argmax([t.area_faces[np.abs(t.face_normals@n-1)<1e-3].sum() for n in t.face_normals])]
    f=f if f[1]<0 else -f
    # Last in, first out: ring, black front, glass, frame.
    ok+=[out('Ring'+k,f,['Tub','Visor','Glass'+k,'BaseStripe']),out('Glass'+k,f,['Tub','Frame'+k]),out('Frame'+k,f,['Tub'])]
assert all(ok)
