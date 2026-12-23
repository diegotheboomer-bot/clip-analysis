"""ARC core: the same outside as arc_slim, with our own board, cables and heatsink made to fit its inside. All mm.

A design study for the sold product, not the first prototype. Nothing here has been built or measured.
Outside parts are taken unchanged from arc_slim/Arc_Slim.step. Run from this folder."""
import sys,json
from pathlib import Path
from math import *
HERE=Path(__file__).resolve().parent;SLIM=HERE.parent/'arc_slim'
sys.path[:0]=[str(HERE.parent),str(SLIM)]
import cadquery as cq, numpy as np
from scipy.interpolate import CubicSpline,PchipInterpolator
from shapely.geometry import Polygon,Point,box as rect
from shapely.ops import unary_union
from shapely import affinity
import common
from common import add,finish
from shell import body
P=json.load(open(SLIM/'parameters.json'))
W,R,H,NOSE,EZ,SLOPE,SIDE,EYE,EY,TILT,YAW,DEPTH=[P[k] for k in ('W','R','H','NOSE','EZ','SLOPE','SIDE','EYE','EY','TILT','YAW','DEPTH')]
NY=cos(radians(YAW))*cos(radians(TILT));WALL=2.8;KEY=(0,P['KEY_Y']);TOP=H+P['POCKET']
WHITE='edf0ef';BLACK='121921';SILVER='c7cdd2';ALU='d3d8dc';ORANGE='c84a08';PCB_C='165342';SS='56606c';AU='c28c43';CABLE='c84a08'

# Heights, bottom to top. The compute module hangs under our board, chip down, on the heatsink.
FAN_X,FAN_Y,FAN_Z,FAN_R=44.0,27.5,P['FAN_Z'],P['FAN_R']      # moved back and to the side, so the tripod thread can sit under the balance point
THREAD=(0,-6)
FIN0=23.5                      # fins start 2.5 above the fan, clear of its screw heads
BASE0,BASE=32.5,3.5            # underside and thickness of the heatsink plate
PAD=.7                         # soft heat pad between chip and heatsink
CHIP=2.0                       # room for the chip: maker gives 6.6 total = 3.0 connector + 1.6 board + 2.0
MOD=1.6;GAP=3.0                # module board, Hirose DF40HC(3.0) connectors
BOARD0=BASE0+BASE+PAD+CHIP+MOD+GAP;BT=1.6;BTOP=BOARD0+BT
MX,MY=3.0,-14.0                # corner of the 55 x 65 module (FriendlyElec CM3588 drawing 2309)
print('calc board from',BOARD0,'to',BTOP,'room above it',TOP-BTOP)

def b(x,y,z,w,d,h,r=0):
    q=cq.Workplane().box(w,d,h)
    return (q.edges('|Z').fillet(r) if r else q).translate((x,y,z))
def bb(x0,x1,y0,y1,z0,z1,r=0):return b((x0+x1)/2,(y0+y1)/2,(z0+z1)/2,x1-x0,y1-y0,z1-z0,r)
def zc(x,y,z,r,h):return cq.Workplane(origin=(x,y,z)).circle(r).extrude(h)
def ring(x,y,z,o,i,h):return zc(x,y,z,o,h).cut(zc(x,y,z-.5,i,h+1))
def skin(d):return body(d,W,R,H,NOSE,EZ,SLOPE,NY,P['ROLL'] if 'ROLL' in P else 7,SIDE)
def plate(g,z,h):
    """Extrude a shapely outline."""
    out=None
    for p in getattr(g,'geoms',[g]):
        q=cq.Workplane(origin=(0,0,z)).polyline(list(p.exterior.coords)[:-1]).close().extrude(h)
        for i in p.interiors:q=q.cut(cq.Workplane(origin=(0,0,z-1)).polyline(list(i.coords)[:-1]).close().extrude(h+2))
        out=q if out is None else out.union(q)
    return out
def section(d,z):
    """Outline of the shell's inside, d mm in from the outer surface, at height z."""
    w=max(skin(d).section(z).wires().vals() if hasattr(cq.Workplane,'section') else [],key=lambda k:k.Length(),default=None)
    return Polygon([(p.x,p.y) for p in (w.positionAt(i/400) for i in range(400))]).buffer(0)
def soften(g,r):return g.buffer(-r).buffer(2*r).buffer(-r).simplify(.02)
def cable(pts,r):
    V=[cq.Vector(*q) for q in pts]
    q=[cq.Solid.makeCylinder(r,(e-a).Length,a,e-a) for a,e in zip(V,V[1:])]+[cq.Solid.makeSphere(r,v,cq.Vector(0,0,1),-90,90,360) for v in V[1:-1]]
    return cq.Workplane(obj=q[0].fuse(*q[1:])),sum((e-a).Length for a,e in zip(V,V[1:]))
def ribbon(st,w,t=.2):
    p=np.array([q[0] for q in st],float);u=np.array([np.array(q[1],float)/np.linalg.norm(q[1]) for q in st])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1)**.7)];T=np.linspace(0,s[-1],22)
    p,u=CubicSpline(s,p)(T),PchipInterpolator(s,u)(T);out=[]
    for a,e,f,g in zip(p,p[1:],u,u[1:]):
        n=np.cross(e-a,f+g);n*=t/2/np.linalg.norm(n)
        c=[a-f*w/2-n,a+f*w/2-n,a+f*w/2+n,a-f*w/2+n];d=[e-g*w/2-n,e+g*w/2-n,e+g*w/2+n,e-g*w/2+n]
        q=[c[::-1],d]+[[c[i],c[(i+1)%4],d[(i+1)%4],d[i]] for i in range(4)]
        out.append(cq.Solid.makeSolid(cq.Shell.makeShell([cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*x) for x in k],close=True)) for v in q for k in ((v[0],v[1],v[2]),(v[0],v[2],v[3]))])))
    return cq.Workplane(obj=cq.Compound.makeCompound(out)),float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum())

# Parts that stay exactly as they are in the prototype case.
old={o.name.split('/')[-1]:o.obj for o in cq.Assembly.importStep(str(SLIM/'Arc_Slim.step')).objects.values() if o.obj is not None}
old={k:v.val() if hasattr(v,'val') else v for k,v in old.items()}
KEEP=('Aerial-1','Anchor','BaseStripe','Battery','Bolt','Bracket','Brand','Camera','Cord','Fan','Fix','FootTrim','Frame','Glass','Lens','Lid','Mic','Ring','Shade','Stud','Visor','WindowSeal')
mat=json.load(open(SLIM/'materials.json'))
for k,v in old.items():
    if k.startswith('Fan'):v=v.translate(cq.Vector(FAN_X-P['FAN_X'],FAN_Y-P['FAN_Y'],0))
    if k.startswith(KEEP) and k!='LidFoam':add(k,v,ORANGE if mat['colors'][k]=='f28c28' else mat['colors'][k],mat['motion'][k])
posts=[((q.xmin+q.xmax)/2,(q.ymin+q.ymax)/2) for q in (old[f'Stud{i}'].BoundingBox() for i in range(9))]

# --- Shell: front half as it is, rear half built again from the same formulas without the old vents, duct and board posts. ---
from shell import profile
_n=NOSE+(H-EZ)*SLOPE-5.5
plan=lambda d,z,h:profile(d,z,h,_n,W,R,radians(YAW))
band=lambda d,t,z,h:plan(d,z,h).cut(plan(d+t,z-.5,h+1))
black=cq.Workplane('YZ',origin=(-140,0,0)).moveTo(-200,7.9).lineTo(-72,7.9).threePointArc((-37,12),(-12,27.5)).threePointArc((-37,42.6),(-72,46)).lineTo(-200,46).close().extrude(280)
outer=skin(0);inner=skin(WALL);full=section(WALL,20);proto=cq.Workplane(obj=old['Tub'])
CUT=-56.5
saved=Path('shell_cache.brep')      # only used with --quick
if '--quick' in sys.argv and saved.exists():tub=cq.Workplane(obj=cq.Shape.importBrep(str(saved)))
else:
    tub=outer.cut(inner).cut(plan(10,H-4,5)).union(band(4.9,5.1,H-4,4).intersect(outer)).cut(band(7.1,2,H-2.4,4))
    tub=tub.cut(outer.cut(skin(1.1)).intersect(black)).intersect(bb(-150,150,CUT,120,-5,90))
    tub=tub.union(b(0,R+3,8.5,16,16,7,4)).cut(zc(0,R+6.2,1,2.8,20)).cut(inner.intersect(bb(-20,20,60,90,0,20))).cut(outer.cut(skin(1.3)).intersect(b(0,0,7.1,360,450,1.6)))
    tub=tub.union(cq.Workplane(obj=cq.Compound.makeCompound([zc(x,y,0,5,H).val() for x,y in posts])).intersect(outer).intersect(bb(-150,150,CUT,120,-5,90)))
    tub=tub.union(proto.intersect(bb(-150,150,-200,CUT,-5,90)))
    tub=tub.cut(cq.Compound.makeCompound([zc(x,y,-1,1.7,84).union(zc(x,y,-1,3.2,4.5)).val() for x,y in posts])).cut(band(7.1,2,H-2.4,4)).cut(band(-3,18,H,5))
    if '--quick' in sys.argv:tub.val().exportBrep(str(saved))

# --- Cooling pocket: open to the outside, closed off from the electronics by the heatsink. ---
near=lambda r:unary_union([Point(p).buffer(r) for p in posts])
# It reaches past the fan on three sides, so the air can spread before it goes out through the tall fins and the slots.
BACK=(38,71)                   # here the fan room runs on to the back wall, for the exits there
zone=lambda g:unary_union([rect(-2.2-g,-11.3-g,120,61+g),rect(28.5-g,-34.5-g,120,0),rect(BACK[0]-g,50,BACK[1]+g,90)])
shut=unary_union([near(7.4),rect(89,-21,120,-6.2),rect(85.4,39.4,120,90)])
pocket=soften(full.intersection(zone(0)).difference(shut),1.5);pocket=max(getattr(pocket,'geoms',[pocket]),key=lambda g:g.area)
wall_=soften(full.buffer(1).intersection(unary_union([zone(2.3),rect(-6.8,-13.6,5,63.3)])),.5)
tub=tub.union(plate(wall_.difference(pocket),2,BASE0-2).intersect(skin(1.5)))
ledge=pocket.difference(pocket.buffer(-3.4))   # the heatsink rests on this step, on a soft cord
tub=tub.union(plate(ledge.intersection(unary_union([rect(70,-38,120,66),rect(BACK[0]-1,64,120,90)])),BASE0-2.2,2.2).intersect(skin(1.5)))
SCREW=[(4,-17),(24,-17.6),(45,-40.2),(75,-40.2),(11,66.7),(33,66.7),(75.5,63.5)]
for x,y in SCREW:tub=tub.union(zc(x,y,2,3.4,BASE0-2)).cut(zc(x,y,BASE0-9,1.25,10))
SLOTS=(8.6,14.6,20.6,26.4);SL=((-4.6,37.8),)      # between two screw posts; further forward the black front would cover them
def slot(y0,y1,z,x0,x1,h=4):return b(0,0,0,24,y1-y0,h).edges('|X').fillet(min(1.9,h/2-.1)).rotate((0,0,0),(0,1,0),20).translate((W-1,(y0+y1)/2,z+h/2)).intersect(bb(x0,x1,-60,60,0,BASE0-2.3))
for z in SLOTS:
    for y0,y1 in SL:tub=tub.cut(slot(y0,y1,z,W-9,W+20))
    tub=tub.cut(b(0,0,0,BACK[1]-BACK[0]-2,24,4).edges('|Y').fillet(1.9).rotate((0,0,0),(1,0,0),-20).translate((sum(BACK)/2,R-1,z+2)).intersect(bb(-150,150,64,120,0,BASE0-2.3)))   # same slots in the back wall
holes=cq.Compound.makeCompound([zc(x,y,-1,1.7,84).union(zc(x,y,-1,3.2,4.5)).val() for x,y in posts]);_m=rect(-23.5,-43,23.5,-5).buffer(-6).buffer(6).union(rect(-12,-20,12,2).buffer(-5).buffer(5))
metal=plate(_m,-1,9);BOSS=10.4                       # tripod plate: a tongue between fan and battery channel carries the thread
FB=[(x,y) for x in (-17,17) for y in (-37,-20)]
tub=tub.union(plate(_m.buffer(2.4),1,BOSS-1).cut(bb(13.9,60,-3,60,5.9,20)))
for x,y in FB:tub=tub.cut(zc(x,y,7,1.7,5)).cut(zc(x,y,9.6,3.2,4))
tub=tub.cut(holes).cut(metal)
mp=plate(_m,0,8).cut(zc(*THREAD,-1,3.175,10))
for x,y in FB:mp=mp.cut(zc(x,y,2,1.4,8));add(f'FootBolt{x}_{y}',zc(x,y,9.6,3,1).union(zc(x,y,2.5,1.4,7.1)),SS,(0,0,-35))
add('Foot',mp,SS,(0,0,-34))
for y in (-3,40):tub=tub.cut(zc(78,y,-1,1.7,6))   # rain drains
FANS=[(FAN_X+u*25,FAN_Y+v*25) for u in (-1,1) for v in (-1,1)]
pads=cq.Workplane(obj=cq.Compound.makeCompound([zc(x,y,0,5.5,FAN_Z).val() for x,y in FANS]))
tub=tub.union(pads).union(ring(FAN_X,FAN_Y,1.5,FAN_R+2.6,FAN_R,FAN_Z-1.5)).cut(zc(FAN_X,FAN_Y,-1,FAN_R,8)).cut(zc(FAN_X,FAN_Y,1.95,FAN_R+1.3,8))
for x,y in FANS:tub=tub.cut(zc(x,y,1.6,1.3,6))
area=len(SLOTS)*4*(sum(q-p for p,q in SL)+BACK[1]-BACK[0]-2);print('calc outlet slots mm2',round(area),'pocket mm2',round(pocket.area))

# --- Battery compartment: a wall keeps the warm air of the electronics away from the battery. ---
bay=full.buffer(1).intersection(unary_union([rect(-120,-40.8,-6.8,37.8),rect(-120,37,-18.5,90)]))
rim=soften(full.buffer(1).intersection(bay.buffer(1.9,join_style=2)).difference(bay),.01)
tub=tub.union(plate(rim,2,TOP-2.1).intersect(inner.union(skin(1.5).intersect(bb(-120,20,-60,90,2,46)))).cut(metal))
# Under the battery runs a closed channel: part of the fresh air from the fan passes below an aluminium plate the battery
# lies on and leaves through two slots on the left. Fins under the plate carry the battery's heat into that air. The battery itself stays on the dry side.
PLATE0,CH=10.4,full.buffer(1).intersection(rect(-120,-11.3,-6.8,37.8))
LEFT,ROOF=((8.6,3.6),(14.2,3.6)),19.0             # left slots (bottom, height) and the roof of the room behind them
STOP=-81.4                                         # left battery stop; left of it the channel is higher, to reach the slot
chw=full.buffer(1).intersection(CH.buffer(1.9,join_style=2)).difference(CH)
high=CH.intersection(rect(-120,-90,STOP+.1,90));hw=high.buffer(1.9,join_style=2).difference(high).intersection(full.buffer(1)).intersection(rect(-120,-90,STOP+.1,90))
chw,hw=(unary_union([g for g in getattr(q,'geoms',[q]) if g.area>1]) for q in (chw,hw))
tub=tub.union(plate(chw,2,PLATE0-2).union(plate(hw,2,ROOF-2)).intersect(skin(1.5))).cut(bb(-7.5,-1.8,5.2,36.8,3,PLATE0-.4)).cut(metal)
for z,h in LEFT:tub=tub.cut(slot(*SL[0],z,W-9,W+20,h).mirror('YZ'))
tub=tub.cut(zc(-90,13,-1,1.7,6)).cut(holes)

# --- Heatsink: one piece of aluminium, cut to the inside of the shell. ---
inside=full.buffer(-.5).difference(near(5.6))
flat=unary_union([rect(-4.5,-21,120,64),rect(8,-50,120,0),rect(6,50,120,71),rect(29.5,50,120,75)])
flat=soften(inside.intersection(flat),1.5)
sink=plate(flat,BASE0,BASE)
fins=soften(pocket.buffer(-1.2),.4).difference(ledge.buffer(.6));FIN_T,PITCH=1.2,3.9
FINS=[20.35+PITCH*i for i in range(-15,13)];FINS=[y for y in FINS if fins.intersects(rect(-10,y-.7,120,y+.7))]
comb=cq.Workplane(obj=cq.Compound.makeCompound([bb(-10,110,y-FIN_T/2,y+FIN_T/2,0,BASE0+.1).val() for y in FINS]))
TALL,FIN1=77.0,9.0             # right of the fan the fins reach almost down to the floor
low=plate(fins,FIN0,BASE0-FIN0+.1).intersect(comb)
for x in np.arange(5,TALL-2,9.4):low=low.cut(bb(x-1.5,x+1.5,-90,90,0,BASE0))     # cross cuts: air can leave the fan in every direction
sink=sink.union(low).union(plate(fins.intersection(rect(TALL,-90,96.5,90)),FIN1,BASE0-FIN1+.1).intersect(comb));n=len(FINS)
# Module, chip side down: package positions read from the maker's drawing (chip 23 x 23 turned 45 degrees).
CX,CY=MX+27.5,MY+30.9
WIFI=(29.8,59.8,51.6,73.6);LTE=(9.5,51.5,-49,-19)
CARD=(BOARD0-3.6,BOARD0-1.2)      # M.2 cards in low sockets: chips face the heatsink. Socket height to be fixed with the part.
land=CARD[0]-PAD
for x0,x1,y0,y1 in ((WIFI[0]+3,WIFI[1]-2,WIFI[2]+1,WIFI[3]-1),(LTE[0]+3,LTE[1]-3,LTE[2]+1.5,LTE[3]-1)):
    sink=sink.union(plate(rect(x0,y0,x1,y1).intersection(flat),BASE0+BASE-.1,land-BASE0-BASE+.1))
for x,y in SCREW:sink=sink.cut(zc(x,y,BASE0-1,1.7,14)).cut(cq.Workplane(origin=(x,y,BASE0+1.8)).circle(1.7).workplane(offset=1.71).circle(3.1).loft()).cut(zc(x,y,BASE0+BASE,3.1,9))
HOLES=[(MX+x,MY+y) for x in (3,52) for y in (3,62)]
STAND=[(62.6,30),(62.6,-22),(55.9,-45),(-1.4,18)];STAND=[p for p in STAND if flat.contains(Point(p).buffer(2.8))]
print('calc board standoffs on the heatsink',STAND)
for x,y in HOLES:sink=sink.union(zc(x,y,BASE0+BASE-.1,2.6,PAD+CHIP+.1))
for x,y in STAND:sink=sink.union(zc(x,y,BASE0+BASE-.1,2.8,BOARD0-BASE0-BASE+.1))
for x,y in HOLES+STAND:sink=sink.cut(zc(x,y,BASE0+.9,1.0,20))   # M2.5 threads, blind: no water path
add('Heatsink',sink,ALU,(0,0,12));print('calc heatsink g',round(common.parts['Heatsink'].Volume()*2.7e-3),'fins',n)
seal=soften(pocket.buffer(1.15),.3).difference(soften(pocket.buffer(.15),.3)).intersection(rect(-20,-20,90,60))
for i,(x,y) in enumerate(SCREW):add(f'SinkBolt{i}',zc(x,y,BASE0-6.5,1.2,9).union(cq.Workplane(origin=(x,y,BASE0+1.9)).circle(1.2).workplane(offset=1.5).circle(2.8).loft()),SS,(0,0,20))
add('ChipPad',b(CX,CY,BASE0+BASE+PAD/2,23,23,PAD).rotate((CX,CY,0),(CX,CY,1),45),'91babc',(0,0,18))

# --- Module and cards under the board. ---
m0=BASE0+BASE+PAD+CHIP
mod=bb(MX,MX+55,MY,MY+65,m0,m0+MOD,1.5)
for x,y in HOLES:mod=mod.cut(zc(x,y,m0-1,1.35,4))
add('Module',mod,'1c3f6e',(0,0,26))
add('Chip',b(CX,CY,m0-CHIP/2,23,23,CHIP).rotate((CX,CY,0),(CX,CY,1),45),BLACK,(0,0,26))
add('ModuleChips',cq.Workplane(obj=cq.Compound.makeCompound([b(MX+x,MY+y,m0-.6,w,d,1.2).val() for x,y,w,d in ((14,11,14,11),(42,12,13,11),(21.4,57.3,7,7),(43,55.9,11.5,13))])),BLACK,(0,0,26))
add('ModuleSockets',cq.Workplane(obj=cq.Compound.makeCompound([b(MX+x,MY+y,m0+MOD+GAP/2,3.4,21.5,GAP).val() for x in (3.4,51.6) for y in (23.2,47.2)])),'3b4650',(0,0,30))
for n_,(x0,x1,y0,y1),h in (('Wifi',WIFI,CARD),('LTE',LTE,CARD)):add(n_,bb(x0,x1,y0,y1,*h),'1f5f4a' if n_!='LTE' else '27496d',(0,0,26))
for n_,q in (('WifiPad',(WIFI[0]+3.3,WIFI[1]-2.3,WIFI[2]+1.3,WIFI[3]-1.3)),('LTEPad',(LTE[0]+3.3,LTE[1]-3.3,LTE[2]+1.8,LTE[3]-1.3))):add(n_,bb(*q,land,CARD[0]),'91babc',(0,0,20))
add('CardSockets',cq.Workplane(obj=cq.Compound.makeCompound([q.val() for q in (bb(WIFI[1],WIFI[1]+6,WIFI[2]+.2,WIFI[3]-.2,CARD[0]-.4,BOARD0),bb(LTE[0]-6,LTE[0],LTE[2]+4.2,LTE[3]-4,CARD[0]-.4,BOARD0))])),BLACK,(0,0,30))

# --- Our board: follows the shell, the screw posts and the backs of both cameras. ---
def k_(x,y,s):return -s*sin(radians(YAW))*(x-s*EYE)+cos(radians(YAW))*(y-EY)   # distance straight back from a camera window
EDGE=30.5
RIGHT=67.5                     # no SSD card: matches wait in the module's own 64 GB until they are uploaded, so the board ends here
half=lambda s:Polygon([(s*EYE-s*sin(radians(YAW))*EDGE+t*cos(radians(YAW)),EY+cos(radians(YAW))*EDGE+s*t*sin(radians(YAW))) for t in (-200,200)]+[(s*EYE-s*sin(radians(YAW))*300+t*cos(radians(YAW)),EY+cos(radians(YAW))*300+s*t*sin(radians(YAW))) for t in (200,-200)])
shell_=section(WALL+1.2,BOARD0).intersection(section(WALL+1.2,BTOP))
want=unary_union([rect(-4.4,-60,RIGHT,90),rect(-27,-100,60,-43.2),rect(-15.4,40.2,10,90)])
batt=rect(-79,-43.2,-6.6,40.2)
turn=lambda g:affinity.translate(affinity.rotate(g,YAW,origin=(0,0)),EYE,EY)      # from the right camera's own frame
corner=rect(44,-74,RIGHT,0).difference(turn(rect(-24,-60,24,EDGE)))                 # beside the right camera the board runs on into the corner
brd=soften(shell_.intersection(unary_union([want.intersection(half(1)).intersection(half(-1)),corner])).difference(near(6)).difference(batt),1.5)
brd=max(getattr(brd,'geoms',[brd]),key=lambda g:g.area)
pcb=plate(brd,BOARD0,BT)
FRONT=[(-22.5,-54),(4,-50)]      # two tall posts carry the front, so pressing the button does not bend the board
for x,y in HOLES+STAND+FRONT:pcb=pcb.cut(zc(x,y,BOARD0-1,1.35,4))
x0,y0,x1,y1=brd.bounds;print('calc board',round(x1-x0,1),'x',round(y1-y0,1),'mm, area cm2',round(brd.area/100,1))
add('Board',pcb,PCB_C,(0,0,34));cq.exporters.export(cq.Workplane(obj=common.parts['Board']).faces('>Z').wires(),'Board.dxf')
for x,y in FRONT:tub=tub.union(zc(x,y,2,3.4,BOARD0-2).cut(metal)).cut(zc(x,y,BOARD0-9,1.0,10))
for i,(x,y) in enumerate(HOLES):
    add(f'Spacer{i}',ring(x,y,m0+MOD,2.6,1.35,GAP),AU,(0,0,30));add(f'ModuleBolt{i}',zc(x,y,BASE0+1.2,.98,BTOP-BASE0-1.2).union(zc(x,y,BTOP,2.2,1.6)),SS,(0,0,44))
for i,(x,y) in enumerate(STAND+FRONT):add(f'BoardBolt{i}',zc(x,y,BOARD0-5,.98,5+BT).union(zc(x,y,BTOP,2.2,1.6)),SS,(0,0,44))
def on(name,items,col):
    for x,y,w,d,h in items:assert brd.contains(rect(x-w/2,y-d/2,x+w/2,y+d/2)),(name,x,y)
    add(name,cq.Workplane(obj=cq.Compound.makeCompound([bb(x-w/2,x+w/2,y-d/2,y+d/2,BTOP,BTOP+h).val() for x,y,w,d,h in items])),col,(0,0,34))
on('Switch',[(*KEY,6.2,6.2,3.5)],SILVER)                                        # sealed switch, C&K KSC type
on('PowerChips',[(12,60,4,4,1),(20,54,5,6,1.2),(30,43,4,4,1),(42,41,4,4,1),(13,53,5,6,1.2),(60.5,5,3,3,1)],BLACK)
on('Coils',[(12.4,67.5,7,7,4.5),(36,44,7,7,4.5),(60.5,10,5,5,3)],'4b4f55')
on('Logic',[(30,-34,7,7,1),(44,-34,4,4,1),(20,-52,3,3,1),(62,-34,6,5,1.5),(49,-22,5,5,1)],BLACK)   # button/battery controller, audio, movement sensor
on('Plugs',[(-6.5,57,9,8,6),(-20.5,-46.5,6,5,2)],'e9e6dc')   # battery, left microphone
# --- Back strip: everything that is used from outside sits on the back edge of the board. USB-C with the SIM slot right below
# it, both under one rubber cover, and four lights behind a dark window. ---
UX,LX=-7,(5,8,11,14)                                  # middle of USB-C and SIM, places of the lights
on('Lights',[(x,73.4,1.6,1,.8) for x in LX],'ffffff')  # side-facing
UZ=BTOP+2.2;ub=brd.intersection(rect(UX-.1,0,UX+.1,99)).bounds[3]
PW,PZ,PH=16.4,45.3,10.6;FLOOR=R-1.8                    # half width, middle and height of the strip; bottom of its recess
def strip(g,y0,y1,x0=-99,x1=99):
    return b(0,(y0+y1)/2,PZ,2*(PW+g),y1-y0,PH+2*g).edges('|Y').fillet(PH/2+g-.02).intersect(bb(x0,x1,y0-1,y1+1,20,80))
def usb(g,y0,y1):return bb(UX-4.5-g,UX+4.5+g,y0,y1,UZ-1.6-g,UZ+1.6+g).edges('|Y').fillet(1.6+g-.05)
SIM=(UX-5.6,UX+5.6,R-2.2-14.35,R-2.2,BOARD0-1.25,BOARD0)       # JAE SF72 push-to-click nano SIM, 11.2 x 14.35 x 1.25, under the board
def sim(g,y0,y1):return bb(SIM[0]-g,SIM[1]+g,y0,y1,SIM[4]-g,SIM[5]+g)
tub=tub.cut(strip(0,FLOOR,R+5)).cut(usb(.15,60,R+5)).cut(usb(1.1,60,FLOOR-.4)).cut(sim(.3,60,R+5)).cut(cq.Workplane(obj=cq.Solid.makeSphere(9,cq.Vector(-PW-1.2,R+7.6,PZ),cq.Vector(0,0,1),-90,90,360)))   # small dish for a fingertip
collar=strip(-.7,FLOOR-.2,FLOOR+.8,-99,-.6).cut(strip(-1.3,FLOOR-1,FLOOR+2,-99,-1.2))                    # raised ring, the cover seals over it
tub=tub.union(collar)
for x in LX:tub=tub.cut(cq.Workplane('XZ',origin=(x,R+1,BTOP+.4)).circle(1.05).extrude(6))
add('UsbC',usb(0,ub-9,FLOOR+.4).cut(usb(-.35,R-7,R+1)).union(bb(UX-4.5,UX+4.5,ub-9,ub-1,BTOP,UZ)).union(bb(UX-3.3,UX+3.3,ub-1.1,FLOOR-.6,UZ-.35,UZ+.35)),SILVER,(0,0,34))
add('UsbSeal',usb(1.05,R-WALL+.05,FLOOR-.45).cut(usb(.05,50,R+3)),BLACK,(0,0,34))
add('SimSocket',sim(0,SIM[2],SIM[3]).cut(bb(UX-4.6,UX+4.6,SIM[2]+1.6,R,BOARD0-1.05,BOARD0-.2)),SILVER,(0,0,34))
add('SimCard',bb(UX-4.4,UX+4.4,FLOOR-.2-12.3,FLOOR-.2,BOARD0-1.0,BOARD0-.33),'f2c14e',(0,0,34))
add('SimSeal',bb(UX-7.4,UX+7.4,ub+.1,R-WALL-.05,40.9,BOARD0+.6).cut(sim(.05,50,R)),BLACK,(0,0,34))
# Rubber cover: soft silicone over a thin hard plate, so it stays flat. Its tongue lies under the light window and the four
# light pegs pass through it, so it cannot get lost.
core=strip(-1.2,FLOOR+1,FLOOR+1.6,-99,.2);tongue=strip(-.9,FLOOR+.05,FLOOR+.65,-.3,14.9)
for x in LX:tongue=tongue.cut(cq.Workplane('XZ',origin=(x,R+1,BTOP+.4)).circle(1.1).extrude(6))
cover=strip(-.12,FLOOR+.05,R+.25,-99,1.2).cut(strip(-.65,FLOOR-1,FLOOR+.82,-99,-.55).cut(strip(-1.35,FLOOR-2,FLOOR+2,-99,-1.25))).cut(usb(.05,60,FLOOR+.45)).cut(core)
cover=cover.union(tongue).union(usb(-.42,ub-.8,FLOOR+.5).cut(usb(-1.05,ub-2,FLOOR+.3)))    # hollow plug that goes into the USB-C socket
add('PortCover',cover,BLACK,(0,60,0));add('PortCoverPlate',core,SS,(0,60,0))
window=strip(-.12,FLOOR+.7,R,1.5,99)
for x in LX:window=window.union(cq.Workplane('XZ',origin=(x,FLOOR+.75,BTOP+.4)).circle(1.0).extrude(FLOOR+.75-ub-.2))
add('LightWindow',window,'1a1d22',(0,45,0))

# --- Key: a cap on a soft rubber seal in the lid presses the switch on the board. No loose button, plug or wires. ---
sw=BTOP+3.5
add('Key',zc(*KEY,H+2.2,7.9,5).union(zc(*KEY,sw+.15,2.6,H+2.4-sw)),SILVER,(0,0,84))
add('KeySeal',ring(*KEY,TOP-1.6,11,2.65,1.5),BLACK,(0,0,70))

# --- Battery seat, as in the prototype. ---
bx,by=P['PACK_X'],P['PACK_Y'];pk=(71,74.5,37.5);keepout=metal
tub=tub.union(b(bx,-10,6.2,64,3,8.4))
for y in (-25,-38):tub=tub.union(b(-53.5,y,6.2,46,3,8.4))        # carry the front of the plate
tub=tub.cut(metal)                                 # the front rib stops at the tripod plate
tub=tub.union(bb(STOP,STOP+3,by-pk[1]/2,39.7,2,26).intersect(outer)).cut(bb(STOP-.1,STOP+3.1,-11.3,37.8,2.8,PLATE0))
CLIP=2.4                                           # holders behind the battery, with room for its metal cover
clips=cq.Workplane(obj=cq.Compound.makeCompound([b(bx+x,by+pk[1]/2+CLIP,14,14.3,2.3,24).val() for x in (-24,24)]))
bp=bb(STOP+3.2,-7,-40.4,39.6,PLATE0,PLATE0+1.2).cut(clips).cut(bb(-18.7,0,37.75,50,0,20))
for y in (q for q in FINS if -9<q<35):bp=bp.union(bb(STOP+3.4,-9.5,y-FIN_T/2,y+FIN_T/2,4,PLATE0+.05).cut(plate(_m.buffer(3),0,PLATE0)))     # in the wind, along it, clear of the tripod plate
for x,y in FB:bp=bp.cut(zc(x,y,PLATE0-1,3.4,4))
add('BatteryPlate',bp,ALU,(0,0,40));print('calc battery plate g',round(common.parts['BatteryPlate'].Volume()*2.7e-3))
# Bent 1 mm aluminium over the battery: takes the heat from the top to the cold plate below. It ends before the battery's lead.
y_=by+pk[1]/2+.2;cover=bb(-78,-8.2,-39.3,y_+1,49.3,50.3).union(bb(-64,-9,y_,y_+1,PLATE0+1.3,50.3)).union(bb(-59,-26.6,y_,39.4,PLATE0+1.3,PLATE0+2.3))
add('BatteryCover',cover,ALU,(0,0,62));print('calc battery cover g',round(common.parts['BatteryCover'].Volume()*2.7e-3))
add('VentCover',plate(high.union(hw).buffer(-.05).intersection(rect(-120,-90,STOP-.1,90)).difference(near(5.1)),ROOF,1.5).intersect(skin(WALL+.05)),'e9e9e6',(0,0,30))
for x in (-24,24):tub=tub.union(b(bx+x,by+pk[1]/2+CLIP,14,14,2,24))

# --- Cables: every one is made to length. ---
lens={}
flat_=lambda g:[[list(map(float,p)) for p in q.exterior.coords] for q in getattr(g,'geoms',[g])]
def M(x,y,z,s):
    q=cq.Workplane(obj=cq.Vertex.makeVertex(x,y,z)).rotate((0,0,0),(1,0,0),TILT).rotate((0,0,0),(0,0,1),s*YAW).translate((s*EYE,EY,EZ))
    return np.array(q.val().toTuple())
for s,k in ((-1,'L'),(1,'R')):
    c=DEPTH+1.29+1.2;r=2.5;ax=M(1,0,0,s)-M(0,0,0,s)
    back=np.array([-s*sin(radians(YAW)),cos(radians(YAW)),0]);w0=np.array([s*EYE,EY,0])
    at=lambda d,z:w0+back*d+np.array([0,0,z])
    sock=EDGE+4.2
    st=[(M(0,c,12.6,s),ax),(M(0,c,16,s),ax)]+[(M(0,c+r-r*cos(radians(v)),16+r*sin(radians(v)),s),ax) for v in (45,90,135)]+[(at(25.6,50.6),ax),(at(28.6,47.6),ax),(at(sock-.6,BTOP+1.3),ax)]
    q,l=ribbon(st,15.5);lens['Camera cable '+k]=l;add('Cable'+k,q,CABLE,(0,0,40))
    ctr=at(sock+2.2,0)
    add('Socket'+k,b(0,0,BTOP+1.2,20,4.6,2.4).rotate((0,0,0),(0,0,1),s*YAW).translate((ctr[0],ctr[1],0)),BLACK,(0,0,34))
route={}
def wire(name,pts,r,col=CABLE):
    route[name]=pts;q,l=cable(pts,r);lens[name]=l;add(name,q,col,(0,0,30))
wire('LeadBattery',[(-70,by+pk[1]/2+.3,30),(-70,43,30),(-60,57,BTOP+3),(-11.2,57,BTOP+3)],2.2)
Z2=BTOP+3
# The fan plugs in under the board. Its lead leaves the wet pocket through a rubber grommet.
add('PlugFan',bb(0,6,66.5,71.5,BOARD0-4.5,BOARD0),'e9e6dc',(0,0,34));add('PlugMicR',bb(60,66,-62,-57,BOARD0-2,BOARD0),'e9e6dc',(0,0,34))
wire('LeadFan',[(16.3,58.7,14),(8,57,14),(1,54,14),(1,69,14),(3,69,18),(3,69,BOARD0-4.6)],1.1,'3b4650')
hole=cq.Workplane('XZ',origin=(1,64,14)).circle(2.3).extrude(5);tub=tub.cut(hole)
add('Grommet',cq.Workplane('XZ',origin=(1,64.2,14)).circle(2.25).circle(1.12).extrude(3.8),BLACK)
# Aerials: all on the free left side, away from the metal. 4G ones are bendable film (Taoglas FXUB63, 96 x 21).
film=skin(WALL+.1).cut(skin(WALL+.4))
add('Aerial4G1',film.intersect(bb(-120,-52,25,90,20.5,41)),'2a6f57')
add('Aerial4G2',film.intersect(bb(-120,-60,-39,22,20.5,41)),'2a6f57')
add('AerialWifi2',film.intersect(bb(-66,-21,40,90,41.5,48.5)),PCB_C)
wire('CoaxWifi1',[(29.4,59.2,41.2),(-30,58.6,41),(-44,72,42.5),(-44,R-WALL-1.3,44)],.6,'3b4650')
wire('CoaxWifi2',[(29.4,59.4,39.4),(-15,59.4,39.4),(-60,48,41),(-90,30,43),(-99.2,20,44)],.6,'3b4650')
wire('Coax4G1',[(50.6,-47.6,38.4),(50.6,-52,38.4),(9,-55.6,38.4),(-1,-55.6,38.4),(-12,-48,38.4),(-30,-46.5,38.4),(-80.5,-45,38.4),(-81,-5,37),(-95,12,35.5),(-98.6,27.5,35)],.6,'3b4650')
wire('Coax4G2',[(48.6,-47.6,37.4),(48.6,-51.2,37),(9,-55.6,36.8),(-1,-55.6,36.8),(-12,-48,36.8),(-30,-46.5,36.8),(-80.5,-45,36.8),(-96,-24,28)],.6,'3b4650')
wire('LeadMicR',[(60.6,-70,31),(63,-60.5,37),(63,-59.5,BOARD0-2.8)],.7)
wire('LeadMicL',[(-60.6,-70,31),(-60.5,-49,40),(-44,-46.6,Z2),(-24.3,-46.5,Z2-1.8)],.7)
# Foam with a foil face under the lid keeps the heat of the sun away from battery and board.
foam=section(WALL,50).buffer(-8.6).difference(near(9)).difference(Point(KEY).buffer(14)).difference(turn(rect(-24,-60,24,40))).difference(affinity.scale(turn(rect(-24,-60,24,40)),-1,1,origin=(0,0)))
foam=max(getattr(foam,'geoms',[foam]),key=lambda g:g.area)
add('LidFoam',plate(soften(foam,2),TOP-4.2,4.1).cut(cq.Workplane(obj=old['Lid'])).cut(plate(rim.buffer(.2),40,30)),'c9ccd0',(0,0,60))
for k in ('LeadBattery','CoaxWifi1','CoaxWifi2','Coax4G1','Coax4G2'):     # notches where they pass the battery wall
    q=cable(route[k],1.0+(1.3 if k=='LeadBattery' else 0))[0];tub=tub.cut(q.intersect(plate(rim.buffer(.3),3,TOP-3)))
add('Tub',tub,WHITE,printed=True)
json.dump({'cables_mm':{k:round(v) for k,v in lens.items()},'BASE0':BASE0,'BASE':BASE,'FIN0':FIN0,'FINS':FINS,'FIN_T':FIN_T,'FILL':[[flat_(g),z0,z1] for g,z0,z1 in ((rim.buffer(.8),2,H+6),(chw.buffer(.4),2,PLATE0),(hw.buffer(.4),2,ROOF),(high.union(hw),ROOF,ROOF+1.5),(rect(STOP-.6,-13.2,STOP+3.6,39.7),PLATE0,26))],'GATE':[-9,-1,5.2,36.8,3,PLATE0-.4],'MODULE':(MX,MY),'POCKET':P['POCKET'],'TALL':TALL,'FIN1':FIN1,'BOARD0':BOARD0,'BTOP':BTOP,'SLOTS':SLOTS,'SL':SL,'LEFT':LEFT,'BACK':BACK,'FULL':flat_(full),'H':H,'W':W,'R':R,'KEY':KEY,'FAN':(FAN_X,FAN_Y,FAN_Z,FAN_R),'board_mm':(x1-x0,y1-y0),'board_cm2':brd.area/100,'heatsink_g':common.parts['Heatsink'].Volume()*2.7e-3},open('parameters.json','w'),indent=1)
if '--quick' in sys.argv:      # parts only, for a fast look while designing
    Path('brep').mkdir(exist_ok=True)
    for k,v in common.parts.items():v.exportBrep(f'brep/{k}.brep')
    json.dump({'colors':common.colors,'motion':common.motion},open('materials.json','w'))
    print('tub pieces',[round(t.Volume()/1000,2) for t in tub.solids().vals()])
else:finish()
