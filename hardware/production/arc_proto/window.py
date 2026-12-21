"""Calc minimum glass on an assumed 0.1 mm grid for the sampled tolerances."""
from itertools import product
import numpy as np
from scipy.spatial.transform import Rotation
from math import ceil
# Assumed front recess, lens-to-glass gap and glass thickness. TODO: measure
RECESS=1.0
FRONT=4+RECESS
LAND=1.8
PUPIL_R=1.6
def samples():
    az=np.arange(128)*2*np.pi/128
    r=np.tan(np.deg2rad(np.linspace(0,127.9/2,24)))[:,None]
    rays=np.column_stack(((r*np.cos(az)).flatten(),-np.ones(r.size*len(az)),(r*np.sin(az)).flatten()))
    p=np.arange(12)*np.pi/6
    pupils=np.vstack(([0,0,0],PUPIL_R*np.array([np.cos(p),p*0,np.sin(p)]).T))
    return rays,pupils
def radius(yaw,tilt,tolerance=True):
    rays,pupils=samples()
    worst=0
    for s in (-1,1):
        inv=Rotation.from_euler('xz',[tilt,s*yaw],degrees=True).inv()
        for dx,dy,dz,dt,da in (product([-1,1],repeat=5) if tolerance else [[0]*5]):
            mat=Rotation.from_euler('xz',[tilt+dt,s*yaw+da],degrees=True)
            origins=inv.apply(mat.apply(pupils)+[.5*dx,.5*dy,.5*dz])
            direction=inv.apply(mat.apply(rays))
            for o in origins:
                pts=o-direction*((FRONT+o[1])/direction[:,1:2])
                worst=max(worst,np.hypot(pts[:,0],pts[:,2]).max())
    return worst
if __name__=='__main__':
    r=radius(44,25)
    print(r,ceil(20*(r+LAND+1))/10)
