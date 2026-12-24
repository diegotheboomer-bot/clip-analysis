"""Can every inside part go straight down through the lid opening? Rays look down on the shell and up at the part.
A part passes if nothing of the shell stands above its underside anywhere in its outline. Run from the build folder."""
import json,numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
m=np.load('mesh.npz');names=list(json.load(open('materials.json'))['colors'])
def scene(k):
    s=rtcore_scene.EmbreeScene();t=TriangleMesh(s,np.ascontiguousarray(m[k+'_v'][m[k+'_f']],'f'));return s,t
g=.4;x,y=np.mgrid[-105:105:g,-145:86:g].reshape(2,-1);n=len(x)
def ray(s,z,d):
    q=s[0].run(np.c_[x,y,np.full(n,z)].astype('f'),np.tile(np.array([[0,0,d]],'f'),(n,1)),query='DISTANCE')
    return np.where((q>0)&(q<900),q,np.nan)
top=200-ray(scene('Tub'),200,-1)
bad=0
skip=('Tub','Lid','Visor','BaseStripe','Bolt','Stud','Brand','Key','Piezo','Cord','GapPad','Foot','Glass','Ring','WindowSeal','Frame','Mic','ChargeNut','ChargeSeal','Cap',
      'Lens','Shade','Aerial','Wire','Coax','Cable','Fuse','SpliceAfterFuse')   # the cap goes in from outside. Lenses: see camera_path.py. Aerials are stick-on strips, cables bend.
# The fuse and its connector hang on loose wires and are tucked under the rim by hand: connector first, then the fuse.
for k in names:
    if k.startswith(skip):continue
    if k=='ChargeBoard':m_=m[k+'_v']-[0,7.6,0]      # goes down 7.6 mm further forward, then slides back (checked below)
    else:m_=m[k+'_v']
    s_=rtcore_scene.EmbreeScene();t_=TriangleMesh(s_,np.ascontiguousarray(m_[m[k+'_f']],'f'))
    low=-200+ray((s_,t_),-200,1)
    d=np.nanmax(np.where(np.isnan(low)|np.isnan(top),-99,top-low))
    if d>.05:bad+=1;i=np.nanargmax(np.where(np.isnan(low)|np.isnan(top),-99,top-low));print('BLOCKED',k,'by mm',round(float(d),2),'at',x[i].round(1),y[i].round(1))
import trimesh
T=lambda k:trimesh.Trimesh(m[k+'_v'],m[k+'_f']);tub=T('Tub');pts=T('ChargeBoard').sample(12000,seed=1)
pts=pts[(pts[:,2]>3)]
for d in np.arange(0,7.7,.4):
    q=pts-[0,d,0];h=tub.contains(q)
    if h.any():bad+=1;print('BLOCKED slide',round(float(d),1),int(h.sum()),q[h].min(0).round(1),q[h].max(0).round(1))
print('blocked parts',bad)
assert not bad
