"""Every part of the built case on its own, for the build guide. usage: export_guide.py BUILD_DIR OUT_JSON"""
import base64,json,re,sys
from pathlib import Path
import numpy as np
src=(Path(__file__).parent/'export.py').read_text();exec('import numpy as np\n'+src[src.index('def smooth('):src.index('bag={}')])
b,out=sys.argv[1:3];M=np.load(b+'/mesh.npz');C={k:'e25a1f' if v=='f28c28' else v for k,v in json.load(open(b+'/materials.json'))['colors'].items()}
# Screws and the like move together; everything else is one piece.
one=lambda n:re.sub(r'^(Bolt|BoardBolt|FanScrew|FixL|FixR|SinkBolt|Stud|Aerial|Anchor)-?\d.*$',r'\1',n)
bag={}
for n in C:
    v,f=M[n+'_v'],M[n+'_f'];g=one(n)
    k='glass' if n.startswith('Glass') else 'metal' if n in('Foot','Heatsink','Key','KeyNut','ChargeNut','ThermalCut') or g in('Bolt','BoardBolt','FanScrew','FixL','FixR','SinkBolt','Stud','Anchor') else 'plain'
    v,N,f=smooth(np.asarray(v,float),np.asarray(f));bag.setdefault((g,C[n],k),[]).append((v,N,f))
lo=np.min([v.min(0) for L in bag.values() for v,_,_ in L],0);hi=np.max([v.max(0) for L in bag.values() for v,_,_ in L],0);st=(hi-lo).max()/65535
e=lambda a:base64.b64encode(a.tobytes()).decode();rows=[];T=0
for (g,c,k),L in bag.items():
    o=0;V=[];Ns=[];F=[]
    for v,N,f in L:V.append(v);Ns.append(N);F.append(f+o);o+=len(v)
    V=np.concatenate(V);F=np.concatenate(F);T+=len(F)
    rows.append(dict(g=g,c='#'+c,k=k,v=e(np.round((V-lo)/st).astype('<u2')),n=e(np.concatenate(Ns).astype('i1')),i=e(F.astype('<u4' if o>65535 else '<u2')),w=o>65535))
json.dump(dict(lo=lo.tolist(),step=st,parts=rows),open(out,'w'));print(len(rows),'pieces',T,'triangles')
