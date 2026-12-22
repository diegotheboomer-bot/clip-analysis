"""Can the coloured pieces go into the shell? Each one is pulled straight out in 0.25 mm steps and may touch nothing.
Also compares the open area of the fan outlet with an older build if its folder is given. Run from the build folder. Needs python-fcl."""
import json,sys,numpy as np,trimesh
m=np.load('mesh.npz');P=json.load(open('parameters.json'));T=lambda k:trimesh.Trimesh(m[k+'_v'].astype(float),m[k+'_f'])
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
def area(z):
    g=.15;x,y=np.mgrid[P['FAN_X']-30:P['FAN_X']+30:g,P['FAN_Y']-30:P['FAN_Y']+30:g].reshape(2,-1);blocked=np.zeros(len(x),bool)
    for k in ('Tub','FanGuard','OutletPaint'):
        if k+'_v' not in z.files:continue
        t=trimesh.Trimesh(z[k+'_v'],z[k+'_f']);t=t.slice_plane([0,0,5.9],[0,0,-1])
        blocked|=t.ray.intersects_any(np.c_[x,y,np.full(len(x),-9.)],np.tile([0,0,1.],(len(x),1)))
    return (~blocked).sum()*g*g
print('outlet open area mm2 without the mesh',round(area(m)),*(['before',round(area(np.load(sys.argv[1]+'/mesh.npz')))] if len(sys.argv)>1 else []))
assert all(ok)
