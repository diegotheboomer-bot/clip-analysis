"""Useful pieces besides the case: python extras.py OUT. Every one fits a bed of 180 x 180 mm and needs no supports."""
import sys
from pathlib import Path
import cadquery as cq
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from common import logo
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
def b(x,y,z,w,d,h,r=0):
    """Box standing on z, centred in x and y."""
    q=cq.Workplane().box(w,d,h)
    if r:q=q.edges('|Z').fillet(r)
    return q.translate((x,y,z+h/2))
def zc(x,y,z,r,h):return cq.Workplane(origin=(x,y,z)).circle(r).extrude(h)

def paint_tag():
    """Same wall as the case, raised logo. For trying the primer and the two sprays, and as a key ring afterwards."""
    top=logo(2,0,2.6,34).faces('>Z').vals()
    mark=cq.Workplane(obj=cq.Compound.makeCompound([cq.Solid.extrudeLinear(f,cq.Vector(0,0,.9)) for f in top]))
    return b(0,0,0,64,34,2.8,6).cut(zc(-26,11,-1,2.2,6)).union(mark)

def insert_block():
    """Six holes like the nine in the lid: 4.0 mm wide, 5 deep, for CNC Kitchen M3 x 3 short."""
    q=b(0,0,0,48,30,9,3)
    for x in (-15,0,15):
        for y in (-7.5,7.5):q=q.cut(zc(x,y,4,2.0,6))
    return q

def solder_jig():
    """Holds the two small Pololu boards flat, edges on a thin ledge, holes free. The slots keep the wires still."""
    q=b(0,0,0,74,52,10,4)
    for x,w,l in ((-17,15.2,17.8),(17,12.7,17.8)):
        q=q.cut(b(x,0,8,w+.5,l+.5,3)).cut(b(x,0,2,w-1.4,l+.5,9))
        for s in (-1,1):
            for d in (-4.5,0,4.5):q=q.cut(b(x+d,s*18.5,6.6,2.0,19,5))
    return q

def board_stand():
    """The NanoPC-T6 on the table, air underneath. Holes at the board's own spots (3, 107 by 3, 57 mm); M2.5 x 8 screws go straight into the plastic."""
    q=b(0,10,0,122,92,3,6).cut(b(0,10,-1,88,60,6,8))      # the board is 80 deep and sticks out 23 past two of the holes
    for x in (-52,52):
        for y in (-27,27):q=q.union(zc(x,y,3,4.2,15)).cut(zc(x,y,8,1.05,12))
    return q

def phone_holder():
    """The phone with the hotspot stays on the tripod pole. Two straps through the back; the notch fits poles of about 20 to 45 mm."""
    W,D,H,t=84,16,95,3.2            # room for a phone with its cover
    q=b(0,0,0,W+2*t,D+2*t,H,4).cut(b(0,0,t,W,D,H,1))
    q=q.cut(b(0,-D/2-t,16,W-22,4*t,H))                       # screen stays free
    q=q.cut(b(0,0,-1,16,9,9))                                # charging cable from below
    back=b(0,D/2+t+6,0,40,14,H)
    v=cq.Workplane().polyline([(0,D/2+t+3),(-17,D/2+t+14),(17,D/2+t+14)]).close().extrude(H)
    q=q.union(back.cut(v))
    for z in (18,68):q=q.cut(b(0,D/2+t+1.9,z,60,3.4,22))      # strap up to 20 mm wide passes behind the notch
    return q

def lens_rings():
    """Black ring for the lens that comes with the camera. Measure the lens, then use the one that just slides on: 12.4, 14.4 or 16.4 mm."""
    q=None
    for i,d in enumerate((12.4,14.4,16.4)):
        o=zc((i-1)*38,0,0,17,1.5).cut(zc((i-1)*38,0,-1,d/2,4));q=o if q is None else q.union(o)
    return q

for name,f in (('1_paint_tag',paint_tag),('2_insert_practice',insert_block),('3_solder_holder',solder_jig),('4_board_stand',board_stand),('5_phone_holder',phone_holder),('6_lens_rings',lens_rings)):
    s=f();v=s.val() if s.size()==1 else cq.Compound.makeCompound(s.vals());p=out/(name+'.stl');v.exportStl(str(p),.03,.1)
    m=trimesh.load(p);assert m.is_volume,name;print(name,(m.bounds[1]-m.bounds[0]).round(1),f'{m.volume/1000:.1f} cm3','pieces',m.body_count)
