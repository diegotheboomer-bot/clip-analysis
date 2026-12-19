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
    accessible(c.zc(p.x,p.y,-80,2.4,80.2),['Hatch','Grip','KeelBridge'])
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
# Use analytic BRep bounds. Cached tessellation adds a mesh deflection allowance.
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
envelope=Bnd_Box()
for v in c.parts.values(): BRepBndLib.AddOptimal_s(v.wrapped,envelope,False,False)
limits=envelope.Get()
dims=[limits[i+3]-limits[i] for i in range(3)]
print('Overall mm',dims)
assert dims[2]<=75 and dims[0]<=2*c.HALF+.01
assert c.SINK[2]>=20 and c.parts['Fan'].BoundingBox().zmax<c.HEIGHT-c.WALL
for x,y in c.FIXINGS:
    accessible(c.zc(x,y,-80,2.4,79.55),['Hatch','Keel','KeelBridge'])
    assert c.overlap(c.zc(x,y,c.BAR_TOP,5.4,.15).val(),c.parts['Keel'])>10
assert c.parts['KeelBridge'].distance(c.parts['Hatch'])>.4
print('Bridge driver paths, keel seats, hatch isolation, width and height pass')
print('Main body bbox reduction %',100*(1-(2*c.HALF)*(c.BACK+c.NOSE)*c.HEIGHT/(198*168*91)))
print('All parts bbox reduction vs c98c06d STEP %',100*(1-np.prod(dims)/(210*170.07190819875*93.45)))
print('STEP reread')
assembly=c.cq.importers.importStep('HaukSix.step')
solids=assembly.solids().vals()
assert all(x.isValid() for x in solids)
expected=sum(v.Volume() for v in c.parts.values())
assert abs(sum(x.Volume() for x in solids)-expected)/expected<.0001
print(len(solids),'valid STEP solids, aggregate volume within 0.01%')
# Nominal midspan bending screen for 7075-T6. Ignore the integral hub
# stiffness and deduct thread major diameter across the entire span.
span=max(x for x,y in c.FIXINGS)-min(x for x,y in c.FIXINGS)
load=sum(c.grams.values())*9.81/1000
I=(26-c.THREAD_D)*c.BAR_T**3/12
flex=load*span**3/(48*71700*I)
stress=load*span*c.BAR_T/(8*I)
gap=c.parts['KeelBridge'].distance(c.parts['Hatch'])
print('Static 1g screen N, MPa, flex mm, hard gap mm',load,stress,flex,gap)
assert flex<gap
# Check the clear rising cores and that the inner wall blocks straight spray.
for side,base in [(-1,39),(1,45)]:
    for level in range(3):
        h=base+6.6*level+1.6
        path=c.cq.Solid.makeCylinder(.95,12,(side*89,3,h-.52),(-side,0,.52))
        assert c.overlap(path,c.parts['Crown'])<1e-5
        assert c.overlap(c.box((side*83,3,h),(10,1,1)).val(),c.parts['Crown'])>1
print('Six sloped ducts clear, horizontal centre rays blocked')
