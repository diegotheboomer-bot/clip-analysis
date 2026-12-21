"""Section actual triangle meshes. Even/odd fill preserves holes."""
import trimesh, numpy as np,json
from PIL import Image,ImageDraw,ImageFont,ImageChops
from pathlib import Path
Path('renders').mkdir(exist_ok=True)
m=np.load('mesh.npz')
def font(n):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
colors=json.load(open('materials.json'))['colors']
def section(name,ax,pos,X,Y,w,title,legend):
    im=Image.new('RGB',(1800,1080),'#fafafa')
    n=np.eye(3)[ax]
    for k,c in colors.items():
        v=m[k+'_v']
        if not v[:,ax].min()<pos<v[:,ax].max():continue
        cut=trimesh.Trimesh(v,m[k+'_f']).section(plane_normal=n,plane_origin=n*pos)
        if cut is None:continue
        mask=Image.new('1',im.size)
        edges=[]
        for p in cut.discrete:
            uv=(np.delete(p,ax,axis=1)-[X,Y])*[1680/w,-1680/w]+[900,530]
            pts=list(map(tuple,uv))
            tmp=Image.new('1',im.size)
            ImageDraw.Draw(tmp).polygon(pts,1)
            mask=ImageChops.logical_xor(mask,tmp)
            edges.append(pts)
        im.paste('#'+dict(Tub='d5dfe6',Lid='8a9fac',Bracket='467491',Cord='f28c28',GlassR='85d1ed',GlassL='85d1ed').get(k,c),mask=mask)
        for pts in edges:ImageDraw.Draw(im).line(pts,'#33414b',2)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,1800,105),fill='#fafafa')
    d.text((62,33),'HAUK    /    ARC     +     '+title,font=font(40),fill='#111923')
    d.rectangle((0,949,1800,1080),fill='#141d27')
    d.text((62,990),legend,font=font(30),fill='white')
    im.save('renders/'+name+'.png')
section('seal',0,14.01,63,80,48,'Lid joint   /   rear fastener','Inside    •    Orange silicone in gland      /      Grey aluminium skirt      /      PA12 outside →')
section('camera',2,43.91,0,-112,205,'Camera bridge   /   horizontal section','Blue aluminium carrier      /      Green CAM415 boards      /      Pale blue glass      /      Front ↓')
section('fastener',0,14.01,66,42,177,'Blind lid insert   /   section','Underside access    •    Adhesive cover below screw      /      Blind insert outside orange gland')
