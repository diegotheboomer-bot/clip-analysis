# SPDX-License-Identifier: MIT
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from mesh import *
def plot(tag,d,power):
    x,y,z=d['x'],d['y'],d['z']
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    fig.suptitle(f'ARC   /   SIMULATED   •   {tag}   /   assumed {power:g} W   •   reduced flow model',fontsize=15)
    a,b,c,h=axes.ravel()
    def edges(ax,v,m):
        lines=[]
        for i,j in zip(*np.where(m[1:]!=m[:-1])):
            lines.append([(v[i+1],z[j]),(v[i+1],z[j+1])])
        for i,j in zip(*np.where(m[:,1:]!=m[:,:-1])):
            lines.append([(v[i],z[j+1]),(v[i+1],z[j+1])])
        ax.add_collection(LineCollection(lines,linewidths=.6,colors='black',alpha=.6))
    def panel(ax,v,w,F,title,limits,axis,flow=False):
        ax.set_facecolor('#d4dae1')
        p=ax.pcolormesh(v,w,F.T,cmap='viridis' if flow else 'inferno',
                        vmin=0 if flow else 40,vmax=None if flow else 120)
        fig.colorbar(p,ax=ax,shrink=.72,label='In-plane m/s' if flow else '°C')
        ax.set(xlim=limits[:2],ylim=limits[2:],aspect='equal',xlabel=axis[0]+' (mm)',ylabel=axis[1]+' (mm)')
        ax.set_title(title,fontsize=11,loc='left')
    crop=(-130,80,-6,104)
    panel(a,y,z,d['temp'],'Chip and pack   /   vertical section',crop,'YZ')
    edges(a,y,d['material'])
    for name,u,v in [('RK',-5,62),('Pack',0,29),('SSD',-26,56)]:
        a.text(u,v,name,fontsize=8,ha='center',va='center',bbox=dict(fc='white',alpha=.8,ec='none',pad=.6))
    for ax,v,mask,field,limits,title in [
        (b,y,d['material']==AIR,d['vin'],crop,'Sealed air'),
        (c,x if tag.startswith('side') else y,d['ext']==OUT,d['vout'],(-300,280,-110,250),'External air')]:
        u,w=field
        speed=np.hypot(u,w)
        panel(ax,v,z,np.where(mask,speed,np.nan),title+'   /   arrows show direction',limits,
              'XZ' if v is x else 'YZ',True)
        X,Z=np.meshgrid((v[:-1]+v[1:])/2,(z[:-1]+z[1:])/2,indexing='ij')
        show=mask&(speed>1e-6)&(X>limits[0])&(X<limits[1])&(Z>limits[2])&(Z<limits[3])
        # Thin dense arrows on the stretched grid without altering the underlying field.
        cells=np.stack((X[show],Z[show]),1)//(7 if ax is b else 24)
        take=np.unique(cells,axis=0,return_index=True)[1]
        ax.quiver(*[q[show][take] for q in (X,Z,u/speed.clip(1e-12),w/speed.clip(1e-12))],
                  color='white',pivot='mid',scale=41 if ax is b else 32,width=.0034)
    panel(h,x,y,d['roof'],'Top surface'+('   /   shade fitted' if tag.startswith('canopy') else '   /   front at bottom'),
          (-108,108,-130,80),'XY')
    fig.savefig('images/'+tag+'.webp',dpi=105,pil_kwargs={'quality':82})
    plt.close(fig)
if __name__=='__main__':
    Path('images').mkdir(exist_ok=True)
    for f in sorted(Path('work').glob('*.npz')):
        with np.load(f) as d:
            if d['ok']:plot(f.stem,d,[8.4,12.1,16.6][int(f.stem[-1])])
