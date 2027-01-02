"""Slim ARC: battery beside the board instead of under it. Air comes in through thin slits hidden under the
bottom edge at both back corners, goes behind the board, forward over the chip, down the front edge of the board, back past the SSD and
out through the one floor fan. The sides have no openings. All mm.

Vented and splash-shielded, not sealed. Based on arc_proto/model.py.
Assumed design geometry unless attributed in README or arc_proto/PARTS."""
import math
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parent/'arc_proto')]
import cadquery as cq, numpy as np
import common
from common import add,finish,word
from math import *
from shapely.geometry import LineString
from shapely.ops import substring
from scipy.interpolate import CubicSpline,PchipInterpolator

# DXF 2310, top viewed from above. Heights and z offsets TODO: measure
PCB=(110,80,1.6); BX=77.3; BY=-52.7; Z=37.2; DIE_H=3.4  # board turned 90 degrees, camera sockets forward, Ethernet edge inward
HOLES=[(3,3),(107,3),(3,57),(107,57)]; HOLE_R=1.6
RJ_H=14; USB_H=16; HDMI_H=14; DC_H=11; C_H=4; FPC_H=3; DRIVE_H=5; CARD_H=5
# TODO: measure on purchased parts, including insulating jacket and cable breakout
PACK=(71,74.5,37.5); PACK_Z=11.6
# FriendlyElec CAM415, from the maker's STEP file and drawing: board, hole pitch, lens front to board, connector.
CAM=(32,32,1.29); CAM_PITCH=28; DEPTH=23.3; FLAT_T=.3; BEND=5
PORT_Z=19.85; THREAD_R=3.175
ANT=(35,.4,11)   # Molex 204281 stick-on aerial, 35 x 11 x 0.1 plus glue, 200 mm lead
BUTTON=(9,2,7.9,37)   # SparkFun 16 mm latching, white ring (about 36 long with head and pins, fits; so does Adafruit 917): head radius and height, body radius, depth below the lid with its terminals
# Assumed machining and moulding choices
S=1.20; W=86*S; N=99; R=63*S+11; H=55.0; WALL=2.8; POCKET=2.0  # plastic lid: 5 mm rim, 3 mm skin
CORD=1.8; WIDTH=2.0; CRUSH=1/3; GD=CORD*(1-CRUSH); TILT=25; YAW=44
from window import FRONT,LAND,RECESS,PUPIL_R
BASELINE=75
if __name__=="__main__" and len(sys.argv)>1:
    BASELINE=float(sys.argv[1])
GLASS=34.8
NOSE=140
ROLL=7
SIDE=tan(radians(YAW))
NY=cos(radians(YAW))*cos(radians(TILT))
SLOPE=tan(radians(TILT))/cos(radians(YAW))
EYE=BASELINE/2
EZ=28.2
EY=-NOSE+EYE*SIDE+FRONT/NY
UP=(0,0,84)
# Fan body and 50 mm hole pitch from the Sunon 60x60x15 drawing. The rest are design choices.
FAN=(60,15); FAN_PITCH=50; FAN_X=44.4; FAN_Y=20.4; FAN_Z=6.0; FAN_R=28.5
PACK_X=-42.8; PACK_Y=-2.3       # left of the board, 34 mm of plug and wiring space behind
MOUNT_X=0.0; MOUNT_Y=-18.0     # tripod thread: the middle of the underside, about 5 mm from the balance point (balance.py)
FOOT_R=20.0                     # round steel plate, so it always looks straight; clear of the outlet
MIC_U=29.0                      # microphone distance from the lens axis, outboard
MIC=(4.0,1.6)                   # Soberton EM4015LW, waterproof (IP67): diameter, height. One, on the left: the fan is on the right
SLIDE=(38,50)                   # flat landing kept free for the quick-release plate (common 38 x 50 mm size)
SLIT=(3.9,4.5,-14,32,65,4.5)     # air intake: thin slits under the bottom edge at both back corners. Distance in from the outside, width, front end (y), back end (x), pitch and bridge between them
KEY_Y=-62.0  # button: centred, with the full 37 mm depth free under the lid, ahead of the board
GAP=.25; FRONT_T=1.0; FRONT_P=1.2   # colour pieces: play around each printed piece, thickness of the black front
WHITE='edf0ef'; BLACK='121921'; SILVER='c7cdd2'; ORANGE='f28c28'; PCB_C='165342'; SS='56606c'; AU='c28c43'
def b(x,y,z,w,d,h,r=0):
    q=cq.Workplane().box(w,d,h)
    if r:q=q.edges('|Z').fillet(r)
    return q.translate((x,y,z))
def zc(x,y,z,r,h):
    return cq.Workplane(origin=(x,y,z)).circle(r).extrude(h)
def yc(x,y,z,r,h):
    return zc(x,z,-y-h,r,h).rotate((0,0,0),(1,0,0),90)
def cable(pts,r):
    """Round cable along straight runs with rounded corners."""
    V=[cq.Vector(*q) for q in pts]
    q=[cq.Solid.makeCylinder(r,(b_-a).Length,a,b_-a) for a,b_ in zip(V,V[1:])]+[cq.Solid.makeSphere(r,v,cq.Vector(0,0,1),-90,90,360) for v in V[1:-1]]
    return cq.Workplane(obj=q[0].fuse(*q[1:]))
def ribbon(stations,w=16,t=.3):
    """Flat camera cable. Each station: centre point and the direction across the ribbon."""
    P=[np.array(q[0],float) for q in stations];A=[np.array(q[1],float) for q in stations];out=[]
    A=[v/np.linalg.norm(v) for v in A]
    for p,q,u,v in zip(P,P[1:],A,A[1:]):
        n=np.cross(q-p,u+v);n*=t/2/np.linalg.norm(n)
        c=[p-u*w/2-n,p+u*w/2-n,p+u*w/2+n,p-u*w/2+n];d=[q-v*w/2-n,q+v*w/2-n,q+v*w/2+n,q-v*w/2+n]
        f=[c[::-1],d]+[[c[i],c[(i+1)%4],d[(i+1)%4],d[i]] for i in range(4)]
        tri=[[k[0],k[1],k[2]] for k in f]+[[k[0],k[2],k[3]] for k in f]
        out.append(cq.Solid.makeSolid(cq.Shell.makeShell([cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*x) for x in k],close=True)) for k in tri])))
    return cq.Workplane(obj=cq.Compound.makeCompound(out)),sum(np.linalg.norm(q-p) for p,q in zip(P,P[1:]))
def soft(stations):
    """Smooth curve through cable stations, two steps between each pair."""
    p=np.array([q[0] for q in stations],float);u=np.array([np.array(q[1],float)/np.linalg.norm(q[1]) for q in stations])
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1)**.7)];T=np.sort(np.r_[t,(t[1:]+t[:-1])/2])
    return list(zip(CubicSpline(t,p)(T),PchipInterpolator(t,u)(T)))
def ring(x,y,z,o,i,h):
    return zc(x,y,z,o,h).cut(zc(x,y,z-.5,i,h+1))
def ry(y,o,i,h):
    return yc(0,y,0,o,h).cut(yc(0,y-.5,0,i,h+1))
from shell import profile,body
LEDGE=4.0; TOP=H+5; EDGE=10; OPEN=10.0; GROOVE=(7.1,2.4); POST=5.7
# TOP, EDGE: body and lid are cut from one shape with one round edge, so no ledge shows where they meet. OPEN: rim width, so every part drops in from above.
# GROOVE: inset and depth, with a soft cord pressed by a tongue on the lid. POST: screw distance from the floor edge.
_n=NOSE+(H-EZ)*SLOPE-5.5   # the lean makes the rounded front edge 5.5 mm deeper, so the lid starts further back
def plan(d,z,h):
    """Top outline moved inward by d mm."""
    return profile(d,z,h,_n,W,R,radians(YAW))
def band(d,t,z,h):
    return plan(d,z,h).cut(plan(d+t,z-.5,h+1))
def whole(d=0):
    return body(d,W,R,TOP,NOSE,EZ,SLOPE,NY,EDGE,SIDE)
def skin(d):
    # Near the outside: the shared shape, cut at the joint. The inside of the wall keeps its own closed top, which becomes the rim.
    return whole(d).cut(b(0,0,H+50,500,500,100)) if d<WALL-.5 else body(d,W,R,H,NOSE,EZ,SLOPE,NY,ROLL,SIDE)
outer=skin(0)
tub=outer.cut(skin(WALL)).cut(plan(OPEN,H-LEDGE,LEDGE+1))
tub=tub.union(band(4.9,OPEN-4.9,H-LEDGE,LEDGE).intersect(outer)).cut(band(GROOVE[0],WIDTH,H-GROOVE[1],4))
add('Cord',band(GROOVE[0]+.05,WIDTH-.1,H-GROOVE[1],GD),BLACK,(0,0,58))
from shapely.geometry import Point,Polygon
def path(w):
    return LineString([(p.x,p.y) for p in (w.positionAt(i/1500) for i in range(1501))])
wire=outer.faces('<Z').val().outerWire()
floor=Polygon(path(wire))
wire=wire.offset2D(-POST)[0]
route=path(wire)
aim=[(23,70),(84,50),(90.5,-14),(51.5,-59.3),(0,-101),(-51.5,-59.3),(-90.5,-14),(-84,50),(-23,70)]
dist=sorted(route.project(Point(p)) for p in aim)
centers=[route.interpolate(t).coords[0] for t in dist]
span=max(y-x for x,y in zip(dist,dist[1:]+[dist[0]+route.length]))
groove=path(plan(GROOVE[0]+WIDTH,0,1).faces('>Z').val().outerWire())
gap=min(groove.distance(Point(p)) for p in centers)
print('calc screws',len(centers),'max arc pitch',span,'min screw hole to groove',gap-1.7)
print('calc minimum floor land',min(floor.boundary.distance(Point(p)) for p in centers)-3.2)
assert gap-2.2>=1.2 and span<=74 and all(floor.contains(Point(p).buffer(3.2)) for p in centers)
lid=whole().intersect(b(0,0,H+50,500,500,100)).union(band(GROOVE[0]+.4,1.2,H-GROOVE[1]+GD,2))
pocket=plan(OPEN+1.5,H-1,POCKET+1)
for x,y in centers:pocket=pocket.cut(zc(x,y,H-2,7,9))
lid=lid.cut(pocket)
tc=[];lc=[];boss=[]
for i,(x,y) in enumerate(centers):
    boss.append(zc(x,y,0,5,H).val());print('calc post',i,round(x,1),round(y,1))
    tc.append(zc(x,y,-1,1.7,84).union(zc(x,y,-1,3.2,9)).val())
    lc.append(zc(x,y,H-1,2.0,4.4).val())      # 4.0 hole for a bought M3 x 3.0 short insert (CNC Kitchen, 4.6 knurl)
    add('Stud'+str(i),ring(x,y,H,2.0,1.55,3),AU,UP)
    add('Bolt'+str(i),zc(x,y,8,1.5,50).union(zc(x,y,5.1,2.75,2.9).cut(zc(x,y,5,1.25,1.4))),SS,(0,0,-98))
_o=list(max(getattr(floor.buffer(-2),'geoms',[floor.buffer(-2)]),key=lambda g:g.area).simplify(.02).exterior.coords)[:-1]
tub=tub.union(cq.Workplane(obj=cq.Compound.makeCompound(boss)).intersect(outer)).cut(cq.Compound.makeCompound(tc))
lid=lid.cut(cq.Compound.makeCompound(lc)).cut(zc(0,KEY_Y,H,8.1,9))   # EAO cut-out: 16 +0.3/+0.1
for s_ in (-1,1):   # 1.7 mm of extra height where each camera cable bends over
    lid=lid.cut(b(0,18.5,H+POCKET+.6,21,16,2.2).rotate((0,0,0),(0,0,1),s_*YAW).translate((s_*EYE,EY,0)))
print('Lid',flush=True)
# FriendlyElec T6HS heatsink, screwed to the board. Outline traced from the maker's photo (T6HS_03.jpg), scaled on the
# board holes, about 0.5 mm accurate. Its height and base are estimated from T6HS_01.jpg: TODO: measure.
top_in=H+POCKET; pad=.5; low=Z+PCB[2]+DIE_H+pad
HS_H,HS_BASE=8.0,2.2
HS=[(5.7,6.6),(59.9,6.6),(59.9,15.0),(76.3,15.0),(76.3,44.1),(69.1,44.1),(69.1,58.8),(12.0,58.8),(12.0,27.9),(5.7,27.9)]
HS_SCREWS=[(66.2,31.8),(16.3,41.6)]
FIN_T=1.1; FIN_V=[7.15,10.0,12.9,20.3,23.2,26.1,29.0,31.9,34.8,37.7,40.6,43.5,52.0,54.9,58.2]   # fins run along the board, front to back
FINS=sorted(BX-v for v in FIN_V); FIN_LOW=low+HS_BASE
hs_=lambda z,h:cq.Workplane(origin=(0,0,z)).polyline(HS).close().extrude(h)
comb=cq.Compound.makeCompound([b(41,v,low+4,90,FIN_T,HS_H).val() for v in FIN_V]+[b(41,v,low+4,90,4.2,HS_H).val() for v in (16.6,47.9)])
sink=hs_(low,HS_BASE).union(hs_(low,HS_H).intersect(cq.Workplane(obj=comb)))
for u in (70.4,50.2,39.9,29.5,19.6):sink=sink.cut(b(u,33,low+HS_BASE+5,1.8,70,10))
for u,v in HS_SCREWS:sink=sink.cut(zc(u,v,low+HS_BASE,3.6,10)).cut(zc(u,v,low-1,1.6,10))
pl=lambda q:q.rotate((0,0,0),(0,0,1),90).translate((BX,BY,0))
add('Heatsink',pl(sink),SILVER,(0,0,46))
for i,(u,v) in enumerate(HS_SCREWS):add('SinkBolt'+str(i),pl(zc(u,v,Z+1.7,1.4,low-Z+1).union(zc(u,v,low+HS_BASE,2.8,4))),SS,(0,0,58))
add('GapPad',pl(b(41.26,36.74,low-pad/2,32,32,pad)),'91babc',(0,0,39))
# Thin ribs keep the plastic lid flat. They run along the air, which crosses the battery and then turns forward.
rib=[b(-46,y,top_in-.8,76,1.8,2.6).val() for y in (-26,3,32)]+[b(x,-8,top_in-.8,1.8,84,2.6).val() for x in (25,42,59)]
lid=lid.union(cq.Workplane(obj=cq.Compound.makeCompound(rib)))
# Logo: the word HAUK, four black printed letters, each 1 mm deep in its own pocket.
def thick(grow,z,h):
    out=[]
    for q in word(0,8,H+5,74).solids().vals():
        f=cq.Workplane(obj=q).faces('<Z').val()
        o=max(f.outerWire().offset2D(grow),key=lambda w:cq.Face.makeFromWires(w).Area()) if grow else f.outerWire()
        i=[max(w.offset2D(-grow),key=lambda w:cq.Face.makeFromWires(w).Area()) if grow else w for w in f.innerWires()]
        out.append(cq.Workplane(obj=cq.Solid.extrudeLinear(o,i,cq.Vector(0,0,h))).translate((0,0,z-H-5)))
    q=out[0]
    for k in out[1:]:q=q.union(k)
    return q
lid=lid.cut(thick(.2,H+3.9,2))
add('Brand',thick(0,H+4,1),BLACK,UP,printed=True)
add('Lid',lid,WHITE,UP,printed=True)
cq.exporters.export(lid,'Lid.step')
print('calc lid volume cm3',round(lid.val().Volume()/1000,1),'heatsink top',low+HS_H,'lid underside',top_in)
# PCB keepouts
def place(q):
    return q.rotate((0,0,0),(0,0,1),90).translate((BX,BY,0))
pcb=b(55,40,Z+.8,*PCB,3);SPACERS=[]
for i,(u,v) in enumerate(HOLES):
    x,y=BX-v,BY+u
    pcb=pcb.cut(zc(u,v,Z-1,HOLE_R,4))
    # Solid offset-shoulder studs leave the PCB hole centres unchanged.
    # Stock M2.5 cap screws (an M3 head would touch the 40-pin plug): 8 long straight into the post, 16 long at the two holes next to a slot, where the top 8 mm of the post is narrower.
    near_slot=i in (0,3)
    level=Z-8 if near_slot else Z
    tub=tub.union(zc(x,y,2,3.6,level-2).intersect(outer))
    if u<50:tub=tub.union(b(x,y+6,level/2-2,2.6,12,level-8))
    tub=tub.cut(zc(x,y,level-7,1.05,9))
    fast=zc(u,v,Z+1.6-(16 if near_slot else 8),1.0,16 if near_slot else 8).union(zc(u,v,Z+1.6,2.25,2.5))
    if near_slot:
        sign=1 if i==0 else -1
        flat=b(u,v+sign*6.6,level+4,10,10,10)
        SPACERS.append(place(zc(u,v,level-.2,3.1,8.2).cut(zc(u,v,level-1,1.4,10)).cut(flat)))
    add('BoardBolt'+str(i),place(fast),SS,(0,0,53))
add('T6',place(pcb),PCB_C,(0,0,32))
def top(name,x,y,w,d,h):
    add(name,place(b(x,y,Z+1.6+h/2,w,d,h)),BLACK if name=='RK' else SS,(0,0,32))
top('RK',41.26,36.74,32.52,32.52,DIE_H)
for i,x in enumerate((19.23,36.74)):top('LAN'+str(i),x,71.975,15.9,21.31,RJ_H)
for i,x in enumerate((51.21,62.59,73.99)):top('HDMI'+str(i),x,71,7.7,23.4,HDMI_H)
top('USB2',88.47,74,13.1,17.4,USB_H)
top('USB3',68.28,7.32,13.2,14.4,USB_H)
top('DC',102.34,76.35,10,12.7,DC_H)
top('TypeC',85.27,4.02,8.94,7.9,C_H)
top('SD',103.27,44,13.21,11.91,3)
for i,x in enumerate((3.5,9.2)):top('CSI'+str(i),x,39.7,3.4,20.6,FPC_H)
USE_SSD=False     # the camera records to the board's own 64 GB; True puts the SSD and its cooler back
for name,x,y,l,h in [('SSD',45.55,18.1,80,DRIVE_H),('Wifi',89.25,42.8,30,CARD_H)]:
    if name!='SSD' or USE_SSD:add(name,place(b(x,y,Z-h/2,l,22,h)),PCB_C,(0,0,30))
    add(name+'Slot',place(b(x+(-l/2 if l==80 else l/2),y,Z-2,5,21,4).cut(b(x,y,Z-h/2,l,22,h))),BLACK,(0,0,30))
# Akasa A-M2HS01-BK, 71 x 22 x 6.4 mm, sticks on. Its fin shape is not published: base 2 mm and six fins are assumed.
SSDFINS=[51.2,54.1,57.0,60.7,64.4,67.3] if USE_SSD else []
if USE_SSD:add('NVMeSink',place(cq.Workplane(obj=cq.Compound.makeCompound([b(45.5,18.1,Z-DRIVE_H-1,71,22,2).val()])).union(cq.Workplane(obj=cq.Compound.makeCompound([b(45.5,BX-x,Z-DRIVE_H-4,71,1.2,4.8).val() for x in SSDFINS])))),BLACK,(0,0,30))
# 40-pin header with a ribbon-cable (IDC) plug: a row of loose jumper plugs would be too tall for the lid.
top('GPIO',31.3,2.95,50.8,5.1,8.5)
add('GpioPlug',place(b(31.3,2.95,Z+1.6+2.6+5.5,51,6.6,11).cut(b(31.3,2.95,Z+1.6+4.5,50.9,5.2,8.2))),BLACK,(0,0,46))
# Straight moulded 5.5 x 2.1 mm plug: room kept for an 11 mm body, 45 mm long with its strain relief.
add('DCPlug',place(yc(102.34,82.8,Z+1.6+DC_H/2,5.4,45)),BLACK,(-20,0,32))
# Duct under the board, foam-sealed to it on three sides. The front stays open to the whole nose:
# an 11 mm slot there cost half of the fan's pressure.
DL,DR,DB,DF=BX-78.4,BX-1.6,BY+109,BY
def wall(x,y,w,d,top):return b(x,y,(2+top)/2,w,d,top-2)
low_=Z-3
duct=wall(DL,(DB+BY)/2,2,DB-BY+2,low_).union(wall(DR,(DB+BY)/2,2,DB-BY+2,low_)).union(wall((DL+DR)/2,DB,DR-DL+2,2,low_))
foam=b(DL,(DB+BY)/2+1.05,Z-1.5,2,DB-BY-.1,3).union(b(DR,(DB+BY)/2+1.05,Z-1.5,2,DB-BY-.1,3)).union(b((DL+DR)/2,DB,Z-1.5,DR-DL+2,2,3))
# The back left corner of the duct steps 2.7 mm to the right: the charging board stands there, so its USB-C port is in the middle of the back.
step=lambda z,h:b(2.9,(23.4+DB+1)/2,z,2,DB+1-23.4,h).union(b(-.15,24.4,z,8.1,2,h))
gone=b(-1.1,(24+DB+2)/2,20,3.4,DB+2-24,60)
duct=duct.cut(gone).union(step((2+low_)/2,low_-2));foam=foam.cut(gone).union(step(Z-1.5,3))
for i,(u,v) in enumerate(HOLES):foam=foam.cut(zc(BX-v,BY+u,Z-12,4.2,14))
for k in [q for q in ('SSD','Wifi','SSDSlot','WifiSlot','NVMeSink') if q in common.parts]:
    bb=common.parts[k].BoundingBox();foam=foam.cut(b((bb.xmin+bb.xmax)/2,(bb.ymin+bb.ymax)/2,Z-5,bb.xlen+.6,bb.ylen+.6,14))
tub=tub.union(duct.intersect(outer))
for i,(u,v) in enumerate(HOLES):   # reopen the board screw holes and shoulders where duct walls cross them
    level=Z-8 if i in (0,3) else Z
    tub=tub.cut(zc(BX-v,BY+u,level-7,1.05,9)).cut(zc(BX-v,BY+u,level,3.4,12))
for q in SPACERS:tub=tub.union(q)
# Bought brass 1/4"-20 insert (ruthex, 12.7 long, 8.7 knurl, 8.0 hole), melted or glued in from inside. A 0.8 mm ledge below it means the
# tripod screw can only pull it tighter, and the thread starts right at the surface.
foot=zc(MOUNT_X,MOUNT_Y,.8,4,20).union(zc(MOUNT_X,MOUNT_Y,-1,3.4,3));FOOT_SPACE=foot
tub=tub.union(zc(MOUNT_X,MOUNT_Y,0,FOOT_R+1.8,7.2).union(zc(MOUNT_X,MOUNT_Y,0,15.3,10.6)).cut(b(FAN_X,FAN_Y,FAN_Z+9.7,60.2,60.2,20)).union(zc(MOUNT_X,MOUNT_Y,0,7.5,14).intersect(b(MOUNT_X+3.2,MOUNT_Y,7,20,20,20)))).cut(foot)
tub=tub.union(b(-7,-40,3.6,12,5,7.2))      # joins the plate round the thread to the air wall in front: a 1 mm gap there was the weak spot
# The duct wall crosses right over this hole. Slot in it, so the thread and the soldering iron get in from above; tape over it afterwards.
tub=tub.cut(b(DL,MOUNT_Y,25,2.6,10,22))
add('Foot',ring(MOUNT_X,MOUNT_Y,.8,3.98,THREAD_R,12.7),AU,(0,0,-34))
add('Battery',b(PACK_X,PACK_Y,PACK_Z+PACK[2]/2,*PACK,3),'26394b',(0,0,12))
print('calc battery gap to lid',top_in-PACK_Z-PACK[2])
for x in (-66,-22):
    for y in (-13,20):tub=tub.union(b(x,y,6.4,14,3,8.8))      # rests under the pack, thin so air can pass under it
for s_,h in ((-1,24),(1,24)):
    side=b(PACK_X+s_*(PACK[0]/2+(2.1 if s_<0 else 1.7)),PACK_Y,2+h/2,3 if s_<0 else 2,PACK[1],h)
    for y in (-24,-2,20):side=side.cut(b(PACK_X+s_*37.6,y,7.2,9,18,8.8))     # fresh air from under the pack also rises along its sides
    tub=tub.union(side)
for s_ in (-1,1):
    for x in (-24,24):
        tub=tub.union(b(PACK_X+x,PACK_Y+s_*(PACK[1]/2+1.6),14,14,2,24))
for s_ in (-1,1):add('Aerial'+str(s_),b(s_*(W-WALL-ANT[1]/2-.15),5.5,42.6,ANT[1],ANT[0],ANT[2]),PCB_C)
# USB-C charging board: IP2368, 4 cells, 48 x 33.9 mm. Part sizes from the seller's pictures. It stands upright behind the duct with its own USB-C
# port against the back wall, so nothing sticks out. It drops in from above before the main board, which then covers it.
RI=R-WALL                       # inner face of the back wall
PX=-1.6;PY=RI-1;PZ=PORT_Z      # face of the board that carries the port, end with the port, middle
add('ChargeBoard',b(PX-.8,PY-24,PZ,1.6,48,33.9).union(cq.Workplane('XZ',origin=(PX+1.6,PY+1,PZ)).slot2D(9,3.2,90).extrude(8.4)).union(b(PX+.8,PY-26,PZ,1.6,26,22))
    .union(b(PX-5.2,PY-22,PZ+6,7.2,14.5,14.5)).union(b(PX-5.7,PY-9,PZ+4,8.2,8.2,11)).union(b(PX-5.7,PY-35,PZ-4,8.2,8.2,11))
    .cut(cq.Workplane('XZ',origin=(0,PY+1.1,PZ)).slot2D(8.5,2.7,90).extrude(7.6)),PCB_C)
# Port: 1 mm of wall in front of the board, and outside it a shallow recess for the body of a charging cable and for the rubber plug.
def pill(y,w,h,d):return cq.Workplane('XZ',origin=(0,y,PZ)).slot2D(h,w,90).extrude(d)
tub=tub.cut(pill(R+1,3.8,9.7,6)).cut(pill(R+1,8,14.2,3))
add('Cap',pill(R-.2,7.6,13.8,1.7).union(pill(R-1.8,2.3,8,6)),BLACK,(0,40,0))
tub=tub.cut(b(PX-.8,PY-3.8,PZ,2,8,34.3))      # the lower corner of the board stands in a small notch in the round inner edge
def hold(x0,x1,y0,y1,z0,z1):return b((x0+x1)/2,(y0+y1)/2,(z0+z1)/2,x1-x0,y1-y0,z1-z0)
G_=.2                           # room on each side of the board
# The rim of the lid reaches 7.4 mm over the board: it goes down 7.6 mm further forward and slides back. Then a printed block drops in behind it.
# The block leans on the duct corner, takes the push of the cable, and the main board above keeps it down.
tub=tub.union(hold(-5,PX-1.6-G_,PY-48,PY-47,2,25)).union(hold(PX+G_,.8,PY-49.5,PY-47,2,34))
tub=tub.union(hold(-5.6,PX-1.6-G_,PY-4,RI+.5,2,35)).union(hold(PX+G_,.8,PY-4,RI+.5,2,PZ-6))
add('PortBlock',hold(-3.2,PX,25.6,PY-48.2,3,36.7),WHITE,(0,0,60),printed=True)
# Power parts behind the battery. Every one is a bought part, see PARTS.md.
BAY=PACK_Y+PACK[1]/2     # back face of the battery
add('ThermalCut',b(-30,BAY+2,40,14.5,3.6,8),SS)                                  # 60 C cut-out strapped to the pack
add('Fuse',b(-49,56.2,26.5,24,17,22,3).union(yc(0,0,0,4.5,56).rotate((0,0,0),(0,0,1),90).translate((-21,56.2,22))),BLACK)   # in-line blade fuse holder
# WAGO 221 lever connectors: no soldering, and they open again. 18.6 deep, 8.4 thick; 13.1, 18.7 or 30 wide for 2, 3 or 5 wires.
for n_,c_ in (('Ground1',(-58.1,47.3,7.1,30,18.6,8.4)),('Ground2',(-50.5,42.3,23.8,30,8.4,18.6)),('Live',(-25.6,42.3,23.8,18.7,8.4,18.6)),('Switched',(-67,50,42,18.7,18.6,8.4)),
              ('Twelve',(-67,50,50.6,18.7,18.6,8.4)),('Pack',(-72.5,42.3,23.8,13.1,8.4,18.6)),('AfterFuse',(-46.5,70,38,13.1,8.4,18.6))):add('Splice'+n_,b(*c_),'d9822b')
for x,y in ((-39.5,44.2),(-26.3,57.4)):tub=tub.union(zc(x,y,2,2.4,3.9)).cut(zc(x,y,2.6,.8,6))
add('Converter',b(-32.9,50.8,6.5,17.8,17.8,1).union(b(-32.9,50.8,9.9,13,13,5.8)),PCB_C)   # left out of the first build: room for Pololu 2834
add('PowerSwitch',b(-14.5,47.5,5.2,15.2,17.8,3.1),PCB_C)                         # left out of the first build: room for Pololu 2809
add('MicPlug',b(11.2,-48.6,Z+1.6+4.4,6,8,8.8),WHITE)                               # the board's own 2-pin microphone socket with its plug
WZ=52.7
for name,pts,rad in [
    ('WireBattery',[(-70,BAY+1.3,31),(-70,37,35),(-72,40,35.8),(-72,42.3,34.4)],1.2),
    ('WireCharge',[(PX-3.2,PY-45.5,PZ+14.2),(-6,40.4,35.6),(-12,41,36.4),(-18,41.4,36.6),(-22,42.3,36.5),(-22,42.3,34)],1.4),
    ('WireBoard',[(-50.6,49.6,44.3),(-54,49.6,44.3),(-54,63,44.3),(-60,63,42.5),(-60,60,42.5)],1.3),
    ('WireFan',[(14.2,50.2,14.5),(10,50.2,14.5),(10,60.5,14.5),(10,61,20),(10,61,52),(4,61,52),(-54,57,52),(-54,63,52),(-60,63,51.2),(-60,60,51.2)],.8),
    ('WireButton',[(-2,KEY_Y,14.6),(-2,KEY_Y,13),(-6.5,-59,13),(-10,-53,16),(-14,-48.6,22),(-53,-48.6,22),(-56,-45,28),(-56,-45,WZ),(-56,37,WZ),(-54.5,42.3,46),(-54.5,42.3,33.8)],1.5),
    ('WireOff',[(78.7,-8,46.5),(80,-8,46.5),(80,34,46.5),(74,42,46.5),(74,58.4,49.5),(12,58.4,49.5),(-4,58,49.5),(-13.6,57.4,45),(-14.4,56.4,36),(-14.4,50,28),(-14.4,48.5,14),(-14.4,47,7.8)],.9),
    ('WirePress',[(78.5,-24,46),(84,-24,46),(84,-46,46),(80.5,-49.2,50),(18,-49.2,51),(15.5,-55,48),(12,-56,28),(8,-58,13.6),(3,-61,13.6),(3,-61,14.6)],.7),
    ('WireMic',[(-63,-68,30),(-62.5,-55,40),(-44,-49.2,49.5),(6,-49.2,49.5),(11.2,-48.8,49.5),(11.2,-48.6,47.8)],.7),
    ('CoaxR',[(46,31,30.5),(75.7,31,29),(83.4,30,29),(83.4,30,45),(97.4,14,45.8)],.6),
    ('CoaxL',[(22,36,30.5),(4,18,28.4),(-1.1,18,28),(-5.7,19,28.2),(-5.7,33,28.6),(-6.2,36.8,29),(-12,37,31),(-12,38,50.3),(-78,8,50.3),(-90,9,47),(-97.4,8,45.8)],.6)]:
    add(name,cable(pts,rad),ORANGE if rad>2 else '7d8a96',(0,0,20))
DUCT_HOLES=[(75.7,31,29),(-1.1,18,28)]
tub=tub.cut(yc(10,DB-4,14.5,2.2,8))     # fan wire, through the back of the duct
for x,y,z in DUCT_HOLES:   # cable holes through the duct wall, closed with a dab of silicone
    tub=tub.cut(yc(0,-4,0,2.2 if z<20 else 1.6,8).rotate((0,0,0),(0,0,1),90).translate((x,y,z)))
    if z>20:tub=tub.cut(b(x,y,z+5,8,3.2,10))      # aerials: open at the top, so the cable drops in with its plug already on the Wi-Fi card
# Real sealed button through the lid: EAO 82-4151 (16 mm, IP67), nut inside. The light ring is on when the camera is on.
kr,kh,kb,kd=BUTTON;kt=H+5
add('Key',zc(0,KEY_Y,kt,kr,kh).cut(ring(0,KEY_Y,kt+kh-.3,7,6.2,1)).union(zc(0,KEY_Y,kt-kd+9,kb,kd-9)).union(b(0,KEY_Y,kt-kd+4.6,9,.8,9.2)),SILVER,UP)
add('KeyRing',ring(0,KEY_Y,kt+kh-.3,7,6.2,.3),'f4f6f7',UP)
add('KeyPlugs',b(0,KEY_Y,kt-kd-4.1,11,12,8),'7d8a96',UP)                            # push-on 2.8 mm plugs: nothing to solder
add('KeyNut',ring(0,KEY_Y,kt-3-3.6,11,8,3.5),SS,UP)
# Fan in the floor, blowing down. Screws come from inside into blind pads.
pads=cq.Workplane(obj=cq.Compound.makeCompound([zc(FAN_X+u*FAN_PITCH/2,FAN_Y+v*FAN_PITCH/2,0,5.5,FAN_Z).val() for u in (-1,1) for v in (-1,1)]))
collar=ring(FAN_X,FAN_Y,1.5,FAN_R+2.6,FAN_R,FAN_Z-1.5)
tub=tub.union(pads.intersect(outer)).union(collar.intersect(outer)).cut(zc(FAN_X,FAN_Y,-1,FAN_R,FAN_Z+1))
# The finger guard is its own black piece, dropped in from inside on a small ledge and held down by the fan. Same openings as before.
tub=tub.cut(zc(FAN_X,FAN_Y,1.95,FAN_R+1.3,FAN_Z))
# V-shaped slats: they hide the inside from every angle and keep fingers out. The lower half blows forward, away from the intake slits.
guard=ring(FAN_X,FAN_Y,2,FAN_R+1.15,FAN_R-.6,FAN_Z-2.05)
_hole=zc(FAN_X,FAN_Y,0,FAN_R-.2,10);LEAN=3.3;SP=4.3;ST=1.2;Z0,Z1=.3,FAN_Z-.05;ZM=(Z0+Z1)/2      # lean of each half, pitch, thickness seen from below: lean > gap, so nothing shows
for i in range(-8,8):
    y=FAN_Y+i*SP-1.4;q=cq.Workplane('YZ',origin=(FAN_X-30,0,0)).polyline([(y,Z0),(y+ST,Z0),(y+ST+LEAN,ZM),(y+ST,Z1),(y,Z1),(y+LEAN,ZM)]).close().extrude(60).intersect(_hole)
    if q.solids().vals():guard=guard.union(q)
for x in (-11,11):guard=guard.union(b(FAN_X+x,FAN_Y,(3+Z1)/2,1.6,60,Z1-3).intersect(_hole))      # two ribs tie the slats together
add('FanGuard',guard,BLACK,(0,0,14),printed=True)
fan=b(0,FAN_Y,FAN_Z+FAN[1]/2,FAN[0]-.4,FAN[0]-.4,FAN[1],3).cut(zc(0,FAN_Y,FAN_Z-1,FAN_R,FAN[1]+2))
fan=fan.union(zc(0,FAN_Y,FAN_Z+1,13,FAN[1]-2))
for q in (45,135):fan=fan.union(b(0,0,FAN_Z+1,59,3,1.6).rotate((0,0,0),(0,0,1),q).translate((0,FAN_Y,0)))
for i in range(7):
    fan=fan.union(b(19.5,0,0,17,12,1.4).rotate((0,0,0),(1,0,0),38).translate((0,FAN_Y,FAN_Z+8.5)).rotate((0,FAN_Y,0),(0,FAN_Y,1),i*360/7))
fan=fan.translate((FAN_X,0,0))
for u in (-1,1):
    for v in (-1,1):
        x,y=FAN_X+u*FAN_PITCH/2,FAN_Y+v*FAN_PITCH/2
        fan=fan.cut(zc(x,y,FAN_Z-1,2.15,FAN[1]+2)); tub=tub.cut(zc(x,y,.8,1.3,7))
        add(f'FanScrew{u}{v}',zc(x,y,FAN_Z+FAN[1],2.75,3).union(zc(x,y,FAN_Z+FAN[1]-20,1.25,20)),SS,(0,0,20))
add('Fan',fan,'2b333b',(0,0,8))
tub=tub.cut(ring(FAN_X,FAN_Y,-1,FAN_R+3.4,FAN_R+2,2.1))   # drip groove: water creeping along the underside stops here
# Air intake: slits straight up through the floor, hidden under the rounded bottom edge. They face down, so rain cannot fall in,
# and they are the lowest point, so water inside runs out there. The edge outside them is where water on the wall drips off.
D0,DW,Y0,X1,PITCH,BRIDGE=SLIT
_ring=Polygon(path(plan(D0,0,1).faces('<Z').wires().val())).difference(Polygon(path(plan(D0+DW,0,1).faces('<Z').wires().val())))
_mid=LineString(path(plan(D0+DW/2,0,1).faces('<Z').wires().val()))
LINES={-1:[],1:[]}
def slits(s_):
    side=Polygon([(s_*X1,0),(s_*60,Y0),(s_*200,Y0),(s_*200,200),(s_*X1,200)])
    p=list(_mid.coords)[:-1];k=[side.contains(Point(q)) for q in p];a=next(i for i in range(len(p)) if k[i] and not k[i-1])
    line=LineString([p[(a+i)%len(p)] for i in range(sum(k))]);n=round(line.length/PITCH);out=[]
    for i in range(n):
        q=substring(line,i*line.length/n+BRIDGE/2+DW/2,(i+1)*line.length/n-BRIDGE/2-DW/2)
        LINES[s_].append(q);out.append(q.buffer(DW/2,16))      # round ends: easier to print and no sharp corner to crack from
    return out
SLITS=[[(round(x,2),round(y,2)) for x,y in g.simplify(.02).exterior.coords] for s_ in (-1,1) for g in slits(s_)]
# Above each slit the air passes a bend: in and up, then out and up. No straight view inside, splashes hit a wall and run back out,
# and every face leans 57 degrees or more, so it prints without supports.
CZ,CH,CS=1.2,7.0,4.6      # start height, height of each half, sideways shift of each half (more than the slit width: nothing shows)
def loft(da,za,db,zb):
    return cq.Workplane().add(cq.Solid.makeLoft([plan(d,z,1).faces('<Z').wires().val() for d,z in ((da,za),(db,zb))],True))
def bend(da,db):      # everything between two lines that follow the bend
    f=lambda d:loft(d,CZ,d+CS,CZ+CH).union(loft(d+CS,CZ+CH,d,CZ+2*CH))
    return f(da).cut(f(db))
_pipe=bend(D0,D0+DW);_shell=bend(1.5,D0+DW+1.8).union(plan(1.5,1.2,CZ+2*CH-1.2).cut(plan(D0+1,1,CZ+2*CH)))
_keep=cq.Workplane(obj=cq.Compound.makeCompound([zc(x,y,-1,5.0,30).val() for x,y in centers]))      # solid round the lid screws
def longer(q,e):
    c=np.array(q.coords);u=c[0]-c[1];v=c[-1]-c[-2];c[0]+=u/np.linalg.norm(u)*e;c[-1]+=v/np.linalg.norm(v)*e;return LineString(c)
COVER=[]
for s_ in (-1,1):
    for q in LINES[s_]:
        for solid,ext in ((_shell,1.8),(_pipe,0)):
            pg=longer(q.simplify(.05),ext).buffer(18,cap_style='flat',quad_segs=32).simplify(.05)
            cutter=cq.Workplane(origin=(0,0,0)).polyline(list(pg.exterior.coords)[:-1]).close().extrude(30)
            COVER.append((ext,solid.intersect(cutter)))
for ext,q in COVER:
    if ext:tub=tub.union(q.intersect(outer))
for ext,q in COVER:
    if not ext:tub=tub.cut(q.cut(_keep))
# Thin cross walls inside each bend, at most 11 mm apart: without them spray from below could fly the length of a slit and pass.
_shells=[q for ext,q in COVER if ext]
for q,sh in zip([q for s_ in (-1,1) for q in LINES[s_]],_shells):
    for f in [(i+1)/(int(q.length/11)+1) for i in range(int(q.length/11))]:
        m_=q.interpolate(f,normalized=True);e_=q.interpolate(f+.01,normalized=True)
        rib=cq.Workplane().box(1.2,24,13).rotate((0,0,0),(0,0,1),math.degrees(math.atan2(e_.y-m_.y,e_.x-m_.x))).translate((m_.x,m_.y,CZ+.6+6.5))
        tub=tub.union(rib.intersect(sh).intersect(outer))
for s_ in (-1,1):      # the visible slit is 0.15 mm wider all round than the bend above it: a clean step instead of two faces almost on top of each other
    for q in LINES[s_]:tub=tub.cut(cq.Workplane(origin=(0,0,-1)).polyline(list(q.buffer(DW/2+.15,16).simplify(.02).exterior.coords)[:-1]).close().extrude(1+CZ+.1))
print('calc intake slits',len(SLITS),'area mm2',round(sum(Polygon(g).area for g in SLITS)),'nearest to foot strip mm',round(min(Polygon(g).distance(Polygon(_o)) for g in SLITS),2),'to a lid screw',round(min(Polygon(g).distance(Point(c)) for g in SLITS for c in centers)-3.2,2))
# Two inner walls from floor to lid. Without them the air would go straight from the intake to the nose and miss the chip.
WT=54.4;inner_=skin(WALL-.5).cut(b(0,0,75,400,400,50)).union(plan(7,49,6))      # reaches the shell below and the rim above
air=b(-54.6,-41.4,(2+WT)/2,98,1.6,WT-2).intersect(inner_).cut(b(-56,-41.4,WT,3.2,5,2*(WT-51)))      # notch: button wires
air=air.union(b(91.3,-19.5,(2+WT)/2,26.4,1.6,WT-2).intersect(inner_))
tub=tub.union(air).cut(FOOT_SPACE)
seal=b(-54.6,-41.4,(WT+top_in)/2,98,3,top_in-WT).union(b(91.2,-19.5,(WT+top_in)/2,26.6,3,top_in-WT))
# The same foam over the front network socket and over the 40-pin plug, so no air slips past beside the heatsink
seal=seal.union(b(6.4,-39.5,(52.9+top_in)/2,24,3,top_in-52.9)).union(b(17.3,-39.5,(42.8+top_in)/2,2.2,3,top_in-42.8)).union(b(74.6,-19.5,(52.5+top_in)/2,7,3,top_in-52.5))
# Two strips on the battery: the closed lid presses them down, so the pack cannot lift out of its rests.
hold=[b(-35,y,(PACK_Z+PACK[2]+top_in)/2,34,10,top_in-PACK_Z-PACK[2]) for y in (-17,12)]      # clear of the button wire, the aerial cable and the ribs
hold=hold[0].union(hold[1])
add('LidFoam',seal.intersect(plan(OPEN+1.7,40,H+POCKET-40)).union(hold).cut(lid).cut(cq.Workplane(obj=cq.Compound.makeCompound(rib))).cut(cq.Workplane(obj=cq.Compound.makeCompound(boss))),'2b333b',(0,0,60))
tub=tub.cut(band(GROOVE[0],WIDTH,H-GROOVE[1],4)).cut(band(-3,OPEN+8,H,5))
# Colours are separate printed pieces set into the white shell, all flush. No paint.
def mask(d):
    q=cq.Workplane('YZ',origin=(-140,0,0)).moveTo(-200,7.9).lineTo(-72,7.9).threePointArc((-37,12),(-12,27.5)).threePointArc((-37,42.6),(-72,46)).lineTo(-200,46).close()
    return (q.offset2D(-d) if d else q).extrude(280).intersect(b(0,-200,57.9+d,360,390,100))
tub=tub.cut(outer.cut(skin(FRONT_P)).intersect(mask(0)))
visor=outer.cut(skin(FRONT_T)).intersect(mask(GAP))
# Small ribs on the hidden half of the edge fill the gap: snug when painted, easy to sand if too tight.
# Not along the bottom edge: the piece is printed standing on it.
ribs=skin(.4).cut(skin(FRONT_T)).intersect(mask(.03)).cut(mask(GAP+.2)).intersect(cq.Workplane(obj=cq.Compound.makeCompound([b(x,-60,27,1.2,200,60).val() for x in (-78,-62,-46,-15,0,15,46,62,78)]))).intersect(b(0,0,68.5,400,400,120))
visor=visor.union(ribs)
# Orange line: one thin hoop that stretches about 1 % over the edge and snaps into its groove. Cut at the back, under the socket.
groove=outer.cut(skin(1.3)).intersect(b(0,0,7.1,360,450,1.6));tub=tub.cut(groove)
stripe=outer.cut(skin(1.2)).intersect(b(0,0,7.1,360,450,1.3)).cut(b(0,R,7,.3,20,4))
add('BaseStripe',stripe,ORANGE,printed=True)
def local(obj,s):
    return obj.rotate((0,0,0),(1,0,0),TILT).rotate((0,0,0),(0,0,1),s*YAW).translate((s*EYE,EY,EZ))
print('calc baseline mm',BASELINE,'window diameter',GLASS,'recess',RECESS)
for m in (5,10,20):print('calc parallax px at',m,'m',818*BASELINE/(1000*m))
g=GLASS/2
for s,k in [(-1,'L'),(1,'R')]:
    def eye(q):return local(q,s)
    aperture=eye(yc(0,-12,0,g-LAND,20))
    # Orange collar: pushed in last, through the hole in the black front, over the edge of the glass.
    lip=g+1.1
    collar=eye(ry(-FRONT,lip,g-LAND,1).union(ry(-4,lip,g+.1,1.2)))
    visor=visor.cut(eye(yc(0,-12,0,lip+GAP,20)))
    bars=cq.Workplane(obj=cq.Compound.makeCompound([b(0,-3.4,lip,1.4,1.2,4).rotate((0,0,0),(0,1,0),a).val() for a in range(0,360,45)]))
    collar=collar.union(eye(ry(-4,lip+GAP-.03,lip-.3,1.2).intersect(bars)))
    tub=tub.union(eye(ry(-3.9,g+4,g-1,8)).intersect(skin(FRONT_P)).cut(groove)).cut(eye(yc(0,-12,0,g+.2,15.1))).cut(eye(yc(0,0,0,g-1,8))).cut(eye(yc(0,-12,0,lip+GAP,9.3)))
    add('Ring'+k,collar,ORANGE,(0,-95,0),printed=True)
    add('Glass'+k,eye(yc(0,-4,0,g,2)),'223344')
    # Black printed frame: goes in from the front and stops on a ledge of the shell, so a hit pushes the glass into solid plastic.
    # Glass and frame are set in black silicone, which is also the water seal. Ring and front are then only cosmetic.
    add('WindowSeal'+k,eye(ry(-2,g,g-2.8,.3)),BLACK)
    add('Frame'+k,eye(ry(-1.7,g+.1,g-2.8,1.2).union(ry(-.5,g+.1,g-3.8,3.5))),BLACK,printed=True)
    # Microphone on the flat face beside the window: 1.2 mm port in the black band, waterproof capsule set in silicone in its own pocket.
    # The other side only gets a shallow dimple, so the front looks the same left and right and has one hole less.
    if s<0:
        pocket=eye(yc(s*MIC_U,-FRONT+WALL-.4,0,MIC[0]/2+1.7,2.2).cut(yc(s*MIC_U,-FRONT+WALL,0,MIC[0]/2+.12,3)))
        port=eye(yc(s*MIC_U,-FRONT-2,0,.6,WALL+4));tub=tub.union(pocket).cut(port);visor=visor.cut(port)
        add('Mic',eye(yc(s*MIC_U,-FRONT+WALL+.05,0,MIC[0]/2,MIC[1])),SILVER)
    else:visor=visor.cut(eye(yc(s*MIC_U,-FRONT-2,0,.6,2.5)))
    # Holder from the CAM415 STEP file. Lens: 2.8 mm F1.0 low-light one, head 16.8 across, 22.5 long to the sensor (shop page).
    # Camera sits 1 mm further back than with the stock lens, so the front stays about 1 mm behind the window.
    add('Lens'+k,eye(yc(0,-1,0,8.4,10).union(yc(0,3.3,0,6,9)).union(b(0,(12.3+DEPTH)/2,0,15.6,DEPTH-12.3,15.6)).union(b(0,DEPTH-1.5,0,17,3,17))
        .union(b(0,DEPTH-1.5,0,25,3,5))),BLACK,(0,0,20))
    # Black printed ring on the lens barrel, right behind the window: you see the lens, not the inside. It lifts out with the camera.
    # A dot of glue on the barrel holds it. This one is for the F1.0 lens; extras.py prints the one for the lens that comes with the camera.
    add('Shade'+k,eye(ry(4.4,g-.4,8.45,1.5)),BLACK,(0,0,20),printed=True)
    card=b(0,DEPTH+CAM[2]/2,0,32,CAM[2],32).union(b(0,DEPTH+CAM[2]+1,9.85,19.3,2,5.3)).union(b(0,DEPTH+CAM[2]+.7,0,25,1.4,5))
    wing=b(0,DEPTH-2,0,34.5,4,34.5).edges('|Y').fillet(4).cut(b(0,DEPTH,0,18.4,12,18.4)).cut(b(0,DEPTH,0,26.4,12,6.4))
    # Open at the top: the camera slides in from above with its lens on, 4 mm behind its place, then moves forward.
    wing=wing.cut(b(0,DEPTH,15,18.4,12,30))
    for j in range(4):
        x,z=(-1)**j*CAM_PITCH/2,(-1)**(j//2)*CAM_PITCH/2
        card=card.cut(yc(x,DEPTH-2,z,1.05,6))
        if j==(2 if s<0 else 3):continue   # the middle post is in the way of a screwdriver here: three screws per camera
        wing=wing.cut(yc(x,DEPTH-5,z,.8,6))
        add('Fix'+k+str(j),eye(yc(x,DEPTH-3.6,z,.8,3.6+CAM[2]).union(yc(x,DEPTH+CAM[2],z,1.9,1.4))),SS,(0,0,22))
    add('Camera'+k,eye(card),PCB_C,(0,0,22))
    # Both cameras are mounted upside down, so the cable leaves at the top; the picture is turned in software.
    # That way a stock 30-way cable (contacts on opposite sides) meets the right pins without a half twist.
    # u points from pin 1 to pin 30, read from the photos in FriendlyElec's CAM415 connection guide.
    M=lambda q:np.array(eye(cq.Workplane(obj=cq.Vertex.makeVertex(*q))).val().toTuple())
    ax=M((-1,0,0))-M((0,0,0));c=DEPTH+CAM[2]+1.2;r=2.5
    start=[((0,c,12.6),ax),((0,c,16),ax)]+[((0,c+r-r*cos(radians(v)),16+r*sin(radians(v))),ax) for v in (30,60,90,120,150)]
    start=[(M(q),v) for q,v in start]
    # Drawn at the full length of cables you can buy (right 100 mm, left 200 mm). The spare hangs in a loop behind each
    # camera, below the lid, so nothing has to be folded or pressed. d: distance behind the lens, height, shift sideways.
    d=lambda k_,z,o=0:np.array([s*(EYE-.695*k_),EY+.719*k_,z])+o*ax
    X=np.array([-1,0,0.]);su=9.2 if s>0 else 3.5;cy=BY+su-1.75;cx=BX-39.7;top_=Z+1.6+(3.8 if s>0 else 1.6)
    if s>0:mid=[(d(23.8,46),ax),(d(27.8,35),ax),((20.6,-68.6,25.2),ax+X*.1),((25,-63.6,25.2),ax+X*.5),((30.5,-62.4,32),ax*.6+X),((35.6,-61.8,40),ax*.2+X),
        ((cx,-58,44.6),X),((cx,-52.5,top_+1),X),((cx,cy-3,top_+.1),X),((cx,cy,top_-.9),X)]
    else:
        up=BY-3.2;U=lambda k_,z,lo,hi,o:[(d(k_+3.4*cos(radians(v)),z+3.4*sin(radians(v)),o),ax) for v in np.linspace(lo,hi,4)]
        mid=[(d(24.2,44.5),ax)]+U(30.7,33.4,200,350,1)+U(37.1,47.2,170,10,3)+[(d(40.2,35,4),ax),(d(40.2,25,4),ax),(d(40.2,14.5,4),ax),(d(41.7,10.2,4),ax*[1,1,0]),(d(45.5,7.7,3.6),ax*[1,1,0]),((5,-62.4,7),(-.45,1,0)),
             ((cx-13,-62.6,7.6),(-.6,1,0)),((cx-2.8,up-2.6,12.4),(-1,.3,0)),((cx,up-.2,20),X),((cx,up,30),X),((cx,up,top_-3),X),((cx,up+.88,top_-.88),X),((cx,up+3,top_),X),((cx,cy,top_),X)]
    way=start[:-2]+soft(start[-2:]+mid)
    assert all(np.dot(u/np.linalg.norm(u),v/np.linalg.norm(v))>.5 for u,v in zip([np.array(q[1],float) for q in way],[np.array(q[1],float) for q in way[1:]])),'cable twists'
    flat,length=ribbon(way)
    print('calc camera cable',k,'path mm',round(length,1),'plus 8 mm inside the connectors')
    add('Cable'+k,flat,'e8ecef',(0,0,22))
    wing=eye(wing)
    bracket=wing if s==-1 else bracket.union(wing)
bracket=bracket.union(b(0,EY+1.6,EZ+4,30,4,4))
# Two screws from above, one behind the other so the camera cables pass on both sides.
by=EY+14
_p=min(centers,key=lambda p:p[1])
bracket=bracket.union(b(0,EY+10,EZ+4,12,28,4)).union(zc(*_p,EZ+2,9.5,4)).cut(zc(*_p,EZ,5.3,9)).cut(b(0,_p[1]-15,EZ+4,10.6,30,9))   # fork, slides over the nose post
bracket=bracket.union(b(0,by,(EZ+17)/2,10,7,EZ-5)).union(b(0,by,12,12,23,4,2))
# Way in for each camera board: 3.4 mm behind its place, then down.
for s in (-1,1):bracket=bracket.cut(local(b(0,DEPTH+3.6,24,32.8,7.2-.02,81),s))
for s in (-1,1):
    y=by+7.5*s
    tub=tub.union(zc(0,y,2,4.5,8)).cut(zc(0,y,4,1.3,8))
    bracket=bracket.cut(zc(0,y,8,1.6,8)).cut(zc(0,y,20,3,20))
    add('Anchor'+str(s),zc(0,y,6,1.25,8).union(zc(0,y,14,2.75,3)),SS,(0,0,33))
for q in (tub,bracket):
    for v in q.solids().vals()[:8]:
        g=v.BoundingBox();print('calc piece',round(v.Volume()),[round(t,1) for t in (g.xmin,g.xmax,g.ymin,g.ymax,g.zmin,g.zmax)])
assert len(bracket.solids().vals())==len(tub.solids().vals())==1
print('calc bracket solids',len(bracket.solids().vals()),'tub solids',len(tub.solids().vals()))
cq.exporters.export(bracket,'Bracket.step')
add('Bracket',bracket,'8d979f',(0,0,22),printed=True)   # same nylon as the shell
assert len(visor.solids().vals())==1
add('Visor',visor,BLACK,(0,-55,0),printed=True)
add('Tub',tub.cut(cq.Workplane(obj=cq.Compound.makeCompound(tc))),WHITE,printed=True)
BOARD_BOX=(DL,DR,DF,DB)
import json
json.dump({k:globals()[k] for k in ('TILT','YAW','EYE','EY','EZ','H','BX','BY','Z','POCKET','PORT_Z','KEY_Y','DEPTH','BUTTON','DUCT_HOLES','FAN_X','PACK_X','MOUNT_X','FINS','FIN_T','FIN_LOW','S','NOSE','SLOPE','SIDE','GLASS','BASELINE','PUPIL_R','BEND','FLAT_T','CRUSH','CORD','GD','WIDTH','R','W','WALL','FAN','FAN_Y','FAN_Z','FAN_R','PACK','PACK_Y','PACK_Z','MOUNT_Y','SLIDE','SLITS','SLIT','FOOT_R','CZ','CH','CS','SSDFINS','LEDGE','OPEN','BOARD_BOX')},open('parameters.json','w'))
# Check connector bodies against the complete housing, including ribs and bosses.
for k in ('LAN0','LAN1','HDMI0','HDMI1','HDMI2','USB2','USB3','DC','TypeC','SD','CSI0','CSI1','SSDSlot','WifiSlot','DCPlug','GpioPlug'):
    clearance=min(common.parts[k].distance(common.parts[part]) for part in ('Tub','Lid','BoardBolt0','BoardBolt1','BoardBolt2','BoardBolt3'))
    print('calc body to housing and board fasteners mm',k,round(clearance,3))
    # The foam frame is allowed to touch the board; the duct wall under it is 3 mm below.
    if clearance<(.4 if k=='GpioPlug' else 1.0)-1e-6:print('TIGHT',k)
for name,minimum in [("Tub",.5)]+[("NVMeSink",3)]*USE_SSD:
    gap=common.parts["Battery"].distance(common.parts[name])
    print("calc battery to",name,"mm",round(gap,3))
    assert gap>=minimum-1e-6
add('DuctFoam',foam,'2b333b',(0,0,10))
finish()
# Small pieces to print first: one window corner, the same corner of the black front, and the tripod thread.
box_=b(EYE,EY-4,28,58,70,60);t_=common.parts['Tub']
for n_,q in (('FitTest_Shell',cq.Workplane(obj=t_).intersect(box_)),('FitTest_Front',cq.Workplane(obj=common.parts['Visor']).intersect(box_)),('FitTest_Thread',cq.Workplane(obj=t_).intersect(zc(MOUNT_X,MOUNT_Y,0,11,15)))):
    v_=max(q.solids().vals(),key=lambda v:v.Volume());v_.exportStl('stl/'+n_+'.stl',.04,.12,relative=False);print('fit test',n_,[round(x,1) for x in (v_.BoundingBox().xlen,v_.BoundingBox().ylen,v_.BoundingBox().zlen)],round(v_.Volume()/1000,1),'cm3')
