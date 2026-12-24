"""Read air.py results straight from the processor folders and draw the air pictures.
usage: air_post.py CASE_DIR MESH_DIR [picture folder]"""
import json,sys,re
from pathlib import Path
import numpy as np
from shapely import contains_xy
from shapely.geometry import MultiPolygon,Polygon
from post import read
c=Path(sys.argv[1]);P=json.load(open(Path(sys.argv[2])/'parameters.json'))
def parse(p,typ,k):
    b=p.read_bytes();i=b.index(b'}')
    m=re.search(rb'\n\s*(\d+)\s*\n?\(',b[i:]);n=int(m[1]);j=i+m.end()
    if b'binary' in b[:1500] :return np.frombuffer(b,typ,n*k,j).reshape(-1,k)
    return np.array(re.sub(rb'[()]',b' ',b[j:]).split()[:n*k],float).reshape(-1,k)
def faces(p):
    b=p.read_bytes();i=b.index(b'}')
    if b'faceCompactList' in b[:1500]:
        m=re.search(rb'\n\s*(\d+)\s*\n?\(',b[i:]);n=int(m[1]);j=i+m.end();o=np.frombuffer(b,'<i4',n,j)
        m=re.search(rb'\n\s*(\d+)\s*\n?\(',b[j+4*n:]);k=int(m[1]);return o,np.frombuffer(b,'<i4',k,j+4*n+m.end())
    raise SystemExit('expected binary faces')
C=[];V=[];U=[];p_=[];T=[]
fan=[];blow=[]
for d in sorted(c.glob('processor*')):
    t=max((float(q.name),q) for q in d.iterdir() if re.fullmatch(r'\d+',q.name))[1]
    M=d/'constant/polyMesh';pts=parse(M/'points','<f8',3);o,l=faces(M/'faces')
    own=parse(M/'owner','<i4',1).ravel();nei=parse(M/'neighbour','<i4',1).ravel()
    nf=len(o)-1;cnt=np.diff(o);fi=np.repeat(np.arange(nf),cnt)
    fc=np.stack([np.bincount(fi,pts[l][:,i],nf)/cnt for i in range(3)],1)
    nxt=np.arange(1,len(l)+1);nxt[o[1:]-1]=o[:-1]
    cr=np.cross(pts[l]-fc[fi],pts[l[nxt]]-fc[fi])/2
    S=np.stack([np.bincount(fi,cr[:,i],nf) for i in range(3)],1)
    n=max(own.max(),nei.max())+1
    vol=np.bincount(own,(fc*S).sum(1)/3,n)-np.bincount(nei,(fc[:len(nei)]*S[:len(nei)]).sum(1)/3,n)
    k=np.bincount(own,minlength=n)+np.bincount(nei,minlength=n)
    ctr=np.stack([(np.bincount(own,fc[:,i],n)+np.bincount(nei,fc[:len(nei),i],n))/k for i in range(3)],1)
    u=read(t/'U');p=read(t/'p');tr=read(t/'T') if (t/'T').exists() else np.zeros(n)
    if np.isscalar(tr):tr=np.full(n,tr)
    b=(M/'boundary').read_text();m=re.search(r'fanin\s*\{.*?nFaces\s+(\d+);\s*startFace\s+(\d+);',b,re.S)
    a,s=int(m[1]),int(m[2])
    if a:
        q=own[s:s+a];w=np.linalg.norm(S[s:s+a],axis=1);fan.append((w.sum(),(w*p[q]).sum(),(w*tr[q]).sum()))
    m=re.search(r'fanout\s*\{.*?nFaces\s+(\d+);\s*startFace\s+(\d+);',b,re.S);assert m,'the fan has no outlet in this mesh: the result is not usable'
    a,s=int(m[1]),int(m[2])
    if a:q=own[s:s+a];w=np.linalg.norm(S[s:s+a],axis=1);blow.append((w.sum(),(w*p[q]).sum()))
    C.append(ctr);V.append(vol);U.append(u);p_.append(p);T.append(tr)
C,V,U,p_,T=[np.concatenate(q) for q in (C,V,U,p_,T)];C=C*1000
f=np.sum(fan,0);a=json.load(open(c/'args.json'));o_=np.sum(blow,0);print('push needed below the fan, through the slats: Pa %.2f'%(1.127*o_[1]/o_[0]))
print('step',t.name,'cells',len(V),'fan suction Pa %.2f'%(-1.127*f[1]/f[0]),'inH2O %.3f'%(-1.127*f[1]/f[0]/249.1))
print('share of used air in what the fan takes in %.3f'%(f[2]/f[0])) if a.get('reverse') else None
up=[]
for name,sg in (('left slits',-1),('right slits',1)):
    q=contains_xy(MultiPolygon([Polygon(g) for g in P['SLITS'] if g[0][0]*sg>0]),C[:,0],C[:,1])&(C[:,2]>.3)&(C[:,2]<2.4)
    w=V[q]*((-1 if a.get('reverse') else 1)*U[q,2]).clip(0);up.append(w.sum());print(name,'share of exhaust in the air %.3f'%((T[q]*w).sum()/w.sum()))
print('left slits take %.0f %% of the air'%(100*up[0]/sum(up)))
F=P['FINS'];g=(C[:,0]>F[0])&(C[:,0]<F[-1])&(abs(C[:,1]+10)<36)&(C[:,2]>P['FIN_LOW'])&(C[:,2]<P['H']+1)
print('mean speed in fin channel m/s %.2f'%((np.linalg.norm(U[g],axis=1)*V[g]).sum()/V[g].sum()))
a_,b_,c_,d_=P['BOARD_BOX'];g=(C[:,0]>a_+3)&(C[:,0]<b_-3)&(C[:,1]>-45)&(C[:,1]<50)&(C[:,2]>25)&(C[:,2]<P['Z']-1)
print('mean speed under board m/s %.2f'%((np.linalg.norm(U[g],axis=1)*V[g]).sum()/V[g].sum()))
np.savez_compressed(c/'cells.npz',C=C.astype('f4'),V=V.astype('f4'),U=U.astype('f4'),p=p_.astype('f4'),T=T.astype('f4'))
