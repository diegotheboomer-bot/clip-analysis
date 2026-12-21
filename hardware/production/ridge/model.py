"""HAUK RIDGE. Parametric concept assembly in mm. X right, Y rear, Z up."""
from math import sin, cos, tan, radians
from shapely.geometry import Polygon
import cadquery as cq
from common import add, logo, finish

BOARD=(90,62,1.6)
PACK=(86,76,22)
SENSOR=(32,32,1.6)
PLATE=(50,38,10)
XT30=(10,30,9)
GLASS=(30,2)
HFOV=75
OVERLAP=10
EYE=47
EYE_HEIGHT=42.5
WALL=2.8
ALTITUDE=72
YAW=(HFOV-OVERLAP)/2
m=tan(radians(YAW))
white='e2e6e5'
bright='f7f9f8'
trim='f28c28'
black='0c1116'
rubber='252d33'
ti='56616a'
gold='d6aa59'
pcb='1b6557'
nose=-73
rear=68
width=106
# Offset the flats first, then form matched radii through the wall.
outline=Polygon([(sign*x,y) for sign in (-1,1) for x,y in
    ([(10,nose),(87,nose+77*m),(width,2),(width,46),(83,rear)]
     if sign==-1 else [(83,rear),(width,46),(width,2),(87,nose+77*m),(10,nose)])])
def shell(inset,z0,z1):
    points=list(outline.buffer(-inset,join_style=2).exterior.coords)[:-1]
    return (cq.Workplane('XY',origin=(0,0,z0)).polyline(points).close().extrude(z1-z0)
            .edges('|Z').fillet(13-inset))
def box(x,y,z,a,b,c,r=0):
    q=cq.Workplane('XY').box(a,b,c)
    if r:q=q.edges('|Z').fillet(r)
    return q.translate((x,y,z))
def cyl(x,y,z,r,h):
    return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)
def tube(x,y,z,r1,r2,h):
    return cyl(x,y,z,r2,h).cut(cyl(x,y,z-1,r1,h+2))
def yc(x,y,z,r,h):
    return cyl(x,z,-y-h,r,h).rotate((0,0,0),(1,0,0),90)
def yr(x,y,z,r1,r2,h):
    return yc(x,y,z,r2,h).cut(yc(x,y-1,z,r1,h+2))
def band(d,t,z0,z1):
    return shell(d,z0,z1).cut(shell(d+t,z0-1,z1+1))
def lifted(n):return (0,0,n)
def rearward(n):return (0,n,0)
print('Bucket and lens seats',flush=True)
bucket=shell(0,0,63).edges('<Z').fillet(7)
bucket=bucket.cut(shell(WALL,WALL,66).edges('<Z').fillet(4))
bucket=bucket.union(band(1.0,5,60,63))
lid=shell(0,63.9,ALTITUDE).edges('>Z').fillet(5)
lid=lid.cut(shell(6,63,69).edges('>Z').fillet(1.8))
seal=band(.2,4.7,63,63.9)
for sign,k in [(-1,'L'),(1,'R')]:
    def eye(q):
        return q.rotate((0,0,0),(0,0,1),sign*YAW).translate((sign*EYE,nose+(EYE-10)*m,EYE_HEIGHT))
    def out(a):return (sign*a*sin(radians(YAW)),-a*cos(radians(YAW)),0)
    # Sensor socket faces inwards, retention ring and gasket sit in a stepped seat.
    bucket=bucket.cut(eye(yc(0,-6,0,17.9,14)))
    socket=yr(0,-5,0,14.4,17.65,10).edges('<Y').fillet(.65)
    socket=socket.cut(yc(0,-6,0,15.25,6.8))
    add('Bezel'+k,eye(socket),black,out(14))
    add('BarrelSeal'+k,eye(yr(0,0,0,17.65,17.9,WALL)),rubber,out(9))
    add('Aperture'+k,eye(yr(0,-5.7,0,12.6,15.15,3.7).edges('<Y').fillet(.38)),black,out(30))
    add('Iris'+k,eye(yr(0,-5.22,0,15.6,16.7,.22)),trim,out(22))
    add('Glass'+k,eye(yc(0,-GLASS[1],0,GLASS[0]/2,GLASS[1])),'193243',out(17))
    add('WindowSeal'+k,eye(yr(0,0,0,13.4,15,.8)),rubber,out(11))
    add('RearLip'+k,eye(yr(0,.8,0,10,14.4,4.2)),black,out(7))
    add('Barrel'+k,eye(yc(0,.5,0,8.5,18)),black,out(-3))
    add('Sensor'+k,eye(box(0,19.3,0,SENSOR[0],SENSOR[2],SENSOR[1])),pcb,lifted(9))
    cradle=box(0,16.9,0,33,3.2,33).cut(yc(0,14,0,10,7))
    for u in (-1,1):
        for v in (-1,1):
            cradle=cradle.cut(yc(u*13,14,v*13,1.1,7))
    add('SensorFrame'+k,eye(cradle),rubber,lifted(8),True)
# Separately accessed rear wet-service zone. Tray runs stop under the board.
print('Battery',flush=True)
bucket=bucket.union(box(0,23,16.5,114,90,31))
bucket=bucket.cut(box(0,28,17,108,94,25))
# Flat bonded plate location on uninterrupted load-bearing floor.
bucket=bucket.cut(box(0,6,-.5,PLATE[0]+2,PLATE[1]+2,2))
for y in (-6,0,6,12,18):
    bucket=bucket.cut(box(0,y,-.1,45,1.2,1.8))
for s in [-1,1]:
    bucket=bucket.union(box(s*59,63,17,12,10,31))
# Service cover and replaceable face gasket
door=box(0,70.8,17,128,4,32).edges('|Y').fillet(4).edges('>Y').fillet(1)
gasket=box(0,68.4,17,113,.8,30).cut(box(0,68,17,108,4,25))
add('BatteryGasket',gasket,rubber,rearward(125))
for i,(x,z) in enumerate([(x,z) for x in (-60,60) for z in (7,27)]):
    bucket=bucket.cut(yc(x,59,z,2.4,11))
    door=door.cut(yc(x,68,z,1.65,7)).cut(yc(x,71,z,3.1,4))
    add('DoorThread'+str(i),yr(x,60,z,1.55,2.4,8),gold)
    bolt=yc(x,61,z,1.5,10).union(yc(x,71,z,2.9,1.6)).cut(yc(x,71.5,z,1.2,2))
    add('DoorBolt'+str(i),bolt,ti,rearward(164))
add('Tailgate',door,rubber,rearward(148),True)
add('TailStripe',box(0,72.9,17,65,.2,1.4),trim,rearward(148))
add('CellPack',box(-6,19,17.5,*PACK,2),'283a43',rearward(93))
add('Insulator',box(-6,19,29,85,75,.8),white,rearward(93))
add('XT30',box(46,34,17,*XT30,1),gold,rearward(93))
tray=box(0,23,5.8,106,82,1.2)
tray=tray.union(box(0,64,10.2,106,2,10)).cut(box(0,64,10,36,6,4))
add('Runner',tray,ti,rearward(93),True)
print('Electronic deck',flush=True)
# Board installed from above. Pads on component keepouts.
board=box(0,24,41.8,*BOARD,3)
for i,(x,y) in enumerate([(x,y) for x in (-40,40) for y in (-2,50)]):
    bucket=bucket.union(cyl(x,y,31,3,10)).cut(cyl(x,y,34,1.8,9))
    board=board.cut(cyl(x,y,40,1.5,4))
    bolt=cyl(x,y,36.6,1.25,6).union(cyl(x,y,42.6,2.4,1.6))
    add('BoardBolt'+str(i),bolt,ti,lifted(25))
    add('BoardThread'+str(i),tube(x,y,35,1.3,1.8,6),gold)
add('RK3588Board',board,pcb,lifted(24))
add('SoC',box(0,24,44.3,23,23,3.4),ti,lifted(24))
for i,x in enumerate([-27,27]):
    add('IO'+str(i),box(x,24,47.1,21,34,9,1),black,lifted(24))
add('ThermalPad',box(0,24,46.5,23,23,1), '94afb1',lifted(29))
# Hollow finned top outside. Thick heat path and pad below the sealed land.
lid=lid.cut(box(0,24,69,69,54,18,8))
add('PlateSeal',box(0,24,72.4,74,59,.8,10).cut(box(0,24,72,70,55,4,8)),rubber,lifted(56))
top=box(0,24,74.3,76,61,3,11).edges('>Z').fillet(1)
top=top.union(box(0,24,70,68,53,6,7)).union(box(0,24,57.5,29,29,21,2))
for s in [-1,1]:
    for j in range(4):
        top=top.union(box(s*(19+5*j),24,77,2.4,47-2*j,3,1.1).edges('>Z').fillet(.75))
add('Spreader',top,ti,lifted(66))
add('HAUK',logo(0,24,75.8,28),bright,lifted(66))
# Recessed piezo control, resilient illuminated interface
lid=lid.cut(cyl(67,21,71.25,11,3))
add('ButtonLED',tube(67,21,71.25,8,10.8,.85),trim,lifted(46))
add('Button',cyl(67,21,71.25,8,1.15).edges('>Z').fillet(.65),black,lifted(46))
glyph=tube(67,21,72.4,3.55,4.35,.1).cut(box(67,25,72,3,6,2))
add('PowerMark',glyph.union(box(67,24,72.45,.8,4.5,.1)),bright,lifted(46))
add('Piezo',cyl(67,21,65,10,4),ti,lifted(46))
# Rear charging island with isolated flush pads. Dry use only.
bucket=bucket.cut(yc(0,59,46,9,15))
add('PowerDock',yc(0,59,46,9,8.9),black)
for i,x in enumerate([-6,-2,2,6]):
    add('Pin'+str(i),yc(x,67.9,46,1.5,.1),gold)
# Separate pressure equalisation, sound and battery feedthrough.
for x,name in [(-34,'Audio'),(34,'Vent')]:
    bucket=bucket.cut(yc(x,64,46,2,7))
    add(name+'Membrane',yc(x,64.9,46,5,.3),black)
add('Mic',box(-34,61.9,46,9,6,8),pcb)
bucket=bucket.cut(cyl(46,8,28,2.4,6))
add('Potting',cyl(46,8,29.5,2.4,2.5),black)
# Shielded power bay on the right, antenna clear of the metal top on the left.
add('Power',box(69,21,40,28,42,7,2),pcb,lifted(19))
add('Radio',box(-68,21,50,24,40,8,2),pcb,lifted(20))
add('Antenna',box(-82,21,67,13,49,1,1),ti,lifted(45))
# Main clamping bosses and lid screws, inside the continuous seal. Bond caps after testing.
print('Closure',flush=True)
posts=[(s*x,y) for s in (-1,1) for x,y in [(86,-11),(95,35),(72,57),(14,-61)]]
for i,(x,y) in enumerate(posts):
    bucket=bucket.union(cyl(x,y,2,4,61)).cut(cyl(x,y,53,2.35,12))
    lid=lid.union(cyl(x,y,63.9,4,6)).cut(cyl(x,y,63,1.7,12)).cut(cyl(x,y,70.1,3.1,5))
    add('Bushing'+str(i),tube(x,y,55,1.55,2.35,8.9),gold)
    bolt=cyl(x,y,56.1,1.5,14).union(cyl(x,y,70.1,2.9,1.7)).cut(cyl(x,y,70.8,1.2,2))
    add('Fastener'+str(i),bolt,ti,lifted(61))
    add('Cap'+str(i),cyl(x,y,71.8,3,.2),white,lifted(61))
print('End guards',flush=True)
for sign,k in [(-1,'L'),(1,'R')]:
    # Floating grip pads with curved shoulders and orange key line.
    end=box(sign*107.5,24,33,3,38,53).edges('|X').fillet(8)
    end=end.edges('>X' if sign==1 else '<X').fillet(1.2)
    for i in range(-4,5):
        cut=box(sign*109,24,33+i*4.6,2,26,2).edges('|X').fillet(.94)
        end=end.cut(cut.rotate((0,24,33+i*4.6),(1,24,33+i*4.6),-10))
    add('Grip'+k,end,rubber,(sign*27,0,0),True)
    add('Dash'+k,box(sign*109.15,24,56,.3,18,1.3).edges('|X').fillet(.56),trim,(sign*27,0,0))
add('Bucket',bucket,white,lifted(-38),True)
add('Reveal',seal,trim,lifted(35))
add('Roof',lid,white,lifted(46),True)
finish()
