// Layout uses canvas units after pitch projection, before the pan/zoom transform.
// Only badge centres move. x and y always refer to the exported pitch position.
function layoutMapMarkers(anchors, radius, bounds) {
  const diameter = 2.3 * radius;
  const markers = anchors
    .filter(p => p.x >= bounds.left && p.x <= bounds.right && p.y >= bounds.top && p.y <= bounds.bottom)
    .map(p => ({ ...p, cx: p.x, cy: p.y }))
    .sort((a, b) => a.id.localeCompare(b.id));

  function keepInside(p) {
    p.cx = Math.max(bounds.left + radius, Math.min(bounds.right - radius, p.cx));
    p.cy = Math.max(bounds.top + radius, Math.min(bounds.bottom - radius, p.cy));
  }
  markers.forEach(keepInside);
  for (let pass = 0; pass < 24; pass++) {
    let largestOverlap = 0;
    for (let i = 0; i < markers.length; i++) {
      const a = markers[i];
      for (let j = i + 1; j < markers.length; j++) {
        const b = markers[j];
        const dx = b.cx - a.cx, dy = b.cy - a.cy, d = Math.hypot(dx, dy);
        const overlap = diameter - d;
        if (overlap <= radius * .01) continue;
        // A diagonal also lets identical anchors fan apart at a viewport corner.
        const nx = d ? dx / d : Math.SQRT1_2, ny = d ? dy / d : Math.SQRT1_2;
        a.cx -= nx * overlap / 2; a.cy -= ny * overlap / 2;
        b.cx += nx * overlap / 2; b.cy += ny * overlap / 2;
        keepInside(a); keepInside(b);
        largestOverlap = Math.max(largestOverlap, overlap);
      }
    }
    if (!largestOverlap) break;
  }
  return markers;
}

function hitMapMarker(markers, x, y, radius) {
  let nearest = null, distance = radius;
  for (const p of markers) {
    const d = Math.hypot(p.cx - x, p.cy - y);
    if (d < distance) { distance = d; nearest = p.id; }
  }
  return nearest;
}

// Observed boxes in this replay are sampled every two video frames; estimated
// boxes can land on intervening frames for just one ID. Read each ID separately.
function replayBoxesAt(frames, f) {
  const exact = frames[f] || [];
  const before = frames[f - 1], after = frames[f + 1];
  if (!before || !after) return exact;
  const present = new Set(exact.map(row => row[0]));
  const next = new Map(after.map(row => [row[0], row]));
  const result = [...exact];
  for (const [id, left, top, right, bottom, estimated] of before) {
    const b = next.get(id);
    if (present.has(id) || !b || estimated || b[5]) continue;
    // The last field records display interpolation. Field 5 retains the export's
    // distinction between a supported track and an occlusion estimate.
    result.push([id, (left + b[1]) / 2, (top + b[2]) / 2, (right + b[3]) / 2,
      (bottom + b[4]) / 2, 0, "interpolated"]);
    present.add(id);
  }
  return result;
}

if (typeof module !== 'undefined') module.exports = { layoutMapMarkers, hitMapMarker, replayBoxesAt };
