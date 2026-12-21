"""Pack the two CAD meshes into an offline WebGL comparison file."""
import base64, json, sys, zlib
from pathlib import Path
import numpy as np

def pack(folder):
    meta=json.loads((folder/'materials.json').read_text())
    out=[]
    with np.load(folder/'mesh.npz',allow_pickle=False) as raw:
        for key,color in meta['colors'].items():
            v=raw[key+'_v']
            f=raw[key+'_f']
            tri=v[f]
            normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-10)
            n=np.zeros_like(v)
            for i in range(3):np.add.at(n,f[:,i],normals)
            n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-10)
            assert abs(v).max()<256
            vn=np.column_stack((128*v,32766*n)).round().astype('<i2')
            out.append([key,color,meta['motion'][key],len(v),len(f)*3,
                        base64.b64encode(zlib.compress(vn.tobytes()+f.astype('<u4').tobytes())).decode()])
    return out

if __name__=='__main__':
    data=[pack(Path(k)) for k in ('arc','ridge')]
    Path(sys.argv[1]).write_text(Path('viewer.html').read_text().replace('/*MODELS*/',json.dumps(data)))
