"""Picture of the inside with the lid off, front of the camera at the top (Blender as a Python module).
usage: inside_picture.py OUT_DIR SAMPLES [bottom] -> inside.png, inside.json (label points); with "bottom" the closed camera from below -> bottom.png, bottom.json"""
import bpy,sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view as view
here=Path(__file__).resolve().parent;out=Path(sys.argv[1]);n=int(sys.argv[2]);bottom='bottom' in sys.argv;m=np.load(here/'mesh.npz');W,H=1400,1500
col=json.load(open(here/'materials.json'))['colors']
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,rgb,rough,metal=0,coat=0):
    q=bpy.data.materials.new(name);q.use_nodes=True;b=q.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*[(v/255)**2.2 for v in bytes.fromhex(rgb)],1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Coat Weight'].default_value=coat;return q
M=dict(white=mat('w','e4e4e1',.55),black=mat('k','101113',.6),orange=mat('o','c84a08',.5),pcb=mat('pcb','1b1e23',.6),chip=mat('chip','08090a',.45),steel=mat('steel','c9ccd0',.28,1),alu=mat('alu','b9bdc2',.4,1),coil=mat('coil','5a5e64',.6),
  plug=mat('plug','efece4',.5),sock=mat('sock','33363b',.5),batt=mat('batt','1f4f8f',.75),wire=mat('wire','26292d',.5),green=mat('green','12513a',.6),blue=mat('blue','123a78',.6),light=mat('light','ffffff',.3),glass=mat('glass','050506',.08,0,1))
use=dict(Battery='batt',Board='pcb',Switch='steel',PowerChips='chip',Logic='chip',Coils='coil',Plugs='plug',Lights='light',UsbC='steel',SocketL='sock',SocketR='sock',CardSockets='sock',PlugFan='plug',PlugMicR='plug',Module='blue',ModuleChips='chip',
  Chip='chip',ModuleSockets='sock',Wifi='green',LTE='green',Heatsink='alu',BatteryPlate='alu',Bracket='alu',LightWindow='glass',GlassL='glass',GlassR='glass',PortCover='black',PortCoverPlate='black',SimSocket='steel',SimCard='plug',MicL='green',MicR='green')
hide=() if bottom else ('Lid','Key','Stud','Brand','Bolt')
def pick(k):
    if k in use:return use[k]
    if k=='Foot' or k.startswith(('FootBolt','Stud','FanGuard')):return 'steel'
    if k.startswith(('Coax','Lead')):return 'wire'
    if k.startswith(('Aerial','Cable')):return 'orange' if k.startswith('Cable') else 'pcb'
    if k.startswith(('BoardBolt','ModuleBolt','Fix','FanScrew','SinkBolt','FootBolt')):return 'steel'
    c=col.get(k,'888888');return 'orange' if c in('c84a08','f28c28') else 'white' if int(c[:2],16)>200 else 'black' if int(c[:2],16)<50 else 'coil'
for k in sorted(k[:-2] for k in m if k.endswith('_v')):
    if k.startswith(hide):continue
    me=bpy.data.meshes.new(k);me.from_pydata(m[k+'_v'].astype(float).tolist(),[],m[k+'_f'].tolist());me.materials.append(M[pick(k)]);o=bpy.data.objects.new(k,me);bpy.context.collection.objects.link(o)
    for p in me.polygons:p.use_smooth=True
    if k!='Tub':                    # the shell keeps the clean shading of each CAD face
        o.modifiers.new('weld','WELD').merge_threshold=.002;w=2.2 if k=='Battery' else .15
        b=o.modifiers.new('b','BEVEL');b.width=w;b.segments=5 if k=='Battery' else 2;b.angle_limit=.7;me.set_sharp_from_angle(angle=.35);o.modifiers.new('n','WEIGHTED_NORMAL').keep_sharp=True
bpy.ops.mesh.primitive_plane_add(size=60000,location=(0,0,64 if bottom else -1.2));bpy.context.object.data.materials.append(mat('floor','0c0c0d',.7))
w=bpy.data.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.53,.58,1);w.node_tree.nodes['Background'].inputs[1].default_value=.22
for loc,e,s in(((-220,-160,420),2.6e6,200),((280,80,300),1.1e6,160),((0,330,260),9e5,200)):
    if bottom:loc=(loc[0],loc[1],-loc[2])
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.size=s;o=bpy.data.objects.new('a',l);o.location=loc;o.rotation_euler=(Vector((0,-10,30))-Vector(loc)).to_track_quat('-Z','Y').to_euler();bpy.context.collection.objects.link(o)
cam=bpy.data.cameras.new('c');cam.lens=85;cam.clip_end=1e5;o=bpy.data.objects.new('c',cam);bpy.context.collection.objects.link(o)
a=math.radians(24);c=Vector((0,-12,30));d=Vector((0,math.sin(a),math.cos(a)))*640
if bottom:c=Vector((0,-14,0));d=Vector((0,.001,-700))
o.location=c+d;z=d.normalized();x=Vector((0,-1,0)).cross(z).normalized();o.rotation_euler=Matrix((x,z.cross(x),z)).transposed().to_euler()
s=bpy.context.scene;s.camera=o;s.render.engine='CYCLES';s.cycles.samples=n;s.cycles.use_denoising=True;s.render.resolution_x,s.render.resolution_y=W,H;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.render.filepath=str(out/('bottom.png' if bottom else 'inside.png'));bpy.context.view_layer.update()
f=lambda p:(lambda q:(round(q.x,4),round(1-q.y,4)))(view(s,o,Vector(p)))
(out/('bottom.json' if bottom else 'inside.json')).write_text(json.dumps({k:f(p) for k,p in dict(screw=(0,-6,0),old=(0,-35,0),front=(0,-90,4),back=(0,60,4),battery=(-43,0,48),board=(30,8,46),camL=(-23,-81,50),camR=(23,-81,50),micL=(-59,-76,33),micR=(59,-76,33),cabL=(-21,-79,53),cabR=(21,-79,53),balance=(-2.1,-6.3,46),sink=(88,20,36),
  usb=(-7,70,49),lights=(9.5,74,46),aerial=(-100,-9,40),battplug=(-6.5,57,51)).items()}))
bpy.ops.render.render(write_still=True)
