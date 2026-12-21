"""Reopen exports, check fitted envelope, and calculate projected exposed area."""
import cadquery as cq
import trimesh, csv, json
from pathlib import Path
import numpy as np
from math import pi
m=np.load('mesh.npz')
def bounds(k):
    v=m[k+'_v']
    return np.array([v.min(0),v.max(0)])
for path in ('Arc_Proto.step','Lid.step','Bracket.step'):
    solids=cq.importers.importStep(path).solids().vals()
    assert all(v.isValid() for v in solids)
    print(path,len(solids),'valid CAD solids')
body=trimesh.load('stl/Tub.stl')
assert body.is_volume and body.body_count==1
names=json.load(open('materials.json'))['colors']
rows=list(csv.DictReader(open('overlaps.csv')))
assert len(rows)==len(names)*(len(names)-1)//2 and not any(float(r['intersection_mm3']) for r in rows)
print('calc pair checks',len(rows),'single volume STL',body.is_volume)
def projection(k):
    v=m[k+'_v'][m[k+'_f']].astype(float)
    return abs(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,2]).sum()/4
# Use the gross lid outline from the STEP, ignoring internal pocket and skirt faces.
lid=cq.importers.importStep('Lid.step')
z=json.load(open('parameters.json'))['H']
outline=lid.section(z+.5).wires().vals()
gross=max(cq.Face.makeFromWires(w).Area() for w in outline)
net=gross-projection('Brand')-pi*9**2
print('calc projected lid cm2 gross, less logo and key',round(gross/100,2),round(net/100,2))
assert net>=26400
new=np.array([bounds(n) for n in names])
size=new[:,1].max(0)-new[:,0].min(0)
# Refine the rounded nose extremum with the actual CAD solid.
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
box=Bnd_Box()
BRepBndLib.AddOptimal_s(cq.importers.importStep('Arc_Proto.step').val().wrapped,box,False,False)
lo,hi=np.array(box.Get()).reshape(2,3)
assert np.max(abs(hi-lo-size))<.05
size=hi-lo
old=np.array([233.92,260.63,88.3])
print('calc size',size.round(2),'axis reductions %',((1-size/old)*100).round(2),'bounding volume reduction %',round((1-size.prod()/old.prod())*100,2))
for watts in (8,10,13):
    shade=40+watts/(16*net/1e6)
    print('calc W, lid/package/shade deg C',watts,round(shade+10,1),round(shade+10+watts,1),round(shade,1))
