// Simulated Hauk Cam for the public preview: stands in for the Pi's recorder API so every control works.
// The real page is pitchcam/static/index.html, served by the Pi at http://10.42.0.1:8080.
(() => {
  const note = document.createElement('p');
  note.textContent = 'Preview with a simulated camera. On the rig, join the HaukCam Wi-Fi and open 10.42.0.1:8080.';
  note.style.cssText = 'text-align:center;color:rgba(255,255,255,.45);font:12px/1.4 system-ui,sans-serif;margin:0 0 10px';
  document.addEventListener('DOMContentLoaded', () => document.body.prepend(note));

  const stamp = () => '2026-12-01_' + new Date().toTimeString().slice(0, 8).replace(/:/g, '-');
  const M = { rec: false, t0: 0, quality: 'standard', recs: [
    { name: '2026-11-29_16-39-25', seconds: 5412, state: 'done', files: [{ name: 'cam0.mp4', mb: 5940 }, { name: 'cam1.mp4', mb: 5930 }] },
    { name: '2026-11-22_11-02-10', seconds: 5380, state: 'done', files: [{ name: 'cam0.mp4', mb: 4010 }, { name: 'cam1.mp4', mb: 4005 }] }] };
  const json = (o, code = 200) => new Response(JSON.stringify(o), { status: code, headers: { 'Content-Type': 'application/json' } });
  const realFetch = window.fetch.bind(window);
  window.fetch = async (path, opt = {}) => {
    const p = String(path), post = (opt.method || 'GET') === 'POST';
    await new Promise(r => setTimeout(r, 60));
    const el = M.rec ? Math.floor((Date.now() - M.t0) / 1000) : 0;
    if (p === '/api/status') {
      const o = { recording: M.rec, quality: M.quality, size: M.quality === 'high' ? '2304x1296' : '1920x1080', cameras: 2,
        temp: 52 + (M.rec ? Math.min(14, el / 20) : 0), warn_temp: 75, max_temp: 82, power: { undervoltage_now: false, undervoltage_since_boot: false },
        minutes_left: M.quality === 'high' ? 104 : 156, last_stop_reason: null, finalising: false };
      if (M.rec) Object.assign(o, { elapsed: el, dropped_pct: [0, 0], name: 'now' });
      return json(o);
    }
    if (p === '/api/recordings') return json(M.rec ? [{ name: stamp(), seconds: el, state: 'recording', files: [] }, ...M.recs] : M.recs);
    if (p === '/api/start' && post) { M.rec = true; M.t0 = Date.now(); return json({ ok: true, message: 'started' }); }
    if (p === '/api/stop' && post) {
      if (M.rec) M.recs.unshift({ name: stamp(), seconds: el, state: 'done', files: [{ name: 'cam0.mp4', mb: Math.round(el * 1.1) }, { name: 'cam1.mp4', mb: Math.round(el * 1.1) }] });
      M.rec = false; return json({ ok: true, message: 'stopped' });
    }
    const q = p.match(/^\/api\/quality\/(high|standard)$/);
    if (q && post) { if (M.rec) return json({ ok: false, message: 'Stop recording first' }, 409); M.quality = q[1]; return json({ ok: true, message: q[1] }); }
    if (p === '/api/shutdown' && post) return json({ ok: true });
    return realFetch(path, opt);
  };
  // Preview frames: a drifting pitch drawn on a canvas, one per camera.
  const cv = document.createElement('canvas'); cv.width = 640; cv.height = 180; const g = cv.getContext('2d');
  window.mockFrame = i => {
    const t = Date.now() / 1000;
    g.fillStyle = i ? '#1c4a2a' : '#17401f'; g.fillRect(0, 0, 640, 180);
    g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 2; g.strokeRect(i ? -4 : 30, 18, 610, 144);
    g.beginPath(); g.arc(i ? 36 : 640, 90, 36, 0, 7); g.stroke();
    for (let k = 0; k < 11; k++) {
      const x = 40 + ((k * 53 + t * (8 + k)) % 560), y = 30 + ((k * 37 + Math.sin(t + k) * 14 + 100) % 120);
      g.fillStyle = k % 2 ? '#f2f2f2' : '#111'; g.beginPath(); g.arc(x, y, 5, 0, 7); g.fill();
    }
    g.fillStyle = 'rgba(255,255,255,.75)'; g.font = '12px sans-serif'; g.fillText(i ? 'RIGHT · simulated' : 'LEFT · simulated', 10, 172);
    return cv.toDataURL('image/jpeg', .7);
  };
})();
