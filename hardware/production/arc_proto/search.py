"""Small assumed design grid. Screen envelopes first, then verify the winner in model.py."""
from math import radians,cos,tan,sin,atan,degrees,pi
from itertools import product
from collections import Counter
from shapely.geometry import LineString,Polygon,Point
from shell import profile,body
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import logo

def outline(work,side):
    edge=work.faces(side).val().outerWire()
    return LineString([(p.x,p.y) for p in (edge.positionAt(i/700) for i in range(701))])

def search():
    rejected=Counter()
    passing=[]
    yaw=radians(44)
    ink=sum(s.Volume() for s in logo(0,8,0,37).solids().vals())/.12
    for scale in [1.17,1.18,1.19,1.20,1.21,1.22]:
        w,r=86*scale,63*scale
        def plan(offset,n):
            return profile(offset,0,1,n,w,r,radians(32.5))
        area=plan(10,131).val().Volume()-pi*9**2-ink
        route=outline(plan(18.5,99),'>Z')
        gland=outline(plan(25,99),'>Z')
        start=route.project(Point(0,70))
        stations=[12.8,60,103,140,max(167,route.length/2-74.4),route.length/2-24.6]
        arcs=sorted((start+s*t)%route.length for t in stations for s in (-1,1))
        pitch=max(y-x for x,y in zip(arcs,arcs[1:]+[arcs[0]+route.length]))
        centers=[route.interpolate(t) for t in arcs]
        for nose,angle,roll in product([138,139,140,141],[23,25,27],[8,10]):
            # Existing flat seats must remain normal to the 25 degree camera axis.
            if abs(19*sin(radians(angle-25)))>.001:
                rejected['window off plane']+=1
                continue
            if r-2.8-70.25<2:
                rejected['rear lead']+=1
                continue
            if area<26400 or pitch>50 or min(gland.distance(q) for q in centers)<6.2:
                rejected['lid or seal']+=1
                continue
            slope=tan(radians(angle))/cos(yaw)
            shell=body(0,w,r,79.4,nose,40,slope,cos(yaw)*cos(radians(angle)),roll,tan(yaw))
            floor=Polygon(outline(shell,'<Z'))
            if not floor.contains(route) or floor.boundary.distance(route)<=3.9:
                rejected['foot trim']+=1
                continue
            bb=shell.val().BoundingBox()
            width,depth,height=bb.xlen,r+13-bb.ymin,85.7
            # Retain ARC width/depth ratio within an assumed 3%.
            if abs(width/depth/(233.92/260.63)-1)>.03:
                rejected['aspect']+=1
                continue
            passing.append((width*depth*height,scale,nose,angle,roll,width,depth,height,area/100))
    print('assumed S nose slope_deg roll_mm | calc W D H mm lid_cm2 (less key and logo)')
    for _,s,n,a,b,x,y,z,area in sorted(passing):
        print(f'{s:.2f} {n} {a} {b} | {x:.2f} {y:.2f} {z:.2f} {area:.2f}')
    print('calc screen rejects',dict(rejected))
    print('calc smallest envelope',min(passing)[1:5])

if __name__=='__main__':
    search()
