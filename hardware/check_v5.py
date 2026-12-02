"""Check exported print meshes and their assembled placement. Requires trimesh, manifold3d and networkx."""
from itertools import combinations
from pathlib import Path
import numpy as np
import trimesh

root = Path(__file__).parent
parts = []
for name, z in (("body",0),("lid",56),("tray",25.2)):
    mesh = trimesh.load(root/f"camera_case_v5_{name}.stl")
    assert mesh.is_volume and mesh.body_count == 1, f"Invalid print solid: {name}"
    mesh.apply_translation([0,0,z])
    parts.append(mesh)
for a,b in combinations(parts,2):
    assert abs(a.intersection(b).volume) < .001, "Assembled solids overlap"
com = np.average([p.center_mass for p in parts],axis=0,weights=[p.volume for p in parts])
print("Uniform-density print geometry centroid (mm):",com.round(2))
print("Horizontal distance to tripod axis (mm):",round(np.linalg.norm(com[:2]-[0,-41]),2))
