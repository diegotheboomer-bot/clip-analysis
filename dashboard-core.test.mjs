import {test} from 'node:test';
import assert from 'node:assert/strict';
import {filterMatch,rangeFor,sequences,teamShape,defendedEnd,matchId,validateReview,escapeHtml} from './dashboard-core.mjs';
function fixture(){
 const d={fps:10,frames:50,step:10,length:100,width:64,positions:{},ball:{},possession:{0:'A',10:'A',20:'B',30:'B',40:'loose'},stats:{},touches:{A1:[[0,25]]},events:[{type:'pass',frame:5,arrive:10,team:'A',from_player:'A1',to_player:'A2'},{type:'pass',frame:20,arrive:25,team:'A',from_player:'A1',to_player:'A2'}]};
 for(let f=0;f<50;f+=10){d.positions[f]=[['GK A',-45,0,0],['GK B',45,0,0],...Array.from({length:8},(_,i)=>[`A${i+1}`,-20+i*2+f/10,-14+i*4,0]),...Array.from({length:8},(_,i)=>[`B${i+1}`,20-i*2-f/10,-14+i*4,0])];d.ball[f]=[f,0];}
 return d;
}
test('range filters recompute distance, touches, possession and passes without mutating source',()=>{
 const d=fixture(),before=JSON.stringify(d),q=filterMatch(d,{start:1,end:3,team:'A',player:'A1'});
 assert.deepEqual(Object.keys(q.positions),['10','20']);assert.equal(q.stats.A1.km,.001);assert.equal(q.stats.A1.poss_s,1.5);assert.equal(q.stats.A1.passes,1);assert.equal(q.stats.A1.tracked_s,2);assert.equal(q.events.length,1);assert.equal(q.share.A,1);assert.equal(q.share.B,1);assert.deepEqual(Object.keys(q.stats),['A1']);assert.equal(JSON.stringify(d),before);
});
test('long missing spans and half boundaries never add travel distance',()=>{
 const d=fixture();d.positions={0:[['A1',0,0,0]],30:[['A1',40,0,0]]};assert.equal(filterMatch(d).stats.A1.km,0);
 d.positions={0:[['A1',0,0,0]],10:[['A1',40,0,0]]};d.halves=[[0,10],[10,50]];assert.equal(filterMatch(d).stats.A1.km,0);
});
test('keeper and outfield filters are explicit and a missing team is empty',()=>{const d=fixture();assert.deepEqual(Object.keys(filterMatch(d,{team:'A',position:'keeper'}).stats),['GK A']);assert.equal(Object.keys(filterMatch(d,{position:'outfield'}).stats).length,16);assert.equal(Object.keys(filterMatch(d,{team:'Z'}).stats).length,0);});
test('range is clamped and excludes its ending boundary',()=>{const d=fixture();assert.deepEqual(rangeFor(d,{start:-2,end:99}),{start:0,end:50});assert.equal(filterMatch(d,{start:0,end:1}).events.length,1);assert.deepEqual(Object.keys(filterMatch(d,{start:1,end:2}).positions),['10']);});
test('sequences split on unknown possession and never imply control through gaps',()=>{const d=fixture();assert.equal(sequences(d).length,2);d.possession={0:'A',10:'loose',20:'A'};assert.equal(sequences(d).length,2);d.possession={0:'A',40:'A'};assert.equal(sequences(d).length,2);});
test('team shape has known dimensions and phase-specific samples',()=>{const d=fixture(),s=teamShape(d,{team:'A',phase:'with'});assert.equal(s.width,28);assert.equal(s.depth,14);assert.equal(s.line,33.5);assert.equal(s.samples,2);assert.equal(teamShape(d,{team:'A',phase:'without'}).samples,2);assert.equal(defendedEnd(d,'A',0),-1);});
test('shape excludes sparse frames and does not invent a defended end',()=>{const d=fixture();for(const f in d.positions)d.positions[f]=d.positions[f].filter(r=>r[0]!=='GK A');assert.equal(teamShape(d,{team:'A'}).line,null);for(const f in d.positions)d.positions[f]=d.positions[f].filter(r=>r[0]!=='A8');assert.equal(teamShape(d,{team:'A'}).samples,0);});
test('keeper determines direction independently for each half',()=>{const d=fixture();d.halves=[[0,20],[20,50]];for(const f in d.positions)if(+f>=20)d.positions[f].find(r=>r[0]==='GK A')[1]=45;assert.equal(defendedEnd(d,'A',0),-1);assert.equal(defendedEnd(d,'A',25),1);});
test('review import rejects other matches, invalid bounds and huge lists',()=>{const d=fixture(),v={version:1,matchId:matchId(d),clips:[{a:0,b:10,title:'Review',note:'note'}]};assert.equal(validateReview(v,d)[0].note,'note');assert.throws(()=>validateReview({...v,matchId:'other'},d));assert.throws(()=>validateReview({...v,clips:[{a:30,b:20}]},d));assert.throws(()=>validateReview({...v,clips:[{a:0,b:100}]},d));assert.throws(()=>validateReview({...v,clips:Array(501).fill({a:0,b:10})},d));});
test('match keys differ across recordings and printable notes are escaped',()=>{const a=fixture(),b=fixture();b.positions[0][0][1]++;assert.notEqual(matchId(a),matchId(b));assert.equal(escapeHtml('<script>"&'), '&lt;script&gt;&quot;&amp;');});
