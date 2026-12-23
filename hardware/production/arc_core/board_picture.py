"""Pictures of the board alone, top and underside, with label positions (Blender as a Python module).
usage: board_picture.py OUT_DIR SAMPLES   -> top.png, under.png, points.json"""
import bpy,sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view as view
here=Path(__file__).resolve().parent;out=Path(sys.argv[1]);n=int(sys.argv[2])
m=np.load(here/'mesh.npz');W,H=1240,1560
def mat(name,rgb,rough,metal=0,coat=0):
    q=bpy.data.materials.new(name);q.use_nodes=True;b=q.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*[(v/255)**2.2 for v in bytes.fromhex(rgb)],1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Coat Weight'].default_value=coat;return q
def scene(under):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M=dict(pcb=mat('pcb','17191d',.75),chip=mat('chip','0b0c0e',.5),steel=mat('steel','c9ccd0',.28,1),coil=mat('coil','5a5e64',.6),plug=mat('plug','efece4',.5),sock=mat('sock','3a3d42',.5),
      blue=mat('blue','123a78',.6),green=mat('green','12513a',.6),gold=mat('gold','d9a441',.3,1),light=mat('light','ffffff',.3))
    use=dict(Board='pcb',Switch='steel',PowerChips='chip',Coils='coil',Logic='chip',SimSocket='steel',SimCard='gold',Plugs='plug',Lights='light',UsbC='steel',SocketL='sock',SocketR='sock',CardSockets='sock',PlugFan='plug',PlugMicR='plug',
      Module='blue',ModuleChips='chip',Chip='chip',ModuleSockets='sock',SSD='green',Wifi='green',LTE='green')
    use.update({k[:-2]:'steel' for k in m if k.startswith(('BoardBolt','ModuleBolt')) and k.endswith('_v')})
    R=Matrix.Rotation(math.pi if under else 0,4,'Y');c=Vector((36,-7,44))
    def put(v,f,k,w=.25):
        me=bpy.data.meshes.new('m');me.from_pydata([R@(Vector(p)-c) for p in v],[],f);o=bpy.data.objects.new('m',me);bpy.context.collection.objects.link(o);me.materials.append(M[k])
        for p in me.polygons:p.use_smooth=False
        o.modifiers.new('weld','WELD').merge_threshold=.001;b=o.modifiers.new('b','BEVEL');b.width=w;b.segments=2;b.angle_limit=.6
    for k,v in use.items():
        if k+'_v' in m:put(m[k+'_v'].tolist(),m[k+'_f'].tolist(),v,.12 if k=='Board' else .22)
    def box(x0,x1,y0,y1,z0,z1,k):
        v=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)];put(v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],k)
    # Typical chips and metal covers, so the bought cards look like cards. Only for the picture.
    for y0,y1 in((-37,-19),(-15,3),(14,27)):box(63.3,79.3,y0,y1,38.6,39.7,'chip')
    box(33,54,54,71,38.2,39.7,'steel');box(13,45,-46,-22,38.2,39.7,'steel')
    w=bpy.data.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.53,.58,1);w.node_tree.nodes['Background'].inputs[1].default_value=.35
    for loc,e,s,col in(((-150,-150,260),1.5e6,170,(1,.96,.9)),((190,60,210),9e5,120,(.85,.92,1)),((0,230,120),7e5,160,(1,1,1))):
        l=bpy.data.lights.new('a','AREA');l.energy=e;l.size=s;l.color=col;o=bpy.data.objects.new('a',l);o.location=loc;o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler();bpy.context.collection.objects.link(o)
    cam=bpy.data.cameras.new('c');cam.lens=103;o=bpy.data.objects.new('c',cam);bpy.context.collection.objects.link(o)
    d=Vector((0,math.sin(math.radians(20)),math.cos(math.radians(20))))*515;o.location=d;z=d.normalized();up=Vector((0,-1,0));x=up.cross(z).normalized();y=z.cross(x)
    o.rotation_euler=Matrix((x,y,z)).transposed().to_euler()     # the front of the camera points up in the picture
    s=bpy.context.scene;s.camera=o;s.render.engine='CYCLES';s.cycles.samples=n;s.cycles.use_denoising=True;s.render.film_transparent=True;s.render.resolution_x,s.render.resolution_y=W,H;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.render.filepath=str(out/('under.png' if under else 'top.png'));bpy.context.view_layer.update()
    return lambda p:(lambda q:(round(q.x,4),round(1-q.y,4)))(view(s,o,R@(Vector(p)-c)))
P={}
top=scene(False);P['top']={k:top(p) for k,p in dict(b0=(-7.3,-39.5,45),b1=(-7.3,35,45),b2=(-78.3,35,45),b3=(-78.3,-39.5,45),chips=(30,-34,46),button=(0,-62,48),camA=(-12,-70,47),camB=(12,-70,47),mic=(-20.5,-46.5,47),lights=(9.5,71,45),battery=(-6.5,57,51),usb=(-7,73,48.7),power=(68,47,49),power2=(12.4,67.5,49)).items()};bpy.ops.render.render(write_still=True)
low=scene(True);P['under']={k:low(p) for k,p in dict(computer=(30.5,17,36.7),storage=(71.3,-6,38.6),wifi=(43,62,38.2),lte=(29,-34,38.2),fan=(3,69,38.8),sim=(-7,68,42),mic=(63,-59.5,41.3)).items()};bpy.ops.render.render(write_still=True)
(out/'points.json').write_text(json.dumps(P))
