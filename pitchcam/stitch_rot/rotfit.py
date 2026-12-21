# Fit the rotation between the two cameras (same lens centre) from SIFT matches on lens-corrected empty-pitch pictures.
import sys,cv2,numpy as np
sys.path.insert(0,'/home/user/clip-analysis/pitchcam')
import stitch as S
F=1181.0; size=(1920,1080); fu=F*0.5
lens=S.fisheye_maps(F,size); fix=lambda im: cv2.remap(im,lens[0],lens[1],cv2.INTER_LINEAR)
d=sys.argv[1]
A=fix(cv2.imread(d+'/bgA.jpg'));B=fix(cv2.imread(d+'/bgB.jpg'))
g=lambda x:cv2.cvtColor(x,cv2.COLOR_BGR2GRAY)
sift=cv2.SIFT_create(20000,contrastThreshold=0.02)
mA=np.zeros(A.shape[:2],np.uint8);mA[:,1300:]=255
mB=np.zeros(B.shape[:2],np.uint8);mB[:,:800]=255
ka,da=sift.detectAndCompute(g(A),mA);kb,db=sift.detectAndCompute(g(B),mB)
good=[x for x,y in cv2.BFMatcher().knnMatch(da,db,k=2) if x.distance<0.8*y.distance]
pa=np.float64([ka[x.queryIdx].pt for x in good]);pb=np.float64([kb[x.trainIdx].pt for x in good])
ray=lambda p: (lambda v: v/np.linalg.norm(v,axis=1,keepdims=True))(np.c_[p[:,0]-960,p[:,1]-540,np.full(len(p),fu)])
ra,rb=ray(pa),ray(pb)
def kabsch(a,b):  # R with R@b ~ a
    U,_,Vt=np.linalg.svd(a.T@b); D=np.diag([1,1,np.sign(np.linalg.det(U@Vt))]); return U@D@Vt
best=None;rng=np.random.default_rng(0)
for _ in range(3000):
    i=rng.choice(len(ra),3,replace=False);R=kabsch(ra[i],rb[i])
    err=np.degrees(np.arccos(np.clip((ra*(rb@R.T)).sum(1),-1,1)));inl=err<0.15
    if best is None or inl.sum()>best[1].sum(): best=(R,inl)
R,inl=best;R=kabsch(ra[inl],rb[inl])
err=np.degrees(np.arccos(np.clip((ra*(rb@R.T)).sum(1),-1,1)))
print('matches',len(ra),'inliers',inl.sum(),'median err deg',np.median(err[inl]).round(3))
print('inlier spread A px x',pa[inl,0].min().round(),pa[inl,0].max().round(),'y',pa[inl,1].min().round(),pa[inl,1].max().round())
rv,_=cv2.Rodrigues(R);print('rotation deg (x,y,z)',np.degrees(rv.ravel()).round(2))
np.save(d+'/R.npy',R)
