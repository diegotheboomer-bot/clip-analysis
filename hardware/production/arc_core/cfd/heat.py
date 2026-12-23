"""OpenFOAM: temperatures of the fitted inside (our board, module, heatsink), solved with the air in the cooling pocket.
Based on arc_slim/cfd/heat.py.

usage: heat.py MESH_DIR CASE_DIR --cfm 6 [--sun] [--intake 43] [--gas .1]
Outside air enters through the fan, runs along the fins and leaves through the slots on the right side and in the back wall; part of it runs under the battery and out on the left. The electronics sit in
still, closed-in air: it is modelled as a solid that conducts like slowly moving air plus radiation between walls (--gas, W/mK,
assumed, see RESULTS). With --inner that air really moves, driven round by the small inner fan (no radiation, so on the safe side). Outside surfaces lose heat by a fixed film coefficient. All loads and materials are assumed."""
import argparse,json,re
from pathlib import Path
import numpy as np
from scipy.ndimage import label
ap=argparse.ArgumentParser()
ap.add_argument('src');ap.add_argument('out')
ap.add_argument('--cfm',type=float,default=5);ap.add_argument('--gas',type=float,default=.1)
ap.add_argument('--sun',action='store_true');ap.add_argument('--cell',type=float,default=2)
ap.add_argument('--intake',type=float,default=None);ap.add_argument('--ambient',type=float,default=40)
ap.add_argument('--lid-sun',type=float,default=.25);ap.add_argument('--iters',type=int,default=300)
ap.add_argument('--battery',type=float,default=.5)      # 1.4 A through about 0.15 ohm is 0.3 W; taken higher for an old pack
ap.add_argument('--inner',type=float,default=0)        # CFM through the small fan inside, 0 = still air
a=ap.parse_args()
if a.intake is None:a.intake=a.ambient
src,out=Path(a.src),Path(a.out)
P=json.load(open(src/'parameters.json'));m=np.load(src/'mesh.npz')
AMB=a.ambient
# As in arc_slim, plus a 4G card sending the live picture (Wi-Fi then only serves the phone).
LOAD=dict(chip=9,wifi=1,lte=2.5,module=1,pcb=1,battery=a.battery,cams=.6);a.watts=sum(LOAD.values())
# name: conductivity W/mK, heat W, CAD parts. Later entries win where parts touch.
SOLID={'gas':(a.gas,0,[]),
 'tub':(.2,0,['Tub','MicL','MicR','GlassL','GlassR','FrameL','FrameR','RingL','RingR','BaseStripe','FanGuard','WindowSealL','WindowSealR','Visor','Cord','Foot','UsbC','UsbSeal','Key','KeySeal','Bracket','Grommet','VentCover','Plugs','PlugFan','CardSockets']),
 'lid':(.2,0,['Lid']),'foam':(.035,0,['LidFoam']),
 'cams':(4,LOAD['cams'],['CameraL','CameraR','LensL','LensR']),
 'battery':(3,LOAD['battery'],['Battery']),
 'pcb':(20,LOAD['pcb'],['Board']),'module':(20,LOAD['module'],['Module','ModuleChips','ModuleSockets']),
 'wifi':(4,LOAD['wifi'],['Wifi']),'lte':(4,LOAD['lte'],['LTE']),'sink':(167,0,['Heatsink','BatteryPlate']),'cover':(115,0,['BatteryCover']),   # 1 mm of 5052 (138 W/mK) in cells of 1.2 mm
 
 'chip':(5,LOAD['chip'],['Chip']),'pad':(3,0,['ChipPad','WifiPad','LTEPad'])}
names=['air']+list(SOLID)+(['inner'] if a.inner else [])
def edges(lo,hi,marks,c):
    q=np.unique([lo,hi,*[v for v in marks if lo<v<hi]]);e=[]
    for u,v in zip(q,q[1:]):e+=list(np.linspace(u,v,max(1,int(np.ceil((v-u)/c-.2))),endpoint=False))
    return np.array(e+[hi])
c=a.cell
bb=lambda k:(m[k+'_v'].min(0),m[k+'_v'].max(0))
fins=[v for x in P['FINS'] for v in (x-P['FIN_T']/2,x+P['FIN_T']/2)]
bx=[v for k in ('Battery','Module') for v in (bb(k)[0][0],bb(k)[1][0])]
by=[v for k in ('Battery','Module','LTE') for v in (bb(k)[0][1],bb(k)[1][1])]
near=lambda vs,keep:[v for v in vs if all(abs(v-u)>.8 for u in keep)]
X=edges(-104,104,bx+[-100.2,-6.8,-2.2,100.2,P['TALL']],c);Y=edges(-146,80,fins+near(by,fins),c)
B0,B1=P['BASE0'],P['BASE0']+P['BASE']
Z=edges(0,P['H']+5,[2.8,4,6,10.4,11.6,21,P['FIN0'],P['FIN1'],B0-2.2,B0,B1,B1+.7,B1+2.7,B1+4.3,P['BOARD0'],P['BTOP'],bb('LTE')[0][2]-.7,bb('LTE')[0][2],49.1,50.1,P['H']-4,P['H'],P['H']+2],c)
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
foot=tag[:,:,np.searchsorted(zc,P['H']+3.5)]==3
rim=foot&(edt(foot,sampling=[np.diff(X).mean(),np.diff(Y).mean()])<3.5+c/2)
sel=rim[:,:,None]&(zc>P['H']-4)&(zc<P['H'])&(tag==-1);tag[sel]=1
from scipy.ndimage import binary_closing
for k in np.where(zc<P['H']-4)[0]:                 # the wall is thinner than a cell behind the orange stripe and the black front
    tag[:,:,k][binary_closing(np.pad(tag[:,:,k]==2,2),np.ones((3,3)))[2:-2,2:-2]&(tag[:,:,k]==-1)&((gy[:,:,k]<-8)|(zc[k]<9))&(np.hypot(gx[:,:,k]-P['FAN'][0],gy[:,:,k]-P['FAN'][1])>33)]=2
tag[(tag==-1)&(abs(gx)<17)&(gy>74.7)&(gz>40)&(gz<50.9)]=2             # back strip with its sockets, cover and seals
tag[(tag==-1)&(abs(gx-1)<4)&(abs(gy-62.2)<2.6)&(abs(gz-14)<4)]=2      # fan lead in its grommet
for y in (-3,40):tag[(tag==-1)&(np.hypot(gx-78,gy-y)<4)&(gz<2.8)]=2        # rain drains, too small for these cells
tag[(tag==-1)&(np.hypot(gx-P['KEY'][0],gy-P['KEY'][1])<9.5)&(gz>P['H']+2)&(gz<P['H']+5)]=3   # the key's rubber seal closes its hole
# The walls round the battery and its air channel are as thin as one cell, so fill their plans by hand.
import shapely
from shapely.geometry import Polygon
tag[(gx>-64)&(gx<-9)&(gy>35.35)&(gy<36.55)&(gz>11.6)&(gz<50.1)]=1+list(SOLID).index('cover')     # its back is thinner than a cell
x0,x1,y0,y1,z0,z1=P['GATE'];gate=(gx>x0)&(gx<x1)&(gy>y0)&(gy<y1)&(gz>z0)&(gz<z1)
for rings,lo,hi in P['FILL']:
    for ring in rings:tag[shapely.contains_xy(Polygon(ring),gx[:,:,0],gy[:,:,0])[:,:,None]&(gz>lo)&(gz<hi)&(tag==-1)&~gate]=2
fx,fy,fz,fr=P['FAN'];VOID=-2
slot=(gx>100.2)&np.any([(gy>u)&(gy<v) for u,v in P['SL']],0)&np.any([(gz>z-.2)&(gz<z+4.2) for z in P['SLOTS']],0)
tag[slot&((tag==2)|(tag==-1))]=VOID
tag[(tag==-1)&(gx>100.2)&np.any([(gy>u-2.5)&(gy<v+2.5) for u,v in P['SL']],0)&(gz>5)&(gz<P['BASE0'])]=VOID   # the slots lean down going out
fanbox=(abs(gx-fx)<30)&(abs(gy-fy)<30)&(gz<fz+15)
left=(gx<-100.2)&(gy>P['SL'][0][0])&(gy<P['SL'][0][1])
for z,q in P['LEFT']:tag[left&(tag==2)&(gz>z-.2)&(gz<z+q+.2)]=VOID
z,q=P['LEFT'][-1];tag[left&(tag==-1)&(gz>P['LEFT'][0][0]-3)&(gz<z+q+1.4)]=VOID      # they lean up going in
OUT=-3                                             # the slots in the back wall, which is curved
tag[~shapely.contains_xy(Polygon(P['FULL'][0]).buffer(.2),gx[:,:,0],gy[:,:,0])[:,:,None]&(gy>60)&(gx>P['BACK'][0]+1)&(gx<P['BACK'][1]-1)&((tag==2)|(tag==-1))&np.any([(gz>z-.2)&(gz<z+4.2) for z in P['SLOTS']],0)]=OUT
tag[fanbox]=VOID
# Two closed spaces: the cooling pocket (moving air) and the dry side (still air).
lab,n=label(tag==-1)
at=lambda x,y,z:lab[np.argmin(abs(xc-x)),np.argmin(abs(yc-y)),np.argmin(abs(zc-z))]
wet,dry=at(fx,fy,fz+16.3),at(80,-45,50)
border=np.unique(np.r_[lab[0].ravel(),lab[-1].ravel(),lab[:,0].ravel(),lab[:,-1].ravel(),lab[...,-1].ravel()])
assert wet>0 and dry>0 and wet!=dry and wet not in border and dry not in border,('not closed',wet,dry,wet in border,dry in border)
tag[lab==wet]=0
for l in range(1,n+1):
    if l!=wet and l not in border:tag[lab==l]=1
if a.inner:                                        # tray at board height that makes the air go round the board, with the fan in it
    ix,iy,iz,ir=83.5,17,42.3,13.8;q=lab==dry;tag[q]=len(names)-1
    e=(gx>ix-15)&(gx<ix+15)&(gy>iy-15)&(gy<iy+15)&(gz>iz)&(gz<iz+10);rr=np.hypot(gx-ix,gy-iy)
    tag[(tag==4)&(abs(gx-ix)<18)&(abs(gy-iy)<18)]=len(names)-1         # the foam is cut away above it
    x0,x1,y0,y1=67.4,101,-45,76;z0=P['BOARD0'];tag[q&(gx>x0)&(gx<x1)&(gy>y0)&(gy<y1)&(gz>z0)&(gz<z0+1.7)&~e]=2
    tag[q&e&((rr>ir)|(rr<ir*.45))]=2;blow=q&e&(tag==len(names)-1)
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
r=np.hypot(ex-fx,ey-fy)
isin=(ot==0)&(nt==VOID)&top&(r<fr)&(r>13)          # ring of the fan, blowing up
isout=(ot==0)&(((nt==VOID)&(E[:,8]==0)&(abs(ex)>99))|(nt==OUT))
if a.cfm==0:isin[:]=False
patch=np.select([isin,isout,(ot==3)&(nt==-1),(ot>0)&(nt==-1)&~((E[:,8]==2)&(E[:,11]<3)),(ot>0)&(nt==-1)],[0,1,2,3,4],5)
print('trapped faces',int((patch==5).sum()))
pn=['intake','fan','lidOut','tubOut','floorOut','rest']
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
solids=list(SOLID);fluids=[k for k in names if k not in SOLID]
w('constant/regionProperties','dictionary',f'regions(fluid({" ".join(fluids)}) solid({" ".join(solids)}));')
w('constant/g','uniformDimensionedVectorField','dimensions [0 1 -2 0 0 0 0];value (0 0 -9.81);')
for k in fluids:
    w(f'constant/{k}/g','uniformDimensionedVectorField','dimensions [0 1 -2 0 0 0 0];value (0 0 -9.81);')
    w(f'constant/{k}/thermophysicalProperties','dictionary','thermoType{type heRhoThermo;mixture pureMixture;transport const;thermo hConst;equationOfState perfectGas;specie specie;energy sensibleEnthalpy;}mixture{specie{molWeight 28.96;}thermodynamics{Cp 1007;Hf 0;}transport{mu 1.95e-5;Pr .705;}}')
    w(f'constant/{k}/turbulenceProperties','dictionary','simulationType RAS;RAS{RASModel kOmegaSST;turbulence on;printCoeffs off;}' if a.cfm else 'simulationType laminar;')
    w(f'constant/{k}/radiationProperties','dictionary','radiation off;radiationModel none;')
vol={k:dv[t==i].sum() for i,k in enumerate(names)}
kap={k:v[0] for k,v in SOLID.items()}
for k in solids:
    if k in('pcb','module'):  # copper layers: 20 along the board, 0.5 through it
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
hl,ht=8.0,8.5;SIDES=ar['tubOut']/(ar['tubOut']+ar['floorOut'])   # the floor is in the shade, so its share of the sun is put on the side walls
G=1000 if a.sun else 0
al,at=a.lid_sun,.25                               # share of sun absorbed: clear anodised lid .35, white lid .25, white nylon .25 (assumed)
shade=.35                                          # share of the shell area facing the sun
Tl,Tt,Tb=AMB+al*G/hl,AMB+at*G*shade/ht/SIDES,AMB
q=a.cfm*4.719474e-4
D={'T':'[0 0 0 1 0 0 0]','p':'[1 -1 -2 0 0 0 0]','p_rgh':'[1 -1 -2 0 0 0 0]','U':'[0 1 -1 0 0 0 0]','k':'[0 2 -2 0 0 0 0]','omega':'[0 0 -1 0 0 0 0]','nut':'[0 2 -1 0 0 0 0]','alphat':'[1 -1 -1 0 0 0 0]'}
def fld(reg,name,internal,b):
    w(f'0/{reg}/{name}','volVectorField' if name=='U' else 'volScalarField',f'dimensions {D[name]};internalField uniform {internal};boundaryField{{'+''.join(f'{k}{{{v}}}' for k,v in b.items())+'}')
def ext(h,T):return f'type externalWallHeatFluxTemperature;mode coefficient;kappaMethod solidThermo;h uniform {h};Ta uniform {T+K0};value uniform {T+K0};'.replace('Ta uniform','Ta')
def cp(me):return f'type compressible::turbulentTemperatureCoupledBaffleMixed;Tnbr T;kappaMethod {"fluidThermo" if me=="air" else "solidThermo"};value uniform 323.15;'
for k in solids:
    aniso=k in('pcb','module')
    c1=cp(k) if not aniso else 'type compressible::turbulentTemperatureCoupledBaffleMixed;Tnbr T;kappaMethod directionalSolidThermo;alphaAni Anialpha;value uniform 323.15;'
    fld(k,'T','323.15',{'".*"':'type zeroGradient;','lidOut':ext(hl,Tl),'tubOut':ext(ht,Tt),'floorOut':ext(ht,Tb),f'"{k}_to_.*"':c1})
    fld(k,'p','1e5',{'".*"':'type calculated;value uniform 1e5;'})
W='".*"'
Ti=a.intake+K0
fld('air','T','318.15',{W:'type zeroGradient;','intake':f'type fixedValue;value uniform {Ti};','fan':'type zeroGradient;','"air_to_.*"':cp('air')})
fld('air','U','(0 0 0)',{W:'type noSlip;','intake':f'type flowRateInletVelocity;volumetricFlowRate {q};value uniform (0 0 0);','fan':'type inletOutlet;inletValue uniform (0 0 0);value uniform (0 0 0);'})
fld('air','p','101325',{W:'type calculated;value uniform 101325;'})
fld('air','p_rgh','101325',{W:'type fixedFluxPressure;value uniform 101325;','fan':'type fixedValue;value uniform 101325;'})
fld('air','k','1e-3',{W:'type fixedValue;value uniform 1e-10;','intake':'type fixedValue;value uniform .02;','fan':'type zeroGradient;'})
fld('air','omega','100',{W:'type omegaWallFunction;blended true;value uniform 100;','intake':'type fixedValue;value uniform 200;','fan':'type zeroGradient;'})
fld('air','nut','0',{W:'type nutLowReWallFunction;value uniform 0;','intake':'type calculated;value uniform 0;','fan':'type calculated;value uniform 0;'})
fld('air','alphat','0',{W:'type calculated;value uniform 0;'})
if a.inner:
    fld('inner','T','333.15',{W:'type zeroGradient;','"inner_to_.*"':cp('air')});fld('inner','U','(0 0 0)',{W:'type noSlip;'})
    fld('inner','p','101325',{W:'type calculated;value uniform 101325;'});fld('inner','p_rgh','101325',{W:'type fixedFluxPressure;value uniform 101325;'})
    fld('inner','k','1e-3',{W:'type fixedValue;value uniform 1e-10;'});fld('inner','omega','100',{W:'type omegaWallFunction;blended true;value uniform 100;'})
    fld('inner','nut','0',{W:'type nutLowReWallFunction;value uniform 0;'});fld('inner','alphat','0',{W:'type calculated;value uniform 0;'})
    c_=np.argwhere(blow);area_=(np.diff(X)[c_[:,0]]*np.diff(Y)[c_[:,1]])[c_[:,2]==c_[0,2]].sum()*1e-6;v_=a.inner*4.719474e-4/area_
    print('inner fan',len(c_),'cells, open area mm2',round(area_*1e6),'speed m/s',round(v_,2))
    w('constant/inner/fvOptions','dictionary','fan{type meanVelocityForce;active yes;selectionMode points;points ('+' '.join('(%.6g %.6g %.6g)'%(xc[i]/1e3,yc[j]/1e3,zc[k]/1e3) for i,j,k in c_)+f');fields (U);Ubar (0 0 {-v_});relaxation .3;}}motor{{type scalarSemiImplicitSource;active yes;selectionMode all;volumeMode absolute;injectionRateSuSp{{h (.25 0);}}}}')
fs='''ddtSchemes{default steadyState;}gradSchemes{default cellLimited Gauss linear 1;}divSchemes{default none;div(phi,U) bounded Gauss linearUpwind default;div(phi,h) bounded Gauss linearUpwind default;div(phi,K) bounded Gauss upwind;div(phi,k) bounded Gauss upwind;div(phi,omega) bounded Gauss upwind;div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;}
laplacianSchemes{default Gauss linear uncorrected;}interpolationSchemes{default linear;}snGradSchemes{default uncorrected;}wallDist{method meshWave;}'''
w('system/fvSchemes','dictionary',fs);w('system/fvSolution','dictionary','SIMPLE{}')
dec='numberOfSubdomains 4;method hierarchical;coeffs{n (2 2 1);delta .001;order xyz;}'
w('system/decomposeParDict','dictionary',dec)
for k in names:
    w(f'system/{k}/fvSchemes','dictionary',fs);w(f'system/{k}/decomposeParDict','dictionary',dec)
    if k in SOLID:w(f'system/{k}/fvSolution','dictionary','solvers{h{solver PCG;preconditioner DIC;tolerance 1e-10;relTol .01;}}SIMPLE{nNonOrthogonalCorrectors 0;}relaxationFactors{equations{h 1;}}')
for k in fluids:w(f'system/{k}/fvSolution','dictionary',f'''solvers{{p_rgh{{solver GAMG;smoother GaussSeidel;tolerance 1e-9;relTol .05;}}"(U|h|k|omega)"{{solver PBiCGStab;preconditioner DILU;tolerance 1e-10;relTol .05;}}}}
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
json.dump(dict(vars(a),load=list(LOAD.values()),Tlid=Tl,Ttub=Tt,Tfloor=Tb,hlid=hl,htub=ht,areas=ar),open(out/'args.json','w'))
