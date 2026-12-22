"""OpenFOAM case for the air outside the sealed box: intake lip, finned duct, fan plane and exhaust.

usage: duct.py MESH_DIR CASE_DIR --cfm 8 [--lid 60] [--canopy 40] [--cell 6] [--old] [--laminar]
MESH_DIR holds mesh.npz and parameters.json from model.py. Half model, symmetric about x = 0.
The fan is a flow boundary: the front face takes air out of the duct, the rear face returns the same
flow 30 degrees downwards, so hot air drawn back to the intake is included. cfm 0 = fan stopped (blocked).
Lid at one fixed temperature. The result is the heat it gives to the air. Radiation is added separately."""
import argparse,json,sys
from pathlib import Path
import numpy as np, trimesh
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'arc_proto')]
from shell import body
import cadquery as cq
from math import radians
ap=argparse.ArgumentParser()
ap.add_argument('src');ap.add_argument('out')
ap.add_argument('--cfm',type=float,default=8);ap.add_argument('--lid',type=float,default=60)
ap.add_argument('--canopy',type=float,default=40);ap.add_argument('--tub',type=float,default=45)
ap.add_argument('--cell',type=float,default=6);ap.add_argument('--old',action='store_true')
ap.add_argument('--laminar',action='store_true');ap.add_argument('--iters',type=int,default=600)
ap.add_argument('--exhaust',type=float,default=46);ap.add_argument('--wind',type=float,default=0)
a=ap.parse_args()
src,out=Path(a.src),Path(a.out)
P=json.load(open(src/'parameters.json'));m=np.load(src/'mesh.npz')
AMB=40.0
tri=out/'constant/triSurface';tri.mkdir(parents=True,exist_ok=True);(out/'system').mkdir(exist_ok=True);(out/'0').mkdir(exist_ok=True)
def put(name,mesh):
    mesh=mesh.copy();mesh.apply_scale(.001);mesh.export(tri/(name+'.stl'))
def part(k):return trimesh.Trimesh(m[k+'_v'],m[k+'_f'])
R=63*P['S']
sh=body(0,86*P['S'],R,P['H'],P['NOSE'],P['EZ'],P['SLOPE'],np.cos(np.radians(P['YAW']))*np.cos(np.radians(P['TILT'])),10,P['SIDE']).val()
v,f=sh.tessellate(.05,.12)
put('tub',trimesh.Trimesh([p.toTuple() for p in v],f))
put('lid',part('Lid'))
names=['tub','lid']
if not a.old:
    put('canopy',part('Canopy'));put('key',part('Key'));names+=['canopy','key']
    x=P['HX']+1; y0,y1=P['FAN_Y'],P['HY']+8.3; z0,z1=P['HZ']-1,P['CEIL']+1
    box=trimesh.creation.box(bounds=[[-x,y0,z0],[x,y1,z1]])
    n=box.face_normals
    for name,sel in [('fanin',n[:,1]<-.9),('fanout',n[:,1]>.9),('fanside',abs(n[:,1])<.9)]:
        put(name,box.submesh([np.where(sel)[0]],append=True));names.append(name)
hd=lambda c,o,l='system':'FoamFile{version 2.0;format ascii;class %s;location "%s";object %s;}\n'%(c,l,o)
import re
# OpenFOAM reads 'word(' as one word, so list keywords need a space.
def w(p,t):(out/p).write_text(re.sub(r'\b(patches|fields|levels|libs|features|vertices|blocks|edges|boundary|faces|hex|simpleGrading|mergePatchPairs|locationInMesh|level)\(',r'\1 (',t))
B=np.array([[0,-150-120,-90],[216,132+120,240]],float)
c=a.cell;N=np.maximum(1,np.round((B[1]-B[0])/c)).astype(int);B[1]=B[0]+N*c
x0,y0,z0=B[0]/1000;x1,y1,z1=B[1]/1000
w('system/blockMeshDict',hd('dictionary','blockMeshDict')+f'''vertices(({x0} {y0} {z0})({x1} {y0} {z0})({x1} {y1} {z0})({x0} {y1} {z0})({x0} {y0} {z1})({x1} {y0} {z1})({x1} {y1} {z1})({x0} {y1} {z1}));
blocks(hex(0 1 2 3 4 5 6 7)({N[0]} {N[1]} {N[2]}) simpleGrading(1 1 1));edges();
boundary(sym{{type symmetryPlane;faces((0 4 7 3));}} far{{type patch;faces((1 2 6 5)(0 1 5 4)(3 7 6 2)(0 3 2 1)(4 5 6 7));}});mergePatchPairs();''')
# Three halvings in the duct: 6 mm background gives 0.75 mm, eight cells across a fin gap.
lev={'tub':(1,1),'lid':(3,3),'canopy':(2,3),'key':(2,2),'fanin':(2,2),'fanout':(2,2),'fanside':(1,1)}
duct=[[0,-140,P['H']],[100,66,P.get('CEIL',P['H']+5+10.8)+.3]]
near=[[0,-150,60],[104,112,P.get('CEIL',95)+6]]
fmt=lambda q:'(%g %g %g)'%tuple(np.array(q)/1000)
w('system/snappyHexMeshDict',hd('dictionary','snappyHexMeshDict')+'castellatedMesh true;snap true;addLayers false;\ngeometry{'+''.join(f'{n}.stl{{type triSurfaceMesh;name {n};}}' for n in names)+
 f'''duct{{type searchableBox;min {fmt(duct[0])};max {fmt(duct[1])};}} near{{type searchableBox;min {fmt(near[0])};max {fmt(near[1])};}} plenum{{type searchableBox;min (0 .06 .03);max (.034 .092 .096);}}}}
castellatedMeshControls{{maxLocalCells 4000000;maxGlobalCells 6000000;minRefinementCells 0;nCellsBetweenLevels 2;features();
refinementSurfaces{{'''+''.join(f'{n}{{level {lev[n]};patchInfo{{type {"patch" if n in ("fanin","fanout") else "wall"};}}}}' for n in names).replace('level (','level (').replace(', ',' ')+
 f'''}} resolveFeatureAngle 30;refinementRegions{{duct{{mode inside;levels((1 {3 if not a.old else 2}));}} near{{mode inside;levels((1 1));}} plenum{{mode inside;levels((1 2));}}}} locationInMesh (0.2011 -0.2013 0.2017);allowFreeStandingZoneFaces true;}}
snapControls{{nSmoothPatch 3;tolerance 1.5;nSolveIter 30;nRelaxIter 5;nFeatureSnapIter 0;}}
addLayersControls{{relativeSizes true;layers{{}} expansionRatio 1;finalLayerThickness .3;minThickness .1;nGrow 0;featureAngle 60;nRelaxIter 3;nSmoothSurfaceNormals 1;nSmoothNormals 3;nSmoothThickness 10;maxFaceThicknessRatio .5;maxThicknessToMedialRatio .3;minMedianAxisAngle 90;nBufferCellsNoExtrude 0;nLayerIter 50;}}
meshQualityControls{{maxNonOrtho 65;maxBoundarySkewness 20;maxInternalSkewness 4;maxConcave 80;minVol 1e-16;minTetQuality -1e30;minArea -1;minTwist .02;minDeterminant .001;minFaceWeight .05;minVolRatio .01;minTriangleTwist -1;nSmoothScale 4;errorReduction .75;}}
mergeTolerance 1e-6;debug 0;''')
q=a.cfm*4.719474e-4/2          # half model, m3/s
rho=101325/287/(273.15+AMB)
w('constant/thermophysicalProperties',hd('dictionary','thermophysicalProperties','constant')+'thermoType{type heRhoThermo;mixture pureMixture;transport const;thermo hConst;equationOfState perfectGas;specie specie;energy sensibleEnthalpy;}\nmixture{specie{molWeight 28.96;} thermodynamics{Cp 1007;Hf 0;} transport{mu 1.93e-5;Pr .705;}}')
w('constant/turbulenceProperties',hd('dictionary','turbulenceProperties','constant')+('simulationType laminar;' if a.laminar else 'simulationType RAS;RAS{RASModel kOmegaSST;turbulence on;printCoeffs off;}'))
w('constant/g',hd('uniformDimensionedVectorField','g','constant')+'dimensions [0 1 -2 0 0 0 0];value (0 0 -9.81);')
fo=not a.old and a.cfm>0
T=lambda t:'%g'%(t+273.15)
walls=[n for n in names if n not in('fanin','fanout')]
def field(name,cls,dim,internal,far,wall,fin=None,fout=None,per={}):
    t=hd(cls,name,'0')+f'dimensions {dim};internalField uniform {internal};boundaryField{{sym{{type symmetryPlane;}} far{{{far}}}'
    for n in names:
        b=wall
        if fo and n=='fanin' and fin:b=fin
        if fo and n=='fanout' and fout:b=fout
        t+=f'{n}{{{per.get(n,b)}}}'
    w('0/'+name,t+'}')
uw=f'(0 {a.wind} 0)'
s,co=np.sin(np.radians(30)),np.cos(np.radians(30))
area=(P.get('HX',0)+1)*2*(P.get('CEIL',0)-P.get('HZ',0)+2)/2*1e-6 or 1
un=q/area
field('U','volVectorField','[0 1 -1 0 0 0 0]',uw,
 f'type freestream;freestreamValue uniform {uw};' if a.wind else 'type pressureInletOutletVelocity;value uniform (0 0 0);','type noSlip;',
 f'type flowRateOutletVelocity;volumetricFlowRate {q};value uniform (0 0 0);',f'type fixedValue;value uniform (0 {un} {-un*s/co});')
field('p','volScalarField','[1 -1 -2 0 0 0 0]','101325','type calculated;value $internalField;','type calculated;value $internalField;')
field('p_rgh','volScalarField','[1 -1 -2 0 0 0 0]','101325','type freestreamPressure;freestreamValue uniform 101325;' if a.wind else 'type totalPressure;p0 uniform 101325;U U;phi phi;rho rho;psi none;gamma 1;value uniform 101325;','type fixedFluxPressure;value uniform 101325;')
fx=lambda t:f'type fixedValue;value uniform {T(t)};'
field('T','volScalarField','[0 0 0 1 0 0 0]',T(AMB),f'type inletOutlet;inletValue uniform {T(AMB)};value uniform {T(AMB)};','type zeroGradient;','type zeroGradient;',fx(a.exhaust),
 {'lid':fx(a.lid),'canopy':fx(a.canopy) if a.canopy!=0 else 'type zeroGradient;','tub':fx(a.tub)})
field('k','volScalarField','[0 2 -2 0 0 0 0]','1e-3','type inletOutlet;inletValue uniform 1e-3;value uniform 1e-3;','type fixedValue;value uniform 1e-10;','type zeroGradient;','type fixedValue;value uniform .01;')
field('omega','volScalarField','[0 0 -1 0 0 0 0]','50','type inletOutlet;inletValue uniform 50;value uniform 50;','type omegaWallFunction;blended true;value uniform 50;','type zeroGradient;','type fixedValue;value uniform 100;')
field('nut','volScalarField','[0 2 -1 0 0 0 0]','0','type calculated;value uniform 0;','type nutLowReWallFunction;value uniform 0;','type calculated;value uniform 0;','type calculated;value uniform 0;')
field('alphat','volScalarField','[1 -1 -1 0 0 0 0]','0','type calculated;value uniform 0;','type compressible::alphatJayatillekeWallFunction;Prt .85;value uniform 0;' if 0 else 'type calculated;value uniform 0;')
w('system/decomposeParDict',hd('dictionary','decomposeParDict')+'numberOfSubdomains 4;method hierarchical;coeffs{n (2 2 1);delta .001;order xyz;}')
w('system/fvSchemes',hd('dictionary','fvSchemes')+'''ddtSchemes{default steadyState;}gradSchemes{default cellLimited Gauss linear 1;}
divSchemes{default none;div(phi,U) bounded Gauss linearUpwind default;div(phi,h) bounded Gauss linearUpwind default;div(phi,K) bounded Gauss upwind;div(phi,k) bounded Gauss upwind;div(phi,omega) bounded Gauss upwind;div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;}
laplacianSchemes{default Gauss linear limited .5;}interpolationSchemes{default linear;}snGradSchemes{default limited .5;}wallDist{method meshWave;}''')
w('system/fvSolution',hd('dictionary','fvSolution')+'''solvers{p_rgh{solver GAMG;smoother GaussSeidel;tolerance 1e-9;relTol .05;}"(U|h|k|omega)"{solver PBiCGStab;preconditioner DILU;tolerance 1e-10;relTol .1;}}
SIMPLE{consistent no;momentumPredictor yes;nNonOrthogonalCorrectors 0;pRefCell 0;pRefValue 101325;residualControl{p_rgh 1e-6;}}
relaxationFactors{fields{rho 1;p_rgh .3;}equations{U .6;h .7;"(k|omega)" .6;}}''')
fl=' '.join(names)
w('system/controlDict',hd('dictionary','controlDict')+f'''application buoyantSimpleFoam;startFrom latestTime;stopAt endTime;endTime {a.iters};deltaT 1;writeControl timeStep;writeInterval {a.iters};purgeWrite 1;writeFormat binary;writePrecision 8;timeFormat general;runTimeModifiable true;
functions{{q{{type wallHeatFlux;libs(fieldFunctionObjects);patches({' '.join(n for n in walls)});writeControl timeStep;writeInterval 20;log true;}}
'''+(''.join(f'''{nm}{{type surfaceFieldValue;libs(fieldFunctionObjects);writeFields false;regionType patch;name fanin;operation {op};{wt}fields({fs});writeControl timeStep;writeInterval 20;log true;}}''' for nm,op,wt,fs in [('fanT','weightedAverage','weightField phi;','T'),('fanP','areaAverage','','p_rgh'),('fanQ','sum','','phi')]) if fo else '')+'}')
w('run.sh','''set -e
cd "$(dirname "$0")"
export WM_PROJECT_DIR=/usr/share/openfoam
export OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
blockMesh > log.block 2>&1
decomposePar -force > log.dec 2>&1
mpirun --oversubscribe -np 4 snappyHexMesh -parallel -overwrite > log.snappy 2>&1
mpirun --oversubscribe -np 4 checkMesh -parallel > log.check 2>&1
rm -rf processor*/0; for p in processor*; do cp -r 0 $p/0; done
mpirun --oversubscribe -np 4 buoyantSimpleFoam -parallel > log.solve 2>&1
''')
json.dump(vars(a),open(out/'args.json','w'))
print('case',out,'cells bg',N.tolist(),'q half',q)
