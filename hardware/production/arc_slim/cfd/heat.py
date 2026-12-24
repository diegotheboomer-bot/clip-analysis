"""OpenFOAM case B: temperatures of the parts, solved together with the air inside the case.

usage: heat.py MESH_DIR CASE_DIR --cfm 5 --watts 12.1 [--sun] [--cell 2] [--split .5]
Cells are blocks cut from the CAD, aligned to the board, pads and fins. Air enters at the two baffle mouths
at 40 C and leaves through the fan. --cfm 0 closes both openings (fan failed, worst case).
Outside surfaces lose heat by a fixed film coefficient. Radiation between inside parts is left out, which
makes the parts slightly hotter than reality. All loads and materials are assumed."""
import argparse,json,re
from pathlib import Path
import numpy as np
from scipy.ndimage import label
from shapely import contains_xy
from shapely.geometry import MultiPoint,MultiPolygon,Polygon
ap=argparse.ArgumentParser()
ap.add_argument('src');ap.add_argument('out')
ap.add_argument('--cfm',type=float,default=5);ap.add_argument('--watts',type=float,default=12.1)
ap.add_argument('--sun',action='store_true');ap.add_argument('--cell',type=float,default=2)
ap.add_argument('--reverse',action='store_true',help='fan blows in, warm air leaves through the slits')
ap.add_argument('--intake',type=float,default=None);ap.add_argument('--ambient',type=float,default=40)
ap.add_argument('--lid-sun',type=float,default=.35);ap.add_argument('--iters',type=int,default=220)
a=ap.parse_args()
if a.intake is None:a.intake=a.ambient
src,out=Path(a.src),Path(a.out)
P=json.load(open(src/'parameters.json'));m=np.load(src/'mesh.npz')
AMB=a.ambient
# Same loads as arc_proto/cfd: chip, SSD, Wi-Fi, board, battery, cameras.
LOAD={8.4:(5,1,.5,1,.3,.6),12.1:(7,1.5,1,1.5,.5,.6),16.6:(9,2,2,2,1,.6)}[a.watts]
# name: conductivity W/mK, heat W, CAD parts. Later entries win where parts touch.
SOLID={'tub':(.2,0,['Tub','MicL','MicR','GlassL','GlassR','FrameL','FrameR','RingL','RingR','BaseStripe','FanGuard','WindowSealL','WindowSealR','Visor','Cord','Foot','Charge','ChargeNut','Key','KeyNut','DuctFoam','Bracket',
  'GPIO','GpioPlug','Fuse','Splice','ButtonPlug','ThermalCut']),
 'lid':(.2,0,['Lid']),'foam':(.035,0,['LidFoam']),
 'cams':(4,LOAD[5],['CameraL','CameraR','LensL','LensR']),
 'battery':(3,LOAD[4],['Battery']),
 'pcb':(20,LOAD[3],['T6','SSDSlot','WifiSlot','CSI0','CSI1','DC','HDMI0','HDMI1','HDMI2','LAN0','LAN1','SD','TypeC','USB2','USB3','DCPlug']),
 'wifi':(4,LOAD[2],['Wifi']),'ssd':(4,LOAD[1],['SSD']),'sink':(167,0,['NVMeSink','Heatsink']),
 'chip':(5,LOAD[0],['RK']),'pad':(3,0,['GapPad'])}
SOLID={k:(c_,w_,[q for q in v if q+'_v' in m.files]) for k,(c_,w_,v) in SOLID.items()};SOLID={k:v for k,v in SOLID.items() if v[2]}      # without the SSD its heat goes too
names=['air']+list(SOLID)
def edges(lo,hi,marks,c):
    q=np.unique([lo,hi,*[v for v in marks if lo<v<hi]]);e=[]
    for u,v in zip(q,q[1:]):e+=list(np.linspace(u,v,max(1,int(np.ceil((v-u)/c-.2))),endpoint=False))
    return np.array(e+[hi])
c=a.cell
bb=lambda k:(m[k+'_v'].min(0),m[k+'_v'].max(0))
fins=[v for x in sorted(P['FINS']+[q for q in P['SSDFINS'] if min(abs(q-f) for f in P['FINS'])>1.5]) for v in (x-P['FIN_T']/2,x+P['FIN_T']/2)]
walls=[v for q in P['BOARD_BOX'] for v in (q-1,q+1)]   # duct under the board
bx=[v for k in ('Battery','T6','RK','SSD','GapPad') if k+'_v' in m.files for v in (bb(k)[0][0],bb(k)[1][0])]
by=[v for k in ('Battery','T6','RK','GapPad') for v in (bb(k)[0][1],bb(k)[1][1])]
near=lambda vs,keep:[v for v in vs if all(abs(v-u)>.8 for u in keep)]
SL=MultiPolygon([Polygon(g) for g in P['SLITS']]);sb=SL.bounds;sw=P['SLIT'][1]      # intake slits: grid lines on both edges of their straight parts
fins_=fins+walls[:4]+[-sb[2],-sb[2]+sw,sb[2]-sw,sb[2]];X=edges(-104,104,fins_+near(bx,fins_),c);div=[-42.2,-40.6,-20.3,-18.7,sb[3]-sw,sb[3]];Y=edges(-146,80,walls[4:]+div+near(by,walls[4:]+div),c)   # div: the two inner walls
z0=P['Z'];Z=edges(0,P['H']+5,[2.8,6,11.6,P['CZ']+2*P['CH'],21,z0-11.4,z0-7,z0-5,z0-3,z0,z0+1.6,z0+5,z0+5.5,41,P['FIN_LOW'],P['FIN_LOW']+5.8,49.1,P['H']-4,P['H'],P['H']+2],c)
xc,yc,zc=[(e[1:]+e[:-1])/2 for e in (X,Y,Z)]
# A tiny sideways shift keeps sample lines off mesh edges.
xs,ys=xc+1.3e-4,yc+1.7e-4
def voxel(k):
    """Cells whose centre is inside part k, by counting surface crossings along z."""
    v,f=m[k+'_v'].astype(float),m[k+'_f'];hits={}
    t=v[f]
    for A,B,C in t:
        i0,i1=np.searchsorted(xs,[min(A[0],B[0],C[0]),max(A[0],B[0],C[0])])
        j0,j1=np.searchsorted(ys,[min(A[1],B[1],C[1]),max(A[1],B[1],C[1])])
        if i0==i1 or j0==j1:continue
        d=(B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1])
        if abs(d)<1e-12:continue
        gx,gy=np.meshgrid(xs[i0:i1],ys[j0:j1],indexing='ij')
        l=((B[1]-C[1])*(gx-C[0])+(C[0]-B[0])*(gy-C[1]))/d
        n=((C[1]-A[1])*(gx-C[0])+(A[0]-C[0])*(gy-C[1]))/d
        o=1-l-n
        for i,j in zip(*np.where((l>=0)&(n>=0)&(o>=0))):
            hits.setdefault((i0+i,j0+j),[]).append(l[i,j]*A[2]+n[i,j]*B[2]+o[i,j]*C[2])
    r=np.zeros((len(xc),len(yc),len(zc)),bool)
    for (i,j),h in hits.items():r[i,j]=np.searchsorted(np.sort(h),zc)%2==1
    return r
tag=np.full((len(xc),len(yc),len(zc)),-1)          # -1 outside, 0 air, 1.. solids
for q,(k,w_,ks) in enumerate(SOLID.values(),1):
    for p in ks:tag[voxel(p)]=q
gx,gy,gz=np.meshgrid(xc,yc,zc,indexing='ij')
# The rim and its cord are thinner than the cells, so close that ring by hand.
from scipy.ndimage import distance_transform_edt as edt
foot=tag[:,:,np.searchsorted(zc,P['H']+3.5)]==2
rim=foot&(edt(foot,sampling=[np.diff(X).mean(),np.diff(Y).mean()])<P['OPEN']-6.5+c/2)
sel=rim[:,:,None]&(zc>P['H']-4)&(zc<P['H'])&(tag==-1);tag[sel]=1
for x,y,z in P['DUCT_HOLES']:                      # cable holes in the duct wall are sealed
    tag[(tag==-1)&(abs(gx-x)<1.3)&(abs(gy-y)<3)&(abs(gz-z)<3)]=1
from scipy.ndimage import binary_closing
for k in np.where(zc<P['H']-4)[0]:                 # the wall is thinner than a cell behind the orange stripe and the black front
    q=tag[:,:,k];q[binary_closing(np.pad(q==1,2),np.ones((3,3)))[2:-2,2:-2]&(q==-1)&((gy[:,:,k]<-8)|(zc[k]<9))&(np.hypot(gx[:,:,k]-P['FAN_X'],gy[:,:,k]-P['FAN_Y'])>33)]=1
tag[(tag==-1)&(np.hypot(gx,gy-P['KEY_Y'])<9.5)&(gz>P['H']+2)&(gz<P['H']+5)]=2   # the button's own seal closes its hole
# The bend above each slit is narrower than two grid cells, so it is not modelled here (air.py does): its block is solid and
# the outside air starts at its top, over the slit's own footprint.
sx=lambda g:contains_xy(g,gx[:,:,0],gy[:,:,0])[:,:,None]&np.ones(tag.shape,bool)
ZT=P['CZ']+2*P['CH'];slit=sx(SL);tv=m['Tub_v'];case=MultiPoint(tv[(tv[:,2]>9)&(tv[:,2]<30)&(tv[:,1]<78.7)][:,:2]).convex_hull.buffer(-.3)
block=sx(SL.buffer(6.4).intersection(case))&(gz<ZT)&(gz>.6);tag[block&(tag==-1)&~slit]=1;mouth=slit&(gz<ZT)
tag[sx(case.difference(case.buffer(-2)))&(gz>6)&(gz<8.2)&(tag==-1)]=1      # the 0.15 mm gap behind the orange line is closed by the line itself
tag[slit&(gz>=ZT)&(gz<ZT+4)&(tag==1)]=-1
fanbox=(abs(gx-P['FAN_X'])<30)&(abs(gy-P['FAN_Y'])<30)&(gz<P['FAN_Z']+15)
VOID=-2
tag[fanbox|mouth]=VOID
for (x,y),(w_,d_),(lo,hi) in (((-56,-41.4),(4.4,3),(50.6,54.4)),):tag[(tag==-1)&(abs(gx-x)<w_/2)&(abs(gy-y)<d_/2)&(gz>lo)&(gz<hi)]=1   # wire notch, filled by the wires
# Air = empty cells joined to the middle of the case.
lab,n=label(tag==-1)
seed=lab[np.argmin(abs(xc-82)),np.argmin(abs(yc+30)),np.argmin(abs(zc-30))]
border=np.unique(np.r_[lab[0].ravel(),lab[-1].ravel(),lab[:,0].ravel(),lab[:,-1].ravel(),lab[...,-1].ravel()])
assert seed>0 and seed not in border,'inside is not closed'
tag[lab==seed]=0
for l in range(1,n+1):                             # tiny trapped pockets become plastic
    if l!=seed and l not in border:tag[lab==l]=1
lab,n=label(tag>=0);big=np.argmax(np.bincount(lab[lab>0]));tag[(lab>0)&(lab!=big)]=-1
keep=tag>=0;ids=np.full(tag.shape,-1);order=np.argwhere(keep);ids[keep]=np.arange(keep.sum())
t=tag[keep];dv=(np.diff(X)[:,None,None]*np.diff(Y)[None,:,None]*np.diff(Z)[None,None,:])[keep]*1e-9
print('cells',len(t),{k:int((t==i).sum()) for i,k in enumerate(names)})
# Faces. A face is (cell, neighbour) with its normal pointing from the lower to the higher index.
nx,ny,nz=len(X),len(Y),len(Z)
pid=lambda i,j,k:(i*ny+j)*nz+k
allf=[]
for ax in range(3):
    pad=[(0,0)]*3;pad[ax]=(1,1)
    I=np.pad(ids,pad,constant_values=-1);G=np.pad(tag,pad,constant_values=-1)
    s0=[slice(None)]*3;s1=list(s0);s0[ax]=slice(0,-1);s1[ax]=slice(1,None)
    lo,hi,gl,gh=I[tuple(s0)],I[tuple(s1)],G[tuple(s0)],G[tuple(s1)]
    use=(lo>=0)|(hi>=0);i,j,k=np.where(use)
    if ax==0:V=[pid(i,j,k),pid(i,j+1,k),pid(i,j+1,k+1),pid(i,j,k+1)]
    if ax==1:V=[pid(i,j,k),pid(i,j,k+1),pid(i+1,j,k+1),pid(i+1,j,k)]
    if ax==2:V=[pid(i,j,k),pid(i+1,j,k),pid(i+1,j+1,k),pid(i,j+1,k)]
    allf.append(np.c_[np.array(V).T,lo[use],hi[use],gl[use],gh[use],np.full(len(i),ax),i,j,k])
F=np.concatenate(allf);inner=(F[:,4]>=0)&(F[:,5]>=0)
A=F[inner];A=A[np.lexsort((A[:,5],A[:,4]))]        # ids rise along each axis, so owner < neighbour
E=F[~inner];flip=E[:,4]<0
own=np.where(flip,E[:,5],E[:,4]);ot=np.where(flip,E[:,7],E[:,6]);nt=np.where(flip,E[:,6],E[:,7])
E[flip,:4]=E[flip,:4][:,::-1]
ex,ey=[ (xc[np.minimum(E[:,9],len(xc)-1)]),(yc[np.minimum(E[:,10],len(yc)-1)])]
top=(E[:,8]==2)
r=np.hypot(ex-P['FAN_X'],ey-P['FAN_Y'])
isout=(ot==0)&(nt==VOID)&top&(r<P['FAN_R'])&(E[:,11]>2)
isin=(ot==0)&(nt==VOID)&top&contains_xy(SL,ex,ey)&(E[:,11]>2)
if a.reverse:isin,isout=isout,isin      # patch 'intake' is always where air enters
if a.cfm==0:isin[:]=isout[:]=False
patch=np.select([isin,isout,(ot==2)&(nt==-1),(ot>0)&(nt==-1)],[0,1,2,3],4)
pn=['intake','fan','lidOut','tubOut','rest']
arr=np.lexsort((own,patch));E,own,patch=E[arr],own[arr],patch[arr]
faces=np.r_[A[:,:4],E[:,:4]];owner=np.r_[A[:,4],own];neigh=A[:,5]
used=np.unique(faces);remap=np.zeros(nx*ny*nz,int);remap[used]=np.arange(len(used))
pts=np.c_[X[used//(ny*nz)],Y[used//nz%ny],Z[used%nz]]/1000;faces=remap[faces]
fa=lambda i:(np.diff(X)[E[i,9]] if 0 else 0)
def area(sel):
    q=pts[faces[len(A):][sel]];return np.linalg.norm(np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]),axis=1).sum()/2
ar={p:area(patch==i) for i,p in enumerate(pn)}
print('areas m2',{k:round(v,5) for k,v in ar.items()})
M=out/'constant/polyMesh';M.mkdir(parents=True,exist_ok=True);(out/'0').mkdir(exist_ok=True);(out/'system').mkdir(exist_ok=True)
def H(cls,obj,loc,note=''):return f'FoamFile{{version 2.0;format ascii;class {cls};{note}location "{loc}";object {obj};}}\n'
def lst(p,cls,rows,note=''):p.write_text(H(cls,p.name,'constant/polyMesh',note)+f'{len(rows)}\n(\n'+'\n'.join(rows)+'\n)\n')
lst(M/'points','vectorField',['(%.7g %.7g %.7g)'%tuple(q) for q in pts])
lst(M/'faces','faceList',['4(%d %d %d %d)'%tuple(q) for q in faces])
lst(M/'owner','labelList',[str(v) for v in owner],f'note "nPoints:{len(pts)} nCells:{len(t)} nFaces:{len(faces)} nInternalFaces:{len(A)}";')
lst(M/'neighbour','labelList',[str(v) for v in neigh])
rows=[];st=len(A)
for i,p in enumerate(pn):
    n=int((patch==i).sum())
    if n:rows.append(f'{p}{{type {"patch" if i<2 else "wall"};nFaces {n};startFace {st};}}')
    st+=n
present=[r.split('{')[0] for r in rows]
lst(M/'boundary','polyBoundaryMesh',rows)
lst(M/'cellZones','regIOobject',[f'{k}{{type cellZone;cellLabels List<label> {(t==i).sum()}('+' '.join(map(str,np.where(t==i)[0]))+');}' for i,k in enumerate(names)])
def w(p,cls,s):
    q=out/p;q.parent.mkdir(parents=True,exist_ok=True)
    q.write_text(H(cls,q.name,str(Path(p).parent))+re.sub(r'\b(libs|fields|patches|fluid|solid|regions)\(',r'\1 (',s))
solids=names[1:]
w('constant/regionProperties','dictionary',f'regions(fluid(air) solid({" ".join(solids)}));')
w('constant/g','uniformDimensionedVectorField','dimensions [0 1 -2 0 0 0 0];value (0 0 -9.81);')
w('constant/air/g','uniformDimensionedVectorField','dimensions [0 1 -2 0 0 0 0];value (0 0 -9.81);')
w('constant/air/thermophysicalProperties','dictionary','thermoType{type heRhoThermo;mixture pureMixture;transport const;thermo hConst;equationOfState perfectGas;specie specie;energy sensibleEnthalpy;}mixture{specie{molWeight 28.96;}thermodynamics{Cp 1007;Hf 0;}transport{mu 1.95e-5;Pr .705;}}')
w('constant/air/turbulenceProperties','dictionary','simulationType RAS;RAS{RASModel kOmegaSST;turbulence on;printCoeffs off;}' if a.cfm else 'simulationType laminar;')
w('constant/air/radiationProperties','dictionary','radiation off;radiationModel none;')
vol={k:dv[t==i].sum() for i,k in enumerate(names)}
kap={k:v[0] for k,v in SOLID.items()}
for k in solids:
    if k=='pcb':  # copper layers: 20 along the board, 0.5 through it
        th='type heSolidThermo;mixture pureMixture;transport constAnIso;thermo hConst;equationOfState rhoConst;specie specie;energy sensibleEnthalpy;';tr='kappa (20 20 .5);'
        ex_='coordinateSystem{type cartesian;origin (0 0 0);rotation{type axesRotation;e1 (1 0 0);e2 (0 1 0);}}'
    else:
        th='type heSolidThermo;mixture pureMixture;transport constIso;thermo hConst;equationOfState rhoConst;specie specie;energy sensibleEnthalpy;';tr=f'kappa {kap[k]};';ex_=''
    w(f'constant/{k}/thermophysicalProperties','dictionary',f'thermoType{{{th}}}mixture{{specie{{molWeight 50;}}transport{{{tr}}}thermodynamics{{Hf 0;Cp 900;}}equationOfState{{rho 2000;}}}}{ex_}')
    w(f'constant/{k}/radiationProperties','dictionary','radiation off;radiationModel none;')
    q=SOLID[k][1]
    if q:w(f'constant/{k}/fvOptions','dictionary',f'heat{{type scalarSemiImplicitSource;active yes;selectionMode all;volumeMode absolute;injectionRateSuSp{{h ({q} 0);}}}}')
K0=273.15
# Outside film: still air 2.5 plus radiation about 6 W/m2K. Sun as an equal rise of the outside temperature.
hl,ht=8.0,8.5
G=1000 if a.sun else 0
al,at=a.lid_sun,.25                               # share of sun absorbed: clear anodised lid .35, white lid .25, white nylon .25 (assumed)
shade=.35                                          # share of the shell area facing the sun
Tl,Tt=AMB+al*G/hl,AMB+at*G*shade/ht
q=a.cfm*4.719474e-4
D={'T':'[0 0 0 1 0 0 0]','p':'[1 -1 -2 0 0 0 0]','p_rgh':'[1 -1 -2 0 0 0 0]','U':'[0 1 -1 0 0 0 0]','k':'[0 2 -2 0 0 0 0]','omega':'[0 0 -1 0 0 0 0]','nut':'[0 2 -1 0 0 0 0]','alphat':'[1 -1 -1 0 0 0 0]'}
def fld(reg,name,internal,b):
    w(f'0/{reg}/{name}','volVectorField' if name=='U' else 'volScalarField',f'dimensions {D[name]};internalField uniform {internal};boundaryField{{'+''.join(f'{k}{{{v}}}' for k,v in b.items())+'}')
def ext(h,T):return f'type externalWallHeatFluxTemperature;mode coefficient;kappaMethod solidThermo;h uniform {h};Ta uniform {T+K0};value uniform {T+K0};'.replace('Ta uniform','Ta')
def cp(me):return f'type compressible::turbulentTemperatureCoupledBaffleMixed;Tnbr T;kappaMethod {"fluidThermo" if me=="air" else "solidThermo"};value uniform 323.15;'
for k in solids:
    aniso=k=='pcb'
    c1=cp(k) if not aniso else 'type compressible::turbulentTemperatureCoupledBaffleMixed;Tnbr T;kappaMethod directionalSolidThermo;alphaAni Anialpha;value uniform 323.15;'
    fld(k,'T','323.15',{'".*"':'type zeroGradient;','lidOut':ext(hl,Tl),'tubOut':ext(ht,Tt),f'"{k}_to_.*"':c1})
    fld(k,'p','1e5',{'".*"':'type calculated;value uniform 1e5;'})
W='".*"'
rev=a.reverse and a.cfm>0;UZ=q/ar['intake'] if rev else 0      # fan in: fixed speed at the fan, free pressure at the slits
Ti=a.intake+K0
fld('air','T','318.15',{W:'type zeroGradient;','intake':f'type fixedValue;value uniform {Ti};','fan':'type zeroGradient;','"air_to_.*"':cp('air')})
fld('air','U','(0 0 0)',{W:'type noSlip;','intake':f'type fixedValue;value uniform (0 0 {UZ});' if rev else 'type pressureInletVelocity;value uniform (0 0 .5);','fan':'type pressureInletOutletVelocity;value uniform (0 0 -1);' if rev else f'type flowRateOutletVelocity;volumetricFlowRate {q};value uniform (0 0 -1);'})
fld('air','p','101325',{W:'type calculated;value uniform 101325;'})
fld('air','p_rgh','101325',{W:'type fixedFluxPressure;value uniform 101325;',**({'fan':'type fixedValue;value uniform 101325;'} if rev else {'intake':'type prghTotalPressure;p0 uniform 101325;value uniform 101325;'})})
fld('air','k','1e-3',{W:'type fixedValue;value uniform 1e-10;','intake':'type fixedValue;value uniform .02;','fan':'type zeroGradient;'})
fld('air','omega','100',{W:'type omegaWallFunction;blended true;value uniform 100;','intake':'type fixedValue;value uniform 200;','fan':'type zeroGradient;'})
fld('air','nut','0',{W:'type nutLowReWallFunction;value uniform 0;','intake':'type calculated;value uniform 0;','fan':'type calculated;value uniform 0;'})
fld('air','alphat','0',{W:'type calculated;value uniform 0;'})
fs='''ddtSchemes{default steadyState;}gradSchemes{default cellLimited Gauss linear 1;}divSchemes{default none;div(phi,U) bounded Gauss linearUpwind default;div(phi,h) bounded Gauss linearUpwind default;div(phi,K) bounded Gauss upwind;div(phi,k) bounded Gauss upwind;div(phi,omega) bounded Gauss upwind;div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;}
laplacianSchemes{default Gauss linear uncorrected;}interpolationSchemes{default linear;}snGradSchemes{default uncorrected;}wallDist{method meshWave;}'''
w('system/fvSchemes','dictionary',fs);w('system/fvSolution','dictionary','SIMPLE{}')
dec='numberOfSubdomains 4;method hierarchical;coeffs{n (2 2 1);delta .001;order xyz;}'
w('system/decomposeParDict','dictionary',dec)
for k in names:
    w(f'system/{k}/fvSchemes','dictionary',fs);w(f'system/{k}/decomposeParDict','dictionary',dec)
    if k!='air':w(f'system/{k}/fvSolution','dictionary','solvers{h{solver PCG;preconditioner DIC;tolerance 1e-10;relTol .01;}}SIMPLE{nNonOrthogonalCorrectors 0;}relaxationFactors{equations{h 1;}}')
w('system/air/fvSolution','dictionary',f'''solvers{{p_rgh{{solver GAMG;smoother GaussSeidel;tolerance 1e-9;relTol .05;}}"(U|h|k|omega)"{{solver PBiCGStab;preconditioner DILU;tolerance 1e-10;relTol .05;}}}}
SIMPLE{{momentumPredictor yes;nNonOrthogonalCorrectors 0;frozenFlow no;pRefCell 0;pRefValue 101325;}}relaxationFactors{{fields{{rho 1;p_rgh .3;}}equations{{U .6;h {".95" if a.cfm else ".8"};"(k|omega)" .6;}}}}''')
# The packaged OpenFOAM build fails on function objects, so results are read by post.py.
w('system/controlDict','dictionary',f'application chtMultiRegionSimpleFoam;startFrom latestTime;stopAt endTime;endTime {a.iters};deltaT 1;writeControl timeStep;writeInterval {a.iters};purgeWrite 1;writeFormat binary;writePrecision 8;timeFormat general;runTimeModifiable true;')
(out/'run.sh').write_text('''set -e
cd "$(dirname "$0")"
export WM_PROJECT_DIR=/usr/share/openfoam OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
cp -r 0 keep
checkMesh -constant > log.check 2>&1 || true
splitMeshRegions -cellZonesOnly -overwrite > log.split 2>&1
rm -rf 0; mv keep 0
decomposePar -allRegions -force > log.dec 2>&1
mpirun --oversubscribe -np 4 chtMultiRegionSimpleFoam -parallel > log.solve 2>&1
reconstructPar -allRegions -latestTime > log.rec 2>&1
rm -rf processor*
''')
np.savez_compressed(out/'grid.npz',x=X,y=Y,z=Z,tag=tag,ids=ids,names=names)
json.dump(dict(vars(a),load=LOAD,Tlid=Tl,Ttub=Tt,hlid=hl,htub=ht,areas=ar),open(out/'args.json','w'))
