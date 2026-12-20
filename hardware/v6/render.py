"""Soft studio views of the tessellated CAD. Run after case.py --mesh."""
import numpy as np, pickle, sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from scipy.ndimage import gaussian_filter
with open('/tmp/hauk6-mesh','rb') as f: meshes,colors,motion=pickle.load(f)
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-10)
views={'service':(-1,.85,.67),'front':(.365,-1,.39),'rear':(-.7,1,.48),'side':(1,0,.13),'bottom':(.32,-.54,-1),'exploded':(1,.68,.57),'cutaway':(.15,-.55,1)}
def draw(name,W):
    rng=np.random.default_rng(42)
    H=int(W*(.9 if name=='exploded' else .75))
    f=norm(np.array(views[name])); r=norm(np.cross([0,0,1],f)); u=np.cross(f,r)
    tris=[];ns=[];cs=[];glass=[]
    for key,(verts,faces) in meshes.items():
        vert=verts.copy()
        if name=='service':
            if key.startswith(('Pack','Pad','Cassette','Pigtail','XTPlug')):vert[:,1]+=90
            elif key.startswith(('Door','Breather')) and not key.startswith('DoorInsert'):continue
        if name=='exploded':
            dz=0
            if key.startswith(('Crown','Ink','Accent','Seal','Glass','Socket3','Acoustic','USB_C','PortSeal','Cap')):dz=75
            elif key in ('Switch','LED','Key'):dz=119
            elif key.startswith(('Keel','Junction','CaseLead','XTSocket','Gland','Belt','TopPad','DoorInsert')):dz=-50
            elif key.startswith(('Pack','Pad','Cassette','Pigtail','XTPlug','Door','Breather')):
                vert[:,1]+=motion[key][1]
                dz=-50
            elif key in ('Grip','TripodInsert'):dz=-72
            elif key.startswith('Close_'):dz=-84
            elif key.startswith('Foam'):dz=-38
            elif key=='Fan':dz=13
            vert[:,2]+=dz
        if name=='cutaway' and key in ('Key','Switch','LED','Locknut') or (name=='cutaway' and key.startswith('Ink')):continue
        if name=='cutaway' and key=='Crown':
            import cadquery as cq
            solid=max((v for v in cq.importers.importStep('HaukSix.step').solids().vals() if v.Center().z>40),key=lambda x:x.Volume())
            assert solid.Center().z>40
            solid=solid.intersect(cq.Workplane('XY').box(260,240,100).translate((0,78,15)).val())
            vs,fs=solid.tessellate(.045,.1)
            vert=np.array([v.toTuple() for v in vs])
            faces=np.array(fs)
        vs=vert[faces]
        normal=norm(np.cross(vs[:,1]-vs[:,0],vs[:,2]-vs[:,0]))
        vn=np.zeros_like(vert)
        for i in range(3):np.add.at(vn,faces[:,i],normal)
        ns.append(norm(vn)[faces]);tris.append(vs)
        paint=np.tile(list(bytes.fromhex(colors[key])),(len(vs),1))
        if key=='Crown':
            x,y,z=(vs.mean(1)-([0,0,75] if name=='exploded' else [0,0,0])).T
            x=np.abs(x)
            face=np.where(x<10.21,-100+19/.84339-np.sqrt(np.maximum(0,361-x*x)),-100+x*.63707)
            paint[(y<face-.04)&(x<78)]=[22,27,34]
        cs.extend(paint)
        glass.extend([1 if key.startswith('Glass') else 0]*len(vs))
    xyz=np.concatenate(tris).astype('f'); ns=np.concatenate(ns).astype('f')
    cs=np.array(cs,'f');glass=np.array(glass)
    scene=rtcore_scene.EmbreeScene()
    model=TriangleMesh(scene,xyz)
    p=xyz.reshape(-1,3)@np.stack([r,u,f]).T
    size=np.ptp(p,axis=0); mid=(p.min(0)+p.max(0))/2
    scale=min(W*(.76 if name=='cutaway' else .84)/size[0],H*.82/size[1])
    def proj(pt):
        return W/2+(np.dot(pt,r)-mid[0])*scale,H/2-(np.dot(pt,u)-mid[1])*scale
    result=np.zeros((H,W,3),'f')
    for start in range(0,H,96):
        yy,xx=np.mgrid[start:min(H,start+96),:W].reshape(2,-1)
        orig=((xx-W/2)/scale+mid[0])[:,None]*r + ((H/2-yy)/scale+mid[1])[:,None]*u+f*400
        rays=np.tile(-f,(len(xx),1)).astype('f')
        hit=scene.run(orig.astype('f'),rays,output=1)
        mask=hit['primID']>=0
        shade=np.exp(-((xx/W-.51)**2*20+(yy/H-.78)**2*73))
        result[yy,xx]=(247-10*yy[:,None]/H-shade[:,None]*42)+[-2,0,2]
        if not mask.any():continue
        idx=hit['primID'][mask]
        b,c=hit['u'][mask,None],hit['v'][mask,None]
        n=norm(((1-b-c)*ns[idx,0]+b*ns[idx,1]+c*ns[idx,2]))
        n[n@f<0]*=-1
        pos=orig[mask]-hit['tfar'][mask,None]*f
        # Cosine-weighted local occlusion
        startp=(pos+.035*n).astype('f')
        oc=np.zeros(len(n),'f')
        for _ in range(6):
            ray=norm(n+norm(rng.normal(size=n.shape).astype('f')))
            oc+=np.maximum(0,1-scene.run(startp,ray.astype('f'),output=1)['tfar']/31)/6
        ao=1-gaussian_filter(np.bincount(np.flatnonzero(mask),weights=oc,minlength=len(mask)).reshape(-1,W),1.6).ravel()[mask]*.64
        light=norm(u*.85-r*.7+f*.42)
        dif=.66+.23*(n@light)+.075*np.maximum(0,n@u)+.09*(n@f)
        spec=np.maximum(0,n@norm(f+light))**42*16+np.maximum(0,n@norm(f+r*1.3+u*.3))**28*21
        col=(cs[idx]*dif[:,None]+spec[:,None]+((1-n@f)**4)[:,None]*34)*ao[:,None]
        # Coated window and lens reflections, projected on the actual discs
        g=glass[idx]>0
        if g.any():
            q=pos[g]; sign=np.sign(q[:,0]); d=(q[:,0]-sign*32)/.8434; h=q[:,2]-48.5-(75 if name=='exploded' else 0)
            rad=np.hypot(d,h)
            gloss=np.exp(-((h-.36*d-6)/2)**2)
            v=11+np.sin(rad*2.7)*3+np.exp(-((rad-8)/.25)**2)*31+np.exp(-((rad-4)/.26)**2)*21
            col[g]=v[:,None]*[.85,1.05,1.28]+gloss[:,None]*[42,46,54]+np.exp(-((d+2)**2+(h-2)**2)/.8)[:,None]*115
        result[yy[mask],xx[mask]]=col
    img=Image.fromarray(np.uint8(np.clip(result,0,255)))
    if name=='cutaway':
        pen=ImageDraw.Draw(img)
        font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',int(W*.017))
        for pts,label,color in [([(-101,3,43),(-68,5,45),(-30,9,52),(0,10,67)],'IN',(0,130,177)), ([(0,10,54),(34,9,48),(68,6,49),(101,3,57)],'OUT',(228,104,16))]:
            line=list(map(proj,pts))
            pen.line(line,fill=color,width=int(W*.005))
            tip=np.array(line[-1]);vec=norm(tip-line[-2])*W*.017
            cross=np.array([vec[1],-vec[0]])*.55
            pen.polygon([tuple(tip),tuple(tip-vec+cross),tuple(tip-vec-cross)],fill=color)
            xx,yy=line[0 if label=='IN' else -1]
            pen.text((xx,yy-W*.014),label,font=font,fill=color,anchor='mb')
        pen.text((W/2,H*.96),'LOW INTAKE     /     DOWNDRAFT FAN     /     HIGH EXHAUST',font=font,fill='#273139',anchor='ms')
    img.save('renders/'+name+'.png')
    print(name,flush=True)
for name in sys.argv[2:] or views:draw(name,int(sys.argv[1]))
