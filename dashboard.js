import {filterMatch,rangeFor,sequences,teamShape,defendedEnd,matchesPlayer,matchId,validateReview,escapeHtml as esc,eventFrame,eventPlayers} from './dashboard-core.mjs';

let mounted=false, filter={start:0,end:null,team:'',player:'',position:''}, clips=[], storageKey='', id='', currentView=null;
const directionCache=new Map();
const directionAt=(team,f)=>{const half=(D.halves||[[0,D.frames]]).find(([a,b])=>f>=a&&f<b)||[0,D.frames],key=team+':'+half[0];if(!directionCache.has(key)){const end=defendedEnd(D,team,f);directionCache.set(key,end===null?null:-end);}return directionCache.get(key);};
let sequenceList=[], sequenceLimit=6, shapeTeam='A', shapePhase='all', compare=['',''], reviewReel=null;
const message = text => { document.getElementById('reviewMessage').textContent=text; };
const labelTime = f => {const s=f/D.fps;return `${Math.floor(s/60)}:${(s%60).toFixed(1).padStart(4,'0')}`;};
const rangeText = (a,b) => `${labelTime(a)}–${labelTime(b)}`;
const save = () => {try{localStorage.setItem(storageKey,JSON.stringify({version:1,matchId:id,clips}));message('Review saved on this device.');}catch{message('Device storage is full or unavailable. Export your review to keep it.');}};
const download = (name,body,type) => {const u=URL.createObjectURL(new Blob([body],{type})),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};
function mount(){
  if(mounted)return;mounted=true;id=matchId(D);storageKey=`hauk.review.${id}`;
  try{const saved=localStorage.getItem(storageKey);if(saved)clips=validateReview(JSON.parse(saved),D);}catch{}
  filter.end=D.frames/D.fps;
  const query=new URLSearchParams(location.search);
  for(const k of ['start','end'])if(query.has(k)&&Number.isFinite(+query.get(k)))filter[k]=+query.get(k);
  for(const k of ['team','player','position'])if(query.has(k))filter[k]=query.get(k);
  const {start,end}=rangeFor(D,filter);filter.start=start/D.fps;filter.end=end/D.fps;
  document.querySelector('header').insertAdjacentHTML('afterend',`<section class="panel analysis-filters" aria-label="Analysis filters">
    <div class="filter-heading"><strong>Explore this match</strong><span id="filterScope" aria-live="polite"></span><button id="resetFilters" class="quiet">Reset</button></div>
    <div class="filter-fields">
      <label>From <span class="input-unit"><input id="filterStart" type="number" min="0" step="0.1" aria-label="Range start in seconds"><small>sec</small></span></label>
      <label>To <span class="input-unit"><input id="filterEnd" type="number" min="0" step="0.1" aria-label="Range end in seconds"><small>sec</small></span></label>
      <label>Team<select id="filterTeam"><option value="">Both teams</option><option value="A">● Team A</option><option value="B">▲ Team B</option></select></label>
      <label>Position<select id="filterPosition"><option value="">All positions</option><option value="outfield">Outfield</option><option value="keeper">Goalkeepers</option></select></label>
      <label>Player<select id="filterPlayer"><option value="">All players</option></select></label>
      <div class="filter-actions"><button id="rangeNow" class="quiet">Last 10 seconds</button><button id="shareRange" class="quiet">Copy view link</button></div>
    </div><p class="filter-help">The time range applies to every chart. Team and player selections filter comparisons, passes and events. Possession and ball location keep team context.</p>
    <div id="filterError" role="status"></div></section>`);
  document.querySelector('#anSec .phead').insertAdjacentHTML('afterend',`<section class="panel sequences-panel"><div class="chd"><div><h3>Sequences</h3><p>Follow a passage of play, watch the clip, or keep it for your review.</p></div><span id="sequenceCount"></span></div><div id="sequences" class="sequence-grid"></div><button id="moreSequences" class="quiet more">Show more</button></section>`);
  document.querySelector('.angrid').insertAdjacentHTML('beforeend',`<section class="panel shape-panel"><div class="chd"><div><h3>Team shape</h3><p>Average width, depth and back-line height in the selected time range. Requires at least eight tracked outfield players per sample.</p></div></div><div class="shape-controls"><label>Team<select id="shapeTeam"><option value="A">● Team A</option><option value="B">▲ Team B</option></select></label><label>Phase<select id="shapePhase"><option value="all">All play</option><option value="with">With the ball</option><option value="without">Without the ball</option></select></label></div><div id="shapeResult"></div></section>`);
  document.querySelector('#cBars').insertAdjacentHTML('afterend',`<div class="compare-pickers"><label>Compare player<select id="compareOne"></select></label><label>With<select id="compareTwo"></select></label></div><div id="comparison" class="compare-cards"></div>`);
  document.querySelector('#replay .mapbox').insertAdjacentHTML('afterend','<div class="pitch-legend" id="pitchLegend"></div>');
  document.querySelector('#eventsSec').insertAdjacentHTML('beforebegin',`<section class="panel review-panel" id="reviewSec"><div class="phead"><h2>Coach’s review</h2><span id="reviewCount"></span></div><div class="review-actions"><button id="saveMoment" class="primary">Save current moment</button><button id="playReview" class="quiet">Play playlist</button><button id="exportReview" class="quiet">Export JSON</button><label class="quiet import-review">Import JSON<input id="importReview" type="file" accept="application/json,.json" hidden></label><button id="printReview" class="quiet">Export printable report</button></div><p class="filter-help">Saved on this device. Export the JSON to keep your notes or move them to another device.</p><div id="reviewMessage" role="status" aria-live="polite"></div><div id="reviewList"></div></section>`);
  document.querySelector('#nav').insertAdjacentHTML('beforeend','<a href="#reviewSec">☆ Coach’s review</a>');
  const side=document.querySelector('.side');side.insertAdjacentHTML('afterbegin','<button id="navToggle" class="quiet nav-toggle" aria-label="Toggle navigation" aria-expanded="false">Menu</button>');
  document.getElementById('navToggle').onclick=()=>{const on=side.classList.toggle('nav-open');document.getElementById('navToggle').setAttribute('aria-expanded',on);};
  document.querySelector('#nav').addEventListener('click',()=>{side.classList.remove('nav-open');document.getElementById('navToggle').setAttribute('aria-expanded','false');});
  const keyMap={filterStart:'start',filterEnd:'end',filterTeam:'team',filterPlayer:'player',filterPosition:'position'};
  for(const [key,value]of Object.entries(keyMap))document.getElementById(key).addEventListener('change',()=>{
    const el=document.getElementById(key),next=el.value;
    if(value==='start'||value==='end'){
      const a=value==='start'?+next:+filter.start,b=value==='end'?+next:+filter.end;
      if(!Number.isFinite(a)||!Number.isFinite(b)||a<0||b<=a||b>D.frames/D.fps+.001){document.getElementById('filterError').textContent='Choose a start before the end, within this clip.';el.value=filter[value];return;}
    }
    filter[value]=(value==='start'||value==='end')?+next:next;
    if(value==='team'||value==='position')filter.player='';sequenceLimit=6;refresh();
  });
  document.getElementById('resetFilters').onclick=()=>{filter={start:0,end:D.frames/D.fps,team:'',player:'',position:''};refresh();};
  document.getElementById('rangeNow').onclick=()=>{filter.end=Math.min(D.frames/D.fps,Math.max(1,V.currentTime));filter.start=Math.max(0,filter.end-10);refresh();};
  document.getElementById('shareRange').onclick=async()=>{const u=new URL(location.href);u.search='';for(const[k,v]of Object.entries(filter))if(v!==''&&v!==null)u.searchParams.set(k,v);u.hash='anSec';try{await navigator.clipboard.writeText(u.href);document.getElementById('filterError').textContent='View link copied.';}catch{document.getElementById('filterError').textContent=`Copy this view link: ${u.href}`;}};
  document.getElementById('shapeTeam').onchange=e=>{shapeTeam=e.target.value;renderShape();};
  document.getElementById('shapePhase').onchange=e=>{shapePhase=e.target.value;renderShape();};
  document.getElementById('moreSequences').onclick=()=>{sequenceLimit+=6;renderSequences();};
  ['compareOne','compareTwo'].forEach((key,i)=>document.getElementById(key).onchange=e=>{compare[i]=e.target.value;renderComparison(false);});
  document.getElementById('saveMoment').onclick=()=>addClip(Math.max(0,Math.round(V.currentTime*D.fps)-2*D.fps),Math.min(D.frames,Math.round(V.currentTime*D.fps)+5*D.fps),'Review moment');
  document.getElementById('playReview').onclick=()=>playRanges(clips,0,true);
  document.getElementById('exportReview').onclick=()=>download('hauk-review.json',JSON.stringify({version:1,matchId:id,clips},null,2),'application/json');
  document.getElementById('importReview').onchange=async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>2e6)throw Error('Choose a review smaller than 2 MB.');const incoming=validateReview(JSON.parse(await file.text()),D);const byId=new Map(clips.map(c=>[c.id,c]));incoming.forEach(c=>byId.set(c.id,c));if(byId.size>500)throw Error('A review can contain at most 500 clips.');clips=[...byId.values()];save();renderReview();}catch(err){message(err.message);}e.target.value='';};
  document.getElementById('printReview').onclick=exportReport;
  ['orV','orH'].forEach(key=>document.getElementById(key).addEventListener('click',renderDirections));
  V.addEventListener('timeupdate',()=>{renderDirections();if(!reviewReel)return;const r=reviewReel;if(V.currentTime*D.fps>=r.list[r.i].b){if(r.all&&r.i+1<r.list.length)playRanges(r.list,r.i+1,true);else{setPlay(false);reviewReel=null;}}});
  document.getElementById('t').addEventListener('input',()=>reviewReel=null);
  document.getElementById('reviewList').addEventListener('click',e=>{const b=e.target.closest('button[data-action]');if(!b)return;const i=+b.dataset.i;if(b.dataset.action==='play')playRanges(clips,i,false);if(b.dataset.action==='remove'){clips.splice(i,1);save();renderReview();}if(b.dataset.action==='up'&&i){[clips[i-1],clips[i]]=[clips[i],clips[i-1]];save();renderReview();}});
  document.getElementById('reviewList').addEventListener('change',e=>{const i=+e.target.dataset.i,k=e.target.dataset.field;if(!clips[i]||!['title','note'].includes(k))return;clips[i][k]=e.target.value;save();});
  document.getElementById('sequences').onclick=e=>{const b=e.target.closest('button[data-seq]');if(!b)return;const s=sequenceList[+b.dataset.seq];if(b.dataset.action==='watch')playRanges([{a:Math.max(0,s.a-2*D.fps),b:Math.min(D.frames,s.b+D.fps)}],0,false);else addClip(s.a,s.b,`${s.kind} · Team ${s.team}`);};
  document.getElementById('events').onclick=e=>{const b=e.target.closest('button[data-event]');if(!b)return;const ev=currentView.events[+b.dataset.event],a=eventFrame(ev),end=Math.max(a+D.fps,ev.arrive??ev.end??a);if(b.dataset.action==='save')addClip(Math.max(0,a-2*D.fps),Math.min(D.frames,end+D.fps),TYPE[ev.type]?.[0]||ev.type);else playRanges([{a:Math.max(0,a-2*D.fps),b:Math.min(D.frames,end+D.fps)}],0,false);};
  // Charts retain their existing click-to-watch behavior. Touch exposes the same detail on a persistent panel.
  const tipPanel=document.createElement('div');tipPanel.id='chartDetail';tipPanel.className='chart-detail';tipPanel.hidden=true;tipPanel.setAttribute('role','status');document.body.appendChild(tipPanel);
  document.querySelector('#anSec').addEventListener('pointerdown',e=>{if(e.pointerType!=='touch')return;const target=e.target.closest('g.lk,g.nd,g.br,g.zc,#flowHit,#runHit');if(!target)return;target.dispatchEvent(new MouseEvent('mousemove',{bubbles:true,clientX:e.clientX,clientY:e.clientY}));const tip=document.querySelector('.tip');if(tip?.classList.contains('show')){tipPanel.replaceChildren();const text=document.createElement('div');text.textContent=tip.innerText;const close=document.createElement('button');close.textContent='Close details';close.className='quiet';close.onclick=()=>tipPanel.hidden=true;tipPanel.append(text,close);tipPanel.hidden=false;}});
  renderReview();
}
function refresh(){
  if(!D?.positions)return;mount();
  const ids=Object.keys(D.stats).filter(p=>matchesPlayer(p,{...filter,player:''}));
  if(filter.player&&!ids.includes(filter.player))filter.player='';
  const picker=document.getElementById('filterPlayer');picker.innerHTML='<option value="">All players</option>'+ids.map(p=>`<option value="${esc(p)}">${esc(shown(p))}</option>`).join('');
  for(const[k,v]of Object.entries({filterStart:filter.start,filterEnd:filter.end,filterTeam:filter.team,filterPlayer:filter.player,filterPosition:filter.position}))document.getElementById(k).value=v;
  document.getElementById('filterStart').max=D.frames/D.fps;document.getElementById('filterEnd').max=D.frames/D.fps;
  currentView=filterMatch(D,filter);DASH_DATA=currentView;
  document.getElementById('filterError').textContent='';
  document.getElementById('filterScope').textContent=`${rangeText(currentView.range.start,currentView.range.end)} · ${filter.team?'Team '+filter.team:'Both teams'}${filter.player?' · '+shown(filter.player):''}`;
  if(filter.team){shapeTeam=filter.team;document.getElementById('shapeTeam').value=shapeTeam;}
  paintKpis();window.repaintAnalysis?.(filter.team || (filter.player ? teamOf(filter.player) : null));renderSequences();renderComparison();renderShape();renderEvents();renderDirections();if(selected)profile(selected);
}
function paintKpis(){
  const q=currentView,s=q.share,n=(s.A||0)+(s.B||0),tot=Object.values(s).reduce((a,b)=>a+b,0);
  for(const t of ['A','B']){
    document.getElementById('k'+t).textContent=n?`${Math.round(100*(s[t]||0)/n)}%`:'—';
    const players=Object.keys(q.stats).filter(p=>teamOf(p)===t),sum=k=>players.reduce((a,p)=>a+q.stats[p][k],0),p=sum('passes'),c=sum('completed');
    document.getElementById('kP'+t).textContent=c;document.getElementById('kP'+t+'s').textContent=p?`of ${p} · ${Math.round(100*c/p)}%`:'none tried';
    document.getElementById('kI'+t).textContent=q.events.filter(e=>e.type==='intercepted'&&teamOf(e.to_player)===t).length;
    document.getElementById('kD'+t).textContent=Math.round(sum('km')*1000);document.getElementById('kD'+t+'s').textContent='m';
  }
  document.getElementById('pbar').innerHTML=['A','contested','loose','B'].map(t=>`<span style="width:${tot?100*(s[t]||0)/tot:0}%;background:var(${t==='A'?'--a':t==='B'?'--b':'--s3'})"></span>`).join('');
  const ch=q.events.filter(e=>e.type==='contested');document.getElementById('kDuel').textContent=ch.length;document.getElementById('kDuelS').textContent='in selected range';
}
function renderSequences(){
  const q=currentView;
  sequenceList=sequences(D).filter(s=>s.b>q.range.start&&s.a<q.range.end&&(!filter.team||s.team===filter.team)&&(!filter.player||s.players.includes(filter.player)))
    .map(s=>{const a=Math.max(s.a,q.range.start),b=Math.min(s.b,q.range.end);return {...s,a,b,passes:q.events.filter(e=>e.type==='pass'&&e.team===s.team&&eventFrame(e)>=a&&eventFrame(e)<b).length};}).filter(s=>s.b-s.a>=D.fps*.5);
  document.getElementById('sequenceCount').textContent=`${sequenceList.length} sequences`;
  document.getElementById('sequences').innerHTML=sequenceList.slice(0,sequenceLimit).map((s,i)=>`<article class="sequence-card"><span class="eyebrow">${s.team==='A'?'●':'▲'} Team ${s.team} · ${rangeText(s.a,s.b)}</span><h4>${esc(s.kind)}</h4><p>${s.passes} completed passes · ${((s.b-s.a)/D.fps).toFixed(1)} seconds</p><div><button data-seq="${i}" data-action="watch" class="primary">Watch sequence</button><button data-seq="${i}" data-action="save" class="quiet">☆ Save</button></div></article>`).join('')||'<p class="empty">No sequences match these filters. Widen the time range or clear the player selection.</p>';
  document.getElementById('moreSequences').hidden=sequenceList.length<=sequenceLimit;
}
function renderComparison(rebuild=true){
  const q=filterMatch(D,{...filter,player:''}),ids=Object.keys(q.stats);
  if(rebuild){compare=compare.map((p,i)=>ids.includes(p)?p:(ids[i]||''));if(compare[0]===compare[1])compare[1]=ids.find(p=>p!==compare[0])||'';
    ['compareOne','compareTwo'].forEach((key,i)=>{const el=document.getElementById(key);el.innerHTML='<option value="">Choose player</option>'+ids.map(p=>`<option value="${esc(p)}">${esc(shown(p))}</option>`).join('');el.value=compare[i];});}
  document.getElementById('comparison').innerHTML=compare.map(p=>{const s=q.stats[p];if(!s)return '<div class="empty">Choose a player to compare.</div>';const duration=(q.range.end-q.range.start)/D.fps;
    return `<article><strong>${esc(shown(p))}</strong><small>${p.startsWith('GK')?'Goalkeeper':'Outfield'} · Team ${teamOf(p)}</small><dl><div><dt>Distance</dt><dd>${Math.round(s.km*1000)} m</dd></div><div><dt>Tracked time</dt><dd>${s.tracked_s.toFixed(1)} s / ${duration.toFixed(1)} s</dd></div><div><dt>Completed passes</dt><dd>${s.completed} / ${s.passes}</dd></div><div><dt>Time on ball</dt><dd>${s.poss_s.toFixed(1)} s</dd></div></dl><button class="quiet" data-profile="${esc(p)}">Open player</button></article>`;}).join('');
  document.querySelectorAll('[data-profile]').forEach(b=>b.onclick=()=>select(b.dataset.profile,true));
}
function renderShape(){
  const q=currentView,shape=teamShape(D,{...q.range,team:shapeTeam,phase:shapePhase}),met=x=>x===null?'Unavailable':`${x.toFixed(1)} m`;
  const s=shape.snapshot, pitchHeight=336*D.width/D.length, centreY=12+pitchHeight/2;
  const svg=s?`<svg viewBox="0 0 360 ${pitchHeight+24}" role="img" aria-label="Team ${shapeTeam} shape snapshot at ${labelTime(s.frame)}"><rect x="12" y="12" width="336" height="${pitchHeight}" rx="8" fill="#09090b" stroke="#ffffff30"/><path d="M180 12V${pitchHeight+12}" stroke="#ffffff30"/><circle cx="180" cy="${centreY}" r="${9.15/D.length*336}" fill="none" stroke="#ffffff30"/>${s.positions.map(p=>{const x=12+(p.x/D.length+.5)*336,y=12+(.5-p.y/D.width)*pitchHeight;return shapeTeam==='B'?`<polygon points="${x},${y-7} ${x+7},${y+5} ${x-7},${y+5}" fill="#c8cdd5"/>`:`<circle cx="${x}" cy="${y}" r="6" fill="#f28c28"/>`;}).join('')}</svg>`:'';
  document.getElementById('shapeResult').innerHTML=`<div class="shape-metrics"><div><small>Width</small><strong>${met(shape.width)}</strong></div><div><small>Depth</small><strong>${met(shape.depth)}</strong></div><div><small>Back-line height</small><strong>${met(shape.line)}</strong></div></div>${svg}<p class="filter-help">${shape.samples?`${shape.samples} qualifying samples · about ${shape.seconds.toFixed(1)} seconds. Diagram is one sample at ${labelTime(s.frame)}; figures are averages. ${shape.line===null?'Back-line height needs a visible keeper to determine the defended end.':''}`:'Not enough tracked players in this phase. Try another phase or time range.'} Check pitch calibration and player identities before using these figures for coaching.</p>${s?'<button id="watchShape" class="quiet">Watch this shape</button>':''}`;
  if(s)document.getElementById('watchShape').onclick=()=>playRanges([{a:Math.max(0,s.frame-D.fps),b:Math.min(D.frames,s.frame+3*D.fps)}],0,false);
}
function renderDirections(){
  const f=fNow,vertical=document.getElementById('orV').getAttribute('aria-pressed')==='true',dir=t=>{const raw=directionAt(t,f),a=directionAt('A',f),d=vertical?(raw===null||a===null?null:raw*a):raw;return d===null?'direction unavailable':vertical?(d>0?'attacks ↑':'attacks ↓'):(d>0?'attacks →':'← attacks');};
  document.getElementById('mapSub').textContent=`Team A ${dir('A')} · drag to move`;
  document.getElementById('pitchLegend').textContent=`● Team A ${dir('A')} · ▲ Team B ${dir('B')}`;
}
function renderEvents(){
  const es=currentView.events;document.getElementById('evCount').textContent=`${es.length} in selected range`;
  document.getElementById('events').innerHTML=es.map((e,i)=>`<li class="reviewable-event"><button data-event="${i}" data-action="watch"><span class="tm">${labelTime(eventFrame(e))}</span><span class="ty">${esc(TYPE[e.type]?.[0]||e.type)}</span><span class="tx">${esc(evText(e))}</span></button><button class="quiet" data-event="${i}" data-action="save" aria-label="Save event at ${labelTime(eventFrame(e))}">☆</button></li>`).join('')||'<li class="empty">No events in this selection.</li>';
}
function addClip(a,b,title){
  a=Math.max(0,Math.round(a));b=Math.min(D.frames,Math.round(b));if(b<=a)return;
  if(clips.length>=500){message('This review has 500 clips. Export it before starting another review.');return;}
  if(clips.some(c=>c.a===a&&c.b===b)){message('That clip is already in your review.');return;}
  clips.push({id:crypto.randomUUID?.()||`${Date.now()}-${clips.length}`,a,b,title,note:''});save();renderReview();
}
function renderReview(){
  document.getElementById('reviewCount').textContent=`${clips.length} saved clips`;
  document.getElementById('playReview').disabled=!clips.length;
  document.getElementById('reviewList').innerHTML=clips.map((c,i)=>`<article class="review-clip"><div class="review-clip-head"><span class="eyebrow">${i+1} · ${rangeText(c.a,c.b)}</span><button class="quiet" data-action="play" data-i="${i}">Watch</button><button class="quiet" data-action="up" data-i="${i}" ${i?'':'disabled'} aria-label="Move clip ${i+1} up">↑</button><button class="quiet" data-action="remove" data-i="${i}" aria-label="Remove clip ${i+1}">Remove</button></div><label>Title<input data-i="${i}" data-field="title" maxlength="160" value="${esc(c.title)}"></label><label>Coach’s note<textarea data-i="${i}" data-field="note" maxlength="2000" placeholder="What should we discuss or practise?">${esc(c.note)}</textarea></label></article>`).join('')||'<p class="empty">Save a sequence, an event or the current moment to start your review.</p>';
}
function playRanges(list,i,all){if(!list[i])return;reel=null;reviewReel={list:list.map(c=>({...c})),i,all};seek(list[i].a);setPlay(true);document.getElementById('replay').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});}
function exportReport(){
  const q=currentView,rows=Object.entries(q.stats).map(([p,s])=>`<tr><td>${esc(shown(p))}</td><td>${Math.round(s.km*1000)} m</td><td>${s.completed}/${s.passes}</td><td>${s.tracked_s.toFixed(1)} s</td></tr>`).join('');
  const html=`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Hauk coach’s review</title><style>body{font:16px/1.5 system-ui;color:#222;max-width:900px;margin:40px auto;padding:20px}h1{border-bottom:3px solid #f28c28}table{border-collapse:collapse;width:100%}td,th{padding:9px;text-align:left;border-bottom:1px solid #ddd}article{break-inside:avoid;border-top:1px solid #ccc;padding:12px 0}p{white-space:pre-wrap}@media print{body{margin:0}}</style><h1>HAUK · Coach’s review</h1><p>Selected range ${rangeText(q.range.start,q.range.end)} · ${esc(filter.team?'Team '+filter.team:'Both teams')} ${esc(filter.player?shown(filter.player):'')}</p><p>Prototype match analysis. Check figures against the footage. Distances depend on pitch calibration and stable player identities.</p><h2>Players</h2><table><tr><th>Player</th><th>Distance</th><th>Completed passes</th><th>Tracked time</th></tr>${rows}</table><h2>Review playlist</h2>${clips.map((c,i)=>`<article><h3>${i+1}. ${esc(c.title)}</h3><small>${rangeText(c.a,c.b)}</small><p>${esc(c.note)}</p></article>`).join('')||'<p>No saved clips.</p>'}<p>Video files are available on the original match page. The JSON export contains clip timings and notes.</p></html>`;
  download('hauk-coach-review.html',html,'text/html');
}
window.haukDirection=directionAt;
const oldPlayClip=playClip;playClip=function(...args){reviewReel=null;return oldPlayClip(...args);};
window.haukProfileData=()=>currentView?filterMatch(D,{start:filter.start,end:filter.end}):null;
const oldEvents=events;events=function(){if(mounted&&currentView)renderEvents();else oldEvents();};
const oldKpis=kpis;kpis=function(){DASH_DATA=null;oldKpis();refresh();};
// Metadata updates and marking edits call kpis; both repaint the same filtered view.
if(typeof D!=='undefined'&&D?.positions)refresh();
window.haukRefresh=refresh;
