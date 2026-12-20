"""HAUK v6 | mm. +Y rear, +Z up. Run from hardware/v6."""
from pathlib import Path
from math import sin,cos,tan,radians,hypot,sqrt,dist
import cadquery as cq
from svgpathtools import svg2paths
import numpy as np
import sys

# Procurement dimensions. All hole patterns, connectors and component heights provisional.
PCB=(100,72,1.6); BOARD_AT=(0,12,32.75); BOARD_HOLES=(92,64)
SINK=(54,44,20); FAN=(40,40,10); CHIP_HEIGHT=3
CAM=(32,32,1.6); CAM_HOLES=(26,26); LENS_D=16; LENS_DEPTH=18
HFOV=75; OVERLAP=10; ASPECT=16/9; PUPIL_RADIUS=3; PUPIL_SETBACK=1.5
FPC_LENGTH=150; FPC_ENDS=5; FPC_RADIUS=4; FPC_WIDTH=11; FPC_THICK=.35; FPC_PINS=31; FPC_PITCH=.3
WINDOW=(30,30,1.5); SLOT_SIDE=.6; GASKET=.8; SHIM=.6
CLEAR_D=26; LIP_Y=4.05; RIM=1.6; GAP=.8
WINDOW_Y=LIP_Y+GASKET; BACK_Y=WINDOW_Y+WINDOW[2]+SHIM
FRONT_GAP=WINDOW_Y+WINDOW[2]+GAP
PACK=(86,76,22); PACK_Y=5; CELL_Z=6.95  # wrapped, protected, including BMS
TRAY_W=92; SLOT_W=38; SLIDE=113; FIT=.6; DOOR_Y=60.8
XT30=(30,9,11); BAY_FLOOR=4.8; CEILING=29.25
MIN_DETAIL=.8
CHARGER=(40,30,8); FUSE=(30,10,10); PORT_RADIUS=7
WIRE_RADIUS=1.35 # 2.7 OD jacket, check selected 16–18 AWG pair

USB_BODY=(40,12,7); USB_BEND=20; USB_D=3.6
BOARD_90=(19,12,8); BOARD_PORT=(51,-17,41)
BOARD_MODE='adapter' if '--adapter' in sys.argv else 'elbow'
MIC=(16,10,9); MIC_AT=(-7,56,45); MIC_HEADER=(10,6,6)
FAN_HEADER=(7,5,6); FLEX_SOCKET=(13,4,2); CAM_SOCKET=(13,2,3); XT_TAIL=14
LOOP_AT=(42,24,62); LOOP_RADIUS=11; LOOP_HEIGHT=6
BUTTON_D=19; BUTTON_DEPTH=33; CAP_D=23; BUTTON_Y=-35
PLATE = (50, 38, 10)  # PLACEHOLDER mm (length X, width Y, thickness Z). Measure before printing.
PAD_DEPTH=.5; EDGE_GAP=1.0; GROOVE_DEPTH=.3; GROOVE_WIDTH=1.2; GROOVE_STEP=6
MIN_FLOOR=3.0
M3_INSERT=(4.6,6); M25_INSERT=(3.8,5); M2_INSERT=(3.2,4)
# Estimated dry masses g, including mounting hardware in grouped estimates
MASSES=dict(cells=280,rock=85,sink=57,fan=20,camera=20,button=32,pd=15,mic=8)
MOUNT=(-1.5,.4); PRINT_G_CC=1.01
# Envelope
HALF=88; NOSE=100; BACK=68; HEIGHT=72; WALL=2.3; SPLIT=31.2
EYE_X=32; EYE_Z=48.5; YAW=(HFOV-OVERLAP)/2
a=radians(YAW); m=tan(a)
SEAM=[(s*x,y) for s in (-1,1) for x,y in [(79,-13),(79,13),(61,55),(54,-55)]]
BLUE='122634'; WHITE='edf0ef'; ORANGE='f28c28'; BLACK='191f25'; RUBBER='353d45'
STEEL='88949d'; DARK='273139'; GREEN='14625c'; GOLD='e1ad5d'
parts={}; colors={}; printed=[]; motion={}; grams={}
def add(name,shape,color,shift=(0,0,0),printable=False,mass=None):
    v=shape.val() if isinstance(shape,cq.Workplane) else shape
    assert v.isValid() and v.Volume()>0,name
    if printable:
        assert len(v.Solids())==1,name
        printed.append(name)
        mass=v.Volume()*PRINT_G_CC/1000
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
# Pull the main seal forward across the rear bulkhead, independent of the door.
def land(d,t,z,h):
    def inset(r):
        return profile(r,z,z+h).intersect(box((0,-89-r,z+h/2),(220,300,h+2)))
    return inset(d).cut(inset(d+t))
lo=lo.union(land(1,4.6,SPLIT-4,4))
hi=hi.union(land(1,4.6,SPLIT,3.5)).union(box((0,61.5,32.95),(112,10,3.5)).intersect(profile(1,31,35)))
add('FoamSeal',land(1.6,2.75,SPLIT-.8,.8),RUBBER,(0,0,-12))
lo=lo.cut(band(0,1.05,SPLIT-2,2))
add('Belt',band(0,1,SPLIT-1.95,1.9).cut(box((0,68,30),(111.2,12,6))),ORANGE,(0,0,-18))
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
# Rear tunnel, open only to the rear. Printed bulkhead supports the pressure seal.
pw,pd,ph=PACK
def block(x,y,z,w,d,h):
    return box((x,y,z),(w,d,h))
# Thick rear jamb and solid bond area. Continuous roof above the tray.
skin=hull(0)
lo=lo.union(block(0,12,16,99,96,29.2))
lo=lo.union(block(0,61,15.3,114,14,30.6).intersect(skin))
lo=lo.cut(block(0,21,(CEILING+BAY_FLOOR)/2,94,110,CEILING-BAY_FLOOR))
lo=lo.cut(block(0,70,17.4,111.2,20,30).edges('|Y').fillet(2.6))
mx,my=MOUNT
# Bond face at Z=0.5. Keep a clean perimeter around the shallow glue channels.
pl,pw_plate,pt=PLATE
pad_l,pad_w=pl+2*EDGE_GAP,pw_plate+2*EDGE_GAP
assert min(pl,pw_plate)>10 and pt>PAD_DEPTH
assert GROOVE_STEP>GROOVE_WIDTH>0 and EDGE_GAP>=1.0
floor_start=PAD_DEPTH+GROOVE_DEPTH
assert BAY_FLOOR-floor_start>=MIN_FLOOR
# Fill beyond the footprint if a future plate extends past the flat bay floor.
lo=lo.union(block(mx,my,BAY_FLOOR/2,pad_l+4,pad_w+4,BAY_FLOOR))
lo=lo.cut(block(mx,my,(PAD_DEPTH-1)/2,pad_l,pad_w,PAD_DEPTH+1))
count=int((pw_plate-5-GROOVE_WIDTH)/(2*GROOVE_STEP))
for i in range(-count,count+1):
    lo=lo.cut(block(mx,my+i*GROOVE_STEP,(floor_start-1)/2,
                    pl-5,GROOVE_WIDTH,floor_start+1))
pull=(0,SLIDE,0)
tray=block(0,5.4,6,TRAY_W,77.2,1.2).cut(block(0,0,6,SLOT_W,100,6))
for sign in (-1,1):
    tray=tray.union(block(sign*45,5.4,12,2,77.2,13))
    add('Pad'+str(sign),block(sign*32,5,6.775,21,74,.35),RUBBER,pull)
# Retain the open-centre tray and finger pull below the connector.
tray=tray.union(block(0,45,9,92,3,7)).union(block(0,50,6.4,48,10,1.8))
tray=tray.cut(block(0,50,6,29,5,6))
add('Cassette',tray,BLACK,pull,True)
add('Pack',block(0,PACK_Y,CELL_Z+ph/2,pw,pd,ph).edges('|Y').fillet(8),BLUE,pull,mass=300)
# XT30 pair across the bay. Case lead unplugs and folds out before withdrawal.
for sign,label in [(-1,'Socket'),(1,'Plug')]:
    add('XT'+label,block(sign*XT30[0]/4,52,20,XT30[0]/2,*XT30[1:]).edges('|X').fillet(1), 'ffb12b',pull if sign==1 else (0,0,0))
lo=lo.cut(block(-49,48,20,8,7,9))
add('Gland',block(-48.25,48,20,2.5,7,9).cut(block(-48,48,20,5,4,7)),BLACK)
# Insulated inline distribution and source protection envelope, outside the bay.
add('Junction',block(-61.5,4,16,8,50,16),BLACK,mass=10)
# Compression door trimmed directly to the outer surface including the corner radii.
door=block(0,DOOR_Y+5,16.8,110,10,27.6).edges('|Y').fillet(2).intersect(skin)
door=door.cut(band(0,1.05,SPLIT-2,2))
add('DoorBelt',band(0,1,SPLIT-1.95,1.35).intersect(block(0,66,30,110,10,6)),ORANGE,(0,160,0))
door=door.cut(yc(0,59,16,1.6,12)).cut(yc(0,66.8,16,4.3,4))
add('Breather',yc(0,66.8,16,4,1.1),RUBBER,(0,160,0))
seal=block(0,60.4,16.95,97,.8,26.7).cut(block(0,60,17,94,3,24.6))
add('DoorSeal',seal,RUBBER,(0,155,0))
for i,(x,z) in enumerate([(x,z) for x in (-51,51) for z in (8,24)]):
    lo=lo.cut(yc(x,53,z,2.3,9))
    door=door.cut(yc(x,60,z,1.7,10)).cut(yc(x,64, z,3.05,6))
    add('DoorInsert'+str(i),yc(x,54,z,2.3,6).cut(yc(x,53,z,1.55,9)),GOLD)
    add('DoorScrew'+str(i),yc(x,54,z,1.5,10).union(yc(x,64,z,2.75,1.6)),STEEL,(0,175,0))
for side in [-1,1]:
    def strip(w,h):
        return block(side*51,69,16,w,6,h).edges('|Y').fillet(w/2-.01)
    door=door.cut(strip(6.4,23.4))
    add('DoorTrim'+str(side),strip(6.2,23.2).intersect(skin),BLACK,(0,178,0))
    add('DoorStop'+str(side),block(side*35,53.65,9,9,14.3,6),RUBBER,(0,160,0))
add('Door',door,WHITE,(0,160,0),True)

print('Optics',flush=True)
camera_y=-NOSE+EYE_X*m
def eye(obj,s):
    return obj.rotate((0,0,0),(0,0,1),s*YAW).translate((s*EYE_X,camera_y,EYE_Z))
ww,wh,wt=WINDOW
plane=FRONT_GAP+LENS_DEPTH
for s,k in [(-1,'L'),(1,'R')]:
    def local(q):return eye(q,s)
    def forward(n):return (s*n*sin(a),-n*cos(a),0)
    assert ww>=30 and wh>=30 and BACK_Y<=7.15, 'Resize frame, stops and mounting rails for larger stock'
    # Blind internal slide. The loading mouth stays behind the seam gasket.
    # The window slides upward first. A removable frame shim supplies seal preload.
    outer=ww+2*SLOT_SIDE+3.2
    frame=block(0,(BACK_Y+1.6)/2,0,outer,BACK_Y+1.6,wh+4.4)
    collar=yc(0,-RIM,0,18,RIM+3).edges('<Y').fillet(.65)
    hi=hi.union(local(frame.union(collar)))
    hi=hi.cut(local(yc(0,-4,0,CLEAR_D/2,LIP_Y+4)))
    hi=hi.cut(local(yc(0,LIP_Y,0,14.7,GASKET)))
    hi=hi.cut(local(yc(0,BACK_Y,0,10.5,3)))
    slot=block(0,WINDOW_Y+(wt+SHIM)/2,-5,ww+2*SLOT_SIDE,wt+SHIM,wh+10)
    hi=hi.cut(local(slot))
    # Clear the inner edge of the main seal flange, retaining the entire sealing land.
    hi=hi.cut(local(block(0,5.75,-17,ww+1.2,2.4,6)))
    add('Glass'+k,local(block(0,WINDOW_Y+wt/2,0,ww,wt,wh)), '304254',(0,0,-39))
    add('Seal'+k,local(yr(13.15,14.65,LIP_Y,GASKET)),RUBBER,(0,0,-39))
    shim=block(0,BACK_Y-SHIM/2,0,ww,SHIM,wh).cut(yc(0,5,0,11.3,4))
    add('Preload'+k,local(shim),DARK,(0,0,-39))
    # Captive when the Keel is closed.
    lo=lo.union(local(block(0,6.1,-19,20,3.8,6)))
    add('Stop'+k,local(block(0,5.9,-16.45,19,2,2.9)),RUBBER,(0,0,-45))
    add('Accent'+k,local(yr(15.15,16.9,-RIM-.11,.11)),ORANGE,forward(36))
    # M12 barrel, dark optical train
    add('Lens'+k,local(yc(0,FRONT_GAP,0,LENS_D/2,LENS_DEPTH)),BLUE,forward(-8),mass=6)
    carrier=box((0,plane-2.1,0),(33,4.2,33)).cut(yc(0,plane-6,0,9,10))
    board=box((0,plane+CAM[2]/2,0),(CAM[0],CAM[2],CAM[1]))
    for j,(u,v) in enumerate([(u,v) for u in (-1,1) for v in (-1,1)]):
        x,z=u*CAM_HOLES[0]/2,v*CAM_HOLES[1]/2
        board=board.cut(yc(x,plane-1,z,1.17,6))
        if v<0:
            carrier=carrier.union(box((x,17,-15),(6,9,4))).cut(zc(x,15,-19,1.15,8))
            rail=box((x,12.7,-9.2),(6,11,6.4)).cut(zc(x,15,-14,1.6,6))
            hi=hi.union(local(rail))
            add(f'FootSeal{k}{j}',local(ring(x,15,-13,1.65,2.65,FIT)),RUBBER)
            add(f'FootNut{k}{j}',local(ring(x,15,-13,1.05,1.6,4)),GOLD)
            add(f'FootBolt{k}{j}',local(zc(x,15,-17,1,8).union(zc(x,15,-18.7,1.9,1.7))),STEEL,(0,0,-18))

        carrier=carrier.cut(yc(x,plane-5,z,1.6,6))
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
hi=hi.union(shield).intersect(box((0,0,SPLIT+75),(300,300,150)))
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
# Edge-mounted charger with rear-facing socket.
add('IP2368',box((-60,-21,51),(CHARGER[2],CHARGER[0],CHARGER[1]),1),GREEN,mass=16)
hi=hi.union(block(-60,-17,68,8,18,4))
# Capsule recess with finger access on the inboard side.
def pocket(y,w,h,d):
    return block(-31,y,54,w,d,h).edges('|Y').fillet(h/2-.1)
hi=hi.union(pocket(64.5,29,23,7))
hi=hi.cut(pocket(67,25,19,6)).cut(yc(-33,59,54,PORT_RADIUS+.2,9))
add('USB_C',yc(-33,49,54,PORT_RADIUS,15),STEEL,mass=9)
add('PortSeal',yc(-33,64,54,9,.8),RUBBER)
add('Cap',yc(-33,64.8,54,9,3.2).edges('>Y').fillet(.8),BLACK)
add('Fuse',box((58,-9,52),FUSE,1),RUBBER,mass=8)
hi=hi.union(box((58,-9,64),(24,5,14)))
# Rigid housings and reserved service volumes. These are gauges, not extra parts.
gauges={}
def reserve(name,obj,exclude):
    gauges[name]=(obj.val(),exclude)
ul,uw,uh=USB_BODY
def usb(name,x,y,z,direction,vertical=False):
    # Clock the panel coupler 90 degrees so its overmould clears the sink.
    width,height=(uh,uw) if vertical else (uw,uh)
    add(name,block(x,y+direction*ul/2,z,width,ul,height),BLACK,mass=6)
    reserve(name,block(x,y+direction*(ul+USB_BEND/2),z,width,USB_BEND,height),[name,'PanelLink'])
usb('PanelPlug',-33,49,54,-1,vertical=True)
usb('ChargerPlug',-60,-1,51,1)
bx,by,bz=BOARD_PORT
exit_x=bx+10
mouth=by+BOARD_90[1]/2
add('PowerElbow',block(bx+BOARD_90[0]/2,by,bz,*BOARD_90),BLACK,mass=6)
out=mouth+(ul if BOARD_MODE=='adapter' else 0)
if BOARD_MODE=='adapter':
    add('BoardStraight',block(exit_x,mouth+ul/2,bz,uw,ul,uh),BLACK,mass=5)
reserve('BoardPower',block(exit_x,out+USB_BEND/2,bz,uw,USB_BEND,uh),
        ['Fused','Return','PowerElbow','BoardStraight'])
# Downward-open channels from roof. Tuck spare thin harness in clear loop area.
for x in (53.5,68.5):
    hi=hi.union(block(x,13,53,1.6,9,34))
for x in (-67.5,-52.5):
    hi=hi.union(block(x,16,57,1.6,7,26))
reserve('Slack',zc(LOOP_AT[0],LOOP_AT[1],LOOP_AT[2]-LOOP_HEIGHT/2,LOOP_RADIUS,LOOP_HEIGHT),[])

# Sealed panel switch
hi=hi.cut(zc(0,BUTTON_Y,HEIGHT-8,BUTTON_D/2+.2,12))
add('Switch',zc(0,BUTTON_Y,HEIGHT-BUTTON_DEPTH,BUTTON_D/2,BUTTON_DEPTH).union(ring(0,BUTTON_Y,HEIGHT,8.35,CAP_D/2,.9).edges('>Z').fillet(.65)),BLACK,(0,0,67),mass=MASSES['button'])
add('Locknut',ring(0,BUTTON_Y,HEIGHT-WALL-4,9.55,12,4),STEEL,(0,0,18))
add('LED',ring(0,BUTTON_Y,HEIGHT,7,8.35,.95),ORANGE,(0,0,67))
add('Key',zc(0,BUTTON_Y,HEIGHT,7,1).edges('>Z').fillet(.55),DARK,(0,0,67))
# Bonded USB microphone in a cradle under rear rain brow
add('Mic',box(MIC_AT,MIC,1),BLACK)
mic_x=MIC_AT[0]+MIC[0]/2
add('MicPlug',block(mic_x+ul/2,56,45,ul,uw,uh),DARK,mass=6)
reserve('MicPlug',block(mic_x+ul+USB_BEND/2,56,45,USB_BEND,uw,uh),['MicPlug','MicWire'])
add('MicHeader',block(33,40,37.35,*MIC_HEADER),BLACK)
add('FanHeader',block(34,11,37.35,*FAN_HEADER),BLACK)
hi=hi.union(box((-5,61,39.3),(21,12,2.4),1))
for x in [-5,-2.5,0,2.5,5]:hi=hi.cut(yc(x,64,45,.77,7))
add('AcousticMembrane',box((0,65.35,45),(15,.3,7)),RUBBER)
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

# Grip flutes in the shell sides
for s in [-1,1]:
    for j in range(7):
        tool=box((s*(HALF+.3),-14+5.6*j,15),(2.3,2.4,14)).edges().fillet(1.09)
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
    tool=stamp(g.exterior,1,HEIGHT-.8)
    for hole in g.interiors: tool=tool.cut(stamp(hole,3,HEIGHT-1))
    hi=hi.cut(tool)
    add('Ink'+str(len(parts)),tool.intersect(box((0,10,HEIGHT-.75),(90,90,.1))),RUBBER,(0,0,52))
# Ensure the full seal path is open after the bosses have been added
lo=lo.cut(band(0,1.05,SPLIT-2,2))
lo=lo.cut(land(1.45,3.05,SPLIT-.8,2))
lo=lo.intersect(box((0,0,SPLIT-FIT-75),(300,300,150)))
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
    zz=20+side*1.5
    lead('Pigtail'+str(side),[(34,43,zz),(34,48,zz),(30,52,zz),(15,52,zz)],WIRE_RADIUS)
    motion['Pigtail'+str(side)]=pull
    lead('CaseLead'+str(side),[(-15,52,zz),(-31,52,zz),(-38,48,zz),(-56,48,zz),(-56,35,zz),(-59,33,zz),(-59,29,zz)],WIRE_RADIUS)
    lead('ChargeLead'+str(side),[(-63+side*1.38,29,16),(-63+side*1.38,32,16),(-63+side*1.38,32,32),(-61+side*1.38,21,32),(-61+side*1.38,0,32),(-61+side*1.38,-4,33),(-61+side*1.38,-4,36)],1.2)
lead('BatteryPositive',[(-57.5,-12,20),(-55,-12,20),(-53,-12,23),(-53,-44,23),(0,-44,23),(0,-41,38)],WIRE_RADIUS)
lead('Switched',[(7,-35,38),(11,-38,31.5),(38,-38,31.5),(40,-27,52),(40,-9,52),(43,-9,52)],WIRE_RADIUS)
turn=out+15
lead('Fused',[(73,-9,52),(75,-9,52),(75,turn,48),(67,turn,42.5),(61,turn-5,42.5),(61,out,42.5)],WIRE_RADIUS)
lead('Return',[(-57.5,-18,11),(-55.6,-18,11),(-55.6,-44,11),(61,-44,11),(70,-32,14),(72,turn,37),(66,turn,39.5),(61,turn-5,39.5),(61,out,39.5)],WIRE_RADIUS)
lead('PanelLink',[(-33,49-ul,54),(-33,-2,54),(-38,-8,54),(-45,-8,54),(-49,-2,54),(-49,26,54),(-50,34,54),(-53,46,54),(-57,49,54),(-60,46,51),(-60,ul-1,51)],USB_D/2)
lead('FanWire',[(21,10,fz+4),(33,10,57),(34,11,44),(34,11,40.35)],.8)
lead('MicWire',[(mic_x+ul,56,45),(51,56,45),(56,51,48),(56,45,50),(52,38,53),(41,34,53),(33,34,49),(33,40,44),(33,40,40.35)],USB_D/2)
ribbons=[]
for s in [-1,1]:
    # Outer edge of the yawed connector controls the free ribbon start.
    add('CameraSocket'+str(s),eye(block(s*8,plane+CAM[2]+CAM_SOCKET[1]/2,-.5,*CAM_SOCKET),s),DARK)
    # centerline of installed run, with service loop left above header
    start=camera_y+(plane+CAM[2]+CAM_SOCKET[1])/cos(a)+(24+FPC_WIDTH/2-EYE_X)*m+.3
    from math import pi
    R=FPC_RADIUS; half=FPC_THICK/2; top=64.5; end=-14
    y0=-46.5; a1=y0+R; a2=a1+2*R; a3=a2+2*R; a4=a3+2*R
    exit_y=a4+R
    fixed=(y0-start)+4*pi*R+(top-48-R)+(top-37-R)+end-exit_y
    low=top-(FPC_LENGTH-FPC_ENDS-fixed)/2
    assert start<y0 and exit_y<end and 35<low<top,(start,y0,exit_y,end,low)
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
    add('RibbonSocket'+str(s),block(s*24,end+FLEX_SOCKET[1]/2,36.35,*FLEX_SOCKET),BLACK)
    reserve('Flex'+str(s),block(s*24,end-2,37,13,4,3),['FPC'+str(s),'RibbonSocket'+str(s)])
for i,side in enumerate((-1,1)):
    reserve('XT'+str(i),block(side*(XT30[0]+XT_TAIL)/2,52,20,XT_TAIL,7,7),
            [('CaseLead' if side<0 else 'Pigtail')+str(k) for k in (-1,1)])
reserve('MicHeader',block(33,40,44.35,10,6,8),['MicWire'])
reserve('FanHeader',block(34,11,45.35,7,6,10),['FanWire'])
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
    for key,(g,skip) in gauges.items():
        for name,obj in parts.items():
            if name in skip:continue
            v=overlap(g,obj)
            if v>1e-5:bad.append(key);print('BLOCKED',key,name,v,flush=True)
    total=sum(grams.values())
    com=sum(np.array(parts[n].Center().toTuple())*w for n,w in grams.items())/total
    print(len(parts),"solids/groups,",len(parts)*(len(parts)-1)//2,"pairs,",len(bad),"collisions")
    print('Mass estimate g',round(total,1),'centroid mm',com,'mount',MOUNT)
    d=PUPIL_SETBACK+FRONT_GAP+RIM+.11
    corner=PUPIL_RADIUS+d*tan(radians(HFOV/2))*hypot(1,1/ASPECT)
    print('Coverage / overlap deg',HFOV+2*YAW,HFOV-2*YAW,'window corner clearance mm',CLEAR_D/2-corner)
    # Sweep each moving solid's conservative bounding prism after unplugging.
    fixed=[p for k,p in parts.items() if motion[k]!=pull and not k.startswith(
        ('CaseLead','XTSocket','DoorScrew','DoorStop','DoorSeal','DoorTrim','DoorBelt','Breather')) and k!='Door']
    obs=0
    for k,obj in parts.items():
        if motion[k]!=pull:continue
        for solid in obj.Solids():
            for piece in ([solid] if k!='Cassette' else [
                block(s*32.5,5.4,6,27,77.2,1.2).val() for s in (-1,1)]+[
                block(s*45,5.4,12,2,77.2,13).val() for s in (-1,1)]+[
                block(0,45,9,92,3,7).val(),block(0,50,6.4,48,10,1.8).val()]):
                b=bounds(piece)
                sweep=box((b.center.x,b.center.y+SLIDE/2,b.center.z),(b.xlen,b.ylen+SLIDE,b.zlen))
                obs+=sum(overlap(sweep.val(),p) for p in fixed)
    print('Battery removal','obstruction mm3',obs,'flex routes mm',ribbons)
    print('balance offset',dist(com[:2],MOUNT))
    assert dist(com[:2],MOUNT)<.5
    assert not bad and obs<1e-5 and corner<CLEAR_D/2 and max(ribbons)<FPC_LENGTH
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
