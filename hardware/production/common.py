"""HAUK prototype assembly tooling. Run each model from its own directory."""
import json
from itertools import combinations
from pathlib import Path
import numpy as np
import cadquery as cq
from svgpathtools import svg2paths
from shapely.geometry import Polygon
from shapely import affinity

parts={}; colors={}; motion={}; printed=[]
def add(name,shape,color,shift=(0,0,0),printed=False):
    if isinstance(shape,cq.Workplane):
        shape=shape.val() if shape.size()==1 else cq.Compound.makeCompound(shape.vals())
    assert name not in parts and shape.isValid() and shape.Volume()>0,name
    parts[name]=shape
    colors[name]=color.lstrip('#')
    motion[name]=shift
    if printed:globals()['printed'].append(name)
    return shape

def logo(x,y,z,width):
    paths=svg2paths(str(Path(__file__).resolve().parents[2]/'pitchcam/brand/hauk-icon.svg'))[0]
    def trace(p):
        pts=[p.point(t) for t in np.linspace(0,1,420)]
        return Polygon([(v.real,v.imag) for v in pts]).buffer(0).simplify(38)
    outer,c1,c2=map(trace,paths[0].continuous_subpaths())
    g=(outer-c1-c2).union(trace(paths[1]))
    a,b,c,d=g.bounds
    g=affinity.scale(g,width/(c-a),width/(c-a),origin='center')
    g=affinity.translate(g,x-(a+c)/2,y-(b+d)/2)
    solids=[]
    for poly in getattr(g,'geoms',[g]):
        def outline(r,dz,h):
            return cq.Workplane('XY',origin=(0,0,z+dz)).polyline(list(r.coords)[:-1]).close().extrude(h)
        mark=outline(poly.exterior,0,.12)
        for hole in poly.interiors:mark=mark.cut(outline(hole,-1,2))
        solids+=mark.solids().vals()
    return cq.Workplane('XY').newObject([cq.Compound.makeCompound(solids)])

def word(x,y,z,width):
    """The name HAUK, four letters, as thin solids centred on x, y."""
    path=svg2paths(str(Path(__file__).resolve().parents[2]/'pitchcam/brand/hauk-wordmark-mono.svg'))[0][0]
    def trace(p):       # corners stay exact, curves get 12 steps
        pts=[g.point(t) for g in p for t in (np.linspace(0,1,13)[:-1] if type(g).__name__!='Line' else (0,))]
        return Polygon([(v.real,-v.imag) for v in pts]).buffer(0)
    rings=list(map(trace,path.continuous_subpaths()))
    outer=[r for r in rings if not any(o is not r and o.contains(r) for o in rings)]
    letters=[Polygon(o.exterior,[r.exterior for r in rings if r is not o and o.contains(r)]) for o in outer]
    a,c=min(p.bounds[0] for p in letters),max(p.bounds[2] for p in letters);b,d=min(p.bounds[1] for p in letters),max(p.bounds[3] for p in letters)
    k=width/(c-a);solids=[]
    for p in letters:
        p=affinity.translate(affinity.scale(p,k,k,origin=(0,0)),x-k*(a+c)/2,y-k*(b+d)/2)
        def outline(r,dz,h):return cq.Workplane('XY',origin=(0,0,z+dz)).polyline(list(r.coords)[:-1]).close().extrude(h)
        mark=outline(p.exterior,0,.12)
        for hole in p.interiors:mark=mark.cut(outline(hole,-1,2))
        solids+=mark.solids().vals()
    return cq.Workplane('XY').newObject([cq.Compound.makeCompound(solids)])

def finish():
    import trimesh
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    variant=Path.cwd().name
    asm=cq.Assembly(name=variant.title())
    meshes={}; boxes={}; problems=[]
    Path('stl').mkdir(exist_ok=True)
    for k,v in parts.items():
        b=Bnd_Box()
        BRepBndLib.AddOptimal_s(v.wrapped,b,False,False)
        boxes[k]=np.array(b.Get()).reshape(2,3)
        asm.add(v,name=k,color=cq.Color(*[b/255 for b in bytes.fromhex(colors[k])]))
        vs,fs=v.tessellate(.05,.12)
        meshes[k]=(np.array([p.toTuple() for p in vs],dtype='f'),np.asarray(fs,dtype='i'))
    np.savez_compressed('mesh.tmp.npz',**{k+'_'+tag:v for k,pair in meshes.items() for tag,v in zip(('v','f'),pair)})
    Path('mesh.tmp.npz').replace('mesh.npz')
    Path('materials.json').write_text(json.dumps({'colors':colors,'motion':motion},indent=2)+'\n')
    bounds=np.stack(list(boxes.values()))
    size=bounds[:,1].max(0)-bounds[:,0].min(0)
    print(variant,'overall',size,flush=True)
    with open('overlaps.csv','w') as f:
        print('part_a,part_b,intersection_mm3',file=f)
        for a,b in combinations(parts,2):
            lo,hi=boxes[a]; l,h=boxes[b]
            vol=0
            if np.all(np.minimum(hi,h)-np.maximum(lo,l)>1e-5):
                vol=sum(abs(s.Volume()) for s in parts[a].intersect(parts[b]).Solids())
            if vol>1e-5:
                problems.append((a,b));print('CLASH',a,b,vol,flush=True)
            print(f'{a},{b},{vol:.6f}',file=f)
    print(len(parts),'groups',len(problems),'overlaps',flush=True)
    assert not problems,problems
    for k in printed:
        file='stl/'+k+'.stl'
        parts[k].exportStl(file,.04,.12,relative=False)
        mesh=trimesh.load(file)
        print(k,'watertight',mesh.is_watertight,'solid',mesh.is_volume,flush=True)
        assert mesh.is_volume,k
    path=variant.title()+'.step'
    asm.export(path)
    solids=cq.importers.importStep(path).solids().vals()
    assert all(v.isValid() for v in solids)
    error=abs(sum(v.Volume() for v in solids)/sum(v.Volume() for v in parts.values())-1)
    assert error<1e-4,error
    print(len(solids),'STEP solids, relative volume error',error)
