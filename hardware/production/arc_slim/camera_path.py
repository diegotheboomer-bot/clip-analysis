"""Finds a way to lift the camera bracket, with both cameras on it, out of the shell. Run from the build folder.
Moves are sideways (forward / back) and up only, tested every millimetre against the shell mesh. Needs python-fcl."""
import json,numpy as np,trimesh
from collections import deque
m=np.load('mesh.npz')
T=lambda k:trimesh.Trimesh(m[k+'_v'].astype(float),m[k+'_f'])
c=trimesh.collision.CollisionManager();[c.add_object(k,T(k)) for k in ('Tub','RetainerL','RetainerR','GlassL','GlassR')]
names=[k for k in json.load(open('materials.json'))['colors'] if k.startswith(('Bracket','Camera','Lens','Shade','Fix'))]
mov=trimesh.collision.CollisionManager()
for k in names:mov.add_object(k,T(k))
def free(dy,dz):
    M=np.eye(4);M[1,3]=dy;M[2,3]=dz
    for k in names:mov.set_transform(k,M)
    return not c.in_collision_other(mov)
start=(0,0);seen={start:None};q=deque([start]);end=None;memo={}
while q:
    p=q.popleft()
    if p[1]>=62:end=p;break
    for d in ((0,1),(1,0),(-1,0),(0,-1),(1,1),(-1,1)):
        n=(p[0]+d[0],p[1]+d[1])
        if n in seen or not(-3<=n[0]<=30 and 0<=n[1]):continue
        if free(n[0],n[1]+.2):seen[n]=p;q.append(n)
if end is None:
    print('no path; highest reached',max(seen,key=lambda p:p[1]),len(seen));raise SystemExit(1)
path=[end]
while seen[path[-1]]:path.append(seen[path[-1]])
path=path[::-1]
turn=[path[0]]+[b for a,b,d in zip(path,path[1:],path[2:]) if (b[0]-a[0],b[1]-a[1])!=(d[0]-b[0],d[1]-b[1])]+[path[-1]]
print('camera bracket comes out: (back mm, up mm)',turn)
