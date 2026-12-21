"""ARC bench prototype. All mm. Assumed design geometry unless attributed in PARTS."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cadquery as cq
import common
from common import add,finish,logo
from math import *
from shapely.geometry import LineString

# DXF 2310, top viewed from above. Heights and z offsets TODO: measure
PCB=(110,80,1.6); OX=-55; OY=-34; Z=61; DIE_H=3.4
HOLES=[(3,3),(107,3),(3,57),(107,57)]; HOLE_R=1.6
RJ_H=14; USB_H=16; HDMI_H=14; DC_H=11; C_H=4; FPC_H=3; DRIVE_H=5; CARD_H=5
# TODO: measure on purchased parts, including insulating jacket and cable breakout
PACK=(71,74.5,37.5); PACK_Z=11.1; CAM=(32,32,1.6); CAM_PITCH=26
DEPTH=17; FLAT_T=.25; BEND=5; STOCK=None
PORT_R=8; CAP_R=11; ANT=(36,1,9); SWITCH_R=9; THREAD_R=3.175
# Assumed machining and moulding choices
S=1.36; W=86*S; N=109; R=63*S; H=82; WALL=2.8
CORD=2.62; WIDTH=3.55; CRUSH=.25; GD=CORD*(1-CRUSH); TILT=25; YAW=44
from window import FRONT,LAND,RECESS,PUPIL_R
BASELINE=75
if __name__=="__main__" and len(sys.argv)>1:
    BASELINE=float(sys.argv[1])
GLASS=32.7
NOSE=155
SIDE=tan(radians(YAW))
NY=cos(radians(YAW))*cos(radians(TILT))
SLOPE=tan(radians(TILT))/cos(radians(YAW))
EYE=BASELINE/2
EZ=40
EY=-NOSE+EYE*SIDE+FRONT/NY
P=4; A=radians(32.5); UP=(0,0,84)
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
def plan(d,z,h):
    w=W-d; nose=-N+d/cos(A); back=R-d; corner=nose+w*tan(A)
    v=cq.Workplane(origin=(0,0,z)).polyline([(0,nose),(w,corner),(w,back),(-w,back),(-w,corner)]).close().extrude(h)
    for y,r in [(nose,34),(corner,50),(back,65)]:
        v=v.edges('|Z').filter(lambda e:abs(e.Center().y-y)<1e-4).fillet(r-d)
    return v
def band(d,t,z,h):
    return plan(d,z,h).cut(plan(d+t,z-.5,h+1))
# Shoulder has closed hard stop faces and a stepped skirt outside the seal.
def skin(d):
    # Offset all planes normal to their face; both forward planes share the lens normals.
    w=W-d
    points=[]
    for z in (d,H-d):
        y=-NOSE-(z-EZ)*SLOPE+d/NY
        points.append([(0,y,z),(w,y+w*SIDE,z),(w,R-d,z),(-w,R-d,z),(-w,y+w*SIDE,z)])
    a,c=points
    def face(ps):
        return cq.Face.makeFromWires(cq.Wire.makePolygon(ps,close=True))
    faces=[face(a[::-1]),face(c)]+[face([a[i-1],a[i],c[i],c[i-1]]) for i in range(5)]
    v=cq.Workplane(obj=cq.Solid.makeSolid(cq.Shell.makeShell(faces)))
    for test,r in [(lambda e:abs(e.Center().x)<.1,26),(lambda e:e.Center().y<0,43),(lambda e:e.Center().y>0,58)]:
        v=v.edges().filter(lambda e: e.BoundingBox().zlen>H/2 and test(e)).fillet(r-d)
    v=v.edges().filter(lambda e:e.BoundingBox().zlen<.001 and e.Center().z>40).fillet(13-d)
    return v.edges().filter(lambda e:e.BoundingBox().zlen<.001 and e.Center().z<40).fillet(8.5-d)
outer=skin(0)
tub=outer.cut(skin(WALL)).cut(plan(30,70,20))
tub=tub.union(band(9,21,76,6).intersect(outer)).cut(band(25,WIDTH,H-GD,4))
tub=tub.cut(band(13.5,2.4,79,5))
lid=plan(13,H,5).edges('>Z').fillet(2).union(band(14,1.4,79.6,3))
add('Cord',band(25.1,3.35,H-GD,GD),BLACK,(0,0,58))
from shapely.geometry import Point,Polygon
def path(w):
    return LineString([(p.x,p.y) for p in (w.positionAt(i/1500) for i in range(1501))])
wire=plan(18.5,0,1).faces('>Z').val().outerWire()
route=path(wire)
start=route.project(Point(0,70))
stations=[14,59,101,149,197,225,262]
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
assert span<=50 and all(floor.contains(Point(p).buffer(3.2)) for p in centers)
tc=[];lc=[];boss=[]
for i,(x,y) in enumerate(centers):
    boss.append(zc(x,y,0,4.7,78).val())
    tc.append(zc(x,y,-1,1.7,84).union(zc(x,y,-1,3.2,4.5)).val())
    lc.append(zc(x,y,81,2.2,4.8).val())
    add('Stud'+str(i),ring(x,y,H,2.2,1.55,3.6),AU,UP)
    add('Bolt'+str(i),zc(x,y,3.5,1.5,81.7).union(zc(x,y,1,2.9,2.5).cut(zc(x,y,.9,1.2,1.4))),SS,(0,0,-98))
# Assumed die-cut adhesive foot. Keep central metal landing and tether clear.
footprint=band(14.6,7.8,-.4,.4)
assert floor.boundary.distance(route)>3.9
add('FootTrim',footprint,'414953',(0,0,-103))
cq.exporters.export(footprint.faces('>Z').wires(),'FootTrim.dxf')
tub=tub.union(cq.Compound.makeCompound(boss)).cut(cq.Compound.makeCompound(tc))
lid=lid.cut(cq.Compound.makeCompound(lc))
print('Lid',flush=True)
# Lid thermal contact
cx,cy=OX+41.26,OY+36.74
POST=15; pad=H-POST-Z-PCB[2]-DIE_H
assert .4<=pad<=2
lid=lid.union(b(cx,cy,H-POST/2,24,24,POST,2))
add('GapPad',b(cx,cy,H-POST-pad/2,23,23,pad),'91babc',(0,0,61))
lid=lid.cut(cq.Compound.makeCompound([b(s*(36+j*6),9,87,2,46-j*3,1.6,.9).val() for s in (-1,1) for j in range(4)]))
add('Brand',logo(0,8,87,37),BLACK,UP)
add('Lid',lid,SILVER,UP)
cq.exporters.export(lid,'Lid.step')
print('calc pad',pad,'gross exposed lid projected mm2',plan(13,0,1).val().Volume())
# PCB keepouts
pcb=b(0,6,Z+.8,*PCB,3)
for i,(u,v) in enumerate(HOLES):
    x,y=u+OX,v+OY
    pcb=pcb.cut(zc(x,y,Z-1,HOLE_R,4))
    tub=tub.union(zc(x,y,2,3.6,Z-2)).cut(zc(x,y,Z-7,1.3,9))
    tub=tub.union(b(x+copysign(12,x),y,26,24,2.6,48))
    add('BoardBolt'+str(i),zc(x,y,Z-6,1.25,7.6).union(zc(x,y,Z+1.6,2.4,2)),SS,(0,0,53))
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
add('NVMeSink',b(-10,-16,Z-DRIVE_H-.9,66,21,1.8),SS,(0,0,30))
# blind antirotation stud in a captive metal foot. Outside tether tab.
foot=b(0,0,4,47,38,8,6)
hexkey=cq.Workplane().polygon(6,13).extrude(7)
tub=tub.cut(foot).union(b(0,0,6.6,52,43,8,6).cut(foot))
for x in (-17,17):
    for y in (-12,12):
        foot=foot.cut(zc(x,y,2,1.4,8))
        tub=tub.cut(zc(x,y,7,1.7,5)).cut(zc(x,y,9,3.2,4))
        add(f'FootBolt{x}_{y}',zc(x,y,9,3,1.5).union(zc(x,y,2.5,1.4,6.5)),SS,(0,0,-35))
add('Foot',foot.cut(hexkey),SS,(0,0,-34))
add('Insert',hexkey.cut(zc(0,0,-1,THREAD_R,9)),AU,(0,0,-50))
add('Battery',b(0,5,PACK_Z+PACK[2]/2,*PACK,3),'26394b',(0,0,12))
print('calc battery gap to PCB',Z-PACK_Z-PACK[2],'to sink',Z-DRIVE_H-1.8-PACK_Z-PACK[2])
for s in (-1,1):
    tub=tub.union(b(s*38,5,14,3,75,24))
    tub=tub.union(b(0,5+s*39.75,12,68,3,20))
    add('Aerial'+str(s),b(s*(W-WALL-.5),4,44,ANT[1],ANT[0],ANT[2]),PCB_C)
add('ThermistorLead',zc(36,5,31,.45,23),ORANGE)
add('PowerLead',yc(4,42.25,25,2.8,30),BLACK)
# Electrical service through the rear. Optional data bore supplied blank.
for name,x,r in [('Charge',-29,PORT_R),('DataBlank',28,PORT_R),('Vent',0,2)]:
    tub=tub.cut(yc(x,R-10,46,r,15))
    if name=='Vent':add(name,yc(x,R-WALL-.35,46,6,.35),BLACK)
    else:add(name,yc(x,R-19,46,r,19).union(yc(x,R,46,CAP_R,2)),BLACK)
tub=tub.union(b(59,R+4,19,17,18,8,4)).cut(zc(59,R+7,10,3.2,20))
# Orange key on continuous dielectric wall
add('Piezo',zc(0,-53,79,8,3),SS)
add('Key',zc(0,-53,87,SWITCH_R,.9),ORANGE,UP)
# open desiccant sleeve
tub=tub.union(b(80,0,9,24,16,14,2).cut(b(80,0,11,19,11,14)))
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
by=EY+46
bracket=bracket.union(b(0,EY+21,44,7,50,4)).union(b(0,by,28,8,7,31)).union(b(0,by,12,30,10,4,2))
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
json.dump({k:globals()[k] for k in ('TILT','YAW','EYE','EY','EZ','NOSE','SLOPE','SIDE','GLASS','BASELINE','PUPIL_R','BEND','FLAT_T','CRUSH','CORD','GD','WIDTH')},open('parameters.json','w'))
finish()
