"""Centreline calculations only. All unverified route points in mm are assumptions."""
import json, numpy as np
from math import ceil,pi
d=json.load(open('parameters.json'))
t,y=np.radians([d['TILT'],d['YAW']])
r=d['BEND']
print('calc symmetric PCB-only minimum baseline mm',round(2*(16*np.cos(y)+np.sin(y)*(18.6*np.cos(t)+16*np.sin(t))),2))
print('calc FPC min radius mm',10*d['FLAT_T'],'assumed design radius mm',r)
assert r>=10*d['FLAT_T']
mx,mz=d['BX']-39.7,d['Z']+3.1           # both camera sockets face forward, one behind the other
for s,row in [(-1,9.2),(1,3.5)]:
    my=d['BY']+row-1.7
    start=[s*(d['EYE']-18.6*np.cos(t)*np.sin(y)),d['EY']+18.6*np.cos(t)*np.cos(y),d['EZ']+18.6*np.sin(t)]
    points=[start,[-20,-76,47],[mx-16,-68,47],[mx,-60,47],[mx,my,mz]] if s<0 else [start,[mx,-66,44],[mx,my,mz]]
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
