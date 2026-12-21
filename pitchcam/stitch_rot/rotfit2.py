# Rotation between the two cameras + lens (normal lens: focal f, radial distortion k1) from SIFT matches on the
# raw empty-pitch pictures. Camera Module 3 Wide at 1080p (full-width binned mode, scaled): nominal f ~ 818 px.
import sys,cv2,numpy as np
from scipy.optimize import least_squares
d=sys.argv[1]; C=np.array([960.,540.])
A=cv2.imread(d+'/bgA.jpg');B=cv2.imread(d+'/bgB.jpg'); g=lambda x:cv2.cvtColor(x,cv2.COLOR_BGR2GRAY)
sift=cv2.SIFT_create(20000,contrastThreshold=0.02)
mA=np.zeros(A.shape[:2],np.uint8);mA[:,1300:]=255; mB=np.zeros(B.shape[:2],np.uint8);mB[:,:620]=255
ka,da=sift.detectAndCompute(g(A),mA);kb,db=sift.detectAndCompute(g(B),mB)
good=[x for x,y in cv2.BFMatcher().knnMatch(da,db,k=2) if x.distance<0.8*y.distance]
pa=np.float64([ka[x.queryIdx].pt for x in good]);pb=np.float64([kb[x.trainIdx].pt for x in good])
def rays(p,f,k1):
    m=(p-C)/f; r2=(m**2).sum(1,keepdims=True); mu=m.copy()
    for _ in range(8): mu=m/(1+k1*(mu**2).sum(1,keepdims=True))      # undo r_d = r_u (1 + k1 r_u^2)
    v=np.c_[mu,np.ones(len(p))]; return v/np.linalg.norm(v,axis=1,keepdims=True)
def kabsch(a,b):
    U,_,Vt=np.linalg.svd(a.T@b); D=np.diag([1,1,np.sign(np.linalg.det(U@Vt))]); return U@D@Vt
ra,rb=rays(pa,818,0),rays(pb,818,0); best=None; rng=np.random.default_rng(0)
for _ in range(3000):
    i=rng.choice(len(ra),3,replace=False);R=kabsch(ra[i],rb[i])
    err=np.degrees(np.arccos(np.clip((ra*(rb@R.T)).sum(1),-1,1)));inl=err<0.3
    if best is None or inl.sum()>best[1].sum(): best=(R,inl)
R,inl=best; print('matches',len(ra),'inliers (f=818)',inl.sum())
def res(q,fixk=None):
    f,k1=q[0],(q[1] if fixk is None else fixk); Rm,_=cv2.Rodrigues(q[-3:])
    a,b=rays(pa[inl],f,k1),rays(pb[inl],f,k1); return np.cross(a,b@Rm.T).ravel()*1000
rv,_=cv2.Rodrigues(R)
for label,q0,fk in (('f free, k1=0',np.r_[818,rv.ravel()],0.0),('f, k1 free',np.r_[818,0,rv.ravel()],None)):
    s=least_squares(res,q0,args=(fk,)); r=np.abs(res(s.x,fk)).reshape(-1,3); e=np.degrees(np.linalg.norm(r,axis=1)/1000)
    print(label,'f %.0f'%s.x[0],'k1 %.3f'%(s.x[1] if fk is None else 0),'median err deg %.3f'%np.median(e),'angle between cams %.1f'%np.degrees(np.linalg.norm(s.x[-3:])))
np.save(d+'/match_inl.npy',np.c_[pa[inl],pb[inl]])
