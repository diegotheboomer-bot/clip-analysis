"""Rotate existing assembly STLs onto the bed without changing their scale."""
from pathlib import Path
import math
import sys
import trimesh

# Elegoo Centauri Carbon 2, ASA. Reserve brim on all four sides per job.
BED = (256, 256, 256)
BRIM = 10

def export(destination, yaw=32.5):
    root = Path(__file__).resolve().parent
    out = Path(destination).resolve()
    if out == root / 'stl':
        raise ValueError('Keep assembly coordinates intact. Choose a different output folder.')
    out.mkdir(parents=True, exist_ok=True)
    # Undo the local camera yaw before turning the PCB face toward the bed.
    for name, z, x in [('Crown', 0, 180), ('Keel', 0, 90), ('Cassette', 0, 0),
                       ('Door', 0, 90), ('CarrierL', yaw, -90), ('CarrierR', -yaw, -90)]:
        mesh = trimesh.load(root / 'stl' / (name + '.stl'))
        volume = mesh.volume
        for angle, axis in [(z, [0, 0, 1]), (x, [1, 0, 0])]:
            mesh.apply_transform(trimesh.transformations.rotation_matrix(math.radians(angle), axis))
        mesh.apply_translation(-mesh.bounds[0])
        path = out / (name + '.stl')
        mesh.export(path)
        check = trimesh.load(path)
        assert check.is_volume and abs(check.volume / volume - 1) < .0001
        assert abs(check.bounds[0, 2]) < .001
        assert len(check.split(only_watertight=False)) == 1, name
        job = check.extents + [2 * BRIM, 2 * BRIM, 0]
        assert all(job <= BED), (name, job, BED)
        print(name, check.extents.round(2), 'including brim', job.round(2))

if __name__ == '__main__':
    export(*sys.argv[1:2], yaw=float(sys.argv[2]) if len(sys.argv)>2 else 32.5)
