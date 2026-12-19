"""HAUK v6 | mm. +Y rear, +Z up. Run from hardware/v6."""
from pathlib import Path
from math import sin,cos,tan,radians,hypot,sqrt,dist
import cadquery as cq
from svgpathtools import svg2paths
import numpy as np
import sys

# Procurement dimensions. All hole patterns, connectors and component heights provisional.
PCB=(100,72,1.6); BOARD_AT=(0,12,46); BOARD_HOLES=(92,64)
SINK=(54,44,20); FAN=(40,40,10); CHIP_HEIGHT=3
CAM=(32,32,1.6); CAM_HOLES=(26,26); LENS_D=16; LENS_DEPTH=18
HFOV=75; OVERLAP=10; ASPECT=16/9; PUPIL_RADIUS=3; PUPIL_SETBACK=1.5
FPC_LENGTH=150; FPC_ENDS=5; FPC_RADIUS=4; FPC_WIDTH=11; FPC_THICK=.35; FPC_PINS=31; FPC_PITCH=.3
WINDOW_D=25; WINDOW_T=2; CLEAR_D=21.4; FRONT_GAP=1.2
BANK=(120,66,27); BANK_AT=(-14,14,10.8); BANK_PLUG=(19,12,7); BEND_SPACE=32
PD_MODULE=(22,30,10); BOARD_PLUG=(16,11,7); USB_D=3.6
MIC=(16,10,9); MIC_AT=(0,60,55); MIC_PLUG=(12,13,7)
BUTTON_D=19; BUTTON_DEPTH=33; CAP_D=23; BUTTON_Y=-35
INSERT_D=10; INSERT_H=9; THREAD_D=6.35; STUD_PROJECTION=7; LEAD=.55
M3_INSERT=(4.6,6); M25_INSERT=(3.8,5); M2_INSERT=(3.2,4)
# Estimated dry masses g, including mounting hardware in grouped estimates
MASSES=dict(bank=260,rock=85,sink=65,fan=20,camera=20,button=32,pd=15,mic=8)
MOUNT=(-4,2); NYLON_G_CC=1.01
# Envelope
HALF=99; NOSE=100; BACK=68; HEIGHT=91; WALL=2.3; SPLIT=39
EYE_X=32; EYE_Z=59.5; YAW=(HFOV-OVERLAP)/2
a=radians(YAW); m=tan(a)
SEAM=[(s*x,y) for s in (-1,1) for x,y in [(90,-14),(90,13),(53,59),(54,-55)]]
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
    return profile(d,d,HEIGHT-d).edges('not |Z').fillet(17-d)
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
print('Bank',flush=True)
bx,by,bz=BANK_AT; bw,bd,bh=BANK
add('Bank',box((bx,by,bz+bh/2),BANK,6),DARK,(0,0,-24),mass=MASSES['bank'])
port=bx+bw/2; pz=bz+bh/2
add('BankPlug',box((port+BANK_PLUG[0]/2,by,pz),BANK_PLUG,1),BLACK)
for s in [-1,1]:
    # L rails, foam strips take up bank tolerance
    x=bx+s*(bw/2+.65)
    lo=lo.union(box((x-s*6,by,(bz+1)/2),(14,54,bz-1),3))
    for k in [-1,1]:
        lo=lo.union(box((x+s*1.25,by+k*19,13),(2.5,14,23),1))
        lo=lo.union(box((bx+s*38,by+k*(bd/2+2),13),(15,2.6,23),1))
    add('BankPad'+str(s),box((bx+s*31,by,41.9),(12,26,8.2),2),RUBBER)
# Thread insert has an 8.45 mm useful bore and a blind PA12 floor
mx,my=MOUNT
lo=lo.union(zc(mx,my,0,13,10.5)).cut(zc(mx,my,-1,INSERT_D/2,1+INSERT_H+.25))
add('Tripod',ring(mx,my,0,THREAD_D/2,INSERT_D/2,INSERT_H),GOLD,mass=5)
# Underside rubber contact annulus
lo=lo.cut(ring(mx,my,-1,6,21,1.6))
add('Grip',ring(mx,my,-.2,6.1,20.9,.8),BLACK,(0,0,-46))

print('Optics',flush=True)
camera_y=-NOSE+EYE_X*m
def eye(obj,s):
    return obj.rotate((0,0,0),(0,0,1),s*YAW).translate((s*EYE_X,camera_y,EYE_Z))
seat=WINDOW_D/2+.24
plane=FRONT_GAP+LENS_DEPTH
for s,k in [(-1,'L'),(1,'R')]:
    def local(q):return eye(q,s)
    def forward(n):return (s*n*sin(a),-n*cos(a),0)
    hi=hi.cut(local(yc(0,-5,0,14.8,14)))
    # Inner shoulder + black carrier. Adhesive bond to flat of shell.
    carrier=yr(CLEAR_D/2,14.5,0,WALL).union(yr(seat,18,-WINDOW_T-.15,WINDOW_T+.15))
    carrier=carrier.edges('<Y').fillet(.48)
    add('Bezel'+k,local(carrier),BLACK,forward(21),True)
    add('Glass'+k,local(yc(0,-WINDOW_T,0,WINDOW_D/2,WINDOW_T)), '304254',forward(29))
    add('Seal'+k,local(yr(WINDOW_D/2,seat,-WINDOW_T,WINDOW_T)),RUBBER,forward(29))
    add('Lip'+k,local(yr(CLEAR_D/2,17.1,-WINDOW_T-1.6,1.35).edges('<Y').fillet(.42)),BLACK,forward(36),True)
    # 0.1 mm adhesive film behind the retaining lip
    add('Accent'+k,local(yr(15.15,16.9,-WINDOW_T-1.71,.11)),ORANGE,forward(36))
    # M12 barrel, dark optical train
    add('Lens'+k,local(yc(0,FRONT_GAP,0,LENS_D/2,LENS_DEPTH)),BLUE,forward(-8),mass=6)
    board=box((0,plane+CAM[2]/2,0),(CAM[0],CAM[2],CAM[1]))
    for j,(u,v) in enumerate([(u,v) for u in (-1,1) for v in (-1,1)]):
        x,z=u*CAM_HOLES[0]/2,v*CAM_HOLES[1]/2
        board=board.cut(yc(x,plane-1,z,1.17,6))
        post=yc(x,1.8,z,3.15,plane-1.8).cut(yc(x,plane-5,z,M2_INSERT[0]/2,6))
        hi=hi.union(local(post))
        add(f'CamNut{k}{j}',local(yc(x,plane-4,z,1.6,4).cut(yc(x,plane-5,z,1.05,6))),GOLD)
        add(f'CamBolt{k}{j}',local(yc(x,plane+CAM[2]-6,z,1,6).union(yc(x,plane+CAM[2],z,1.85,1.6))),STEEL,forward(-17))
    add('Camera'+k,local(board),GREEN,forward(-9),mass=MASSES['camera']-6)
# Curved eye shield. A tapered wing wrapping both front facets.
mask=(cq.Workplane('XZ',origin=(0,-30,0)).moveTo(0,49)
      .spline([(13,46),(30,40.5),(45,42),(57,48),(70,60),(76,69),(73,72),(52,73.5),(30,73.9),(12,73),(0,72)],includeCurrent=True)
      .mirrorY().extrude(90))
shield=band(-1.6,1.52,39,39).intersect(mask)
for s in (-1,1):
    shield=shield.cut(eye(yc(0,-6,0,18.3,12),s))
add('Visor',shield,BLACK,(0,-16,18),True)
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
rotor=zc(X,Y,fz+1,7,8)
for angle in range(0,360,45):
    rotor=rotor.union(box((10,2,0),(13,5,4),2).rotate((0,0,0),(0,0,1),angle).translate((X,Y,fz+5)))
add('Fan',fan.union(rotor),BLACK,(0,0,18),mass=MASSES['fan'])
add('PD',box((70,32,55),PD_MODULE,2),GREEN)
hi=hi.union(box((70,32,74.9),(5,30,29.8),2))
add('PDplug',box((50+BOARD_PLUG[0]/2,8,52),BOARD_PLUG,1),BLACK)
# Sealed panel switch
hi=hi.cut(zc(0,BUTTON_Y,HEIGHT-8,BUTTON_D/2+.2,12))
add('Switch',zc(0,BUTTON_Y,HEIGHT-BUTTON_DEPTH,BUTTON_D/2,BUTTON_DEPTH).union(ring(0,BUTTON_Y,HEIGHT,8.35,CAP_D/2,2).edges('>Z').fillet(.65)),BLACK,(0,0,67),mass=MASSES['button'])
add('Locknut',ring(0,BUTTON_Y,HEIGHT-WALL-4,9.55,12,4),STEEL,(0,0,18))
add('LED',ring(0,BUTTON_Y,HEIGHT,7,8.35,2.1),ORANGE,(0,0,67))
add('Key',zc(0,BUTTON_Y,HEIGHT,7,2.25).edges('>Z').fillet(.55),DARK,(0,0,67))
# Bonded USB microphone in a cradle under rear rain brow
add('Mic',box(MIC_AT,MIC,1),BLACK)
add('MicPlug',box((0,48.5,55),MIC_PLUG),DARK)
hi=hi.union(box((0,61,49.3),(21,12,2.4),1))
for x in [-5,-2.5,0,2.5,5]:hi=hi.cut(yc(x,64,55,.77,7))
add('AcousticMembrane',box((0,65.35,55),(15,.3,7)),RUBBER)
hi=hi.union(box((0,69,60),(26,6,2.6),2).union(box((0,71,57.5),(26,2,5),.8)))

print('Ducts and detailing',flush=True)
# Three downward-facing rain sheds per side. Inside mouths are above their exits.
for s,base in [(-1,51),(1,58)]:
    vent=None
    for level in range(3):
        h=base+6.6*level
        hi=hi.cut(box((s*HALF,3,h+1.6),(10,40,3.2)))
        q=cq.Workplane('XZ',origin=(0,25,0)).polyline([(HALF,h+5.6),(HALF+6,h+1.5),(HALF+6,h-1.6),(HALF+4.4,h-1.6),(HALF+4.4,h+.6),(HALF,h+3.45)]).close().extrude(44)
        vent=q if vent is None else vent.union(q)
    for y in [-18.1,24.1]:
        vent=vent.union(box((HALF+2.6,y,base+8.5),(5.2,1.8,19.8)))
    if s<0:vent=vent.mirror('YZ')
    vent=vent.edges('|Y').filter(lambda e:abs(e.Center().x-s*(HALF+6))<.1 and e.Length()>10).fillet(.62)
    add('Louvre'+str(s),vent,WHITE,(s*25,0,24),True)
# Grip flutes in the PA12 sides
for s in [-1,1]:
    for j in range(7):
        tool=box((s*(HALF+.71),-14+5.6*j,25),(2.3,2.4,14)).edges().fillet(1.09)
        lo=lo.cut(tool.rotate((0,-14+5.6*j,25),(1,-14+5.6*j,25),-19))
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
assert lo.val().Volume()>80000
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
lead('PowerIn',[(65,by,pz),(73,by,pz),(77,by,30),(77,by,41),(74,22,47),(74,26,48)],USB_D/2)
lead('PowerOut',[(66,8,52),(71,8,52),(71,17,52)],USB_D/2)
lead('Control',[(10.6,-35,60),(14,-35,50),(56,-35,50),(65,-22,61),(65,16,58)],1)
lead('FanWire',[(21,10,fz+4),(33,10,72),(34,11,49)],.8)
lead('MicWire',[(0,42,55),(0,39,55),(-30,39,54),(-32,40,49)],1.5)
ribbons=[]
for s in [-1,1]:
    # centerline of installed run, with service loop left above header
    start=camera_y+(plane+CAM[2])/cos(a)+(24+FPC_WIDTH/2-EYE_X)*m+.3
    from math import pi
    R=FPC_RADIUS; half=FPC_THICK/2; top=81; end=-19
    y0=-55; a1=y0+R; a2=a1+2*R; a3=a2+2*R; a4=a3+2*R
    exit_y=a4+R
    fixed=(y0-start)+4*pi*R+(top-60-R)+(top-49-R)+end-exit_y
    low=top-(FPC_LENGTH-FPC_ENDS-fixed)/2
    assert start<y0 and exit_y<end and 49<low<top
    ribbons.append(fixed+2*(top-low))
    # Offset the centre path on both sides to maintain actual thickness through bends.
    def arc(Y,Z,degrees,r):
        return [(Y+r*cos(radians(t)),Z+r*sin(radians(t))) for t in degrees]
    def side(h):
        return ([(start,60+h)]+arc(y0,60+R,[-90,-45,0],R-h)
                +arc(a1+R,top,[180,90,0],R+h)
                +arc(a2+R,low,[180,270,360],R-h)
                +arc(a3+R,top,[180,90,0],R+h)
                +arc(exit_y,49+R,[180,225,270],R-h)+[(end,49+h)])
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
            if v>1e-5:bad.append((k,t,v));print('CLASH',k,t,v,flush=True)
    total=sum(grams.values())
    com=sum(np.array(parts[n].Center().toTuple())*w for n,w in grams.items())/total
    print(len(parts),"solids/groups,",len(parts)*(len(parts)-1)//2,"pairs,",len(bad),"collisions")
    print('Mass estimate g',round(total,1),'centroid mm',com,'mount',MOUNT)
    d=PUPIL_SETBACK+FRONT_GAP+WINDOW_T+1.71
    corner=PUPIL_RADIUS+d*tan(radians(HFOV/2))*hypot(1,1/ASPECT)
    print('Coverage / overlap deg',HFOV+2*YAW,HFOV-2*YAW,'window corner clearance mm',CLEAR_D/2-corner)
    reserve=box((port+BEND_SPACE/2,by,pz),(BEND_SPACE,16,13))
    obs=sum(overlap(reserve.val(),p) for k,p in parts.items() if k not in ('BankPlug','PowerIn'))
    engagement=min(STUD_PROJECTION-.2,INSERT_H)-LEAD
    print('Plug bay mm',BEND_SPACE,'obstruction mm3',obs,'flex routes mm',ribbons,'usable thread mm',engagement)
    assert dist(com[:2],MOUNT)<2
    assert not bad and obs<1e-5 and BEND_SPACE>=30 and corner<CLEAR_D/2 and max(ribbons)<FPC_LENGTH and engagement>=6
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
