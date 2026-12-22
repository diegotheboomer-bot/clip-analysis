"""ARC with through-flow cooling: side intakes high up, fan in the floor blowing down. All mm.

Vented and splash-shielded, not sealed. Based on arc_proto/model.py.
Assumed design geometry unless attributed in README or arc_proto/PARTS."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'arc_proto')]
import cadquery as cq
import common
from common import add,finish,logo
from math import *
from shapely.geometry import LineString

# DXF 2310, top viewed from above. Heights and z offsets TODO: measure
PCB=(110,80,1.6); OX=-55; OY=-41.0; Z=58.9; DIE_H=3.4
HOLES=[(3,3),(107,3),(3,57),(107,57)]; HOLE_R=1.6
RJ_H=14; USB_H=16; HDMI_H=14; DC_H=11; C_H=4; FPC_H=3; DRIVE_H=5; CARD_H=5
# TODO: measure on purchased parts, including insulating jacket and cable breakout
PACK=(74.5,71,37.5); PACK_Z=11.6; CAM=(32,32,1.6); CAM_PITCH=26
DEPTH=17; FLAT_T=.25; BEND=5; STOCK=None
PORT_R=8; CAP_R=11; ANT=(36,1,9); SWITCH_R=9; THREAD_R=3.175
# Assumed machining and moulding choices
S=1.20; W=86*S; N=99; R=63*S; H=79.4; WALL=2.8
CORD=2.62; WIDTH=3.55; CRUSH=.25; GD=CORD*(1-CRUSH); TILT=25; YAW=44
from window import FRONT,LAND,RECESS,PUPIL_R
BASELINE=75
if __name__=="__main__" and len(sys.argv)>1:
    BASELINE=float(sys.argv[1])
GLASS=34.8
NOSE=140
ROLL=10
SIDE=tan(radians(YAW))
NY=cos(radians(YAW))*cos(radians(TILT))
SLOPE=tan(radians(TILT))/cos(radians(YAW))
EYE=BASELINE/2
EZ=40
EY=-NOSE+EYE*SIDE+FRONT/NY
P=4; A=radians(32.5); UP=(0,0,84)
# Fan body and 50 mm hole pitch from the Sunon 60x60x15 drawing. The rest are design choices.
FAN=(60,15); FAN_PITCH=50; FAN_Y=42.4; FAN_Z=6.0; FAN_R=28.5
PACK_Y=-24.5                    # pack turned 90 degrees and moved forward to make room for the fan
MOUNT_Y=-15.0                   # tripod thread, clear of the outlet and nearer the cameras and pack
MIC_U=29.0                      # microphone distance from the lens axis, outboard (board size assumed 14 x 12 x 3)
SLIDE=(50,60)                   # flat landing kept free for the quick-release plate
SLOT=(3.0,56,20,(35,41,47,53,59))  # intake slots: height, length, centre y, lower edges
BAFFLE_X=87.0; BAFFLE_TOP=66.5  # inner wall behind the slots: air goes up and over, water runs back out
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
def plan(d,z,h,n=N):
    return profile(d,z,h,n,W,R,A)
def band(d,t,z,h):
    return plan(d,z,h).cut(plan(d+t,z-.5,h+1))
def skin(d):
    return body(d,W,R,H,NOSE,EZ,SLOPE,NY,ROLL,SIDE)
outer=skin(0)
tub=outer.cut(skin(WALL)).cut(plan(30,70,20))
tub=tub.union(band(9,21,H-6,6).intersect(outer)).cut(band(25,WIDTH,H-GD,4))
tub=tub.cut(band(11.7,2.4,H-3,5))
lid=plan(10,H,5,131).edges('>Z').fillet(2).union(band(12.2,1.4,H-2.4,3))
add('Cord',band(25.1,3.35,H-GD,GD),BLACK,(0,0,58))
from shapely.geometry import Point,Polygon
def path(w):
    return LineString([(p.x,p.y) for p in (w.positionAt(i/1500) for i in range(1501))])
wire=plan(18.5,0,1).faces('>Z').val().outerWire()
route=path(wire)
start=route.project(Point(0,70))
stations=[36,80,120,148,max(167,route.length/2-74.4),route.length/2-20]
dist=sorted([(start+s*u)%route.length for s in (-1,1) for u in stations])
centers=[route.interpolate(t).coords[0] for t in dist]
span=max(y-x for x,y in zip(dist,dist[1:]+[dist[0]+route.length]))*wire.Length()/route.length
gland=path(plan(25,0,1).faces('>Z').val().outerWire())
floor=Polygon(path(outer.faces('<Z').val().outerWire()))
gap=min(gland.distance(Point(p)) for p in centers)
print('calc screws',len(centers),'max arc pitch',span,'min centre to groove',gap)
for label,r in [('through',1.7),('lid insert',2.2),('bottom counterbore',3.2)]:
    print('calc min planar clearance to gland',label,gap-r)
    assert gap-r>=3
print('calc minimum floor land',min(floor.boundary.distance(Point(p)) for p in centers)-3.2)
# The wide pair spans the fan. The lid edge there is straight 5 mm plate.
assert span<=74 and all(floor.contains(Point(p).buffer(3.2)) for p in centers)
tc=[];lc=[];boss=[]
for i,(x,y) in enumerate(centers):
    boss.append(zc(x,y,0,5,H-4).val());print('calc post',i,round(x,1),round(y,1))
    tc.append(zc(x,y,-1,1.7,84).union(zc(x,y,-1,3.2,4.5)).val())
    lc.append(zc(x,y,H-1,2.2,4.4).val())
    add('Stud'+str(i),ring(x,y,H,2.2,1.55,3.3),AU,UP)
    add('Bolt'+str(i),zc(x,y,3.5,1.5,H-.5).union(zc(x,y,1,2.9,2.5).cut(zc(x,y,.9,1.2,1.4))),SS,(0,0,-98))
# Assumed die-cut adhesive foot. Keep central metal landing and tether clear.
footprint=band(14.6,7.8,-.4,.4)
assert floor.boundary.distance(route)>3.9
footprint=footprint.cut(zc(0,FAN_Y,-1,FAN_R+4,2))
add('FootTrim',footprint,'414953',(0,0,-103))
cq.exporters.export(footprint.faces('>Z').wires(),'FootTrim.dxf')
tub=tub.union(cq.Compound.makeCompound(boss)).cut(cq.Compound.makeCompound(tc))
lid=lid.cut(cq.Compound.makeCompound(lc))
print('Lid',flush=True)
# Lid thermal contact
cx,cy=OX+41.26,OY+36.74
POST=14.5; pad=H-POST-Z-PCB[2]-DIE_H
assert .4<=pad<=2
lid=lid.union(b(cx,cy,H-POST/2,24,24,POST,2))
add('GapPad',b(cx,cy,H-POST-pad/2,23,23,pad),'91babc',(0,0,61))
# Fins under the lid in the free channel between the two connector rows, along the side-to-side flow.
fins=[b(1,y,H-6.2,96,1.8,12.6).val() for y in (-23.5,-17,18-29.7,.1+8.4,14.2)]
lid=lid.union(cq.Workplane(obj=cq.Compound.makeCompound(fins)))
add('Brand',logo(0,8,H+5,37),BLACK,UP)
add('Lid',lid,SILVER,UP)
cq.exporters.export(lid,'Lid.step')
print('calc pad',pad,'gross exposed lid projected mm2',plan(10,0,1,131).val().Volume())
# PCB keepouts
pcb=b(0,OY+40,Z+.8,*PCB,3)
for i,(u,v) in enumerate(HOLES):
    x,y=u+OX,v+OY
    pcb=pcb.cut(zc(x,y,Z-1,HOLE_R,4))
    # Solid offset-shoulder studs leave the PCB hole centres unchanged.
    # TODO: measure shoulder contact and stock fastener length.
    near_slot=i in (0,3)
    level=Z-8 if near_slot else Z
    tub=tub.union(zc(x,y,2,3.6,level-2))
    tub=tub.union(b(x,y+6,25,2.6,12,46))
    tub=tub.cut(zc(x,y,level-7,1.3,9))
    fast=zc(x,y,level-6,1.25,Z+1.6-level+6).union(zc(x,y,Z+1.6,2.4,2))
    if near_slot:
        sign=1 if i==0 else -1
        flat=b(x,y+sign*6.6,level+4,10,10,10)
        fast=fast.union(zc(x,y,level,3.1,8).cut(flat))
    add('BoardBolt'+str(i),fast,SS,(0,0,53))
add('T6',pcb,PCB_C,(0,0,32))
def top(name,x,y,w,d,h):
    add(name,b(OX+x,OY+y,Z+1.6+h/2,w,d,h),BLACK if name=='RK' else SS,(0,0,32))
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
    add(name,b(x+OX,y+OY,Z-h/2,l,22,h),PCB_C,(0,0,30))
    add(name+'Slot',b(x+OX+(-l/2 if l==80 else l/2),y+OY,Z-2,5,21,4).cut(b(x+OX,y+OY,Z-h/2,l,22,h)),BLACK,(0,0,30))
add('NVMeSink',b(-10,OY+18,Z-DRIVE_H-.9,66,21,1.8),SS,(0,0,30))
# blind antirotation stud in a captive metal foot. Outside tether tab.
foot=b(0,MOUNT_Y,4,47,38,8,6)
hexkey=cq.Workplane(origin=(0,MOUNT_Y,0)).polygon(6,13).extrude(6.4)
tub=tub.cut(foot).union(b(0,MOUNT_Y,6.6,52,43,8,6).cut(foot))
for x in (-17,17):
    for y in (MOUNT_Y-12,MOUNT_Y+12):
        foot=foot.cut(zc(x,y,2,1.4,8))
        tub=tub.cut(zc(x,y,7,1.7,5)).cut(zc(x,y,9.6,3.2,4))
        add(f'FootBolt{x}_{y}',zc(x,y,9.6,3,1).union(zc(x,y,2.5,1.4,7.1)),SS,(0,0,-35))
add('Foot',foot.cut(hexkey),SS,(0,0,-34))
add('Insert',hexkey.cut(zc(0,MOUNT_Y,-1,THREAD_R,9)),AU,(0,0,-50))
add('Battery',b(0,PACK_Y,PACK_Z+PACK[2]/2,*PACK,3),'26394b',(0,0,12))
print('calc battery gap to PCB',Z-PACK_Z-PACK[2],'to sink',Z-DRIVE_H-1.8-PACK_Z-PACK[2])
for s in (-1,1):
    tub=tub.union(b(s*(PACK[0]/2+2.1),PACK_Y,14,3,PACK[1],24))
    tub=tub.union(b(s*35.6,PACK_Y+PACK[1]/2+1.35,14,9,1.5,24)).union(b(s*32,PACK_Y-PACK[1]/2-1.6,14,16,2,24))
    add('Aerial'+str(s),b(s*(W-WALL-2.2),2,26,ANT[1],ANT[0],ANT[2]),PCB_C)
add('ThermistorLead',zc(PACK[0]/2+1.7,PACK_Y,31,.45,21),ORANGE)
add('PowerLead',yc(31,PACK_Y+PACK[1]/2,38,2.8,12),BLACK)
# Electrical service through the rear. Optional data bore supplied blank.
for name,x,r in [('Charge',-22,PORT_R),('DataBlank',22,PORT_R)]:
    tub=tub.cut(yc(x,R-10,46,r,15))
    add(name,yc(x,R-19,46,r,19).union(yc(x,R,46,CAP_R,2)),BLACK)
tub=tub.union(b(49,R+4,19,17,18,8,4)).cut(zc(49,R+7,10,3.2,20))
# Orange key on continuous dielectric wall
add('Piezo',zc(0,-52,H-3,8,3),SS)
add('Key',zc(0,-52,H+5,SWITCH_R,.9),ORANGE,UP)
# Fan in the floor, blowing down. Screws come from inside into blind pads.
pads=cq.Workplane(obj=cq.Compound.makeCompound([zc(u*FAN_PITCH/2,FAN_Y+v*FAN_PITCH/2,0,5.5,FAN_Z).val() for u in (-1,1) for v in (-1,1)]))
collar=ring(0,FAN_Y,1.5,FAN_R+2,FAN_R,FAN_Z-1.5)
tub=tub.union(pads.intersect(outer)).union(collar.intersect(outer)).cut(zc(0,FAN_Y,-1,FAN_R,FAN_Z+1))
for q in (0,60,120):   # finger guard, set back from the floor face
    tub=tub.union(b(0,0,3.3,2*FAN_R+1,2,2.6).rotate((0,0,0),(0,0,1),q).translate((0,FAN_Y,0)))
add('FanMesh',zc(0,FAN_Y,1.4,FAN_R-.2,.5),'20262c',(0,0,-60))
fan=b(0,FAN_Y,FAN_Z+FAN[1]/2,FAN[0]-.4,FAN[0]-.4,FAN[1],3).cut(zc(0,FAN_Y,FAN_Z-1,FAN_R,FAN[1]+2))
fan=fan.union(zc(0,FAN_Y,FAN_Z+1,13,FAN[1]-2))
for q in (45,135):fan=fan.union(b(0,0,FAN_Z+1,59,3,1.6).rotate((0,0,0),(0,0,1),q).translate((0,FAN_Y,0)))
for i in range(7):
    fan=fan.union(b(19.5,0,0,17,12,1.4).rotate((0,0,0),(1,0,0),38).translate((0,FAN_Y,FAN_Z+8.5)).rotate((0,FAN_Y,0),(0,FAN_Y,1),i*360/7))
for u in (-1,1):
    for v in (-1,1):
        x,y=u*FAN_PITCH/2,FAN_Y+v*FAN_PITCH/2
        fan=fan.cut(zc(x,y,FAN_Z-1,2.15,FAN[1]+2)); tub=tub.cut(zc(x,y,1.6,1.3,6))
        add(f'FanScrew{u}{v}',zc(x,y,FAN_Z+FAN[1],3.2,2.2).union(zc(x,y,2,1.25,FAN_Z+FAN[1]-2)),SS,(0,0,20))
add('Fan',fan,'2b333b',(0,0,8))
# Side intakes. The slots slope up going in, the pocket floor drains out of the lowest slot.
sh,sl,sy,sz=SLOT
for s in (-1,1):
    pocket=b(s*(BAFFLE_X+7),sy,(sz[0]-3+BAFFLE_TOP)/2,14,sl+8,BAFFLE_TOP-sz[0]+3).intersect(outer)
    room=b(s*(BAFFLE_X+1.6+20),sy,(sz[0]-1+90)/2,40,sl+4.8,90-sz[0]+1).intersect(skin(WALL)).cut(b(0,sy,90,300,100,2*(90-H+6)))
    tub=tub.union(pocket.cut(room).cut(b(s*(BAFFLE_X+7),sy,H,60,100,2*(H-BAFFLE_TOP))))
    for z in sz:
        cutter=b(0,0,0,24,sl,sh).edges('|X').fillet(1.45).rotate((0,0,0),(0,1,0),s*25).translate((s*(W-1),sy,z+sh/2))
        tub=tub.cut(cutter.intersect(b(s*(BAFFLE_X+1.7+30),sy,60,60,100,60)))
# Recess the black finish and ring by the paint thickness so all surfaces are flush.
mask=cq.Workplane('YZ',origin=(-140,0,0)).moveTo(-200,13.2).lineTo(-72,13.2).threePointArc((-37,18),(-12,40)).threePointArc((-37,61),(-72,64)).lineTo(-200,64).close().extrude(280)
finish_skin=outer.cut(skin(.12))
visor=finish_skin.intersect(mask).intersect(b(0,0,43.2,360,450,60))
stripe=finish_skin.intersect(b(0,0,12.55,360,450,1.3))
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
bracket=bracket.union(b(0,EY-2.95,44,2*(EYE-20),1.9,4))
# twin screws accessible from above through a flanged bridge foot
by=EY+21.5
bracket=bracket.union(b(0,EY+10,44,7,28,4)).union(b(0,by,28,8,7,31)).union(b(0,by,12,30,10,4,2))
for s in (-1,1):
    tub=tub.union(zc(10*s,by,2,4.5,8)).cut(zc(10*s,by,4,1.3,8))
    bracket=bracket.cut(zc(10*s,by,8,1.6,8))
    add('Anchor'+str(s),zc(10*s,by,5,1.25,9).union(zc(10*s,by,14,2.4,2)),SS,(0,0,33))
assert len(bracket.solids().vals())==len(tub.solids().vals())==1
print('calc bracket solids',len(bracket.solids().vals()),'tub solids',len(tub.solids().vals()))
cq.exporters.export(bracket,'Bracket.step')
add('Bracket',bracket,SS,(0,0,22))
add('Visor',visor,BLACK)
add('Tub',tub,WHITE,printed=True)
import json
json.dump({k:globals()[k] for k in ('TILT','YAW','EYE','EY','EZ','H','OY','Z','S','NOSE','SLOPE','SIDE','GLASS','BASELINE','PUPIL_R','BEND','FLAT_T','CRUSH','CORD','GD','WIDTH','R','W','WALL','FAN','FAN_Y','FAN_Z','FAN_R','PACK','PACK_Y','PACK_Z','MOUNT_Y','SLIDE','SLOT','BAFFLE_X','BAFFLE_TOP','OX')},open('parameters.json','w'))
# Check connector bodies against the complete housing, including ribs and bosses.
for k in ('LAN0','LAN1','HDMI0','HDMI1','HDMI2','USB2','USB3','DC','TypeC','SD','CSI0','CSI1','SSDSlot','WifiSlot','PowerLead'):
    clearance=min(common.parts[k].distance(common.parts[part]) for part in ('Tub','Lid','BoardBolt0','BoardBolt1','BoardBolt2','BoardBolt3'))
    print('calc body to housing and board fasteners mm',k,round(clearance,3))
    assert clearance>=2-1e-6,k
for name,minimum in [("Tub",.5),("NVMeSink",3)]:
    gap=common.parts["Battery"].distance(common.parts[name])
    print("calc battery to",name,"mm",round(gap,3))
    assert gap>=minimum-1e-6
finish()
