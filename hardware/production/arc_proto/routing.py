"""Centreline calculations only. All unverified route points in mm are assumptions."""
import json, numpy as np
from math import ceil,pi
d=json.load(open('parameters.json'))
t,y=np.radians([d['TILT'],d['YAW']])
r=d['BEND']
print('calc symmetric PCB-only minimum baseline mm',round(2*(16*np.cos(y)+np.sin(y)*(18.6*np.cos(t)+16*np.sin(t))),2))
print('calc FPC min radius mm',10*d['FLAT_T'],'assumed design radius mm',r)
assert r>=10*d['FLAT_T']
my=d['OY']+39.7
mz=d['Z']+3.1
for s,mouth in [(-1,-53.2),(1,-47.5)]:
    start=[s*(d['EYE']-18.6*np.cos(t)*np.sin(y)),d['EY']+18.6*np.cos(t)*np.cos(y),d['EZ']+18.6*np.sin(t)]
    points=[start,[s*35,-54,55],[-73,-46 if s<0 else -52,65 if s<0 else 73],[-72,my,mz] if s<0 else [-68,my,71]]
    if s>0: points.append([-55,my,mz])
    points.append([mouth,my,mz])
    delta=np.diff(points,axis=0)
    lengths=np.linalg.norm(delta,axis=1)
    vec=delta/lengths[:,None]
    turns=np.arccos((vec[:-1]*vec[1:]).sum(axis=1))
    trim=r*np.tan(turns/2)
    remain=lengths-np.r_[0,trim]-np.r_[trim,0]
    assert min(remain)>0
    length=sum(remain)+sum(turns)*r
    print('calc',('left' if s<0 else 'right'),'rounded path mm',round(length,1),'with assumed 20 mm allowance, round up to 5 mm',5*ceil((length+20)/5))
print('calc seal nominal squeeze %, fill %',round(100*d['CRUSH'],2),round(100*pi*d['CORD']**2/4/d['WIDTH']/d['GD'],2))
print('calc insert edge to gland mm',25-18.5-2.2)
