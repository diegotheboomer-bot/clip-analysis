# Smooth follow-cam for a panorama clip: pan + zoom following the ball, solved as one smooth path over the whole clip.
#   python3 smoothcam.py PANO.mp4 ball.json players.json OUTDIR
# Writes OUTDIR/follow.mp4 (1920x1080) and OUTDIR/overview.mp4 (whole panorama with the crop drawn), plus path.json.
import os, sys, json, subprocess
import numpy as np, cv2
from scipy.sparse import diags, eye
from scipy.sparse.linalg import spsolve
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import balltrack

OW, OH = 1920, 1080
ZMIN, ZMAX = 0.26, 0.55      # crop width as a share of the panorama width: closest / widest
CTX = 0.10                   # players within this share of the width around the ball decide the zoom
SPEED_WIDE = 900.0           # px/s of ball speed that pushes the zoom fully out (fast play = see more)
LAM_V, LAM_A = 4.0, 6000.0   # path smoothing: weight on speed and on change of speed (acceleration) per frame
KEEP = 0.30                  # ball must stay within this share of the crop width from the centre (else path is pulled)

def smooth_path(target, weight, lam_v, lam_a):
    """Minimise sum w*(x-t)^2 + lam_v*|dx|^2 + lam_a*|d2x|^2 (one sparse solve): smooth like a camera operator."""
    n = len(target)
    D1 = diags([-1, 1], [0, 1], shape=(n - 1, n)); D2 = diags([1, -2, 1], [0, 1, 2], shape=(n - 2, n))
    A = diags(weight) + lam_v * (D1.T @ D1) + lam_a * (D2.T @ D2)
    return spsolve(A.tocsc(), weight * target)

def fill(v, known):
    idx = np.where(known)[0]
    return np.interp(np.arange(len(v)), idx, v[idx]) if len(idx) else v

def main():
    pano, ballf, plf, out = sys.argv[1:5]
    cap = cv2.VideoCapture(pano); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    PW, PH = int(cap.get(3)), int(cap.get(4)); n = int(cap.get(7))
    ball = balltrack.track(json.load(open(ballf)))
    pl = {int(k): np.array(v) for k, v in json.load(open(plf)).items()}
    bx, by, known = np.zeros(n), np.zeros(n), np.zeros(n, bool)
    for f, (x, y, c, est) in ball.items():
        if f < n: bx[f], by[f], known[f] = x, y, True
    print('ball found on %d of %d scanned frames' % (sum(1 for f in ball if not ball[f][3]), len(json.load(open(ballf)))))
    # where the ball is unknown: middle of the players (weak pull), ball position filled in between sightings
    feet = {f: np.c_[(b[:, 0] + b[:, 2]) / 2, b[:, 3]] for f, b in pl.items() if len(b)}
    pf = sorted(feet)
    tx, ty = fill(bx, known), fill(by, known)
    w = np.where(known, 1.0, 0.0)
    if not known.any():
        tx = np.array([np.median(feet[min(pf, key=lambda g: abs(g - f))][:, 0]) for f in range(n)]); ty[:] = PH * 0.65; w[:] = 0.3
    # zoom target: fit players near the ball; widen when the ball moves fast
    spd = np.abs(np.gradient(cv2.GaussianBlur(tx.reshape(1, -1), (0, 0), 3).ravel())) * fps
    zw = np.zeros(n)
    for f in range(n):
        p = feet[min(pf, key=lambda g: abs(g - f))]
        near = p[np.abs(p[:, 0] - tx[f]) < CTX * PW]
        span = (np.ptp(near[:, 0]) * 1.6) if len(near) >= 2 else 0
        zw[f] = np.clip(max(span, ZMIN * PW) + (ZMAX - ZMIN) * PW * min(spd[f] / SPEED_WIDE, 1), ZMIN * PW, ZMAX * PW)
    # solve smooth paths; then pull harder wherever the ball would leave the safe middle of the crop, and re-solve
    cw = smooth_path(zw, np.ones(n), 40, 60000)
    cx = smooth_path(tx, w + 1e-3, LAM_V, LAM_A)
    for _ in range(6):
        off = np.abs(cx - tx) / cw
        bad = known & (off > KEEP)
        if not bad.any(): break
        w = np.where(bad, w * 4, w); cx = smooth_path(tx, w + 1e-3, LAM_V, LAM_A)
    ch = np.minimum(cw * OH / OW, PH); cw = ch * OW / OH
    cy = smooth_path(np.clip(ty, 0, PH), w + 1e-3, LAM_V * 4, LAM_A * 4) + 0.04 * ch   # ball a bit above centre: less sky, more pitch
    cx = np.clip(cx, cw / 2, PW - cw / 2); cy = np.clip(cy, ch / 2, PH - ch / 2)
    print('crop width %d-%d px; ball outside middle 60%% on %d frames' % (cw.min(), cw.max(), int((known & (np.abs(cx - tx) / cw > KEEP)).sum())))
    json.dump([[round(a, 2), round(b, 2), round(c, 2)] for a, b, c in zip(cx, cy, cw)], open(out + '/path.json', 'w'))
    VW = 1920; VH = round(PH * VW / PW / 2) * 2; s = VW / PW
    enc = lambda fn, w_, h_: subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w_}x{h_}', '-r', str(fps), '-i', '-',
        '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', fn], stdin=subprocess.PIPE)
    e1, e2 = enc(out + '/follow.mp4', OW, OH), enc(out + '/overview.mp4', VW, VH)
    for f in range(n):
        ok, img = cap.read()
        if not ok: break
        w_, h_ = cw[f], ch[f]; x0, y0 = cx[f] - w_ / 2, cy[f] - h_ / 2
        k = OW / w_
        M = np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]])     # sub-pixel crop: no stepping when the camera moves slowly
        e1.stdin.write(cv2.warpAffine(img, M, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).tobytes())
        ov = cv2.resize(img, (VW, VH), interpolation=cv2.INTER_AREA)
        dim = (ov * 0.55).astype(np.uint8)
        a, b, c, d = int(round(x0 * s)), int(round(y0 * s)), int(round((x0 + w_) * s)), int(round((y0 + h_) * s))
        dim[b:d, a:c] = ov[b:d, a:c]
        q = lambda v: int(round(v * s * 16))                    # sub-pixel rectangle (shift=4) so the box glides
        cv2.rectangle(dim, (q(x0), q(y0)), (q(x0 + w_), q(y0 + h_)), (40, 140, 242), 3, cv2.LINE_AA, 4)
        e2.stdin.write(dim.tobytes())
    for e in (e1, e2): e.stdin.close(); e.wait()
    print('done', f + 1)

main()
