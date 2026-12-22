"""Camera spacing, cable bend and seal numbers. Camera cable lengths are printed by model.py, which draws the real path."""
import json, numpy as np
from math import pi
d=json.load(open('parameters.json'))
t,y=np.radians([d['TILT'],d['YAW']])
r=d['BEND']
print('calc symmetric PCB-only minimum baseline mm',round(2*(16*np.cos(y)+np.sin(y)*((d['DEPTH']+1.3)*np.cos(t)+16*np.sin(t))),2))
print('calc FPC min radius mm',10*d['FLAT_T'],'assumed design radius mm',r)
assert r>=10*d['FLAT_T']
print('calc seal nominal squeeze %, fill %',round(100*d['CRUSH'],2),round(100*pi*d['CORD']**2/4/d['WIDTH']/d['GD'],2))
