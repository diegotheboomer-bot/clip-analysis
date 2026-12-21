# old panorama pixels (fisheye model) -> new panorama pixels (normal lens), via camera A/B raw pixels
import numpy as np,cv2
W0,H0=1920,1080
def geom(F,R,FC,W,H,yt,yb,thr,fish):
    rv,_=cv2.Rodrigues(R); Rh,_=cv2.Rodrigues(rv/2)
    def proj(v):
        x,y,z=v[...,0],v[...,1],v[...,2]
        if fish:
            rr=np.hypot(x,y)+1e-12; th=np.arctan2(rr,z); r=F*th; u,w=W0/2+r*x/rr,H0/2+r*y/rr; bad=th>np.radians(88)
        else:
            zz=np.maximum(z,1e-6); u,w=W0/2+F*x/zz,H0/2+F*y/zz; bad=z<0.2
        return np.where(bad,-1e4,u),np.where(bad,-1e4,w)
    ths=np.linspace(-thr,thr,W); ys=np.linspace(yt,yb,H)/FC
    T,Y=np.meshgrid(ths,ys); m=np.stack([np.sin(T),Y,np.cos(T)],-1); a=m@Rh.T; b=a@R
    (ua,wa),(ub,wb)=proj(a),proj(b); ok=lambda u,w:(u>4)&(u<W0-4)&(w>4)&(w<H0-4)
    va,vb=ok(ua,wa),ok(ub,wb); r0=np.where((va|vb).any(1))[0][0]; x0=np.where((va|vb).any(0))[0][0]
    return dict(F=F,R=R,Rh=Rh,FC=FC,W=W,yt=yt,thr=thr,fish=fish,r0=r0,x0=x0,proj=proj,valid=(va|vb)[r0:,x0:])
def p2ray(g,x,y):   # panorama px -> mid-frame ray
    th=-g['thr']+(x+g['x0'])*2*g['thr']/(g['W']-1); Y=(y+g['r0'])*1.0/g['FC']+g['yt']/g['FC']
    return np.stack([np.sin(th),Y,np.cos(th)],-1)
def ray2p(g,m):
    th=np.arctan2(m[...,0],m[...,2]); Y=m[...,1]/np.hypot(m[...,0],m[...,2])
    return (th+g['thr'])*(g['W']-1)/(2*g['thr'])-g['x0'], Y*g['FC']-g['yt']-g['r0']
def pix2ray(g,u,w,cam):  # raw pixel -> ray in that camera frame
    if g['fish']:
        dx,dy=u-W0/2,w-H0/2; r=np.hypot(dx,dy)+1e-12; th=r/g['F']; s=np.sin(th)
        return np.stack([s*dx/r,s*dy/r,np.cos(th)],-1)
    return np.stack([(u-W0/2)/g['F'],(w-H0/2)/g['F'],np.ones_like(u)],-1)
def convert(old,new,x,y):
    m=p2ray(old,np.atleast_1d(x),np.atleast_1d(y)); a=m@old['Rh'].T
    ua,wa=old['proj'](a); b=a@old['R']; ub,wb=old['proj'](b)
    useA=(ua>0)&(ua<W0)&(wa>0)&(wa<H0)
    ra=pix2ray(new,ua,wa,0); rb=pix2ray(new,ub,wb,1)
    mA=ra@new['Rh']; mB=(rb@new['R'].T)@new['Rh']
    mm=np.where(useA[...,None],mA,mB); return ray2p(new,mm)
import sys; d=sys.argv[1] if len(sys.argv)>1 and __name__=='__main__' else 'fg'
OLD=geom(1181.0,np.load(d+'/R.npy'),1181.0,3600,2200,-900,1300,np.radians(86),True)
NEW=geom(818.0,np.load(d+'/R818.npy'),1000.0,3142,1860,-760,1100,np.radians(90),False)
