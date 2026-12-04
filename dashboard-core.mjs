// Analysis transforms leave source tracking and marking data unchanged.
export const teamOf = id => id?.startsWith('A') || id === 'GK A' ? 'A' : id?.startsWith('B') || id === 'GK B' ? 'B' : 'R';
export const eventFrame = e => e.frame ?? e.start ?? 0;
export const eventPlayers = e => [e.from_player, e.to_player, e.player, ...(e.players || [])].filter(Boolean);
export function rangeFor(d, f = {}) {
  const start = Math.max(0, Math.min(d.frames - 1, Math.round((Number(f.start) || 0) * d.fps)));
  const requested = Number.isFinite(Number(f.end)) && f.end !== '' ? Math.round(Number(f.end) * d.fps) : d.frames;
  return { start, end: Math.max(start + 1, Math.min(d.frames, requested)) };
}
export function matchesPlayer(id, f) {
  return id !== 'REF' && (!f.team || teamOf(id) === f.team) && (!f.player || id === f.player)
    && (!f.position || (f.position === 'keeper' ? id.startsWith('GK') : !id.startsWith('GK')));
}
export function filterMatch(d, filter = {}) {
  const {start, end} = rangeFor(d, filter), fps = d.fps, step = d.step || 3;
  const entries = Object.entries(d.positions).map(([k, v]) => [+k, v]).filter(([k]) => k >= start && k < end).sort((a,b)=>a[0]-b[0]);
  const positions = Object.fromEntries(entries.map(([k, rows])=>[k,rows.filter(r=>matchesPlayer(r[0],filter))]));
  const ids = [...new Set(entries.flatMap(([,rows])=>rows.map(r=>r[0])).filter(id=>matchesPlayer(id,filter)))];
  const stats = Object.fromEntries(ids.map(id=>[id,{passes:0,completed:0,received:0,lost:0,won:0,touches:0,poss_s:0,km:0,tracked_s:0}]));
  const previous = {};
  const boundaries=(d.halves||[]).map(h=>h[0]);
  for (const [k, rows] of entries) for (const r of rows) {
    const s = stats[r[0]]; if (!s) continue;
    s.tracked_s += Math.min(step, end-k)/fps;
    const last = previous[r[0]];
    if (last && k-last[0] <= fps && !boundaries.some(f=>f>last[0]&&f<=k)) s.km += Math.hypot(r[1]-last[1], r[2]-last[2])/1000;
    previous[r[0]] = [k,r[1],r[2]];
  }
  const events = d.events.filter(e => eventFrame(e) >= start && eventFrame(e) < end)
    .filter(e=>(!filter.team || e.team === filter.team || eventPlayers(e).some(id=>teamOf(id)===filter.team))
      && (!filter.player || eventPlayers(e).includes(filter.player))
      && (!filter.position || eventPlayers(e).some(id=>matchesPlayer(id,filter))));
  for (const e of events) {
    const a=stats[e.from_player], b=stats[e.to_player];
    if (e.type === 'pass' || e.type === 'intercepted') {
      if(a){a.passes++;if(e.type==='pass')a.completed++;else a.lost++;}
      if(b){if(e.type==='pass')b.received++;else b.won++;}
    }
  }
  const touches = {};
  for (const [id, spans] of Object.entries(d.touches || {})) if(stats[id]) {
    touches[id] = spans.map(([a,b])=>[Math.max(a,start),Math.min(b,end)]).filter(([a,b])=>b>a);
    stats[id].touches = spans.filter(([a])=>a>=start && a<end).length;
    stats[id].poss_s = touches[id].reduce((s,[a,b])=>s+(b-a)/fps,0);
  }
  const possession=Object.fromEntries(Object.entries(d.possession).filter(([k])=>+k>=start&&+k<end));
  const share={A:0,B:0,contested:0,loose:0};Object.values(possession).forEach(t=>share[t]=(share[t]||0)+1);
  const ball=Object.fromEntries(Object.entries(d.ball).filter(([k])=>+k>=start&&+k<end));
  return {...d,contextPositions:Object.fromEntries(entries),positions,pos:Object.values(positions).map(rows=>Object.fromEntries(rows.map(r=>[r[0],r]))),stats,events,touches,possession,share,ball,
    bk:Object.keys(ball).map(Number),pk:Object.keys(possession).map(Number),range:{start,end},filter:{...filter}};
}
export function sequences(d) {
  const keys=Object.keys(d.possession).map(Number).sort((a,b)=>a-b), groups=[];let active=null;
  for(const f of keys){const team=d.possession[f];if(team!=='A'&&team!=='B'){active=null;continue;}
    const last=active;
    if(last && last.team===team && f-last.last<=(d.step||3)*2){last.last=f;last.b=Math.min(d.frames,f+(d.step||3));}
    else {active={a:f,b:Math.min(d.frames,f+(d.step||3)),last:f,team};groups.push(active);}
  }
  return groups.map(g=>{
    const ev=d.events.filter(e=>eventFrame(e)>=g.a&&eventFrame(e)<g.b);
    const recovery=d.events.find(e=>e.type==='intercepted'&&teamOf(e.to_player)===g.team&&Math.abs((e.arrive??e.frame)-g.a)<=d.fps);
    const loss=ev.find(e=>e.type==='intercepted'&&teamOf(e.from_player)===g.team);
    const passes=ev.filter(e=>e.type==='pass'&&e.team===g.team).length;
    return {...g,kind:recovery?'Recovery':loss?'Turnover':passes>=2?'Passing sequence':'Possession',passes,
      players:[...new Set(ev.flatMap(eventPlayers))],id:`${g.team}:${g.a}:${g.b}`};
  }).filter(g=>g.b-g.a>=d.fps || g.kind==='Recovery' || g.kind==='Turnover');
}
export function defendedEnd(d, team, f) {
  const halves=d.halves||[[0,d.frames]],half=halves.find(([a,b])=>f>=a&&f<b)||halves[0];
  const xs=Object.entries(d.positions).filter(([k])=>+k>=half[0]&&+k<half[1]).flatMap(([,rs])=>rs.filter(r=>r[0]===`GK ${team}`).map(r=>r[1])).sort((a,b)=>a-b);
  if(!xs.length)return null;const x=xs[Math.floor(xs.length/2)];return Math.abs(x)<d.length*.1?null:Math.sign(x);
}
export function teamShape(d, {start=0,end=d.frames,team='A',phase='all'}={}) {
  const samples=[],ends=new Map(); const pk=Object.keys(d.possession).map(Number).sort((a,b)=>a-b);let pi=0;
  for(const [key,rows] of Object.entries(d.positions).sort((a,b)=>+a[0]-+b[0])) {
    const f=+key;if(f<start||f>=end)continue;
    while(pi+1<pk.length&&pk[pi+1]<=f)pi++;
    const holder=pk.length&&pk[pi]<=f&&f-pk[pi]<=(d.step||3)*2?d.possession[pk[pi]]:null;
    if(phase!=='all' && (!['A','B'].includes(holder)||(phase==='with'?holder!==team:holder===team)))continue;
    const ps=rows.filter(r=>teamOf(r[0])===team&&!r[0].startsWith('GK'));
    if(ps.length<8)continue;
    const xs=ps.map(r=>r[1]),ys=ps.map(r=>r[2]);
    const half=(d.halves||[[0,d.frames]]).find(([a,b])=>f>=a&&f<b)||[0,d.frames];
    if(!ends.has(half[0]))ends.set(half[0],defendedEnd(d,team,f));
    const defended=ends.get(half[0]),depth=Math.max(...xs)-Math.min(...xs),width=Math.max(...ys)-Math.min(...ys);
    const back=defended===null?null:xs.sort((a,b)=>defended<0?a-b:b-a).slice(0,4);
    samples.push({frame:f,width,depth,line:back?back.reduce((s,x)=>s+(d.length/2-defended*x),0)/4:null,
      positions:ps.map(r=>({id:r[0],x:r[1],y:r[2]})),defended});
  }
  const avg=key=>{const v=samples.map(s=>s[key]).filter(x=>x!==null);return v.length?v.reduce((a,b)=>a+b,0)/v.length:null;};
  return {width:avg('width'),depth:avg('depth'),line:avg('line'),samples:samples.length,seconds:samples.length*(d.step||3)/d.fps,snapshot:samples[Math.floor(samples.length/2)]||null};
}
export function validateReview(value, d) {
  if(!value||value.version!==1||!Array.isArray(value.clips)||value.clips.length>500)throw Error('Choose a Hauk review JSON with at most 500 clips.');
  if(value.matchId!==matchId(d))throw Error('This review belongs to a different match.');
  return value.clips.map(c=>{
    if(!Number.isFinite(c.a)||!Number.isFinite(c.b)||c.a<0||c.b<=c.a||c.b>d.frames)throw Error('Review contains an invalid clip range.');
    return {id:String(c.id||`${c.a}:${c.b}`).slice(0,100),a:c.a,b:c.b,title:String(c.title||'Saved moment').slice(0,160),note:String(c.note||'').slice(0,2000)};
  });
}
export function matchId(d) {
  // Includes recording identity when available; fall back to a stable content fingerprint.
  const content=JSON.stringify([d.match_id||d.session_id||'',d.fps,d.frames,d.length,d.width,d.positions,d.ball]);
  let h=2166136261;for(let i=0;i<content.length;i++)h=Math.imul(h^content.charCodeAt(i),16777619);
  return `hauk-${(h>>>0).toString(16)}`;
}
export function escapeHtml(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
