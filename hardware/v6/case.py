"""HAUK v6 | mm. +Y rear, +Z up. Run from hardware/v6."""
from pathlib import Path
from math import sin,cos,tan,radians,hypot,sqrt,dist
import cadquery as cq
from svgpathtools import svg2paths
import numpy as np
import sys

# Procurement dimensions. All hole patterns, connectors and component heights provisional.
PCB=(100,72,1.6); BOARD_AT=(0,12,34); BOARD_HOLES=(92,64)
SINK=(54,44,20); FAN=(40,40,7); CHIP_HEIGHT=3
CAM=(32,32,1.6); CAM_HOLES=(26,26); LENS_D=16; LENS_DEPTH=18
HFOV=75; OVERLAP=10; ASPECT=16/9; PUPIL_RADIUS=3; PUPIL_SETBACK=1.5
FPC_LENGTH=150; FPC_ENDS=5; FPC_RADIUS=4; FPC_WIDTH=11; FPC_THICK=.35; FPC_PINS=31; FPC_PITCH=.3
WINDOW_D=25; WINDOW_T=2; CLEAR_D=21.4; FRONT_GAP=1.2
PACK=(84,70,21); BMS=(50,20,5); PACK_Y=4
CHARGER=(40,30,8); FUSE=(30,10,10); PORT_RADIUS=7
WIRE_RADIUS=1.35 # 2.7 OD jacket, check selected 16–18 AWG pair

BOARD_PLUG=(16,11,7); USB_D=3.6
MIC=(16,10,9); MIC_AT=(0,60,45); MIC_PLUG=(12,13,7)
BUTTON_D=19; BUTTON_DEPTH=33; CAP_D=23; BUTTON_Y=-35
HUB_D=9.4; THREAD_DEPTH=7.0; THREAD_D=6.35; STUD_PROJECTION=7; LEAD=.55
M3_INSERT=(4.6,6); M25_INSERT=(3.8,5); M2_INSERT=(3.2,4)
# Estimated dry masses g, including mounting hardware in grouped estimates
MASSES=dict(cells=280,rock=85,sink=57,fan=20,camera=20,button=32,pd=15,mic=8)
MOUNT=(0,-2); NYLON_G_CC=1.01
# Envelope
HALF=88; NOSE=100; BACK=68; HEIGHT=72; WALL=2.3; SPLIT=28
EYE_X=32; EYE_Z=48.5; YAW=(HFOV-OVERLAP)/2
a=radians(YAW); m=tan(a)
SEAM=[(s*x,y) for s in (-1,1) for x,y in [(79,-13),(79,13),(51,58),(54,-55)]]
BLUE='122634'; WHITE='edf0ef'; ORANGE='f28c28'; BLACK='191f25'; RUBBER='353d45'
STEEL='88949d'; DARK='273139'; GREEN='14625c'; GOLD='e1ad5d'
parts={}; colors={}; printed=[]; motion={}; grams={}
def add(name,shape,color,shift=(0,0,0),printable=False,mass=None):
    v=shape.val() if isinstance(shape,cq.Workplane) else shape
    assert v.isValid() and v.Volume()>0,name
    if printable:
        assert len(v.Solids())==1,name
        printed.append(name)
        mass=v.Volume()*NYLON_G_CC/1000
    parts[name]=v; colors[name]=color; motion[name]=shift
    grams[name]=mass if mass is not None else v.Volume()/1000
    return v
def box(center,size,r=0):
    b=cq.Workplane('XY').box(*size)
    if r:b=b.edges('|Z').fillet(r)
    return b.translate(center)
def zc(x,y,z,r,h):
    return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)
def yc(x,y,z,r,h):
    return zc(x,z,-y-h,r,h).rotate((0,0,0),(1,0,0),90)
def ring(x,y,z,r,R,h):
    return zc(x,y,z,R,h).cut(zc(x,y,z-1,r,h+2))
def yr(r,R,y,h):
    return yc(0,y,0,R,h).cut(yc(0,y-1,0,r,h+2))
def profile(d,start,end):
    w=HALF-d; tip=-NOSE+d/cos(a); back=BACK-d
    q=cq.Workplane('XY',origin=(0,0,start)).polyline([(0,tip),(w,tip+w*m),(w,back),(-w,back),(-w,tip+w*m)]).close().extrude(end-start)
    for y,r in [(tip,19),(tip+w*m,34),(back,43)]:
        q=q.edges('|Z').filter(lambda e:abs(e.Center().y-y)<.01).fillet(r-d)
    return q
def band(d,t,z,h):
    return profile(d,z,z+h).cut(profile(d+t,z-1,z+h+1))
def hull(d):
    return profile(d,d,HEIGHT-d).edges('not |Z').fillet(7.5-d)
print('Building shell',flush=True)
shell=hull(0).cut(hull(WALL))
lo=shell.intersect(box((0,0,SPLIT-75),(300,300,150)))
hi=shell.intersect(box((0,0,SPLIT+75),(300,300,150)))
lo=lo.union(band(1,4.6,SPLIT-4,4)).cut(band(1.45,3.05,SPLIT-.8,2))
hi=hi.union(band(1,4.6,SPLIT,3.5))
add('FoamSeal',band(1.6,2.75,SPLIT-.8,.8),RUBBER,(0,0,-12))
# Visible orange reveal, bonded in a shallow rebate
lo=lo.cut(band(0,1.05,SPLIT-2,2))
add('Belt',band(0,1,SPLIT-1.95,1.9),ORANGE,(0,0,-18))
for i,(x,y) in enumerate(SEAM):
    # webs connect each boss to the wall
    dx,dy=(0,9) if y>50 else ((4 if x>0 else -4,-8) if y<-50 else (9 if x>0 else -9,0))
    def boss(z,h):
        return zc(x,y,z,4.7,h).union(box((x+dx*.5,y+dy*.5,z+h/2),(abs(dx)+3,abs(dy)+3,h))).intersect(profile(1,z-1,z+h+1))
    # M3 x 12 from below, head seats 6 mm below split
    lo=lo.union(boss(17,SPLIT-17)).union(zc(x,y,0,4.7,19).intersect(hull(.65))).cut(zc(x,y,-1,3.45,SPLIT-5)).cut(zc(x,y,0,1.7,45))
    hi=hi.union(boss(SPLIT,10)).cut(zc(x,y,SPLIT-1,M3_INSERT[0]/2,8))
    add('Socket3_'+str(i),ring(x,y,SPLIT,1.55,M3_INSERT[0]/2,M3_INSERT[1]),GOLD)
    add('Close_'+str(i),zc(x,y,SPLIT-6,1.5,12).union(zc(x,y,SPLIT-9,2.85,3).cut(zc(x,y,SPLIT-9,1.25,1.5))),STEEL,(0,0,-61))
print('Battery',flush=True)
# Removable bottom hatch with perimeter lap, blind threaded boss and isolating roof
pw,pd,ph=PACK
def slab(w,d,z,h,r=5):
    return box((0,PACK_Y,z+h/2),(w,d,h),r)
lo=lo.union(slab(114,100,1,6).cut(slab(94,80,0,9)))
lo=lo.cut(slab(106,92,-1,5.6)).cut(slab(94,80,-1,9))
hatch=slab(105.4,91.4,0,3.8)
seal=slab(96.8,85.6,3.8,.8).cut(slab(94.2,81,3,2))
add('HatchSeal',seal,RUBBER,(0,0,-37))
# Narrow upstanding tray and solid roof
tray=slab(94,80,6.6,22.9).cut(slab(88,74,5,22.5,2))
tray=tray.cut(yc(0,39,13,2,10))
lo=lo.union(tray).cut(yc(0,62,13,2,10))
add('Breather',yc(0,68,13,4,.65),RUBBER)
# Sealed cable gland at front edge
for j,x in enumerate([-13]):
    lo=lo.cut(yc(x,-38,17,3.5,8))
    add('Gland'+str(j),yc(x,-36,17,3.45,3).cut(yc(x,-37,17,3,6)),BLACK)
for j,(x,y) in enumerate([(x,y) for x in (-50,50) for y in (-32,18,40)]):
    lo=lo.union(zc(x,y,5,4,7)).cut(zc(x,y,4.6,2.3,8))
    add('HatchInsert'+str(j),ring(x,y,4.6,1.55,2.3,6),GOLD)
    hatch=hatch.cut(zc(x,y,-1,1.65,7)).cut(zc(x,y,-1,2.95,3))
    add('HatchScrew'+str(j),zc(x,y,2,1.5,8).union(zc(x,y,.2,2.75,1.8)),STEEL,(0,0,-54))
# Thin compressible cradle. BMS sits outside cell envelope on the divider side.
for j,(x,y) in enumerate([(x,y) for x in (-32,32) for y in (-18,26)]):
    add('Pad'+str(j),box((x,y,4.5),(14,18,1.4)),RUBBER,(0,0,-33))
    add('TopPad'+str(j),box((x,y,26.85),(14,18,1.3)),RUBBER)
for i in range(4):
    add('Cell'+str(i),yc((i-1.5)*pw/4,PACK_Y-pd/2,5.2+ph/2,ph/2,pd),BLUE,(0,0,-29),mass=MASSES['cells']/4)
add('BMS',box((-60,4,16),(BMS[2],BMS[0],BMS[1])),GREEN,mass=10)
lo=lo.union(box((-64,4,12),(3,49,21)))
# Removable structural keel crossmember, machined as one piece with the tapped hub.
# Four independent flush countersunk fixings. No contact with hatch or hatch hardware.
mx,my=MOUNT
BAR_T=2.65; BAR_BASE=-.45; BAR_TOP=BAR_BASE+BAR_T
FIXINGS=[(x,y) for x in [-70,70] for y in [-7,5]]
bridge=box((mx,my,BAR_BASE+BAR_T/2),(154,26,BAR_T),5)
bridge=bridge.union(zc(mx,my,BAR_BASE,HUB_D/2,THREAD_DEPTH))
bridge=bridge.cut(zc(mx,my,-1,THREAD_D/2,10))
hatch=hatch.cut(box((0,my,.825),(120,27,3.65))).cut(zc(mx,my,0,6,6))
# Radial silicone wiper in the hatch bore. It seals against the hub, not the tripod foot.
add('Wiper',ring(mx,my,2.7,HUB_D/2,6,1.05),RUBBER)
for side in (-1,1):
    lo=lo.union(box((side*66.75,my,3.05),(27.5,32,4.1),2))
lo=lo.cut(box((0,my,.825),(155,27,3.65),5))
# Preserve screwdriver tunnels through the new reinforcement.
for x,y in SEAM:
    if abs(x)>75:lo=lo.cut(zc(x,y,-1,3.45,SPLIT-5))
for j,(x,y) in enumerate(FIXINGS):
    # Local pads stand proud of the recessed floor and carry the bridge.
    seat=zc(x,y,BAR_TOP,5.6,8.5)
    lo=lo.union(seat).cut(zc(x,y,1,2.3,8.2))
    add('KeelInsert'+str(j),ring(x,y,BAR_TOP,1.55,2.3,6),GOLD)
    bridge=bridge.cut(zc(x,y,-1,1.7,5)).cut(cq.Solid.makeCone(3.2,1.7,1.5,(x,y,BAR_BASE)))
    bolt=zc(x,y,1,1.5,6.65).union(cq.Workplane(obj=cq.Solid.makeCone(3,1.5,1.5,(x,y,-.35))))
    add('BridgeBolt'+str(j),bolt,STEEL,(0,0,-68))
add('KeelBridge',bridge,STEEL,(0,0,-54),mass=bridge.val().Volume()*.00281)
add('Grip',ring(mx,my,-.65,5,12,.2),BLACK,(0,0,-55))
add('Hatch',hatch,WHITE,(0,0,-43),True)

print('Optics',flush=True)
camera_y=-NOSE+EYE_X*m
def eye(obj,s):
    return obj.rotate((0,0,0),(0,0,1),s*YAW).translate((s*EYE_X,camera_y,EYE_Z))
seat=WINDOW_D/2+.24
plane=FRONT_GAP+LENS_DEPTH
for s,k in [(-1,'L'),(1,'R')]:
    def local(q):return eye(q,s)
    def forward(n):return (s*n*sin(a),-n*cos(a),0)
    # Rear-loaded glazing. Integral front lip and seat.
    collar=yc(0,-WINDOW_T-1.6,0,18,WINDOW_T+3.4).edges('<Y').fillet(.65)
    hi=hi.union(local(collar))
    hi=hi.cut(local(yc(0,-7,0,CLEAR_D/2,12))).cut(local(yc(0,-WINDOW_T,0,seat,7)))

    add('Glass'+k,local(yc(0,-WINDOW_T,0,WINDOW_D/2,WINDOW_T)), '304254',forward(29))
    add('Seal'+k,local(yr(WINDOW_D/2,seat,-WINDOW_T,WINDOW_T)),RUBBER,forward(29))

    add('Accent'+k,local(yr(15.15,16.9,-WINDOW_T-1.71,.11)),ORANGE,forward(36))
    # M12 barrel, dark optical train
    add('Lens'+k,local(yc(0,FRONT_GAP,0,LENS_D/2,LENS_DEPTH)),BLUE,forward(-8),mass=6)
    carrier=box((0,plane-2.1,0),(33,4.2,33)).cut(yc(0,13,0,9,10))
    board=box((0,plane+CAM[2]/2,0),(CAM[0],CAM[2],CAM[1]))
    for j,(u,v) in enumerate([(u,v) for u in (-1,1) for v in (-1,1)]):
        x,z=u*CAM_HOLES[0]/2,v*CAM_HOLES[1]/2
        board=board.cut(yc(x,plane-1,z,1.17,6))
        carrier=carrier.cut(yc(x,plane-5,z,1.6,6))
        if v<0:
            carrier=carrier.union(box((x,11,-15),(6,8,4))).cut(zc(x,10,-19,1.15,8))
            rail=box((x,7.3,-9.5),(6,11.4,7)).cut(zc(x,10,-14,1.6,6))
            hi=hi.union(local(rail))
            add(f'FootNut{k}{j}',local(ring(x,10,-13,1.05,1.6,4)),GOLD)
            add(f'FootBolt{k}{j}',local(zc(x,10,-17,1,8).union(zc(x,10,-18.7,1.9,1.7))),STEEL,(0,0,-18))

        add(f'CamNut{k}{j}',local(yc(x,plane-4,z,1.6,4).cut(yc(x,plane-5,z,1.05,6))),GOLD)
        add(f'CamBolt{k}{j}',local(yc(x,plane+CAM[2]-5,z,1,5).union(yc(x,plane+CAM[2],z,1.85,1.6))),STEEL,forward(-17))
    add('Carrier'+k,local(carrier),DARK,forward(-9),True)
    add('Camera'+k,local(board),GREEN,forward(-9),mass=MASSES['camera']-6)
# Curved eye shield. A tapered wing wrapping both front facets.
mask=(cq.Workplane('XZ',origin=(0,-30,0)).moveTo(0,49)
      .spline([(13,46),(30,40.5),(45,42),(57,48),(70,60),(76,69),(73,72),(52,73.5),(30,73.9),(12,73),(0,72)],includeCurrent=True)
      .mirrorY().extrude(90).translate((0,0,-11)))
shield=band(-1.6,2.3,28,39).intersect(mask)
for s in (-1,1):
    shield=shield.cut(eye(yc(0,-6,0,18.3,12),s))
hi=hi.union(shield)
print('Board',flush=True)
X,Y,Z=BOARD_AT
pcb=box((X,Y,Z+PCB[2]/2),PCB,3)
for j,(u,v) in enumerate([(u,v) for u in (-1,1) for v in (-1,1)]):
    x,y=X+u*BOARD_HOLES[0]/2,Y+v*BOARD_HOLES[1]/2
    pcb=pcb.cut(zc(x,y,Z-1,1.42,6))
    cz=Z+PCB[2]
    hi=hi.union(ring(x,y,cz,1.9,4.2,HEIGHT-1-cz).union(zc(x,y,cz+8,2.1,HEIGHT-cz-10)))
    add(f'RockNut{j}',ring(x,y,cz,1.32,1.9,5),GOLD)
    add(f'RockBolt{j}',zc(x,y,Z,1.25,8).union(zc(x,y,Z-2.1,2.35,2.1)),STEEL,(0,0,-12))
add('Rock',pcb,GREEN,mass=MASSES['rock'])
thermal=Z+PCB[2]+CHIP_HEIGHT
add('SoC',box((X,Y,thermal-CHIP_HEIGHT/2),(28,28,CHIP_HEIGHT)),BLACK)
sink=box((X,Y,thermal+1.5),(SINK[0],SINK[1],3))
for x in np.linspace(-SINK[0]/2+1,SINK[0]/2-1,14):
    sink=sink.union(box((X+x,Y,thermal+SINK[2]/2),(1.2,SINK[1],SINK[2])))
add('Sink',sink,STEEL,(0,0,8),mass=MASSES['sink'])
fz=thermal+SINK[2]
fan=box((X,Y,fz+FAN[2]/2),FAN,3).cut(zc(X,Y,fz-1,18,14))
rotor=zc(X,Y,fz+1,7,FAN[2]-2)
for angle in range(0,360,45):
    rotor=rotor.union(box((10,2,0),(13,5,4),2).rotate((0,0,0),(0,0,1),angle).translate((X,Y,fz+FAN[2]/2)))
add('Fan',fan.union(rotor),BLACK,(0,0,18),mass=MASSES['fan'])
# Charge module above left rear PCB margin and sealed rear bulkhead
add('IP2368',box((-52,19,51),CHARGER,2),GREEN,mass=16)
hi=hi.union(box((-52,19,62.5),(32,6,15)))
hi=hi.cut(yc(-33,63,55,PORT_RADIUS+.2,9))
add('USB_C',yc(-33,49,55,PORT_RADIUS,19),STEEL,mass=9)
add('PortSeal',yc(-33,68,55,9,.7),RUBBER)
add('Cap',yc(-33,68.7,55,9,3).edges('>Y').fillet(1),BLACK)
add('Fuse',box((58,-9,48),FUSE,1),RUBBER,mass=8)
hi=hi.union(box((58,-9,61.5),(24,5,17)))
add('PDplug',box((50+BOARD_PLUG[0]/2,8,40),BOARD_PLUG,1),BLACK)

# Sealed panel switch
hi=hi.cut(zc(0,BUTTON_Y,HEIGHT-8,BUTTON_D/2+.2,12))
add('Switch',zc(0,BUTTON_Y,HEIGHT-BUTTON_DEPTH,BUTTON_D/2,BUTTON_DEPTH).union(ring(0,BUTTON_Y,HEIGHT,8.35,CAP_D/2,2).edges('>Z').fillet(.65)),BLACK,(0,0,67),mass=MASSES['button'])
add('Locknut',ring(0,BUTTON_Y,HEIGHT-WALL-4,9.55,12,4),STEEL,(0,0,18))
add('LED',ring(0,BUTTON_Y,HEIGHT,7,8.35,2.1),ORANGE,(0,0,67))
add('Key',zc(0,BUTTON_Y,HEIGHT,7,2.25).edges('>Z').fillet(.55),DARK,(0,0,67))
# Bonded USB microphone in a cradle under rear rain brow
add('Mic',box(MIC_AT,MIC,1),BLACK)
add('MicPlug',box((0,48.5,45),MIC_PLUG),DARK)
hi=hi.union(box((0,61,39.3),(21,12,2.4),1))
for x in [-5,-2.5,0,2.5,5]:hi=hi.cut(yc(x,64,45,.77,7))
add('AcousticMembrane',box((0,65.35,45),(15,.3,7)),RUBBER)
hi=hi.union(box((0,69,50),(26,6,2.6),2).union(box((0,71,47.5),(26,2,5),.8)))

print('Ducts and detailing',flush=True)
# Recessed rounded mouths. Each passage climbs 4.5 mm inside a thickened wall.
# The lower baffle drains towards the mouth. The inner and outer slots have no
# shared horizontal sight line. Leave the lower screw towers clear.
for s,base in [(-1,39),(1,45)]:
    back=box((s*(HALF-4.9),3,base+11),(8,44,24),1.2)
    hi=hi.union(back)
    for level in range(3):
        h=base+6.6*level
        # Sheared capsule swept from the external face to the plenum
        mouth=(cq.Workplane('YZ',origin=(s*HALF,3,h+1.6)).slot2D(40,3.2).val())
        duct=cq.Solid.extrudeLinear(mouth.translate((s,0,-.52)),[],(-s*11,0,5.72))
        hi=hi.cut(duct)

# Grip flutes in the PA12 sides
for s in [-1,1]:
    for j in range(7):
        tool=box((s*(HALF+.71),-14+5.6*j,15),(2.3,2.4,14)).edges().fillet(1.09)
        lo=lo.cut(tool.rotate((0,-14+5.6*j,15),(1,-14+5.6*j,15),-19))
# Brand mark from original path contours, with the SVG y transform accounted for
from shapely.geometry import Polygon
paths=svg2paths('../../pitchcam/brand/hauk-icon.svg')[0]
def trace(p):
    pts=[p.point(t) for t in np.linspace(0,1,420)]
    return Polygon([((p.real-8845)*.0031,(p.imag-8845)*.0031+16) for p in pts]).buffer(0).simplify(.12)
outer,c1,c2=map(trace,paths[0].continuous_subpaths())
logo=(outer-c1-c2).union(trace(paths[1]))
for g in getattr(logo,'geoms',[logo]):
    def stamp(curve,h,z):
        return cq.Workplane('XY',origin=(0,0,z)).polyline(list(curve.coords)[:-1]).close().extrude(h)
    tool=stamp(g.exterior,1,HEIGHT-.65)
    for hole in g.interiors: tool=tool.cut(stamp(hole,3,HEIGHT-1))
    hi=hi.cut(tool)
    add('Ink'+str(len(parts)),tool.intersect(box((0,10,HEIGHT-.6),(90,90,.1))),RUBBER,(0,0,52))
# Ensure the full seal path is open after the bosses have been added
lo=lo.cut(band(1.45,3.05,SPLIT-.8,2))
assert lo.val().Volume()>60000
add('Keel',lo,WHITE,(0,0,-45),True)
add('Crown',hi,WHITE,(0,0,52),True)
# Wiring space models, round leads and flat side-by-side camera flexes
def lead(name,points,r):
    rods=[]
    for p,q in zip(points,points[1:]):
        v=cq.Vector(*q)-cq.Vector(*p)
        rods.append(cq.Solid.makeCylinder(r,v.Length,cq.Vector(*p),v.normalized()))
    for p in points[1:-1]:rods.append(cq.Solid.makeSphere(r,cq.Vector(*p),angleDegrees1=-90))
    add(name,rods[0].fuse(*rods[1:]),RUBBER)
# Paired power harness. Model both insulated conductors, positive via the switch and fuse.
for side in [-1,1]:
    z=17+side*1.38
    lead('PackLead'+str(side),[(-13,-31,z),(-13,-40,z),(-60,-40,z),(-60,-21,z)],WIRE_RADIUS)
    lead('ChargeLead'+str(side),[(-60+side*1.38,29,16),(-60+side*1.38,32,16),(-60+side*1.38,32,47)],1.2)
lead('BatteryPositive',[(-57.5,-12,20),(-55,-12,20),(-53,-12,23),(-53,-44,23),(0,-44,23),(0,-41,38)],WIRE_RADIUS)
lead('Switched',[(7,-35,38),(11,-35,31),(38,-35,31),(40,-27,48),(40,-9,48),(43,-9,48)],WIRE_RADIUS)
lead('Fused',[(73,-9,48),(74.5,-9,48),(74.5,8,41),(66,8,41)],WIRE_RADIUS)
lead('Return',[(-57.5,-18,11),(-55.6,-18,11),(-55.6,-44,11),(61,-44,11),(68,-32,14),(70,8,38),(66,8,38)],WIRE_RADIUS)
lead('PanelLink',[(-33,49,55),(-33,39,55),(-36,37,51),(-36,34,51)],1.9)
lead('FanWire',[(21,10,fz+4),(33,10,57),(34,11,37)],.8)
lead('MicWire',[(0,42,45),(0,39,45),(-30,39,44),(-32,40,37)],1.5)

ribbons=[]
for s in [-1,1]:
    # centerline of installed run, with service loop left above header
    start=camera_y+(plane+CAM[2])/cos(a)+(24+FPC_WIDTH/2-EYE_X)*m+.3
    from math import pi
    R=FPC_RADIUS; half=FPC_THICK/2; top=64.5; end=-19
    y0=-55; a1=y0+R; a2=a1+2*R; a3=a2+2*R; a4=a3+2*R
    exit_y=a4+R
    fixed=(y0-start)+4*pi*R+(top-48-R)+(top-37-R)+end-exit_y
    low=top-(FPC_LENGTH-FPC_ENDS-fixed)/2
    assert start<y0 and exit_y<end and 35<low<top
    ribbons.append(fixed+2*(top-low))
    # Offset the centre path on both sides to maintain actual thickness through bends.
    def arc(Y,Z,degrees,r):
        return [(Y+r*cos(radians(t)),Z+r*sin(radians(t))) for t in degrees]
    def side(h):
        return ([(start,48+h)]+arc(y0,48+R,[-90,-45,0],R-h)
                +arc(a1+R,top,[180,90,0],R+h)
                +arc(a2+R,low,[180,270,360],R-h)
                +arc(a3+R,top,[180,90,0],R+h)
                +arc(exit_y,37+R,[180,225,270],R-h)+[(end,37+h)])
    wire=cq.Workplane('YZ',origin=(s*24-FPC_WIDTH/2,0,0)).moveTo(*side(half)[0])
    for seq in [side(half),side(-half)[::-1]]:
        if seq[0][0]==end:wire=wire.lineTo(*seq[0])
        for i in range(1,len(seq)-1,3):wire=wire.lineTo(*seq[i]).threePointArc(seq[i+1],seq[i+2])
        wire=wire.lineTo(*seq[-1])
    wire=wire.close().extrude(FPC_WIDTH)
    add('FPC'+str(s),wire,'bd7136')
print('Intersections',flush=True)
from functools import cache
@cache
def bounds(q):return q.BoundingBox()
def overlap(a,b):
    A,B=bounds(a),bounds(b)
    if any(getattr(A,d+'max')<=getattr(B,d+'min')+1e-5 or getattr(B,d+'max')<=getattr(A,d+'min')+1e-5 for d in 'xyz'):return 0
    return sum(abs(v.Volume()) for v in a.intersect(b).Solids())
def check():
    from itertools import combinations
    bad=[]
    with open('overlaps.csv','w') as f:
        print('part_a,part_b,common_mm3',file=f)
        for k,t in combinations(parts,2):
            v=overlap(parts[k],parts[t])
            print(f'{k},{t},{v:.6f}',file=f)
            if v>1e-5:bad.append((k,t,v));print('CLASH',k,t,v,parts[k].intersect(parts[t]).Center(),flush=True)
    total=sum(grams.values())
    com=sum(np.array(parts[n].Center().toTuple())*w for n,w in grams.items())/total
    print(len(parts),"solids/groups,",len(parts)*(len(parts)-1)//2,"pairs,",len(bad),"collisions")
    print('Mass estimate g',round(total,1),'centroid mm',com,'mount',MOUNT)
    d=PUPIL_SETBACK+FRONT_GAP+WINDOW_T+1.71
    corner=PUPIL_RADIUS+d*tan(radians(HFOV/2))*hypot(1,1/ASPECT)
    print('Coverage / overlap deg',HFOV+2*YAW,HFOV-2*YAW,'window corner clearance mm',CLEAR_D/2-corner)
    sweep=slab(pw,pd,-20,46.2,1).val()
    obs=sum(overlap(sweep,p) for k,p in parts.items() if not k.startswith(('Cell','Pad','Grip','Hatch','Wiper','KeelBridge','BridgeBolt')))

    engagement=min(STUD_PROJECTION-.2,THREAD_DEPTH)-LEAD
    print('Battery removal','obstruction mm3',obs,'flex routes mm',ribbons,'usable thread mm',engagement)
    print("balance offset",dist(com[:2],MOUNT))
    assert not bad and obs<1e-5 and corner<CLEAR_D/2 and max(ribbons)<FPC_LENGTH and engagement>=6
def save():
    for folder in ['stl','renders']:Path(folder).mkdir(exist_ok=True)
    asm=cq.Assembly(name='HaukSix')
    for k,v in parts.items():
        asm.add(v,name=k,color=cq.Color(*[b/255 for b in bytes.fromhex(colors[k])]))
        if k in printed:
            file='stl/'+k+'.stl'
            v.exportStl(file,.042,.12,relative=False)
            import trimesh
            mesh=trimesh.load(file)
            print(k,'watertight',mesh.is_watertight,'volume',mesh.volume)
            assert mesh.is_volume
    asm.save('HaukSix.step')
    parts['KeelBridge'].exportStep('KeelBridge.step')
if __name__=='__main__':
    if '--mesh' in sys.argv:
        import pickle
        meshes={}
        for n,v in parts.items():
            vs,fs=v.tessellate(.045,.1)
            meshes[n]=(np.array([p.toTuple() for p in vs]),np.array(fs))
        with open('/tmp/hauk6-mesh','wb') as file: pickle.dump((meshes,colors,motion),file)
    check()
    save()
    if "--verify" in sys.argv:
        sys.modules["case"]=sys.modules[__name__]
        import verify
