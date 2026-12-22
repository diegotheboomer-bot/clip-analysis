"""Shared trial and production CAD envelopes. Assumed dimensions in mm."""
import cadquery as cq
from math import cos,tan
def profile(d,z,h,n,W,R,A):
    w=W-d; nose=-n+d/cos(A); back=R-d; corner=nose+w*tan(A)
    v=cq.Workplane(origin=(0,0,z)).polyline([(0,nose),(w,corner),(w,back),(-w,back),(-w,corner)]).close().extrude(h)
    for y,r in [(nose,33),(corner,43),(back,51)]:   # same corners as body(), so the shoulder is even all round
        v=v.edges('|Z').filter(lambda e:abs(e.Center().y-y)<1e-4).fillet(r-d)
    return v
def body(d,W,R,H,NOSE,EZ,SLOPE,NY,ROLL,SIDE):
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
    for test,r in [(lambda e:abs(e.Center().x)<.1,33),(lambda e:e.Center().y<0,43),(lambda e:e.Center().y>0,51)]:
        v=v.edges().filter(lambda e: e.BoundingBox().zlen>H/2 and test(e)).fillet(r-d)
    v=v.edges().filter(lambda e:e.BoundingBox().zlen<.001 and e.Center().z>H/2).fillet(ROLL-d)
    return v.edges().filter(lambda e:e.BoundingBox().zlen<.001 and e.Center().z<H/2).fillet(7-d)
