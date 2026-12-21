# Two-camera stitch for small overlaps (the OpenCV stitcher fails): rotation fitted from matches (rotfit2.py; lens checked with k1fit.py),
# normal-lens (f 818 px at 1080p) cameras projected onto one cylinder. Folder DIR holds cam1.mp4 (left), cam0.mp4 (right),
# bgA.jpg/bgB.jpg (empty-pitch medians) and R818.npy (from rotfit2.py). Usage:
#   python3 cyl.py DIR sync T SECONDS            -> frame offset k of the right camera
#   python3 cyl.py DIR render2 T SECONDS K OUT [CRF]  -> sharp join around players, brightness faded
# Cylinder panorama from two cameras sharing a centre (Camera Module 3 Wide = normal lens, f ~818 px at 1080p): A (left, cam1) and B (right, cam0) with R (b->a).
import os,sys,cv2,numpy as np,subprocess,json
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
d=sys.argv[1]; cmd=sys.argv[2]
F=818.0; W0,H0=1920,1080; FC=1000.0
R=np.load(d+'/R818.npy'); rv,_=cv2.Rodrigues(R); Rh,_=cv2.Rodrigues(rv/2)
def proj(v):  # rays (N,3) in camera frame -> raw pixels. Normal (rectilinear) lens: straightest edges at no extra
    # distortion (checked 21 Dec; the old fisheye f=1181 model bent the far wall into a V)
    x,y,z=v[...,0],v[...,1],v[...,2]; zz=np.maximum(z,1e-6)
    u=W0/2+F*x/zz; w=H0/2+F*y/zz; bad=z<0.2
    u[bad]=-1e4; w[bad]=-1e4; return u.astype(np.float32),w.astype(np.float32)
th0=np.radians(float(sys.argv[3]) if len(sys.argv)>3 and cmd!='render' else -86)
def maps(W,H,ytop,ybot):
    ths=np.linspace(np.radians(-90),np.radians(90),W); ys=np.linspace(ytop,ybot,H)/FC
    T,Y=np.meshgrid(ths,ys); m=np.stack([np.sin(T),Y,np.cos(T)],-1)
    a=m@Rh.T; b=a@R  # m in mid frame -> A frame -> B frame
    return proj(a),proj(b)
def valid(u,w,margin=4): return (u>margin)&(u<W0-margin)&(w>margin)&(w<H0-margin)
def cap(p,t): c=cv2.VideoCapture(p); c.set(cv2.CAP_PROP_POS_MSEC,t*1000); return c

if cmd in ('sync','render'):
    t0=float(sys.argv[3]); secs=float(sys.argv[4])
    W,H,yt,yb=3142,1860,-760,1100
    (ua,wa),(ub,wb)=maps(W,H,yt,yb); va,vb=valid(ua,wa),valid(ub,wb)
    rows=np.where((va|vb).any(1))[0]; cols=np.where((va|vb).any(0))[0]
    ov=va&vb; oc=np.where(ov.any(0))[0]; c0,c1=oc[0],oc[-1]
    print('overlap cols',c0,c1,flush=True)
if cmd=='sync':
    # small maps, overlap region only, ground rows
    sub=np.s_[:, c0+10:c1-10]
    sa=(ua[sub],wa[sub]);sb=(ub[sub],wb[sub]);m=ov[sub]
    def frames(p,t,n):
        c=cap(p,t);out=[]
        for i in range(n):
            ok,f=c.read()
            if not ok:break
            out.append(f)
        return out
    n=int(secs*30); fa=frames(d+'/cam1.mp4',t0,n); fb=frames(d+'/cam0.mp4',t0-90/30,n+180)
    g=lambda f,s: cv2.GaussianBlur(cv2.cvtColor(cv2.remap(f,s[0],s[1],cv2.INTER_AREA),cv2.COLOR_BGR2GRAY),(5,5),0).astype(np.float32)
    A=[g(f,sa) for f in fa]; B=[g(f,sb) for f in fb]
    dA=[np.abs(A[i+1]-A[i])*m for i in range(len(A)-1)]; dB=[np.abs(B[i+1]-B[i])*m for i in range(len(B)-1)]
    res=[]
    for k in range(-90,91):  # B frame index = i + 90 + k  -> right camera k frames later than left
        e=[np.corrcoef(dA[i].ravel(),dB[i+90+k].ravel())[0,1] for i in range(0,len(dA),3) if 0<=i+90+k<len(dB)]
        res.append((np.nanmean(e),k))
    res.sort(reverse=True);print('best k (right frame = left frame + k):',[(round(c,3),k) for c,k in res[:5]])
if cmd=='render':
    k=int(sys.argv[5]); out=sys.argv[6]
    # crop: rows where both cameras have picture at the middle, columns with any picture
    r0,r1=rows[0],rows[-1]; x0,x1=cols[0],cols[-1]
    ua,wa,ub,wb,va,vb=[z[r0:r1,x0:x1] for z in (ua,wa,ub,wb,va,vb)]
    c0-=x0;c1-=x0;Hh,Ww=ua.shape
    xs=np.arange(Ww)[None,:].astype(np.float32); al=np.clip((xs-c0)/(c1-c0),0,1)  # 0 = all A, 1 = all B
    wA=(va*(1-al*vb)).astype(np.float32); wB=(vb*(1-(1-al)*va)).astype(np.float32); s=np.maximum(wA+wB,1e-6)
    wA=(wA/s)[...,None];wB=(wB/s)[...,None]
    bga=cv2.remap(cv2.imread(d+'/bgA.jpg'),ua,wa,cv2.INTER_LINEAR).astype(np.float32);bgb=cv2.remap(cv2.imread(d+'/bgB.jpg'),ub,wb,cv2.INTER_LINEAR).astype(np.float32)
    o=(va&vb); gain=(bga[o].mean(0)/np.maximum(bgb[o].mean(0),1)).astype(np.float32); print('gain',gain.round(2),flush=True)
    Wo,Ho=(Ww//2)*2,(Hh//2)*2
    enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{Ww}x{Hh}','-r','30','-i','-',
        '-vf',f'crop={Wo}:{Ho}:0:0','-c:v','libx264','-crf','18','-preset','medium','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
    ca=cap(d+'/cam1.mp4',t0); cb=cap(d+'/cam0.mp4',t0+k/30)
    for i in range(int(secs*30)):
        ok1,A=ca.read(); ok2,B=cb.read()
        if not(ok1 and ok2):break
        P=cv2.remap(A,ua,wa,cv2.INTER_LINEAR).astype(np.float32)*wA+cv2.remap(B,ub,wb,cv2.INTER_LINEAR).astype(np.float32)*gain*wB
        P=np.clip(P,0,255).astype(np.uint8); enc.stdin.write(P.tobytes())
        if i==150: cv2.imwrite(out.replace('.mp4','.jpg'),P)
    enc.stdin.close();enc.wait();print('done',i+1,'frames',Ww,'x',Hh)
if cmd=='render2':
    # sharp join that goes around players (dp_seam from stitch.py), brightness faded across the overlap
    import stitch as S
    t0=float(sys.argv[3]); secs=float(sys.argv[4]); k=int(sys.argv[5]); out=sys.argv[6]
    W,H,yt,yb=3142,1860,-760,1100
    (ua,wa),(ub,wb)=maps(W,H,yt,yb); va,vb=valid(ua,wa),valid(ub,wb)
    rows=np.where((va|vb).any(1))[0]; cols=np.where((va|vb).any(0))[0]
    r0,r1,x0,x1=rows[0],rows[-1],cols[0],cols[-1]
    ua,wa,ub,wb,va,vb=[z[r0:r1,x0:x1] for z in (ua,wa,ub,wb,va,vb)]
    Hh,Ww=ua.shape; ov=va&vb; oc=np.where(ov.any(0))[0]; c0,c1=int(oc[0]),int(oc[-1])+1
    bga=cv2.remap(cv2.imread(d+'/bgA.jpg'),ua,wa,cv2.INTER_LINEAR).astype(np.float32);bgb=cv2.remap(cv2.imread(d+'/bgB.jpg'),ub,wb,cv2.INTER_LINEAR).astype(np.float32)
    gain=(bga[ov].mean(0)/np.maximum(bgb[ov].mean(0),1))
    # line-up correction: the lens model is a few px off, so the two empty-pitch pictures disagree in the overlap
    # (fence, wall, trees) and the background twitches whenever the join moves. Measure the remaining shift F with
    # optical flow on the empty pitch, smooth it, and share it across the overlap: A is moved by -r*F, B by (1-r)*F,
    # r going 0 -> 1 from the overlap's left edge to its right edge, so both meet everywhere and nothing moves outside.
    gA0=cv2.cvtColor(bga.astype(np.uint8),cv2.COLOR_BGR2GRAY); gB0=cv2.cvtColor(np.clip(bgb*gain,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY)
    q0,q1=max(c0-20,0),min(c1+20,Ww); qa=gA0[:,q0:q1].copy(); qb=gB0[:,q0:q1].copy(); o=ov[:,q0:q1]; qa[~o]=0; qb[~o]=0
    Fl=np.zeros((Hh,Ww,2),np.float32); Fl[:,q0:q1]=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(qa,qb,None)
    mk=cv2.erode(ov.astype(np.float32),np.ones((9,9)))
    Fl=np.dstack([cv2.GaussianBlur(Fl[...,i]*mk,(0,0),25)/np.maximum(cv2.GaussianBlur(mk,(0,0),25),1e-3) for i in (0,1)])
    mag=np.hypot(Fl[...,0],Fl[...,1]); print('line-up shift in overlap px: median %.1f p95 %.1f'%(np.median(mag[ov]),np.percentile(mag[ov],95)),flush=True); CAPL=float(os.environ.get('LINEUP_CAP','8')); Fl*=np.minimum(1,CAPL/np.maximum(mag,1e-3))[...,None]
    L=np.where(ov.any(1),ov.argmax(1),0); R=np.where(ov.any(1),Ww-1-ov[:,::-1].argmax(1),1)
    xx=np.arange(Ww,dtype=np.float32)[None,:]; r=np.clip((xx-L[:,None])/np.maximum(R-L,1)[:,None],0,1)[...,None]
    Fl=np.where(ov[...,None],Fl,0)
    yy,xg=np.mgrid[:Hh,:Ww].astype(np.float32)
    aF=(-r*Fl).astype(np.float32); bF=((1-r)*Fl).astype(np.float32)
    ua,wa=[cv2.remap(z.astype(np.float32),xg+aF[...,0],yy+aF[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for z in (ua,wa)]
    ub,wb=[cv2.remap(z.astype(np.float32),xg+bF[...,0],yy+bF[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for z in (ub,wb)]
    ma=[cv2.convertMaps(ua,wa,cv2.CV_16SC2),cv2.convertMaps(ub,wb,cv2.CV_16SC2)]
    bga=cv2.remap(cv2.imread(d+'/bgA.jpg'),ua,wa,cv2.INTER_LINEAR).astype(np.float32);bgb=cv2.remap(cv2.imread(d+'/bgB.jpg'),ub,wb,cv2.INTER_LINEAR).astype(np.float32)
    e=np.abs(cv2.cvtColor(bga.astype(np.uint8),6).astype(int)-cv2.cvtColor(np.clip(bgb*gain,0,255).astype(np.uint8),6))[ov].mean()
    print('empty-pitch mismatch in overlap: %.2f grey levels after line-up'%e,flush=True)
    lut=np.stack([np.clip(np.arange(256)*g,0,255) for g in gain],1).astype(np.uint8)[:,None,:]
    mAb,mBb=va[:,c0:c1],vb[:,c0:c1]; bw=c1-c0
    outside=np.where(ov[::2,c0:c1:2],0,1e6).astype(np.float32)
    bcol=np.arange(bw)[None,:]
    ramp=np.clip((bw-bcol)/bw,0,1).astype(np.float32); wide=ramp*ramp*(3-2*ramp)
    wide=np.where(~mAb,0,np.where(~mBb,1,wide)).astype(np.float32)[...,None]
    LOW=8; sm=(max(bw//LOW,1),max(Hh//LOW,1))
    mAs=cv2.GaussianBlur(cv2.resize(mAb.astype(np.float32),sm,interpolation=cv2.INTER_AREA),(0,0),6)
    mBs=cv2.GaussianBlur(cv2.resize(mBb.astype(np.float32),sm,interpolation=cv2.INTER_AREA),(0,0),6)
    def low(img,msk,ms):
        s=cv2.GaussianBlur(cv2.resize(img.astype(np.float32)*msk[...,None],sm,interpolation=cv2.INTER_AREA),(0,0),6); return s/np.maximum(ms,1e-3)[...,None]
    takeA=((((np.arange(Ww)[None,:]<c0)&va)|~vb)*255).astype(np.uint8)
    Wo,Ho=(Ww//2)*2,(Hh//2)*2
    enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{Ww}x{Hh}','-r','30','-i','-',
        '-vf',f'crop={Wo}:{Ho}:0:0','-c:v','libx264','-crf',sys.argv[7] if len(sys.argv)>7 else '18','-preset','medium','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
    # empty-pitch picture per camera (grey, half size, overlap only): anything that differs from it is a player
    sA=cv2.cvtColor(bga[::2,c0:c1:2].astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)
    sB=cv2.cvtColor(np.clip(bgb[::2,c0:c1:2]*gain,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)
    ker=np.ones((7,7),np.uint8)
    s0=S.dp_seam(cv2.GaussianBlur(np.abs(sA-sB),(0,0),2)+outside[:sA.shape[0],:sA.shape[1]],None,0).astype(np.float32)
    away=np.abs(np.arange(sA.shape[1],dtype=np.float32)[None,:]-s0[:,None])
    ca=cap(d+'/cam1.mp4',t0); cb=cap(d+'/cam0.mp4',t0+k/30); prev=None; dema=None; cut=[]
    for i in range(int(secs*30)):
        ok1,fa=ca.read(); ok2,fb=cb.read()
        if not(ok1 and ok2):break
        A=cv2.remap(fa,*ma[0],cv2.INTER_LINEAR); B=cv2.LUT(cv2.remap(fb,*ma[1],cv2.INTER_LINEAR),lut)
        gA=cv2.cvtColor(A[::2,c0:c1:2],cv2.COLOR_BGR2GRAY).astype(np.float32); gB=cv2.cvtColor(B[::2,c0:c1:2],cv2.COLOR_BGR2GRAY).astype(np.float32)
        cost=cv2.GaussianBlur(cv2.absdiff(gA,gB).astype(np.float32),(0,0),1.5)+outside[:gA.shape[0],:gA.shape[1]]
        # players: the two cameras can agree on a player, so the join would happily cut through them. Treat anything
        # that differs from the empty pitch (in either camera) as a wall, so the join goes round players
        fA=np.abs(gA-sA)>30; fB=np.abs(gB-sB)>30
        fg=cv2.dilate((fA|fB).astype(np.uint8),ker)
        cost=cost+fg*60.0
        # empty picture follows slow light changes (only where no player is)
        nf=fg==0; sA[nf]+=0.02*(gA[nf]-sA[nf]); sB[nf]+=0.02*(gB[nf]-sB[nf])
        # stay near last frame's join, but a jump costs at most CAP per row: when a player walks into the join it
        # hops past them in one frame instead of slicing through them for several frames
        # pinned to the empty-pitch join: it only bends where a player blocks it, and straight back after
        sh=S.dp_seam(cost+0.5*away,None,lam=0); prev=sh
        if os.environ.get('SEAMDBG'):
            rr=np.arange(len(sh)); q=fg[rr,np.clip(sh,0,fg.shape[1]-1)]>0; q[:405]=False; cut.append(int(q.sum()))
            if i in (100,300,500,700):
                vis=cv2.cvtColor(gA.astype(np.uint8),8); m=fg>0; vis[m]=(vis[m]*0.5+np.array([0,0,128])).astype(np.uint8)
                vis[rr,np.clip(sh,0,vis.shape[1]-1)]=(0,255,255); cv2.imwrite(out.replace('.mp4','_sv%d.png'%i),vis[300:])
        seam=np.repeat(sh*2,2)[:Hh]
        useA=((bcol<seam[:,None])&mAb)|~mBb
        w3=cv2.blur(useA.astype(np.float32),(5,5))[...,None]
        Ab,Bb=A[:,c0:c1],B[:,c0:c1]
        # brightness match from the empty parts only: players near the join used to leak into it as dark smudges
        clear=cv2.resize((fg==0).astype(np.uint8),(bw,Hh),interpolation=cv2.INTER_NEAREST).astype(bool)
        mA2,mB2=mAb&clear,mBb&clear
        smk=lambda m:cv2.GaussianBlur(cv2.resize(m.astype(np.float32),(max(bw//LOW,1),max(Hh//LOW,1)),interpolation=cv2.INTER_AREA),(0,0),6)
        dd=np.clip(low(Ab,mA2,smk(mA2))-low(Bb,mB2,smk(mB2)),-90,90); dema=dd if dema is None else 0.9*dema+0.1*dd
        dfull=cv2.resize(dema,(bw,Hh),interpolation=cv2.INTER_LINEAR)
        band=np.clip(Ab*w3+Bb*(1-w3)+dfull*(wide-w3),0,255).astype(np.uint8)
        o=B; cv2.copyTo(A,takeA,o); o[:,c0:c1]=band
        enc.stdin.write(o.tobytes())
        if i==150: cv2.imwrite(out.replace('.mp4','.jpg'),o)
    enc.stdin.close();enc.wait();print('done',i+1,'frames',Ww,'x',Hh,flush=True)
    if cut: a=np.array(cut); print('rows of player cut per frame: mean %.2f, frames cutting a player (>=3 rows): %d'%(a.mean(),(a>=3).sum()))
