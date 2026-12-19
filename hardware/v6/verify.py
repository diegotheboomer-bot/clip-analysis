"""Additional optical and service checks, after the build."""
import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
import trimesh
import case as c

scene=rtcore_scene.EmbreeScene()
triangles=np.vstack([trimesh.load('stl/'+k+'.stl').triangles for k in c.printed])
mesh=TriangleMesh(scene,np.ascontiguousarray(triangles,dtype='f'))
slope=c.tan(c.radians(c.HFOV/2))
for side in [-1,1]:
    face=np.array([side*c.sin(c.a),-c.cos(c.a),0])
    right=np.array([c.cos(c.a),side*c.sin(c.a),0])
    up=np.array([0,0,1])
    center=np.array([side*c.EYE_X,c.camera_y,c.EYE_Z])-face*(c.FRONT_GAP+c.PUPIL_SETBACK)
    rays=np.array([face+right*x+up*y for x in np.linspace(-slope,slope,61)
                   for y in np.linspace(-slope/c.ASPECT,slope/c.ASPECT,35)])
    pupil=[center]+[center+c.PUPIL_RADIUS*(np.cos(t)*right+np.sin(t)*up)
                   for t in np.arange(24)*np.pi/12]
    hits=scene.run(np.repeat(pupil,len(rays),axis=0).astype('f'),np.tile(rays,(len(pupil),1)).astype('f'))
    print('Camera',side,len(hits),'rays, blocked by printed parts:',sum(hits>=0))
    assert max(hits)<0
for x,y in c.SEAM:
    tool=c.zc(x,y,-5,3.2,c.SPLIT-1).val()
    assert c.overlap(tool,c.parts['Keel'])<1e-5
print('Clear 6.4 mm driver gauge below all',len(c.SEAM),'M3 heads')
def accessible(tool,keys):
    for k in keys:
        v=c.overlap(tool.val(),c.parts[k])
        assert v<1e-5,(k,v)
for i in range(6):
    p=c.parts['HatchScrew'+str(i)].Center()
    accessible(c.zc(p.x,p.y,-80,2.4,80.2),['Hatch','Grip','Tripod'])
for side,key in [(-1,'L'),(1,'R')]:
    for u in (-1,1):
        accessible(c.eye(c.zc(u*13,10,-100,2.25,81.3),side),
                   ['Crown','Carrier'+key,'Camera'+key])
        for v in [-1,1]:
            accessible(c.eye(c.yc(u*13,c.plane+c.CAM[2]+1.6,v*13,2.25,80),side),
                       ['Carrier'+key,'Camera'+key])
for j in range(4):
    p=c.parts['RockBolt'+str(j)].Center()
    accessible(c.zc(p.x,p.y,-70,2.6,70+c.Z-2.1),['Crown','Rock','CameraR','CameraL'])
print('Hatch, camera carrier, bench camera and board drivers clear')
bounds=[v.BoundingBox() for v in c.parts.values()]
dims=[max(getattr(bb,d+'max') for bb in bounds)-min(getattr(bb,d+'min') for bb in bounds) for d in 'xyz']
print('Overall mm',dims)
print('Main body bbox reduction %',100*(1-(2*c.HALF)*(c.BACK+c.NOSE)*c.HEIGHT/(198*168*91)))
print('All parts bbox reduction vs c98c06d STEP %',100*(1-np.prod(dims)/(210*170.07190819875*93.45)))
print('STEP reread')
assembly=c.cq.importers.importStep('HaukSix.step')
solids=assembly.solids().vals()
assert all(x.isValid() for x in solids)
expected=sum(v.Volume() for v in c.parts.values())
assert abs(sum(x.Volume() for x in solids)-expected)/expected<.0001
print(len(solids),'valid STEP solids, aggregate volume within 0.01%')
