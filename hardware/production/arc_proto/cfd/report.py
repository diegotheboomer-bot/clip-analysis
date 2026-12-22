# SPDX-License-Identifier: MIT
"""Results are simulated. Thresholds, component power and conditions are assumed."""
from mesh import *
import csv
names=['Sun','Front wind','Side wind','White shade','No sun','10 mm fins','15 mm fins','Insulation']
runs=list(zip([c+'0' for c in variants]+['sun1','sun3','sun4'],names+['Sun · far refinement','Sun · local refinement','Sun · finer chip']))
loads=[8.4,12.1,16.6]
data={}
errors=[]
rows=[]
for run,name in runs:
    for i,p in enumerate(loads):
        tag=f'{run}_{i}'
        with np.load(f'work/{tag}.npz') as d:
            s=d['stats']
            a=d['parts']
            b=d['balance']
            if not d['ok']:
                errors.append(tag)
                continue
            assert np.isfinite(np.r_[s,a,b]).all()
            assert b[3]<2 and b[4]<.001 and b[5]<.03 and b[6]<1e-8
            assert abs(a.sum()-b[1])<.02*b[1] and abs(b[1]-b[0]-p)<1e-6
            assert Path('images/'+tag+'.webp').exists()
            flags=[label for val,threshold,label in zip(s[:3],[85,70,60],['RK','SSD','discharge']) if val>threshold]
            if s[2]>45: flags.append('charge')
            rows.append(['simulated',name,p,tag,*s,' '.join(flags),*a,*b])
            data[run,i]=s,a,b
if errors: raise SystemExit('Unconverged simulated runs, inspect logs: '+str(errors))
with open('results.csv','w') as f:
    w=csv.writer(f,lineterminator=chr(10))
    w.writerow('status case assumed_W tag RK_max_C SSD_max_C battery_face_max_C battery_avg_C air_avg_C lid_max_C shell_max_C flags lid_W tub_W glass_W screen_W sun_W total_in_W total_out_W imbalance_pct heat_L1_rel step_K mass_max_m3s iterations'.split())
    w.writerows(rows)
out=['# ARC • simulated steady states','',
     'All outputs below are **simulated** with reduced airflow. All conditions and limits are **assumed**. No hardware test. Click a case for all four plots. [CSV](results.csv) includes full precision and residuals. [Method and caveats](README.md).','',
     '## Simulated temperatures in °C','',
     'Flags use assumed limits above 85 °C RK, 70 °C SSD, 60 °C pack discharge and 45 °C charge. Charge flags compare a recording temperature to a limit. Charging was never simulated. Reported temperatures have been rounded after flagging.','',
     'Simulated case | Assumed W | RK peak | SSD peak | Pack face peak | Pack mean | Air mean | Lid peak | Shell peak | Over limit',
     '---|---:|---:|---:|---:|---:|---:|---:|---:|---']
for _,name,p,tag,*r in rows:
    out.append(f'[{name}](images/{tag}.webp) | {p} | '+' | '.join(f'{v:.1f}' for v in r[:7])+' | '+r[7])
out+=['','## Simulated heat paths in watts','',
      'Positive values leave each body. Sun is absorbed power. Total input includes electronics and sun. Lid includes fins. Shade exchanges with the lid cancel in the total. These paths include sunlight and do not isolate chip heat.','',
      'Simulated log | Assumed W | Sun | Total in | Lid | Tub | Glass | Shade | Total out at domain | Error % | Heat residual | Step K',
      '---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:']
for run,name in runs:
    for i,p in enumerate(loads):
        s,a,b=data[run,i]
        out.append(f'[{name}](logs/{run}.log) | {p} | '+' | '.join(f'{v:.3f}' for v in [*b[:2],*a,b[2]])+f' | {b[3]:.5f} | {b[4]:.2e} | {b[5]:.4f}')
out+=['','## Simulated reduction relative to still sun in °C','',
      'Positive means cooler. Each cell gives RK / battery face. Environmental changes are separate runs, never additive.','',
      'Simulated change | Assumed 8.4 W | Assumed 12.1 W | Assumed 16.6 W','---|---:|---:|---:']
for run,name in runs[1:]:
    line=[name]
    for i in range(3):
        v=data['sun0',i][0]-data[run,i][0]
        if run=='sun1':assert abs(v[0])<2
        if run=='sun4':assert abs(data['sun3',i][0][0]-data[run,i][0][0])<2
        line.append(f'{v[0]:+.2f} / {v[2]:+.2f}')
    out.append(' | '.join(line))
Path('RESULTS.md').write_text('\n'.join(out)+'\n')
print('simulated',len(rows),'accepted. Worst percent imbalance',max(v[2][3] for v in data.values()))
# Local viewer with no external dependencies.
page="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARC · simulated heat and air</title>
<style>
body{max-width:1060px;margin:auto;padding:3vw;background:#f5f6f7;color:#18202a;font:16px/1.45 system-ui}
small{font-weight:bold;letter-spacing:.1em}h1{margin:.25em 0;letter-spacing:-.04em}
select{font:inherit;padding:.6em;border:1px solid #ccc;border-radius:9px;color:inherit;background:white;max-width:100%}
img{width:100%;margin:1em 0}article{display:flex;flex-wrap:wrap;gap:12px 24px;margin-top:1.2em}
b{display:block;font-size:1.3em}strong{color:#bb3400}a{color:inherit}p{max-width:70ch}
</style>
<small>HAUK / ARC &nbsp; • &nbsp; SIMULATED</small>
<h1>Heat and airflow</h1>
<p>Steady state at an assumed 40 °C. Reduced airflow model. No hardware measurements.
Select an assumed load and environment to compare simulated temperatures and heat paths.</p>
<select id="case" aria-label="Scenario"></select>
<select id="load" aria-label="Assumed power"><option>8.4 W</option><option selected>12.1 W</option><option>16.6 W</option></select>
<article></article>
<p id="alert"></p>
<a id="link"><img alt="Simulated vertical temperatures, internal and external velocity and top surface"></a>
<p id="energy"></p>
<p>Positive heat flows leave the surface and include absorbed sun. Velocity scales vary. Arrows show direction only.
<a id="log">Solver log</a> · <a href="results.csv">All simulated values</a> · <a href="README.md">Assumptions</a></p>
<script>
const rows=DATA, get=id=>document.getElementById(id), scenario=get('case'), load=get('load')
rows.filter((_,i)=>i%3===0).forEach(r=>scenario.add(new Option(r[1])))
function update(){
 const r=rows[3*scenario.selectedIndex+load.selectedIndex], tag=r[3]
 document.querySelector('article').innerHTML=['RK peak','SSD peak','Pack face','Pack mean','Air mean','Lid peak','Shell peak'].map((s,i)=>'<div>'+s+'<b>'+r[4+i].toFixed(1)+' °C</b></div>').join('')
 get('alert').innerHTML='<strong>Above assumed limits</strong> &nbsp; '+(r[11]||'None')+'. Charging is excluded from the simulation.'
 get('link').href=document.querySelector('img').src='images/'+tag+'.webp'
 get('log').href='logs/'+tag.split('_')[0]+'.log'
 get('energy').textContent=['Lid','Tub','Windows','Shade','Absorbed sun','Total input','Total out'].map((s,i)=>s+' '+r[i+12].toFixed(2)+' W').join('  ·  ')
}
scenario.onchange=load.onchange=update
update()
</script></html>"""
Path('index.html').write_text(page.replace('DATA',json.dumps(rows)))
