# SPDX-License-Identifier: MIT
"""Assumed rectilinear surrogate of compact ARC 38483fa. Input lengths mm."""
import numpy as np
from types import SimpleNamespace
import json
from pathlib import Path
PAR=json.loads((Path(__file__).parent.parent/'parameters.json').read_text())
OUT,AIR,TUB,LID,POST,PAD,PCB,RK,SSD,SINK,BAT,WIFI,CAM,ARM,GLASS,SCREEN,FIN,FOAM=range(18)
K=np.array([.0274,.0274,.2,167,167,3,20,5,4,167,3,4,4,167,1,.2,167,.04])
variants=['sun','front','side','canopy','dark','fin10','fin15','sheet']
def mesh(case,level):
    assert PAR['Z']==58.9 and PAR['BASELINE']==75 and PAR['H']==79.4
    x=[-650,-300,-160,-113,-100,-96,-93.2,-83,-65,-55,-45,-35.5,-30,-25,-14,-2,3,12,23,35.5,45,55,68,83,93.2,96,100,113,160,300,650]
    y=[-675,-345,-187,-140,-125,-121,-118.2,-108,-98,-96,-92,-80,-67,-54,-41,-34.25,-20,-15,0,8,12,22,37,40.5,55,68.2,71,75,90,137,295,625]
    z=[-300,-120,-50,-17,-4,0,2.8,11.6,22,33,45,49.1,50.6,52.1,53.9,58.9,60.5,63.9,64.9,71,77,79.4,84.4,87,91,99.4,114,145,220,380]
    if case.startswith('fin'):
        x=x+[a+b for a in range(-41,40,10) for b in (0,2)]
        if case=='fin10': z[z.index(99.4)]=94.4
    if case=='canopy': z=[h for h in z if h not in (87,91)]+[88.9,93.4,95.4]
    if case=='sheet': z+=[9.6,47.1]
    def edges(axis,v):
        a=np.unique(v)
        if level in (2,3,4):
            # Separate local sensitivity study, subdivide chip, shell and air layers.
            points=([-96,-30,-25,-14,-2,93.2],[-121,-20,-15,0,8,68.2],
                    [-4,0,49.1,60.5,63.9,77,84.4,87])
            if level>=3: points=([-14],[-15],[0,49.1,60.5,63.9,77])
            mid=[(b+c)/2 for b,c in zip(a,a[1:]) if b in points[axis]]
            if level==4:
                mid.extend(([-19.5],[-3.75],[61.35,63.05,59.7])[axis])
            return np.unique([*a,*mid])
        cutoff=[1e6,16,11,8][level]
        return np.concatenate([np.linspace(b,c,int(np.ceil((c-b)/cutoff)) if c-b<50 else level+1,endpoint=False)
                               for b,c in zip(a,a[1:])]+[a[-1:]])
    e=[edges(i,v) for i,v in enumerate([x,y,z])]
    xyz=[(v[1:]+v[:-1])/2 for v in e]
    X,Y,Z=np.meshgrid(*xyz,indexing='ij')
    a=np.zeros(X.shape,dtype=int)
    def box(tag,x0,x1,y0,y1,z0,z1):
        a[(X>=x0)&(X<x1)&(Y>=y0)&(Y<y1)&(Z>=z0)&(Z<z1)]=tag
    box(TUB,-96,96,-121,71,0,79.4)
    box(AIR,-93.2,93.2,-118.2,68.2,2.8,77)
    box(LID,-83,83,-108,55,77,84.4)
    box(POST,-25,-2,-15,8,64.9,77)
    box(PAD,-25,-2,-15,8,63.9,64.9)
    box(RK,-30,3,-20,12,60.5,63.9)
    box(PCB,-55,55,-41,40.5,58.9,60.5)
    box(WIFI,23,55,0,22,53.9,58.9)
    box(SSD,-45,35.5,-34.25,-15,53.9,58.9)
    box(SINK,-45,23,-34.25,-15,52.1,53.9)
    dz=2 if case=='sheet' else 0
    box(BAT,-35.5,35.5,-34.25,40.5,11.6-dz,49.1-dz)
    if dz: box(FOAM,-35.5,23,-34.25,-15,47.1,52.1)
    for s in [-1,1]:
        low,high=sorted([23*s,55*s])
        box(CAM,low,high,-98,-96,22,53.9)
        box(GLASS,low,high,-121,-118.2,22,53.9)
    box(ARM,-55,55,-96,-92,33,45)
    box(ARM,-14,-2,-96,-80,2.8,45)
    if case=='canopy': box(SCREEN,-96,96,-121,71,93.4,95.4)
    if case.startswith('fin'):
        for i in range(-41,40,10):
            box(FIN,i,i+2,-80,37,84.4,84.4+int(case[3:]))
    assert set(range(GLASS+1))<=set(np.unique(a))
    ds=np.meshgrid(*[np.diff(b)/1000 for b in e],indexing='ij')
    return SimpleNamespace(e=e,xyz=xyz,tag=a.ravel(),shape=a.shape,
         widths=np.array([v.ravel() for v in ds]),vol=np.prod(ds,axis=0).ravel(),
         pos=np.array([v.ravel() for v in (X,Y,Z)]))
