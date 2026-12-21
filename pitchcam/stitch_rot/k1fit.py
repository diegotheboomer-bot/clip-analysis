import cv2,numpy as np,sys
d=sys.argv[1]; f=818.0; C=(960,540)
imgs=[cv2.cvtColor(cv2.imread(d+'/bg%s.jpg'%s),6) for s in 'AB']
lsd=cv2.createLineSegmentDetector()
def undist(img,k1,fp=640,ow=2200,oh=1300):
    u,v=np.meshgrid((np.arange(ow)-ow/2)/fp,(np.arange(oh)-oh/2)/fp); r2=u*u+v*v; s=1+k1*r2
    return cv2.remap(img,(C[0]+f*u*s).astype(np.float32),(C[1]+f*v*s).astype(np.float32),cv2.INTER_LINEAR,borderValue=0)
for k1 in np.arange(-0.20,0.11,0.02):
    tot=0
    for im in imgs:
        L=lsd.detect(undist(im,k1))[0].reshape(-1,4); l=np.hypot(L[:,2]-L[:,0],L[:,3]-L[:,1]); tot+=np.sort(l)[-40:].sum()
    print('k1 %+.2f  longest-40 straight segments total %.0f px'%(k1,tot))
