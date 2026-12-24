"""OpenFOAM case A: where the air goes. Real CAD, inside and outside in one mesh, fan on.

usage: air.py MESH_DIR CASE_DIR --cfm 5 [--cell 6] [--iters 400]
The fan is a flow boundary: its top face takes the flow, its bottom face returns the same flow downwards.
Results: pressure the fan must supply, share of flow per side, and hot air drawn back into the intakes.
Buoyancy is left out here because the fan drives the air. Part temperatures come from heat.py."""
import argparse,json,re
from pathlib import Path
import numpy as np, trimesh
ap=argparse.ArgumentParser()
ap.add_argument('src');ap.add_argument('out')
ap.add_argument('--cfm',type=float,default=5);ap.add_argument('--cell',type=float,default=6.4);ap.add_argument('--iters',type=int,default=400)
ap.add_argument('--reverse',action='store_true',help='fan blows in, warm air leaves through the slits')
a=ap.parse_args()
src,out=Path(a.src),Path(a.out)
P=json.load(open(src/'parameters.json'));m=np.load(src/'mesh.npz')
tri=out/'constant/triSurface';tri.mkdir(parents=True,exist_ok=True)
for d in ('system','0'):(out/d).mkdir(exist_ok=True)
keys=sorted({k[:-2] for k in m.files})
part=lambda k:trimesh.Trimesh(m[k+'_v'],m[k+'_f'])
def put(name,*meshes):
    q=trimesh.util.concatenate(meshes);q.apply_scale(.001);q.export(tri/(name+'.stl'))
groups={'tub':['Tub','Foot','Visor','BaseStripe','RingL','RingR','FanGuard','LidFoam'],'lid':['Lid','GapPad'],'battery':['Battery'],
 'board':['T6','RK','Heatsink','SSD','NVMeSink','Wifi','SSDSlot','WifiSlot','CSI0','CSI1','DC','HDMI0','HDMI1','HDMI2','LAN0','LAN1','SD','TypeC','USB2','USB3','DCPlug','DuctFoam','GPIO','GpioPlug'],
 'front':['Bracket','CameraL','CameraR','LensL','LensR','ShadeL','ShadeR','GlassL','GlassR','FrameL','FrameR','WindowSealL','WindowSealR'],
 'ports':['Charge','ChargeNut','Key','KeyNut','Fuse','Splice','ButtonPlug']}
# Fill the screw holes and seal groove. Their fraction-of-a-millimetre gaps are closed in the real case.
def plug(x,y,r,z0,z1):
    q=trimesh.creation.cylinder(radius=r,height=z1-z0,sections=24);q.apply_translation([x,y,(z0+z1)/2]);return q
from shapely.geometry import Polygon
from shapely.ops import unary_union
v,f=m['Cord_v'],m['Cord_f'];tri2=[Polygon(v[q][:,:2]) for q in f]
ring=unary_union([q.buffer(.02) for q in tri2 if q.area>1e-4]).buffer(.2)
fill=trimesh.creation.extrude_polygon(ring,2.7);fill.apply_translation([0,0,P['H']-2.5]);plugs=[fill]
for k in keys:
    if k.startswith(('Bolt','FootBolt')):
        v=m[k+'_v'];x,y=(v.max(0)+v.min(0))[:2]/2
        plugs+=[plug(x,y,3.35,.05,3.6),plug(x,y,1.9,3,P['H']+1)] if k.startswith('Bolt') else [plug(x,y,3.35,7,11)]
    if k.startswith('BoardBolt'):
        v=m[k+'_v'];v=v[v[:,2]>P['Z']+1.6];x,y=(v.max(0)+v.min(0))[:2]/2;plugs+=[plug(x,y,4.3,P['Z']-8.5,P['Z']+.2)]
# The two camera cables at full length, each short piece thickened from 0.3 to 2.7 mm so the mesh can see it.
for k in ('CableL','CableR'):
    for q in part(k).split(only_watertight=False):
        v=np.asarray(q.vertices);n=np.linalg.svd(v-v.mean(0))[2][2];plugs.append(trimesh.convex.convex_hull(np.vstack([v+1.2*n,v-1.2*n])))
plugs.append(trimesh.creation.box(bounds=[[-57.8,-42.4,50.8],[-54.2,-40.4,54.6]]))      # wire notch in the inner wall, filled by the wires
for x,y,z in P['DUCT_HOLES']:plugs+=[trimesh.creation.box(bounds=[[x-2,y-2.4,z-2.4],[x+2,y+2.4,z+2.4]])]
for g,ks in groups.items():put(g,*[part(k) for k in ks if k+'_v' in m.files],*(plugs if g=='tub' else []))
fx,fy,fz,fr=P['FAN_X'],P['FAN_Y'],P['FAN_Z'],P['FAN_R']
# The frame sits flat on the floor with a 1.9 mm deep recess under the blades. The air leaves inside that recess, 1.3 mm above the slats, so the slats steer it here too.
rim=trimesh.creation.annulus(r_min=fr-.1,r_max=29.8,height=2.2,sections=72);rim.apply_translation([fx,fy,fz+1.1])
put('fanframe',trimesh.creation.box(bounds=[[fx-29.8,fy-29.8,fz+1.9],[fx+29.8,fy+29.8,fz+15]]),rim)
c=trimesh.creation.cylinder(radius=fr-.4,height=14.7,sections=72);c.apply_translation([fx,fy,fz+1.3+7.35])
n=c.face_normals
for name,sel in [('fanin',n[:,2]*(-1 if a.reverse else 1)>.9),('fanout',n[:,2]*(-1 if a.reverse else 1)<-.9),('fanside',abs(n[:,2])<.9)]:
    put(name,c.submesh([np.where(sel)[0]],append=True))
names=list(groups)+['fanframe','fanin','fanout','fanside']
walls=[n for n in names if n not in('fanin','fanout')]
def w(p,cls,t):
    loc,obj=p.split('/')
    t=re.sub(r'\b(patches|fields|levels|libs|features|vertices|blocks|edges|boundary|faces|hex|simpleGrading|mergePatchPairs|locationInMesh|level)\(',r'\1 (',t)
    (out/p).write_text(f'FoamFile{{version 2.0;format ascii;class {cls};location "{loc}";object {obj};}}\n'+t)
c=a.cell
B0=np.array([-240,-260,-210],float);N=np.round(np.array([480,456,450])/c).astype(int);B1=B0+N*c
x0,y0,z0=B0/1000;x1,y1,z1=B1/1000
w('system/blockMeshDict','dictionary',f'''vertices(({x0} {y0} {z0})({x1} {y0} {z0})({x1} {y1} {z0})({x0} {y1} {z0})({x0} {y0} {z1})({x1} {y0} {z1})({x1} {y1} {z1})({x0} {y1} {z1}));
blocks(hex(0 1 2 3 4 5 6 7)({N[0]} {N[1]} {N[2]}) simpleGrading(1 1 1));edges();
boundary(far{{type patch;faces((0 4 7 3)(1 2 6 5)(0 1 5 4)(3 7 6 2)(0 3 2 1)(4 5 6 7));}});mergePatchPairs();''')
top=P['H']+P['POCKET'];
box={'slats':([P['FAN_X']-32,P['FAN_Y']-32,-4],[P['FAN_X']+32,P['FAN_Y']+32,8],3),'inside':([-101,-100,3],[101,77,top],2),'finsbox':([P['FINS'][0]-6,-50,P['Z']+2],[P['FINS'][-1]+6,30,top],3)}
for i,g in enumerate(P['SLITS']):      # the slits are narrow: the finest cells around each
    g=np.array(g);box['in%d'%i]=([*(g.min(0)-6),-3],[*(g.max(0)+6),P['CZ']+2*P['CH']+3],3)
f=lambda q:'(%g %g %g)'%tuple(np.array(q)/1000)
w('system/snappyHexMeshDict','dictionary','castellatedMesh true;snap true;addLayers false;geometry{'+''.join(f'{n}.stl{{type triSurfaceMesh;name {n};}}' for n in names)+
 ''.join(f'{k}{{type searchableBox;min {f(q[0])};max {f(q[1])};}}' for k,q in box.items())+
 '}castellatedMeshControls{maxLocalCells 4000000;maxGlobalCells 6000000;minRefinementCells 0;nCellsBetweenLevels 2;features();refinementSurfaces{'+
 ''.join(f'{n}{{level(2 2);patchInfo{{type {"patch" if n in ("fanin","fanout") else "wall"};}}}}' for n in names)+
 '}resolveFeatureAngle 30;refinementRegions{'+''.join(f'{k}{{mode inside;levels((1 {q[2]}));}}' for k,q in box.items())+
 '''}locationInMesh(0.2011 -0.2013 0.2017);allowFreeStandingZoneFaces true;}
snapControls{nSmoothPatch 3;tolerance 1.5;nSolveIter 15;nRelaxIter 5;nFeatureSnapIter 0;}
addLayersControls{relativeSizes true;layers{} expansionRatio 1;finalLayerThickness .3;minThickness .1;nGrow 0;featureAngle 60;nRelaxIter 3;nSmoothSurfaceNormals 1;nSmoothNormals 3;nSmoothThickness 10;maxFaceThicknessRatio .5;maxThicknessToMedialRatio .3;minMedianAxisAngle 90;nBufferCellsNoExtrude 0;nLayerIter 50;}
meshQualityControls{maxNonOrtho 65;maxBoundarySkewness 20;maxInternalSkewness 4;maxConcave 80;minVol 1e-16;minTetQuality -1e30;minArea -1;minTwist .02;minDeterminant .001;minFaceWeight .05;minVolRatio .01;minTriangleTwist -1;nSmoothScale 4;errorReduction .75;}
mergeTolerance 1e-6;debug 0;''')
q=a.cfm*4.719474e-4
w('constant/transportProperties','dictionary','transportModel Newtonian;nu 1.72e-5;DT DT [0 2 -1 0 0 0 0] 1e-4;')
w('constant/turbulenceProperties','dictionary','simulationType RAS;RAS{RASModel kOmegaSST;turbulence on;printCoeffs off;}')
def field(name,cls,dim,internal,far,wall,fin,fout,per={}):
    t=f'dimensions {dim};internalField uniform {internal};boundaryField{{"procBoundary.*"{{type processor;value uniform {internal};}}far{{{far}}}'
    for n in names:t+=f'{n}{{{per.get(n,fin if n=="fanin" else fout if n=="fanout" else wall)}}}'
    w('0/'+name,cls,t+'}')
S,V='volScalarField','volVectorField'
T=lambda t:f'type fixedValue;value uniform {t+273.15:g};'
area=np.pi*(fr-.3)**2*1e-6
field('U',V,'[0 1 -1 0 0 0 0]','(0 0 0)','type pressureInletOutletVelocity;value uniform (0 0 0);','type noSlip;',
 f'type flowRateOutletVelocity;volumetricFlowRate {q};value uniform (0 0 0);',f'type fixedValue;value uniform (0 0 {(1 if a.reverse else -1)*q/area});')
zg='type zeroGradient;'
field('p',S,'[0 2 -2 0 0 0 0]','0','type totalPressure;p0 uniform 0;',zg,zg,zg)
io=lambda v:f'type inletOutlet;inletValue uniform {v};value uniform {v};'
# Tracer: 1 in the exhaust, 0 outside. Its value at the intakes is the share of hot air drawn back in.
field('T',S,'[0 0 0 0 0 0 0]','0',io(0),zg,zg,'type fixedValue;value uniform 1;')
field('k',S,'[0 2 -2 0 0 0 0]','1e-3',io('1e-3'),'type fixedValue;value uniform 1e-10;',zg,'type fixedValue;value uniform .01;')
field('omega',S,'[0 0 -1 0 0 0 0]','50',io(50),'type omegaWallFunction;blended true;value uniform 50;',zg,'type fixedValue;value uniform 100;')
cz='type calculated;value uniform 0;'
field('nut',S,'[0 2 -1 0 0 0 0]','0',cz,'type nutLowReWallFunction;value uniform 0;',cz,cz)
w('system/decomposeParDict','dictionary','numberOfSubdomains 4;method hierarchical;coeffs{n (2 2 1);delta .001;order xyz;}')
w('system/fvSchemes','dictionary','''ddtSchemes{default steadyState;}gradSchemes{default cellLimited Gauss linear 1;}
divSchemes{default none;div(phi,U) bounded Gauss linearUpwind default;div(phi,T) bounded Gauss upwind;div(phi,k) bounded Gauss upwind;div(phi,omega) bounded Gauss upwind;div((nuEff*dev2(T(grad(U))))) Gauss linear;div(div(phi,U)) Gauss linear;}
laplacianSchemes{default Gauss linear limited .5;}interpolationSchemes{default linear;}snGradSchemes{default limited .5;}wallDist{method meshWave;}''')
w('system/fvSolution','dictionary','''solvers{"(p|Phi)"{solver GAMG;smoother GaussSeidel;tolerance 1e-9;relTol .05;}"(U|k|omega|T)"{solver PBiCGStab;preconditioner DILU;tolerance 1e-10;relTol .1;}}
SIMPLE{consistent no;nNonOrthogonalCorrectors 0;}
relaxationFactors{fields{p .3;}equations{U .7;"(k|omega)" .6;T 1;}}''')
# The packaged OpenFOAM build fails on function objects, so results are read by post.py.
w('system/controlDict','dictionary',f'''application simpleFoam;startFrom latestTime;stopAt endTime;endTime {a.iters};deltaT 1;writeControl timeStep;writeInterval 50;purgeWrite 1;writeFormat binary;writePrecision 8;timeFormat general;runTimeModifiable true;''')
(out/'run.sh').write_text('''set -e
cd "$(dirname "$0")"
export WM_PROJECT_DIR=/usr/share/openfoam OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
M="mpirun --oversubscribe -np 4"
blockMesh > log.block 2>&1
decomposePar -force > log.dec 2>&1
$M snappyHexMesh -parallel -overwrite > log.snappy 2>&1
$M checkMesh -parallel > log.check 2>&1
for p in processor*; do rm -rf $p/0; cp -r 0 $p/0; done
# First-order start, then second order. Starting at second order is unstable.
sed 's/div(phi,U) bounded Gauss linearUpwind default/div(phi,U) bounded Gauss upwind/' system/fvSchemes > up; cp system/fvSchemes keep; cp up system/fvSchemes
sed -i 's/endTime [0-9]*/endTime 150/' system/controlDict
$M simpleFoam -parallel > log.start 2>&1
cp keep system/fvSchemes; sed -i 's/endTime 150/endTime END/' system/controlDict
$M simpleFoam -parallel > log.solve 2>&1
'''.replace('END',str(a.iters)))
json.dump(vars(a),open(out/'args.json','w'))
