const test = require('node:test');
const assert = require('node:assert/strict');
const {layoutMapMarkers, hitMapMarker, replayBoxesAt} = require('./map-markers.js');
const match = require('./match.json');
const boxes = require('./boxes.json').frames;
const bounds = {left: -100, right: 100, top: -100, bottom: 100};

test('separated players stay on their coordinates and offscreen players stay offscreen', () => {
  const result = layoutMapMarkers([{id:'A', x:30, y:8}, {id:'B', x:23, y:8}, {id:'C', x:120, y:5}], 2, bounds);
  assert.deepEqual(result.map(p => [p.id, p.cx, p.cy]), [['A',30,8], ['B',23,8]]);
});

test('three identical anchors remain selectable, independent of input order', () => {
  const src = ['A','B','C'].map(id => ({id, x:0, y:0}));
  const result = layoutMapMarkers(src, 2, bounds);
  assert.deepEqual(result, layoutMapMarkers([...src].reverse(), 2, bounds));
  for (const p of result) {
    assert.equal(p.x, 0); assert.equal(p.y, 0);
    assert.equal(hitMapMarker(result, p.cx, p.cy, 2), p.id);
    for (const q of result) if (q !== p) assert.ok(Math.hypot(p.cx-q.cx, p.cy-q.cy) >= 4);
  }
  assert.equal(hitMapMarker(result, 87, 67, 2), null);
});

test('every exported sample keeps each player selectable and preserves each coordinate and estimate flag', () => {
  for (const rows of Object.values(match.positions)) {
    const anchors = rows.filter(r => r[0] !== 'REF').map(([id,x,y,estimated]) => ({id,x,y,estimated}));
    const original = JSON.stringify(anchors);
    const result = layoutMapMarkers(anchors, 24/12.3, bounds);
    assert.equal(result.length, anchors.length);
    for (const p of result) {
      assert.equal(hitMapMarker(result, p.cx, p.cy, 24/12.3), p.id);
      for (const q of result) if (q !== p) assert.ok(Math.hypot(p.cx-q.cx, p.cy-q.cy) >= 48/12.3);
      assert.equal(p.estimated, anchors.find(a=>a.id===p.id).estimated);
    }
    assert.equal(JSON.stringify(anchors), original);
  }
});

test('bounds keep an edge pair readable', () => {
  for (const x of [-99,99]) for (const y of [-99,99]) {
    const [a,b] = layoutMapMarkers(['A','B'].map(id => ({id,x,y})), 2, bounds);
    assert.ok(Math.hypot(a.cx-b.cx, a.cy-b.cy) >= 4);
    for (const p of [a,b]) assert.ok(Math.abs(p.cx) <= 98 && Math.abs(p.cy) <= 98);
  }
});

test('frame 565 keeps exact estimates and restores only bracketing observed boxes', () => {
  const rows = replayBoxesAt(boxes, 565);
  for (const row of boxes[565]) assert.deepEqual(rows.find(r => r[0] === row[0]), row);
  const a = boxes[564].find(r=>r[0]==='B4'), b = boxes[566].find(r=>r[0]==='B4');
  assert.deepEqual(rows.find(r=>r[0]==='B4'), ['B4', ...[1,2,3,4].map(i=>(a[i]+b[i])/2), 0, 'interpolated']);
  assert.equal(new Set(rows.map(r=>r[0])).size, rows.length);
});

test('open-ended gaps, different IDs, estimates and gaps longer than one frame are never bridged', () => {
  const a=['A',1,2,3,4,0], b=['B',2,3,4,5,0];
  const frames = {1:[a], 3:[b], 6:[a], 8:[a.slice(0,5).concat(1)]};
  for (const f of [0,2,4,5,7,9,10]) assert.deepEqual(replayBoxesAt(frames, f), []);
});
