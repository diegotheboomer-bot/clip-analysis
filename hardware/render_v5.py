import bpy, math
from mathutils import Vector
from pathlib import Path
root = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
def material(name,color,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    node=m.node_tree.nodes.get('Principled BSDF');node.inputs['Base Color'].default_value=(*color,1);node.inputs['Roughness'].default_value=rough
    return m
white=material('White ASA',(.88,.9,.91),.42)
for part,z in [('body',0),('lid',56),('tray',25.2)]:
    bpy.ops.wm.stl_import(filepath=str(root/f'camera_case_v5_{part}.stl'))
    obj=bpy.context.object;obj.name=part;obj.location.z=z;obj.data.materials.append(white)
# Millimetre coordinates for the print; export glTF in metres for mobile viewers.
bpy.ops.object.select_all(action='SELECT')
for obj in list(bpy.context.selected_objects):
    obj.scale=(.001,)*3;obj.location.z*=.001
bpy.ops.export_scene.gltf(filepath=str(root/'hauk_v5.glb'),export_format='GLB',use_selection=True)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.00015))
bpy.context.object.data.materials.append(material('Studio surface',(.095,.12,.14),.75))
target=Vector((0,-.025,.027))
def aim(obj):obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
for xyz,power,size in [((.16,.16,.27),3,.18),((-.20,-.06,.14),2,.15),((.02,-.20,.30),4,.20)]:
    bpy.ops.object.light_add(type='AREA',location=xyz);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;aim(o)
bpy.ops.object.camera_add(location=(-.13,.27,.20));cam=bpy.context.object;aim(cam);cam.data.type='ORTHO';cam.data.ortho_scale=.245;cam.data.clip_start=.001
s=bpy.context.scene;s.camera=cam;s.render.engine='CYCLES';s.view_settings.exposure=-1.5;s.cycles.samples=64;s.cycles.use_denoising=False
s.world=bpy.data.worlds.new('Studio');s.world.color=(.32,)*3
s.render.resolution_x=1100;s.render.resolution_y=820;s.render.resolution_percentage=100
s.render.filepath=str(root/'hauk_v5.png');bpy.ops.render.render(write_still=True)
