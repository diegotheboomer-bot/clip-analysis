# SPDX-License-Identifier: MIT
"""Open finite volume CHT screening solver. All settings assumed, results simulated."""
from mesh import *
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu, LinearOperator,gmres
from scipy.ndimage import label
import sys,time
T0=313.15
SIGMA=5.670374419e-8
RHO=1.125
CP=1007.
NU=1.72e-5
loads=[(5,1,.5,1,.3),(7,1.5,1,1.5,.5),(9,2,2,2,1)]
def inc(i,j,n):
    t=np.arange(len(i))
    return coo_matrix((np.r_[np.ones(len(t)),-np.ones(len(t))],(np.r_[i,j],np.r_[t,t])),shape=(n,len(t))).tocsr()
def pairs(g):
    # One oriented volume flux per shared face. Pair facing walls along each ordinate.
    tag=g.tag
    idx=np.arange(len(tag)).reshape(g.shape)
    rows=[];rad=[];bd=[]
    for ax in range(3):
        q=np.moveaxis(idx,ax,0).reshape(g.shape[ax],-1)
        i,j=q[:-1].ravel(),q[1:].ravel()
        rows.append((i,j,np.full(len(i),ax)))
        for sign,l in ((-1,q[0]),(1,q[-1])):
            bd.append((l,np.full(len(l),ax),np.full(len(l),sign)))
        for line in q.T:
            b=np.where(tag[line]>AIR)[0]
            if not len(b):continue
            for k in (b[0],b[-1]):rad.append((line[k],-1,ax))
            for k in b[:-1][np.diff(b)>1]:
                h=b[np.searchsorted(b,k)+1]
                rad.append((line[k],line[h],ax))
    return [tuple(map(np.concatenate,zip(*a))) for a in (rows,bd)]+[np.array(rad).T]
def factor(A):
    return splu(A.tocsc(),permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0)
def setup(g,case):
    (i,j,ax),(b,ba,sign),(ri,rj,ra)=pairs(g)
    n=len(g.tag); m=g.tag; w=g.widths; V=g.vol
    area=V[i]/w[ax,i]; h=(w[ax,i]+w[ax,j])/2
    ab=V[b]/w[ba,b]
    k=np.broadcast_to(K[m],(3,n)).copy()
    k[2,m==PCB]=.5
    cond=2*area/(w[ax,i]/k[ax,i]+w[ax,j]/k[ax,j])
    B=inc(i,j,n)
    bc=ab*2*K[OUT]/w[ba,b]
    A0=B.multiply(cond)@B.T+diags(np.bincount(b,bc,minlength=n))
    faces=(m[i]<=AIR)&(m[j]<=AIR)
    assert np.all(m[i[faces]]==m[j[faces]])
    l,r,d=i[faces],j[faces],ax[faces]
    # Darcy projection. Relaxation time limits acceleration over the unresolved mixing length.
    # Additional near-wall resistance is bounded by the local slot Poiseuille resistance.
    wind=1 if case=='front' else (0 if case=='side' else -1)
    ext=m[l]==OUT
    tau0=.09 if wind>=0 else .30
    tau=np.where(ext,tau0,.10)
    wall=np.full((3,n),np.inf)
    for u,v in [(i,j),(j,i)]:
        f=(m[u]<=AIR)&(m[v]>AIR)
        wall[ax[f],u[f]]=w[ax[f],u[f]]/2
    dist=np.minimum(wall[:,l],wall[:,r])
    dist[d,np.arange(len(l))]=np.inf
    inv=3*NU/np.min(dist,axis=0)**2
    mob=1/(1/tau+inv)
    Af=area[faces]
    H=mob*Af/h[faces]
    Hb=2*tau0*ab/w[ba,b]
    flux0=2.0*(d==wind)*ext*Af*mob/tau
    ub=2.*(ba==wind)*sign*ab
    fluid=np.where(m<=AIR)[0]
    D=inc(l,r,n)
    P=(D.multiply(H)@D.T+diags(np.bincount(b,Hb,minlength=n))).tocsr()
    regions,count=label((m==AIR).reshape(g.shape))
    assert count==1,count
    anchor=np.where(m==AIR)[0][0]
    P[anchor,anchor]+=1
    lu=factor(P[fluid][:,fluid])
    def flow(t):
        src=flux0+mob*Af*(d==2)*9.81/T0*(t[l]+t[r])/2
        p=np.zeros(n)
        p[fluid]=lu.solve(-(D@src+np.bincount(b,ub,minlength=n))[fluid])
        return src+H*(D.T@p),ub+Hb*p[b]
    # All sun is intercepted by first solid in each vertical column.
    cube=m.reshape(g.shape)
    xy=np.where(np.any(cube>AIR,axis=2))
    sky=np.ravel_multi_index((*xy,g.shape[2]-1-np.argmax(cube[xy][:,::-1]>AIR,axis=1)),g.shape)
    solar=np.zeros(n)
    alpha=np.where(np.isin(m[sky],[LID,FIN]),.35,np.where((g.pos[2,sky]<64)&(g.pos[2,sky]>13.2),.9,.25))
    if case!='dark': solar[sky]=1000*alpha*V[sky]/w[2,sky]
    # Six-ordinate gray radiation. Unit projected view down each face normal.
    openair=rj<0
    eps=np.where(np.isin(m[ri],[LID,FIN]),.85,.9)
    eps[~openair]=1/(1/eps[~openair]+1/np.where(np.isin(m[rj[~openair]],[LID,FIN]),.85,.9)-1)
    rf=V[ri]/w[ra,ri]*SIGMA*eps
    G=inc(ri[~openair],rj[~openair],n)
    def radiation(t):
        a=T0+t[ri]; c=T0+np.where(openair,0,t[rj])
        return rf*(a+c)*(a*a+c*c)
    def matrix(t,f,fb):
        rad=radiation(t)
        diag=np.bincount(b,np.maximum(fb,0)*RHO*CP,minlength=n)+np.bincount(ri[openair],rad[openair],minlength=n)
        # Donor cell advective enthalpy flux.
        adv=coo_matrix((f*RHO*CP,(np.arange(len(f)),np.where(f>=0,l,r))),shape=(len(f),n)).tocsr()
        return (A0+diags(diag)+D@adv+G.multiply(rad[~openair])@G.T).tocsr()
    def report(t,f,fb,q):
        mass=np.abs(D@f+np.bincount(b,fb,minlength=n)).max()
        discharge=np.sum((np.maximum(fb,0)*RHO*CP+bc)*t[b])
        rad=radiation(t)*(t[ri]-np.where(openair,0,t[rj]))
        total=discharge+rad[openair].sum()
        # Exchange with ambient or another body across external air. Exclude cavity.
        surface=np.zeros(n)
        for u,v in [(i,j),(j,i)]:
            use=(m[u]>AIR)&(m[v]==OUT)
            np.add.at(surface,u[use],cond[use]*(t[u[use]]-t[v[use]]))
        np.add.at(surface,ri[openair],rad[openair])
        use=(~openair)&((m[ri]==SCREEN)|(m[rj]==SCREEN))
        np.add.at(surface,ri[use],rad[use]);np.add.at(surface,rj[use],-rad[use])
        parts=[surface[np.isin(m,a)].sum() for a in [[LID,FIN],[TUB],[GLASS],[SCREEN]]]
        err=100*abs(total-q.sum())/q.sum()
        velocity=np.zeros((3,n))
        for end in (l,r):np.add.at(velocity,(d,end),.5*f/Af)
        np.add.at(velocity,(ba,b),.5*sign*fb/ab)
        return mass,total,err,parts,velocity
    return flow,matrix,solar,report
def solve(case,level):
    g=mesh(case,level)
    print('simulated',case,level,g.shape,flush=True)
    flow,matrix,solar,report=setup(g,case)
    m=g.tag; V=g.vol; n=len(m)
    pre=None
    for load,(chip,ssd,wifi,board,bat) in enumerate(loads):
        tag=case+str(level)+'_'+str(load)
        q=solar.copy()
        for code,power in [(RK,chip),(SSD,ssd),(WIFI,wifi),(PCB,board),(BAT,bat),(CAM,.6)]:
            use=m==code
            q[use]+=power*V[use]/V[use].sum()
        if load==0:
            t=np.where(m==OUT,0.,10.)
        history=[]
        ok=False
        print('simulated',tag,'iter dT_K heat_L1_rel mass_max_m3s in_W out_W imbalance_pct',flush=True)
        for it in range(1,241):
            f,fb=flow(t)
            A=matrix(t,f,fb)
            if pre is None or it==4 and load==0:
                pre=LinearOperator((n,n),matvec=factor(A).solve)
            tn,info=gmres(A,q,x0=t,M=pre,rtol=1.e-6,restart=20,maxiter=2)
            if info:
                print('Krylov retry fresh factor',it,info,flush=True)
                pre=LinearOperator((n,n),matvec=factor(A).solve)
                tn=pre@q
            step=np.max(np.abs(tn-t))
            res=np.sum(abs(A@t-q))/q.sum()
            mass,total,err,parts,velocity=report(t,f,fb,q)
            print(it,'%.6g %.6g %.3g %.6f %.6f %.6g'%(step,res,mass,q.sum(),total,err),flush=True)
            if step<.03 and res<.001 and mass<1e-8 and err<2:
                ok=True
                break
            history=(history+[(t,tn-t)])[-(16 if level>=3 or case=="canopy" else 6):]
            if it<240:
                beta=.32
                if len(history)==1:
                    t=t+beta*(tn-t)
                else:
                    # Anderson mixing on the temperature fixed point.
                    v=np.array([h[1] for h in history])
                    D=np.diff(v,axis=0)
                    coef=np.linalg.lstsq(D.T,v[-1],rcond=1e-6)[0]
                    update=beta*v[-1]-coef@np.diff(np.array([h[0] for h in history])+beta*v,axis=0)
                    t=t+(update if abs(update).max()<2*step else beta*v[-1])
        print('simulated',tag,ok,parts,flush=True)
        archive=dict(t=t+40,velocity=velocity,m=m,shape=g.shape,x=g.e[0],y=g.e[1],z=g.e[2],
                     balance=[solar.sum(),q.sum(),total,err,res,step,mass,it],parts=parts,ok=ok)
        # Keep only a temporary compressed field until rendering.
        from post import record
        record(tag,**archive)
if __name__=='__main__':
    Path('work').mkdir(exist_ok=True)
    solve(sys.argv[1],int(sys.argv[2]))
