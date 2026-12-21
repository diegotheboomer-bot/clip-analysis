# follow cam as a virtual camera (straight lines), kept inside what the cameras actually saw
import sys,json,subprocess,numpy as np,cv2
sys.path.insert(0,'.'); from conv import NEW as G
from scipy.sparse import diags; from scipy.sparse.linalg import spsolve
pano,trk,plf,out=sys.argv[1:5]
cap=cv2.VideoCapture(pano); n=int(cap.get(7)); PW,PH=int(cap.get(3)),int(cap.get(4)); fps=30
valid=cv2.erode(G['valid'][:PH,:PW].astype(np.uint8),np.ones((9,9)))
OW,OH=1920,1080; DTH=2*G['thr']/(G['W']-1)
def maps(cx,cy,cw,ow,oh):
    yaw=-G['thr']+(cx+G['x0'])*DTH; tilt=np.arctan((cy+G['r0']+G['yt'])/G['FC']); fv=(ow/2)/np.tan(cw*DTH/2)
    u,v=np.meshgrid(np.arange(ow)-ow/2+0.5,np.arange(oh)-oh/2+0.5); x,y,z=u/fv,v/fv,np.ones_like(u)
    ct,st=np.cos(tilt),np.sin(tilt); y,z=ct*y+st*z,-st*y+ct*z
    cyw,syw=np.cos(yaw),np.sin(yaw); x,z=cyw*x+syw*z,-syw*x+cyw*z
    th=np.arctan2(x,z); Y=y/np.hypot(x,z)
    return ((th+G['thr'])/DTH-G['x0']).astype(np.float32),(Y*G['FC']-G['yt']-G['r0']).astype(np.float32)
def smooth(t,w,lv,la):
    k=len(t); D1=diags([-1,1],[0,1],shape=(k-1,k)); D2=diags([1,-2,1],[0,1,2],shape=(k-2,k))
    return spsolve((diags(w)+lv*(D1.T@D1)+la*(D2.T@D2)).tocsc(),w*t)
T={int(k):v for k,v in json.load(open(trk)).items()}; P={int(k):np.array(v) for k,v in json.load(open(plf)).items()}
kn=np.zeros(n,bool); bx=np.zeros(n); by=np.zeros(n)
for f,(x,y,c,e) in T.items():
    if f<n: bx[f],by[f],kn[f]=x,y,True
i=np.where(kn)[0]; bx=np.interp(np.arange(n),i,bx[i]); by=np.interp(np.arange(n),i,by[i])
pf=sorted(P); zw=np.zeros(n)
for f in range(n):
    p=P[min(pf,key=lambda g:abs(g-f))]; fx=(p[:,0]+p[:,2])/2; near=fx[np.abs(fx-bx[f])<0.1*PW]
    zw[f]=np.clip(max(np.ptp(near)*1.6 if len(near)>1 else 0,0.19*PW),0.19*PW,0.36*PW)
w=np.where(kn,1.0,0.02)
cw=smooth(zw,np.ones(n),40,60000); cx=smooth(bx,w,4,6000); cy=smooth(by,w,16,24000)-0.03*cw
# keep inside the recorded picture: tilt up / zoom in where the view would show black, then smooth again
lift=np.zeros(n); shrink=np.ones(n)
for f in range(0,n,3):
    for step in range(40):
        a,b=maps(cx[f],cy[f]-lift[f],cw[f]*shrink[f],96,54)
        ins=(a>=0)&(a<PW-1)&(b>=0)&(b<PH-1)
        okk=ins.copy(); okk[ins]=valid[b[ins].astype(int),a[ins].astype(int)]>0
        if okk.all(): break
        if step%2==0: lift[f]+=15
        else: shrink[f]*=0.96
lift=np.maximum.accumulate(lift[::-1])[::-1]*0+lift
for arr in (lift,shrink):
    idx=np.arange(0,n,3); arr[:]=np.interp(np.arange(n),idx,arr[idx])
lift=smooth(np.maximum(lift,0),np.ones(n),20,20000)+np.maximum(0,lift-smooth(lift,np.ones(n),20,20000)).max()
shrink=smooth(shrink,np.ones(n),20,20000)-np.maximum(0,smooth(shrink,np.ones(n),20,20000)-shrink).max()
e=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{OW}x{OH}','-r','30','-i','-','-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
black=0
for f in range(n):
    ok,img=cap.read()
    if not ok: break
    a,b=maps(cx[f],cy[f]-lift[f],cw[f]*shrink[f],OW,OH)
    fr=cv2.remap(img,a,b,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
    black+=int((fr.max(2)<3).mean()>0.002)
    e.stdin.write(fr.tobytes())
e.stdin.close(); e.wait(); print('done',f+1,'frames; frames with black edge:',black,'; zoom crop',int((cw*shrink).min()),int((cw*shrink).max()))
