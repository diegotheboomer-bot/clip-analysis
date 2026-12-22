"""Slim ARC: battery beside the board instead of under it. Air comes in at both sides, is ducted
over the chip, down the front edge of the board, back past the SSD and out through the floor fan. All mm.

Vented and splash-shielded, not sealed. Based on arc_proto/model.py.
Assumed design geometry unless attributed in README or arc_proto/PARTS."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parent/'arc_proto')]
import cadquery as cq
import common
from common import add,finish,logo
from math import *
from shapely.geometry import LineString

# DXF 2310, top viewed from above. Heights and z offsets TODO: measure
PCB=(110,80,1.6); BX=77.3; BY=-52.7; Z=37.2; DIE_H=3.4  # board turned 90 degrees, camera sockets forward, Ethernet edge inward
HOLES=[(3,3),(107,3),(3,57),(107,57)]; HOLE_R=1.6
RJ_H=14; USB_H=16; HDMI_H=14; DC_H=11; C_H=4; FPC_H=3; DRIVE_H=5; CARD_H=5
# TODO: measure on purchased parts, including insulating jacket and cable breakout
PACK=(71,74.5,37.5); PACK_Z=11.6; CAM=(32,32,1.6); CAM_PITCH=26
DEPTH=17; FLAT_T=.25; BEND=5; STOCK=None
PORT_R=8; CAP_R=11; PORT_Z=27.5; ANT=(36,1,9); SWITCH_R=9; THREAD_R=3.175
# Assumed machining and moulding choices
S=1.20; W=86*S; N=99; R=63*S; H=55.0; WALL=2.8; POCKET=2.0  # plastic lid: 5 mm rim, 3 mm skin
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
FAN=(60,15); FAN_PITCH=50; FAN_X=37.3; FAN_Y=19.0; FAN_Z=6.0; FAN_R=28.5
PACK_X=-42.8; PACK_Y=3.7        # left of the board, plug and wiring space behind
MOUNT_X=0.0; MOUNT_Y=-35.0     # tripod thread, centred left to right, clear of the outlet
MIC_U=29.0                      # microphone distance from the lens axis, outboard (board size assumed 14 x 12 x 3)
SLIDE=(60,50)                   # flat landing kept free for the quick-release plate
SLOT=(3.0,56,20,(9.5,15.5,21.5,27.5,33.5))  # intake slots: height, length, centre y, lower edges
LEFT_OPEN=34.0  # length of the inner opening on the battery side, so most air takes the chip side
KEY_Y=-40.0  # button, over the 3 mm part of the lid
BAFFLE_X=87.0; BAFFLE_TOP=40.0  # inner wall behind the slots: air goes up and over, water runs back out
WHITE='edf0ef'; BLACK='121921'; SILVER='c7cdd2'; ORANGE='f28c28'; PCB_C='165342'; SS='56606c'; AU='c28c43'
def b(x,y,z,w,d,h,r=0):
    q=cq.Workplane().box(w,d,h)
    if r:q=q.edges('|Z').fillet(r)
    return q.translate((x,y,z))
def zc(x,y,z,r,h):
    return cq.Workplane(origin=(x,y,z)).circle(r).extrude(h)
def yc(x,y,z,r,h):
    return zc(x,z,-y-h,r,h).rotate((0,0,0),(1,0,0),90)
def ring(x,y,z,o,i,h):
    return zc(x,y,z,o,h).cut(zc(x,y,z-.5,i,h+1))
def ry(y,o,i,h):
    return yc(0,y,0,o,h).cut(yc(0,y-.5,0,i,h+1))
from shell import profile,body
LEDGE=4.0; RIM=6.5; OPEN=10.0; GROOVE=(7.1,2.4); POST=5.7
# RIM: even shoulder between shell edge and lid. OPEN: rim width, so every part drops in from above.
# GROOVE: inset and depth, with a soft cord pressed by a tongue on the lid. POST: screw distance from the floor edge.
_n=NOSE+(H-EZ)*SLOPE-5.5   # the lean makes the rounded front edge 5.5 mm deeper, so the lid starts further back
def plan(d,z,h):
    """Top outline moved inward by d mm."""
    return profile(d,z,h,_n,W,R,radians(YAW))
def band(d,t,z,h):
    return plan(d,z,h).cut(plan(d+t,z-.5,h+1))
def skin(d):
    return body(d,W,R,H,NOSE,EZ,SLOPE,NY,ROLL,SIDE)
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
aim=[(23,63),(84,46),(90.5,-14),(51.5,-59.3),(0,-101),(-51.5,-59.3),(-90.5,-14),(-84,46),(-23,63)]
dist=sorted(route.project(Point(p)) for p in aim)
centers=[route.interpolate(t).coords[0] for t in dist]
span=max(y-x for x,y in zip(dist,dist[1:]+[dist[0]+route.length]))
groove=path(plan(GROOVE[0]+WIDTH,0,1).faces('>Z').val().outerWire())
gap=min(groove.distance(Point(p)) for p in centers)
print('calc screws',len(centers),'max arc pitch',span,'min screw hole to groove',gap-1.7)
print('calc minimum floor land',min(floor.boundary.distance(Point(p)) for p in centers)-3.2)
assert gap-2.2>=1.2 and span<=74 and all(floor.contains(Point(p).buffer(3.2)) for p in centers)
lid=plan(RIM,H,5).edges('>Z').fillet(3).union(band(GROOVE[0]+.4,1.2,H-GROOVE[1]+GD,2))
pocket=plan(OPEN+1.5,H-1,POCKET+1)
for x,y in centers:pocket=pocket.cut(zc(x,y,H-2,7,9))
lid=lid.cut(pocket)
tc=[];lc=[];boss=[]
for i,(x,y) in enumerate(centers):
    boss.append(zc(x,y,0,5,H).val());print('calc post',i,round(x,1),round(y,1))
    tc.append(zc(x,y,-1,1.7,84).union(zc(x,y,-1,3.2,4.5)).val())
    lc.append(zc(x,y,H-1,2.2,4.4).val())
    add('Stud'+str(i),ring(x,y,H,2.2,1.55,3.3),AU,UP)
    add('Bolt'+str(i),zc(x,y,3.5,1.5,H-.5).union(zc(x,y,1,2.9,2.5).cut(zc(x,y,.9,1.2,1.4))),SS,(0,0,-98))
# Assumed die-cut adhesive foot. Keep central metal landing and tether clear.
_o,_i=[list(max(getattr(floor.buffer(-d),'geoms',[floor.buffer(-d)]),key=lambda g:g.area).simplify(.02).exterior.coords)[:-1] for d in (2,9.6)]
footprint=cq.Workplane(origin=(0,0,-.4)).polyline(_o).close().polyline(_i).close().extrude(.4)
footprint=footprint.cut(zc(FAN_X,FAN_Y,-1,FAN_R+4,2))
add('FootTrim',footprint,'414953',(0,0,-103))
cq.exporters.export(footprint.faces('>Z').wires(),'FootTrim.dxf')
tub=tub.union(cq.Workplane(obj=cq.Compound.makeCompound(boss)).intersect(outer)).cut(cq.Compound.makeCompound(tc))
lid=lid.cut(cq.Compound.makeCompound(lc))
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
add('Brand',logo(0,8,H+5,37),BLACK,UP)
add('Lid',lid,WHITE,UP)
cq.exporters.export(lid,'Lid.step')
print('calc lid volume cm3',round(lid.val().Volume()/1000,1),'heatsink top',low+HS_H,'lid underside',top_in)
# PCB keepouts
def place(q):
    return q.rotate((0,0,0),(0,0,1),90).translate((BX,BY,0))
pcb=b(55,40,Z+.8,*PCB,3)
for i,(u,v) in enumerate(HOLES):
    x,y=BX-v,BY+u
    pcb=pcb.cut(zc(u,v,Z-1,HOLE_R,4))
    # Solid offset-shoulder studs leave the PCB hole centres unchanged.
    # TODO: measure shoulder contact and stock fastener length.
    near_slot=i in (0,3)
    level=Z-8 if near_slot else Z
    tub=tub.union(zc(x,y,2,3.6,level-2).intersect(outer))
    if u<50:tub=tub.union(b(x,y+6,level/2-2,2.6,12,level-8))
    tub=tub.cut(zc(x,y,level-7,1.3,9))
    fast=zc(u,v,level-6,1.25,Z+1.6-level+6).union(zc(u,v,Z+1.6,2.4,2))
    if near_slot:
        sign=1 if i==0 else -1
        flat=b(u,v+sign*6.6,level+4,10,10,10)
        fast=fast.union(zc(u,v,level,3.1,8).cut(flat))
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
for name,x,y,l,h in [('SSD',45.55,18.1,80,DRIVE_H),('Wifi',89.25,42.8,30,CARD_H)]:
    add(name,place(b(x,y,Z-h/2,l,22,h)),PCB_C,(0,0,30))
    add(name+'Slot',place(b(x+(-l/2 if l==80 else l/2),y,Z-2,5,21,4).cut(b(x,y,Z-h/2,l,22,h))),BLACK,(0,0,30))
add('NVMeSink',place(b(45,18,Z-DRIVE_H-.9,66,21,1.8)),SS,(0,0,30))
# Right-angle power plug, so the lead turns down behind the pack.
add('DCPlug',place(b(102.34,88.2,Z+1.6+DC_H/2,9,11,9,2)),BLACK,(-20,0,32))
# Duct under the board, foam-sealed to it on three sides. The front stays open to the whole nose:
# an 11 mm slot there cost half of the fan's pressure.
DL,DR,DB,DF=BX-78.4,BX-1.6,BY+109,BY
def wall(x,y,w,d,top):return b(x,y,(2+top)/2,w,d,top-2)
low_=Z-3
duct=wall(DL,(DB+BY)/2,2,DB-BY+2,low_).union(wall(DR,(DB+BY)/2,2,DB-BY+2,low_)).union(wall((DL+DR)/2,DB,DR-DL+2,2,low_))
foam=b(DL,(DB+BY)/2+1.05,Z-1.5,2,DB-BY-.1,3).union(b(DR,(DB+BY)/2+1.05,Z-1.5,2,DB-BY-.1,3)).union(b((DL+DR)/2,DB,Z-1.5,DR-DL+2,2,3))
for i,(u,v) in enumerate(HOLES):foam=foam.cut(zc(BX-v,BY+u,Z-12,4.2,14))
for k in ('SSD','Wifi','SSDSlot','WifiSlot','NVMeSink'):
    bb=common.parts[k].BoundingBox();foam=foam.cut(b((bb.xmin+bb.xmax)/2,(bb.ymin+bb.ymax)/2,Z-5,bb.xlen+.6,bb.ylen+.6,14))
tub=tub.union(duct.intersect(outer))
for i,(u,v) in enumerate(HOLES):   # reopen the board screw holes and shoulders where duct walls cross them
    level=Z-8 if i in (0,3) else Z
    tub=tub.cut(zc(BX-v,BY+u,level-7,1.3,9)).cut(zc(BX-v,BY+u,level,3.4,12))
# One metal plate, flush with the floor, with the tripod thread cut straight into it: the quick-release plate clamps metal
# to metal and its screw grips from the first turn. Four screws from inside hold it.
foot=b(MOUNT_X,MOUNT_Y,4,47,38,8,6)
tub=tub.cut(foot).union(b(MOUNT_X,MOUNT_Y,6.6,52,40.4,8,6).cut(foot))
for x in (MOUNT_X-17,MOUNT_X+17):
    for y in (MOUNT_Y-12,MOUNT_Y+12):
        foot=foot.cut(zc(x,y,2,1.4,8))
        tub=tub.cut(zc(x,y,7,1.7,5)).cut(zc(x,y,9.6,3.2,4))
        add(f'FootBolt{x:g}_{y:g}',zc(x,y,9.6,3,1).union(zc(x,y,2.5,1.4,7.1)),SS,(0,0,-35))
add('Foot',foot.cut(zc(MOUNT_X,MOUNT_Y,-1,THREAD_R,10)),SS,(0,0,-34))
add('Battery',b(PACK_X,PACK_Y,PACK_Z+PACK[2]/2,*PACK,3),'26394b',(0,0,12))
print('calc battery gap to lid',top_in-PACK_Z-PACK[2])
for y in (-4,30):tub=tub.union(b(PACK_X,y,6.4,64,3,8.8))      # rests under the pack
for s_,h in ((-1,24),(1,24)):
    tub=tub.union(b(PACK_X+s_*(PACK[0]/2+(2.1 if s_<0 else 1.7)),PACK_Y,2+h/2,3 if s_<0 else 2,PACK[1],h).cut(b(MOUNT_X,MOUNT_Y,4,47,38,8,6)))
for s_ in (-1,1):
    for x in (-24,24):
        tub=tub.union(b(PACK_X+x,PACK_Y+s_*(PACK[1]/2+1.6),14,14,2,24).cut(b(MOUNT_X,MOUNT_Y,4,47,38,8,6)))
for s_ in (-1,1):add('Aerial'+str(s_),b(s_*(W-WALL-4),-21,31,ANT[1],ANT[2],ANT[0]),PCB_C)
add('ThermistorLead',zc(PACK_X,PACK_Y+PACK[1]/2+4,20,.45,26),ORANGE)
add('PowerLead',yc(PACK_X+14,PACK_Y+PACK[1]/2,40,2.8,12),BLACK)
# One capped socket, centred on the back.
for name,x,r in [('Charge',0,PORT_R)]:
    tub=tub.cut(yc(x,R-10,PORT_Z,r,15))
    add(name,yc(x,R-17,PORT_Z,r,17).union(yc(x,R,PORT_Z,CAP_R,2)),BLACK)
tub=tub.union(b(0,R+3,8.5,16,16,7,4)).cut(zc(0,R+6.2,1,2.8,20))
# Orange key on continuous dielectric wall
add('Piezo',zc(0,KEY_Y,H-1,8,3),SS)
add('Key',zc(0,KEY_Y,H+5,SWITCH_R,.9),ORANGE,UP)
# Fan in the floor, blowing down. Screws come from inside into blind pads.
pads=cq.Workplane(obj=cq.Compound.makeCompound([zc(FAN_X+u*FAN_PITCH/2,FAN_Y+v*FAN_PITCH/2,0,5.5,FAN_Z).val() for u in (-1,1) for v in (-1,1)]))
collar=ring(FAN_X,FAN_Y,1.5,FAN_R+2,FAN_R,FAN_Z-1.5)
tub=tub.union(pads.intersect(outer)).union(collar.intersect(outer)).cut(zc(FAN_X,FAN_Y,-1,FAN_R,FAN_Z+1))
for q in (0,60,120):   # finger guard, set back from the floor face
    tub=tub.union(b(0,0,3.3,2*FAN_R+1,2,2.6).rotate((0,0,0),(0,0,1),q).translate((FAN_X,FAN_Y,0)))
mesh=zc(FAN_X,FAN_Y,1.4,FAN_R-.2,.5)     # punched stainless sheet, 3 mm holes on a 3.8 mm hex grid (52 % open, calc)
holes=[(FAN_X+3.8*(i+.5*(j%2)),FAN_Y+3.8*.866*j) for j in range(-9,10) for i in range(-9,10) if hypot(3.8*(i+.5*(j%2)),3.29*j)<FAN_R-2.4]
mesh=mesh.cut(cq.Workplane(origin=(0,0,1)).pushPoints(holes).circle(1.5).extrude(2))
add('FanMesh',mesh,'20262c',(0,0,-60))
fan=b(0,FAN_Y,FAN_Z+FAN[1]/2,FAN[0]-.4,FAN[0]-.4,FAN[1],3).cut(zc(0,FAN_Y,FAN_Z-1,FAN_R,FAN[1]+2))
fan=fan.union(zc(0,FAN_Y,FAN_Z+1,13,FAN[1]-2))
for q in (45,135):fan=fan.union(b(0,0,FAN_Z+1,59,3,1.6).rotate((0,0,0),(0,0,1),q).translate((0,FAN_Y,0)))
for i in range(7):
    fan=fan.union(b(19.5,0,0,17,12,1.4).rotate((0,0,0),(1,0,0),38).translate((0,FAN_Y,FAN_Z+8.5)).rotate((0,FAN_Y,0),(0,FAN_Y,1),i*360/7))
fan=fan.translate((FAN_X,0,0))
for u in (-1,1):
    for v in (-1,1):
        x,y=FAN_X+u*FAN_PITCH/2,FAN_Y+v*FAN_PITCH/2
        fan=fan.cut(zc(x,y,FAN_Z-1,2.15,FAN[1]+2)); tub=tub.cut(zc(x,y,1.6,1.3,6))
        add(f'FanScrew{u}{v}',zc(x,y,FAN_Z+FAN[1],3.2,2.2).union(zc(x,y,2,1.25,FAN_Z+FAN[1]-2)),SS,(0,0,20))
add('Fan',fan,'2b333b',(0,0,8))
# Side intakes. The slots slope up going in, the pocket floor drains out of the lowest slot.
sh,sl,sy,sz=SLOT
for s in (-1,1):
    pocket=b(s*(BAFFLE_X+7),sy,(sz[0]-3+BAFFLE_TOP)/2,14,sl+8,BAFFLE_TOP-sz[0]+3).intersect(outer)
    room=b(s*(BAFFLE_X+1.6+20),sy,(sz[0]-1+90)/2,40,sl+4.8,90-sz[0]+1).intersect(skin(WALL)).cut(b(0,sy,90,300,100,2*(90-H+LEDGE)))
    tub=tub.union(pocket.cut(room).cut(b(s*(BAFFLE_X+7),sy,H,60,100,2*(H-BAFFLE_TOP))))
    if s<0:tub=tub.union(b(s*(BAFFLE_X+.8),sy+LEFT_OPEN/2+1.6,(BAFFLE_TOP-1+top_in-.3)/2,1.6,sl+4.8-LEFT_OPEN,top_in+.7-BAFFLE_TOP))
    for z in sz:
        cutter=b(0,0,0,24,sl,sh).edges('|X').fillet(1.45).rotate((0,0,0),(0,1,0),s*25).translate((s*(W-1),sy,z+sh/2))
        tub=tub.cut(cutter.intersect(b(s*(BAFFLE_X+1.7+30),sy,45,60,100,90)))
tub=tub.cut(band(GROOVE[0],WIDTH,H-GROOVE[1],4)).cut(band(-3,OPEN+8,H,5))
# Recess the black finish and ring by the paint thickness so all surfaces are flush.
mask=cq.Workplane('YZ',origin=(-140,0,0)).moveTo(-200,7.9).lineTo(-72,7.9).threePointArc((-37,12),(-12,27.5)).threePointArc((-37,42.6),(-72,46)).lineTo(-200,46).close().extrude(280)
finish_skin=outer.cut(skin(.12))
visor=finish_skin.intersect(mask).intersect(b(0,0,37.9,360,450,60))
stripe=finish_skin.intersect(b(0,0,7.2,360,450,1.3))
tub=tub.cut(visor).cut(stripe)
add('BaseStripe',stripe,ORANGE)
def local(obj,s):
    return obj.rotate((0,0,0),(1,0,0),TILT).rotate((0,0,0),(0,0,1),s*YAW).translate((s*EYE,EY,EZ))
print('calc baseline mm',BASELINE,'window diameter',GLASS,'recess',RECESS)
for m in (5,10,20):print('calc parallax px at',m,'m',818*BASELINE/(1000*m))
g=GLASS/2
for s,k in [(-1,'L'),(1,'R')]:
    def eye(q):return local(q,s)
    aperture=eye(yc(0,-12,0,g-LAND,20))
    surround=eye(ry(-FRONT,g+1.6,g+.25,.12))
    visor=visor.cut(aperture).cut(surround)
    tub=tub.union(eye(ry(-3.9,g+3,g+.2,8))).cut(aperture).cut(eye(yc(0,-4,0,g+.2,12)))
    add('Ring'+k,surround,ORANGE)
    add('Glass'+k,eye(yc(0,-4,0,g,2)),'223344')
    add('WindowSeal'+k,eye(ry(-2,g,g-2.8,1.5)),BLACK)
    add('Retainer'+k,eye(ry(-.5,g+.1,g-3.8,3.5)),SS)
    # Microphone on the flat face beside the window: 1.2 mm port in the black band, membrane, small board.
    add('MicSeal'+k,eye(yc(s*MIC_U,-FRONT+WALL+.05,0,3,.3)),SILVER)
    add('Mic'+k,eye(b(s*MIC_U,-FRONT+WALL+1.95,0,12,3,14)),PCB_C)
    port=eye(yc(s*MIC_U,-FRONT-2,0,.6,WALL+4));tub=tub.cut(port);visor=visor.cut(port)
    add('Lens'+k,eye(yc(0,-1,0,8,DEPTH+1)),BLACK,(0,0,20))
    card=b(0,DEPTH+.8,0,32,1.6,32)
    wing=b(0,DEPTH-2,0,34,4,34).edges('|Y').fillet(5).cut(yc(0,10,0,10,10))
    for j in range(4):
        x,z=(-1)**j*CAM_PITCH/2,(-1)**(j//2)*CAM_PITCH/2
        card=card.cut(yc(x,15,z,1.2,6))
        wing=wing.cut(yc(x,12,z,1.1,6))
        fast=yc(x,14,z,1,4.6)
        if j in (0,3):fast=fast.union(yc(x,18.6,z,1.8,1.4))
        add('Fix'+k+str(j),eye(fast),SS,(0,0,22))
    add('Camera'+k,eye(card),PCB_C,(0,0,22))
    wing=eye(wing)
    bracket=wing if s==-1 else bracket.union(wing)
bracket=bracket.union(b(0,EY-2.95,EZ+4,2*(EYE-20),1.9,4))
# twin screws accessible from above through a flanged bridge foot
by=EY+21.5
_p=min(centers,key=lambda p:p[1])
bracket=bracket.union(b(0,EY+10,EZ+4,7,28,4)).union(zc(*_p,EZ+2,9.5,4)).cut(zc(*_p,EZ,5.3,9)).cut(b(0,_p[1]-15,EZ+4,10.6,30,9))   # fork, slides forward onto the nose post.union(b(0,by,(EZ+17)/2,8,7,EZ-5)).union(b(0,by,12,30,10,4,2))
for s in (-1,1):
    tub=tub.union(zc(10*s,by,2,4.5,8)).cut(zc(10*s,by,4,1.3,8))
    bracket=bracket.cut(zc(10*s,by,8,1.6,8))
    add('Anchor'+str(s),zc(10*s,by,5,1.25,9).union(zc(10*s,by,14,2.4,2)),SS,(0,0,33))
for q in (tub,bracket):
    for v in q.solids().vals()[:8]:
        g=v.BoundingBox();print('calc piece',round(v.Volume()),[round(t,1) for t in (g.xmin,g.xmax,g.ymin,g.ymax,g.zmin,g.zmax)])
assert len(bracket.solids().vals())==len(tub.solids().vals())==1
print('calc bracket solids',len(bracket.solids().vals()),'tub solids',len(tub.solids().vals()))
cq.exporters.export(bracket,'Bracket.step')
add('Bracket',bracket,SS,(0,0,22))
add('Visor',visor,BLACK)
add('Tub',tub.cut(cq.Workplane(obj=cq.Compound.makeCompound(tc))),WHITE,printed=True)
BOARD_BOX=(DL,DR,DF,DB)
import json
json.dump({k:globals()[k] for k in ('TILT','YAW','EYE','EY','EZ','H','BX','BY','Z','POCKET','PORT_Z','KEY_Y','FAN_X','PACK_X','MOUNT_X','FINS','FIN_T','FIN_LOW','S','NOSE','SLOPE','SIDE','GLASS','BASELINE','PUPIL_R','BEND','FLAT_T','CRUSH','CORD','GD','WIDTH','R','W','WALL','FAN','FAN_Y','FAN_Z','FAN_R','PACK','PACK_Y','PACK_Z','MOUNT_Y','SLIDE','SLOT','BAFFLE_X','BAFFLE_TOP','LEFT_OPEN','LEDGE','OPEN','BOARD_BOX')},open('parameters.json','w'))
# Check connector bodies against the complete housing, including ribs and bosses.
for k in ('LAN0','LAN1','HDMI0','HDMI1','HDMI2','USB2','USB3','DC','TypeC','SD','CSI0','CSI1','SSDSlot','WifiSlot','DCPlug'):
    clearance=min(common.parts[k].distance(common.parts[part]) for part in ('Tub','Lid','BoardBolt0','BoardBolt1','BoardBolt2','BoardBolt3'))
    print('calc body to housing and board fasteners mm',k,round(clearance,3))
    # The foam frame is allowed to touch the board; the duct wall under it is 3 mm below.
    assert clearance>=1.0-1e-6,k
for name,minimum in [("Tub",.5),("NVMeSink",3)]:
    gap=common.parts["Battery"].distance(common.parts[name])
    print("calc battery to",name,"mm",round(gap,3))
    assert gap>=minimum-1e-6
add('DuctFoam',foam,'2b333b',(0,0,10))
finish()
