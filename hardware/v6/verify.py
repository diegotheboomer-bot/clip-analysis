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
for i in range(4):
    p=c.parts['DoorScrew'+str(i)].Center()
    accessible(c.yc(p.x,65.6,p.z,2.4,80),['Door','Keel','Crown'])
for side,key in [(-1,'L'),(1,'R')]:
    for u in (-1,1):
        accessible(c.eye(c.zc(u*13,15,-100,2.25,81.3),side),
                   ['Crown','Carrier'+key,'Camera'+key])
        for v in [-1,1]:
            accessible(c.eye(c.yc(u*13,c.plane+c.CAM[2]+1.6,v*13,2.25,80),side),
                       ['Carrier'+key,'Camera'+key])
for j in range(4):
    p=c.parts['RockBolt'+str(j)].Center()
    accessible(c.zc(p.x,p.y,-70,2.6,70+c.Z-2.1),['Crown','Rock','CameraR','CameraL'])
print('Door, camera carrier, bench camera and board drivers clear')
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
from itertools import combinations
for a,b in combinations(c.printed,2):
    gap=c.parts[a].distance(c.parts[b])
    print(a,b,'gap mm',round(gap,4))
    assert gap>=.5-1e-6
print('Main body bbox reduction %',100*(1-(2*c.HALF)*(c.BACK+c.NOSE)*c.HEIGHT/(198*168*91)))
print('All parts bbox reduction vs c98c06d STEP %',100*(1-np.prod(dims)/(210*170.07190819875*93.45)))
print('STEP reread')
assembly=c.cq.importers.importStep('HaukSix.step')
solids=assembly.solids().vals()
assert all(x.isValid() for x in solids)
expected=sum(v.Volume() for v in c.parts.values())
assert abs(sum(x.Volume() for x in solids)-expected)/expected<.0001
print(len(solids),'valid STEP solids, aggregate volume within 0.01%')
# Check the clear rising cores and that the inner wall blocks straight spray.
for side,base in [(-1,39),(1,45)]:
    for level in range(3):
        h=base+6.6*level+1.6
        path=c.cq.Solid.makeCylinder(.95,12,(side*89,3,h-.52),(-side,0,.52))
        assert c.overlap(path,c.parts['Crown'])<1e-5
        assert c.overlap(c.box((side*83,3,h),(10,1,1)).val(),c.parts['Crown'])>1
print('Six sloped ducts clear, horizontal centre rays blocked')

# Rear service with seals removed. Slide the two housings apart along X.
for key,dx in [('XTSocket',-8),('XTPlug',8)]:
    b=c.parts[key].BoundingBox()
    sweep=c.box((b.center.x+dx/2,b.center.y,b.center.z),
                (b.xlen+abs(dx),b.ylen,b.zlen))
    accessible(sweep,['Keel','Cassette','Pack'])
for key in ('Door','DoorTrim1','DoorTrim-1','Breather','Cap','USB_C'):
    assert c.parts[key].BoundingBox().ymax<=c.BACK+.06,key
print('Rear envelope and 16 mm XT30 separation clear, flexible leads hand-managed')
features={'shell': c.WALL, 'pad floor': c.BAY_FLOOR-c.floor_start,
          'tunnel roof':c.SPLIT-.8-c.CEILING,'tray':1.2,'door side web':55-51-3.2,
          'lens lip':1.6,'grip relief':1.15-.3,'logo relief':.8,'mic webs':2.5-2*.77}
assert min(features.values())>=c.MIN_DETAIL-1e-6
print('Nominal FDM features mm',features)

# Verify the complete residual solid prism, including the deepest channels.
# Check the actual BRep, so an accidental through-hole fails even off centre.
thick=c.BAY_FLOOR-c.floor_start
core=c.block(c.mx,c.my,c.floor_start+thick/2,c.pad_l,c.pad_w,thick).val()
keel=c.parts['Keel']
assert thick>=c.MIN_FLOOR and abs(c.overlap(core,keel)-core.Volume())<1e-4
pocket=c.block(c.mx,c.my,c.PAD_DEPTH/2,c.pad_l,c.pad_w,c.PAD_DEPTH).val()
assert c.overlap(pocket,keel)<1e-5
texture=c.block(c.mx,c.my,c.PAD_DEPTH+c.GROOVE_DEPTH/2,c.pad_l,c.pad_w,c.GROOVE_DEPTH).val()
removed=texture.Volume()-c.overlap(texture,keel)
assert abs(removed-(2*c.count+1)*(c.pl-5)*c.GROOVE_WIDTH*c.GROOVE_DEPTH)<1e-4
plate=c.block(c.mx,c.my,c.PAD_DEPTH-c.pt/2,*c.PLATE)
accessible(plate,c.parts)
for x,y in c.SEAM:
    assert c.overlap(plate.val(),c.zc(x,y,-c.pt,3.2,c.pt+1).val())<1e-5
print('Plate gauge mm',c.PLATE,'clear. Solid web mm',thick,'grooves',2*c.count+1)

# Camera stays installed. With the Keel and bottom stops removed, withdraw
# the shim first, then the glazing. Sweep the entire rectangular stack.
for sign,eye in [(-1,'L'),(1,'R')]:
    stack=c.block(0,c.WINDOW_Y+(c.wt+c.SHIM)/2,-20,c.ww,c.wt+c.SHIM,c.wh+40)
    accessible(c.eye(stack,sign),[k for k in c.parts if k not in
               ['Glass'+eye,'Preload'+eye,'Stop'+eye,'Keel','Belt','FoamSeal']
               and c.bounds(c.parts[k]).zmax>c.SPLIT])
    # At both edges of the compressed seal and at the back pressure shim.
    for y,r in [(c.LIP_Y,13.15),(c.WINDOW_Y,13.15),(c.BACK_Y,10.5)]:
        cone=c.PUPIL_RADIUS+(c.FRONT_GAP+c.PUPIL_SETBACK-y)*slope*np.hypot(1,1/c.ASPECT)
        assert cone<r,(eye,y,cone,r)
print('Both window withdrawal sweeps and seal apertures clear')
for a,b in combinations(c.gauges,2):
    assert c.overlap(c.gauges[a][0],c.gauges[b][0])<1e-5,(a,b)
print('Distinct connector clearances',list(c.gauges))

# Distances from rigid housings to printed plastic, excluding mating hardware.
for name in ['PowerElbow','BoardStraight','ChargerPlug','PanelPlug','MicPlug',
             'MicHeader','XTPlug','XTSocket','FanHeader','CameraSocket-1',
             'CameraSocket1','RibbonSocket-1','RibbonSocket1']:
    if name not in c.parts:continue
    nearest=min((c.parts[name].distance(c.parts[k]),k) for k in c.printed)
    assert nearest[0]>=.5-1e-6,(name,nearest)
    print(name,'to printed plastic mm',round(nearest[0],3),nearest[1])
assert c.parts['PanelPlug'].distance(c.parts['Sink'])>2
