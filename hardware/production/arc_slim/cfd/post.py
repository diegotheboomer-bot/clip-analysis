"""Read heat.py results: hottest and average temperature per part, and the heat balance.
usage: post.py CASE_DIR [CASE_DIR ...]"""
import json,re,sys
from pathlib import Path
import numpy as np
def read(p):
    b=p.read_bytes();i=b.index(b'internalField')
    if b[i:i+40].split()[1]==b'uniform':return float(b[i:].split(b';')[0].split()[2])
    vec=b'List<vector>' in b[i:i+60]
    j=b.index(b'(',i);n=int(b[:j].split()[-1])
    k=3 if vec else 1
    if b'binary' in b[:1500]:v=np.frombuffer(b,'<f8',n*k,j+1)
    else:v=np.array(b[j:b.index(b'\n)\n',j)].replace(b'(',b' ').replace(b')',b' ').split(),float)
    return v.reshape(n,3) if vec else v
def labels(p):
    b=p.read_bytes();i=b.index(b'// *') if b'// *' in b else 0
    j=b.index(b'(',i);n=int(b[i:j].split()[-1])
    if b'binary' in b[:1500]:return np.frombuffer(b,'<i4',n,j+1)
    return np.array(b[j+1:b.index(b')',j)].split(),int)
def load(case):
    c=Path(case);g=np.load(c/'grid.npz');t=max((float(d.name),d) for d in c.iterdir() if re.fullmatch(r'\d+',d.name) and d.name!='0')[1]
    n=g['ids'].max()+1;T=np.zeros(n);U=np.zeros((n,3));m=g['tag'][g['tag']>=0]
    for k in g['names']:
        a=labels(c/'constant'/str(k)/'polyMesh/cellRegionAddressing');T[a]=read(t/str(k)/'T')-273.15
        if k=='air':U[a]=read(t/'air/U')
    return c,g,T,U,m
if __name__=='__main__':
    for case in sys.argv[1:]:
        c,g,T,U,m=load(case);a=json.load(open(c/'args.json'))
        X,Y,Z=g['x'],g['y'],g['z'];ids=g['ids'];tag=g['tag'];keep=tag>=0
        dx,dy,dz=[np.diff(e)/1000 for e in (X,Y,Z)]
        dv=(dx[:,None,None]*dy[None,:,None]*dz[None,None])[keep]
        names=[str(k) for k in g['names']]
        # Heat leaving: outside faces by film coefficient, plus warm air through the fan.
        F=np.zeros(tag.shape);F[keep]=T
        q={'lid':0,'tub':0}
        for ax,ar in ((0,dy[None,:,None]*dz[None,None]),(1,dx[:,None,None]*dz[None,None]),(2,dx[:,None,None]*dy[None,:,None])):
            ar=np.broadcast_to(ar,[1 if i==ax else s for i,s in enumerate(tag.shape)])
            ar=np.broadcast_to(ar,tag.shape);d=[dx[:,None,None],dy[None,:,None],dz[None,None]][ax]/2
            for s in (1,-1):
                nb=np.roll(tag,-s,ax);e=[slice(None)]*3;e[ax]=-1 if s==1 else 0;nb[tuple(e)]=-1
                for k,h,Ta,kk in (('lid',a['hlid'],a['Tlid'],.2),('tub',a['htub'],a['Ttub'],.2)):
                    sel=(nb==-1)&((tag==2) if k=='lid' else (tag>0)&(tag!=2))
                    u=1/(1/h+np.broadcast_to(d,tag.shape)[sel]/kk)
                    q[k]+=(u*ar[sel]*(F[sel]-Ta)).sum()
        # Exact sum of the air's gain through the fan disc.
        fan=0;tf=0;Q=a['cfm']*4.719474e-4
        if Q:
            rv=a.get('reverse');k0=np.searchsorted(Z,(15.2 if rv else 21)+1e-6)-(0 if rv else 1)      # fan blowing in: the air leaves at the slits
            while rv and not ((tag[:,:,k0]==0)&(tag[:,:,k0-1]==-2)).any():k0-=1
            top=(tag[:,:,k0]==0)&(tag[:,:,k0-1]==-2)
            w=np.maximum(-U[ids[:,:,k0][top],2],0)*(dx[:,None]*dy[None])[top]
            tf=(w*F[:,:,k0][top]).sum()/w.sum();fan=Q*101325/287.1/(a['intake']+273.15)*1007*(tf-a['intake'])
        W=sum(a['load']);sunW=0
        print(f"{c.name:10s} {a['cfm']:g} CFM {a['watts']} W {'sun' if a['sun'] else 'shade'} | "+' '.join(f'{k} {T[m==i].max():.1f}' for i,k in enumerate(names) if k not in('air','cams','pad','sink'))+
          f" | battery avg {np.average(T[m==names.index('battery')],weights=dv[m==names.index('battery')]):.1f} air avg {np.average(T[m==0],weights=dv[m==0]):.1f} fan air {tf:.1f} | out W: air {fan:.2f} lid {q['lid']:.2f} shell {q['tub']:.2f} sum {fan+q['lid']+q['tub']:.2f} of {W:.2f}")
