"""Where the finished camera balances, against the tripod thread. Usage: balance.py [folder with mesh.npz and parameters.json]
Weights: solid volume x density for plastic and metal. Bought parts have their weight from the note beside them."""
import json,sys
from pathlib import Path
import numpy as np,trimesh
D=Path(sys.argv[1] if len(sys.argv)>1 else '.');m=np.load(D/'mesh.npz');P=json.load(open(D/'parameters.json'))
ASA,AL,STEEL,GLASS=1.07e-3,2.7e-3,7.9e-3,2.5e-3
FIX={'Battery':400,'Fan':50,'T6':90,'CameraL':10,'CameraR':10,'LensL':35,'LensR':35,'Charge':10,'ChargeNut':1,'ChargeSeal':1,'Cap':3,'ChargeBoard':25,'ChargePlug':3,'CableUsb':12,'Key':20,'SpliceGround1':4,'SpliceGround2':4,'SpliceLive':3,'SpliceSwitched':3,'SpliceTwelve':3,'SplicePack':2,'SpliceAfterFuse':2,'Converter':3,'PowerSwitch':3,'Fuse':12}   # grams, all estimates until weighed
MET={'Foot':STEEL,'FanMesh':STEEL,'Heatsink':AL,'GlassL':GLASS,'GlassR':GLASS}
PLA=('Tub','Lid','Visor','Bracket','FrameL','FrameR','RingL','RingR','BaseStripe','Brand','FanGuard','Cord')
W=[];C=[]
for k in sorted(q[:-2] for q in m.files if q.endswith('_v')):
    v=m[k+'_v'];t=trimesh.Trimesh(v,m[k+'_f']);c=t.center_mass if abs(t.volume)>1 else (v.max(0)+v.min(0))/2
    if k in FIX:g=FIX[k];c=(v.max(0)+v.min(0))/2 if k!='T6' else c
    elif k in MET:g=abs(t.volume)*MET[k]
    elif k in PLA:g=abs(t.volume)*ASA
    elif k.startswith(('Bolt','Stud','FootBolt','FanScrew','SinkBolt','KeyNut','Fix')):g=abs(t.volume)*STEEL
    elif k.startswith(('Wire','Coax')):g=abs(t.volume)*2.5e-3
    else:continue
    W.append(g);C.append(c)
W=np.array(W);c=(W[:,None]*np.array(C)).sum(0)/W.sum()
print('weight g %.0f'%W.sum(),'balance point x %.1f y %.1f z %.1f'%tuple(c),'| from the thread: %.1f to the side, %.1f behind'%(c[0]-P['MOUNT_X'],c[1]-P.get('MOUNT_Y',-35)))
