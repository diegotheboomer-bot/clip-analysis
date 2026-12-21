"""HAUK Arc. All coordinates in mm, +Z up, front faces -Y. Concept envelopes."""
import cadquery as cq
from math import sin, cos, tan, radians
from common import add, logo, finish

# Mechanical allocations, subject to supplier selection
PCB=(90,62,1.6); CPU=(23,23,3.4); PACK=(86,76,22); XT30=(30,9,11)
CAM=(32,32,1.6); LENS_R=9; LENS_DEPTH=18; WINDOW=(28,2)
ANT=(22,26,1); MIC=(12,7,9)
W=86; NOSE=96; REAR=63; H=63; WALL=2.8; SHOULDER=17
HALF_ANGLE=32.5; EYE=31; EYE_Z=37
A=radians(HALF_ANGLE)
SPLIT=17; SEAL=.6; TOP=SPLIT+SEAL
SCREWS=[(s*x,y) for s in (-1,1) for x,y in [(47,-50),(73,-16),(73,21),(46,46)]]
WHITE='edf0ef'; BLACK='11161c'; CARBON='242b35'; ACCENT='f28c28'
ALLOY='ced5d8'; GOLD='caa367'; GREEN='246556'; SEALANT='3b4651'
UP=(0,0,85); DOWN=(0,0,-54)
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
    w=W-d; nose=-NOSE+d/cos(A); back=REAR-d; corner=nose+w*tan(A)
    v=cq.Workplane(origin=(0,0,z)).polyline([(0,nose),(w,corner),(w,back),(-w,back),(-w,corner)]).close().extrude(h)
    for y,r in [(nose,22),(corner,38),(back,51)]:
        v=v.edges('|Z').filter(lambda e:abs(e.Center().y-y)<1e-4).fillet(r-d)
    return v
def band(d,t,z,h):
    return plan(d,z,h).cut(plan(d+t,z-.5,h+1))
def skin(d):
    return plan(d,d,H-2*d).edges('not |Z').fillet(SHOULDER-d)
def eye(v,s):
    return v.rotate((0,0,0),(0,0,1),HALF_ANGLE*s).translate((s*EYE,-NOSE+EYE*tan(A),EYE_Z))
# Two continuous shells. Independent inner foam seal and cosmetic reveal.
outside=skin(0)
shell=outside.cut(skin(WALL))
lo=shell.intersect(b(0,0,SPLIT-50,210,210,100)).union(band(.4,16,SPLIT-3,3))
hi=shell.intersect(b(0,0,TOP+50,210,210,100)).union(band(.4,16,TOP,3))
add('PerimeterSeal',band(2.6,3,SPLIT,SEAL),SEALANT,(0,0,-17))
add('AmberReveal',band(0,1.8,SPLIT,SEAL),ACCENT,(0,0,-17))
# Bonded plate land with locally thickened floor.
lo=lo.union(b(0,-2,2.4,58,46,3.2,5)).cut(b(0,-2,-.5,52,40,2,2))
for y in [-14,-8,-2,4,10]:lo=lo.cut(b(0,y,.5,45,1.2,.6))
for j,(x,y) in enumerate(SCREWS):
    # Outside-access heads and sealing washers, shoulder sleeves set compression.
    lo=lo.union(zc(x,y,0,5,SPLIT).intersect(outside)).cut(zc(x,y,-1,3.75,11)).cut(zc(x,y,0,1.75,25))
    hi=hi.union(zc(x,y,TOP,4.7,10)).cut(zc(x,y,TOP-.1,2.3,7.1))
    add(f'Insert{j}',ring(x,y,TOP,2.3,1.52,6),GOLD,UP)
    add(f'Spacer{j}',ring(x,y,SPLIT,3.6,1.7,SEAL),ALLOY,(0,0,-14))
    add(f'Washer{j}',ring(x,y,9.5,3.45,1.6,.5),BLACK,DOWN)
    add(f'Bolt{j}',zc(x,y,9.5,1.5,14).union(zc(x,y,7.5,2.85,2).cut(zc(x,y,7,1.1,1.6))),CARBON,(0,0,-84))
print('Structure',flush=True)
# Black mask follows the complete front arc, narrowing at both sides.
# This represents a 0.25 mm co-moulded/printed decorative skin.
mask=(cq.Workplane('YZ',origin=(-95,0,0)).moveTo(-105,19)
      .lineTo(-72,19).threePointArc((-36,23),(-12,39))
      .threePointArc((-36,53),(-72,55)).lineTo(-105,55).close().extrude(190))
visor=skin(-.25).cut(outside).intersect(mask)
for s,k in [(-1,'L'),(1,'R')]:
    local=lambda v:eye(v,s)
    fwd=(s*sin(A)*35,-cos(A)*35,60)
    # Continuous outward lip, captive glazing and internal threaded retainer.
    hi=hi.union(local(yc(0,-2.8,0,18,10.8).edges('<Y').fillet(1.0)))
    hi=hi.cut(local(yc(0,-6,0,12,16))).cut(local(yc(0,-1.5,0,14.4,12)))
    visor=visor.cut(local(yc(0,-6,0,18.05,16)))
    add('Ring'+k,local(ry(-2.95,16.9,15.55,.15)),ACCENT,UP)
    add('GlazeSeal'+k,local(ry(-1.5,14,12.2,.6)),SEALANT,UP)
    add('Glass'+k,local(yc(0,-.9,0,WINDOW[0]/2,WINDOW[1])), '203442',UP)
    add('Retainer'+k,local(ry(1.1,14.4,10,6.9)),BLACK,UP)
    add('Lens'+k,local(yc(0,2,0,LENS_R,LENS_DEPTH)),CARBON,(0,0,40))
    add('Camera'+k,local(b(0,20+CAM[2]/2,0,CAM[0],CAM[2],CAM[1])),GREEN,(0,0,40))
    # Barrel centering bushing. Module screw holes and clamp geometry TBD.
    add('Bushing'+k,local(ry(2.5,10,9,5.5)),BLACK,(0,0,40))
add('Visor',visor,BLACK,UP)
print('Optics',flush=True)
# Metallic external heat island. Perimeter bonded joint outside the opening.
hi=hi.cut(b(0,8,64,101,77,5,24)).cut(b(0,8,61,79,56,10,17))
add('PlateBond',b(0,8,61.75,98,74,.5,23).cut(b(0,8,61.5,83,60,2,19)),SEALANT,(0,0,104))
lid=b(0,8,63.15,100,76,2.3,23.5).edges('>Z').fillet(.85)
# Long, shallow scallops direct runoff to the radiused rim.
for s in (-1,1):
    for j in range(4):
        lid=lid.cut(b(s*(27+5*j),8,64.4,2.4,50-6*j,1.4,1.15))
add('Radiator',lid,ALLOY,(0,0,113))
add('Hauk',logo(0,8,64.3,36),BLACK,(0,0,113))
add('ThermalPost',b(0,8,50.9,24,24,22.2,3),ALLOY,(0,0,87))
add('TIM',b(0,8,39.4,23,23,.8),'a3b6be',(0,0,47))
# Low-profile membrane key with translucent ring on an annular land.
key=-48
hi=hi.cut(zc(0,key,61.5,12,5)).cut(zc(0,key,59,8.5,7))
add('KeySeal',ring(0,key,61.5,11.8,8.7,.45),SEALANT,UP)
add('Status',ring(0,key,61.95,11.8,9.8,1.5),ACCENT,UP)
add('Key',zc(0,key,61.95,9.8,1.9).edges('>Z').fillet(.55),CARBON,UP)
add('KeyPCB',zc(0,key,55,10,5),GREEN,UP)
# Rear overmoulded isolated charging targets, no USB connector in wet zone.
for j in range(4):
    x=6*j-9
    hi=hi.cut(yc(x,58,33,1.75,8))
    add(f'Contact{j}',yc(x,59,33,1.15,4),GOLD,UP)
    add(f'Potting{j}',yc(x,60.2,33,1.75,2.8).cut(yc(x,60,33,1.15,4)),CARBON,UP)
add('DockPCB',b(0,57.5,33,27,3,7),GREEN,UP)
for x,name in [(-23,'Mic'),(23,'Vent')]:
    hi=hi.cut(yc(x,58,42,1.4,9))
    add(name+'Membrane',yc(x,59.9,42,4,.3),SEALANT,UP)
add('Microphone',b(-23,56.4,42,*MIC),BLACK,UP)
# Main board, edge clearances and RF isolation zones
for j,(x,y) in enumerate([(x,y) for x in (-40,40) for y in (-18,34)]):
    hi=hi.union(zc(x,y,35.6,3.5,25).intersect(skin(1)).cut(b(0,8,61,79,56,10,17)))
    hi=hi.union(b(x+(-3 if x<0 else 3),y,58.7,7,6,4))
    hi=hi.cut(zc(x,y,35,1.9,7))
    add(f'PCBNut{j}',ring(x,y,35.6,1.9,1.32,5),GOLD,UP)
pcb=b(0,8,34.8,*PCB,3)
for j,(x,y) in enumerate([(x,y) for x in (-40,40) for y in (-18,34)]):
    pcb=pcb.cut(zc(x,y,33,1.5,4))
    add(f'PCBbolt{j}',zc(x,y,34,1.25,6).union(zc(x,y,32,2.25,2)),CARBON,(0,0,15))
add('MainPCB',pcb,GREEN,(0,0,25))
add('RK3588',b(0,8,37.3,*CPU),BLACK,(0,0,25))
for s in [-1,1]:
    add('Devices'+str(s),b(s*25,8,40.1,24,37,9,2),CARBON,(0,0,25))
    add('Aerial'+str(s),b(s*61,6,58,*ANT),GREEN,UP)
# Flat protected battery, impact supports and pull connector.
add('Battery',b(0,3,15.6,*PACK,3),'202e39',(0,0,-22))
add('ShockPad',b(0,3,4.3,84,74,.6,2),SEALANT,(0,0,-28))
lo=lo.cut(b(0,46,16,43,15,7,2)) # relief inside the perimeter compression land
add('LeadPlug',b(0,46.4,10.4,*XT30,1),ACCENT,(0,0,-22))
for s in [-1,1]:
    lo=lo.union(b(s*45,2,10,2.4,72,16))
    add('PackSide'+str(s),b(s*43.4,2,12,.8,70,12),SEALANT,DOWN)
    add('StrapEnd'+str(s),b(s*45.5,3,22.3,1,18,8.6),SEALANT,(0,0,-11))
add('Strap',b(0,3,27.6,92,18,2,1.5),SEALANT,(0,0,-11))
add('Keel',lo,WHITE,DOWN,True)
add('Crown',hi,WHITE,UP,True)
finish()
