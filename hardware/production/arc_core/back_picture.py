"""Pictures of the back strip (Blender as a Python module).
usage: back_picture.py MESH.npz OUT.png VIEW SAMPLES WIDTH HEIGHT     VIEW: case, closed, open"""
import bpy,sys,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
import json
src,out,view,n,W,H=sys.argv[1],sys.argv[2],sys.argv[3],*map(int,sys.argv[4:7]);m=np.load(src)
col=json.load(open(Path(src).with_name('materials.json')))['colors']
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,rgb,rough,metal=0,coat=0,glow=0):
    q=bpy.data.materials.new(name);q.use_nodes=True;b=q.node_tree.nodes['Principled BSDF'];c=(*[(v/255)**2.2 for v in bytes.fromhex(rgb)],1)
    b.inputs['Base Color'].default_value=c;b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Coat Weight'].default_value=coat
    if glow:b.inputs['Emission Color'].default_value=c;b.inputs['Emission Strength'].default_value=glow
    return q
M=dict(white=mat('w','e9e9e6',.5),black=mat('k','0c0d0f',.6),orange=mat('o','c84a08',.45),rubber=mat('r','101113',.68),glass=mat('g','050506',.08,0,1),steel=mat('s','c9ccd0',.25,1),card=mat('c','f3f3f1',.4),gold=mat('au','d9a441',.3,1),on=mat('on','ffb27a',.3,0,0,9),grey=mat('gr','56606c',.5))
special=dict(Key='steel',PortCover='rubber',PortCoverPlate='rubber',LightWindow='glass',UsbC='steel',SimSocket='steel',SimCard='card',UsbSeal='rubber',SimSeal='rubber')
def pick(k):
    if k in special:return special[k]
    c=col.get(k,'888888');return 'orange' if c in('c84a08','f28c28') else 'white' if int(c[:2],16)>200 else 'black' if int(c[:2],16)<50 else 'grey'
def put(v,f,k,w=.15):
    me=bpy.data.meshes.new('m');me.from_pydata(v,[],f);me.materials.append(M[k]);o=bpy.data.objects.new('m',me);bpy.context.collection.objects.link(o)
    if w:o.modifiers.new('weld','WELD').merge_threshold=.002        # shell: no weld, so each CAD face keeps its own clean shading
    if w:b=o.modifiers.new('b','BEVEL');b.width=w;b.segments=2;b.angle_limit=.7
    for p in me.polygons:p.use_smooth=True
    if w:me.set_sharp_from_angle(angle=.35);o.modifiers.new('n','WEIGHTED_NORMAL').keep_sharp=True
    return o
HX,HY,A=1.25,77.2,-math.radians(128)
for k in sorted(k[:-2] for k in m if k.endswith('_v')):
    v,f=m[k+'_v'].astype(float),m[k+'_f'].tolist()
    if v[:,1].max()<-20 and view!='case':continue
    if view=='open' and k in('PortCover','PortCoverPlate'):
        q=v[:,0]<HX;d=v[q,:2]-(HX,HY);v[q,0]=HX+d[:,0]*math.cos(A)-d[:,1]*math.sin(A);v[q,1]=HY+d[:,0]*math.sin(A)+d[:,1]*math.cos(A)
    if view=='open' and k=='SimCard':v[:,1]+=8.5
    put(v.tolist(),f,pick(k),0 if k in('Tub','Lid') else .12)
for x in(5,8,11,14):        # the lights as they look when lit behind the dark window
    bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=.62,depth=.05,location=(x,78.62,45.3),rotation=(math.pi/2,0,0));bpy.context.object.data.materials.append(M['on'])
bpy.ops.mesh.primitive_plane_add(size=60000,location=(0,0,-1.2));g=mat('floor','17181b',.55);bpy.context.object.data.materials.append(g)
w=bpy.data.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.16,.165,.18,1);w.node_tree.nodes['Background'].inputs[1].default_value=.22
def area(loc,to,e,s):
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.size=s;o=bpy.data.objects.new('a',l);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();bpy.context.collection.objects.link(o)
c=(0,78,45);area((-260,330,330),c,2.1e6,150);area((300,260,160),c,3.5e5,120);area((0,-200,420),(0,0,40),1.6e6,260)
cam=bpy.data.cameras.new('c');cam.clip_end=1e5;o=bpy.data.objects.new('c',cam);bpy.context.collection.objects.link(o)
loc,to,lens=dict(case=((-230,560,290),(0,2,20),62),closed=((-26,190,72),(0,78,44.6),62),open=((-46,176,72),(1,80,44.6),56))[view]
o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();cam.lens=lens
s=bpy.context.scene;s.camera=o;s.render.film_transparent=False;s.render.engine='CYCLES';s.cycles.samples=n;s.cycles.use_denoising=True;s.render.resolution_x,s.render.resolution_y=W,H;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.render.filepath=str(Path(out).resolve());bpy.ops.render.render(write_still=True)
