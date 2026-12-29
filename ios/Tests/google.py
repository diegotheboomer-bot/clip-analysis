# A stand-in for Google and YouTube, for the checks: python3 google.py PORT [plain] [FOLDER]. "off" in the path of the address: that channel may not go live yet.
# With a FOLDER it also receives the live picture like YouTube does (needs ffmpeg, port PORT + 1) and keeps it there as 1.flv, 2.flv, ... GET /seen tells the checks what arrived, GET /kick cuts the line for 6 seconds.
import base64, hashlib, json, subprocess, sys, threading, time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
port, plain = int(sys.argv[1]), "plain" in sys.argv
box = Path(sys.argv[-1]) if len(sys.argv) > 2 and sys.argv[-1] != "plain" else None
seen, gone, doors, shows, wire = {}, set(), [], {}, {"n": 0, "p": None, "hold": .3}
def receive():
    box.mkdir(parents=True, exist_ok=True)
    for f in box.glob("*.flv"): f.unlink()
    while True:
        wire["n"] += 1
        wire["p"] = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-listen", "1", "-timeout", "86400", "-i", f"rtmp://127.0.0.1:{port + 1}/live2/k1", "-c", "copy", "-flush_packets", "1", str(box / f"{wire['n']}.flv")], stdin=subprocess.DEVNULL)
        wire["p"].wait(); time.sleep(wire["hold"]); wire["hold"] = .3
def size(n): f = box / f"{n}.flv" if box else None; return f.stat().st_size if f and f.exists() else 0
def club(who):      # the accounts server, for the pictures only: /club/parent and /club/coach
    boss, at = who == "coach", int(time.time() * 1000); g = lambda i, opp, days, **k: {"id": i, "opp": opp, "comp": "League", "at": at + days * 864e5, "home": True, "done": False, "live": False, "films": 0, "us": None, "them": None, "yt": None} | k
    team = {"id": "team-0001", "name": "U13 Boys", "role": "admin" if boss else "parent", "no": "", "waiting": False, "squad": [{"id": "shirt-012", "no": "12", "name": "Adam Kerr", "pos": "Defender"}], "matches": [g("m1", "Westgate Colts", 0, live=True, yt="aaaaaaaaaaa", us=2, them=1), g("m2", "Brookfield", 7), g("m3", "St. Aldric", -7, done=True, films=1, us=3, them=0)]}
    if not boss: del team["squad"]
    if boss: team |= {"parents": True, "first": True, "people": [{"id": "user-0002", "name": "Peter Kerr", "email": "peter@example.com", "role": "parent", "no": "12"}], "asks": []}
    c = {"id": "club-0001", "name": "Northvale FC", "colour": 1, "admin": boss, "teams": [team]}
    if boss: c |= {"plan": "team", "games": 10, "used": 3, "admins": [{"id": "user-0001", "name": "Alex Moreno", "email": "alex@example.com"}]}
    return {"id": "user-0001" if boss else "user-0002", "name": "Alex Moreno" if boss else "Peter Kerr", "email": "alex@example.com" if boss else "peter@example.com", "clubs": [] if who == "new" else [c]}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, d, s=200):
        b = d.encode() if isinstance(d, str) else json.dumps(d).encode() if d is not None else b""
        self.send_response(s); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def bad(self, why, s=403): self.out({"error": {"errors": [{"reason": why}]}}, s)
    def parts(self): u = urlparse(self.path); return u.path, {k: v[0] for k, v in parse_qs(u.query).items()}
    def body(self): return self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
    def me(self):
        if self.headers.get("Authorization") == "Bearer a1": return True
        self.bad("authError", 401)
    def do_GET(self):
        path, q = self.parts()
        if path.startswith("/club/") and path.endswith("/feed"):
            mine = "/x/" not in path; x = lambda i, team, club, opp, colour, live, us, them, m: {"id": i, "team": "team-000" + team, "teamName": "U13 Boys" if team == "1" else "First team", "club": club, "opp": opp, "colour": colour, "at": time.time() * 1000 - (0 if live else 3 * 864e5), "home": True, "live": live, "done": not live, "mine": m, "open": True, "following": m, "us": us, "them": them, "yt": "aaaaaaaaaaa" if live else None, "films": 0 if live else 1}
            return self.out([x("m1", "1", "Northvale FC", "Westgate Colts", 1, True, 2, 1, mine), x("m9", "2", "Harbour Town", "Elm Park", 2, False, 1, 3, False)])
        if path.startswith("/club/") and path.endswith("/teams"): return self.out([{"id": "team-0002", "name": "First team", "club": "Harbour Town", "colour": 2, "following": True}])
        if path.startswith("/club/") and path.endswith("/me"): return self.out(club(path.split("/")[2]))
        if path == "/seen": return self.out({"parts": [size(n) for n in range(1, wire["n"] + 1) if size(n)], "shows": list(shows.values())})
        if path == "/kick": wire["hold"] = 6; wire["p"].kill(); return self.out({})
        if path.endswith("/auth"):
            assert q["scope"].endswith("/auth/youtube") and q["code_challenge_method"] == "S256" and q["redirect_uri"].startswith("com.googleusercontent.apps.1-test:/")
            if path.startswith("/no/"): return self.out(q["redirect_uri"] + "?" + urlencode({"error": "access_denied", "state": q["state"]}))
            seen["c1"] = q; return self.out(q["redirect_uri"] + "?" + urlencode({"code": "c1", "state": q["state"]}))
        if not self.me(): return
        if path.endswith("/yt/channels"): return self.out({"items": [] if path.startswith("/none/") else [{"id": "UCtest", "snippet": {"title": "Northvale FC", "thumbnails": {}}}]})
        if path.endswith("/yt/liveStreams"): return self.out({"items": doors})
        s = shows.get(q.get("id"))
        if path.endswith("/yt/liveBroadcasts"):
            if path.startswith("/off/"): return self.bad("liveStreamingNotEnabled")
            if s and s["status"]["lifeCycleStatus"] == "ready" and s.get("bound") and size(wire["n"]) > 50000:
                s["status"]["lifeCycleStatus"] = "live"; s["snippet"]["actualStartTime"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            return self.out({"items": [s] if s else []})
        if path.endswith("/yt/videos"): return self.out({"items": [{"id": s["id"], "snippet": {"title": s["snippet"]["title"], "categoryId": "20"}, "liveStreamingDetails": {"concurrentViewers": "4"}}] if s else []})
        self.out({}, 404)
    def do_POST(self):
        path, q = self.parts(); text = self.body()
        if "/yt/" not in path:
            f = {k: v[0] for k, v in parse_qs(text).items()}
            if path.endswith("/revoke"): gone.add(f["token"]); return self.out({})
            if f["grant_type"] == "refresh_token": return self.out({"error": "invalid_grant"}, 400) if f["refresh_token"] in gone else self.out({"access_token": "a1"})
            c = seen.pop(f["code"], None); h = f["code_verifier"] if plain else base64.urlsafe_b64encode(hashlib.sha256(f["code_verifier"].encode()).digest()).decode().rstrip("=")
            if not c or c["code_challenge"] != h or c["redirect_uri"] != f["redirect_uri"]: return self.out({"error": "invalid_grant"}, 400)
            gone.discard("r1"); return self.out({"access_token": "a1", "refresh_token": "r1", "scope": "openid" if path.startswith("/untick/") else c["scope"]})
        if not self.me(): return
        if path.startswith("/off/"): return self.bad("liveStreamingNotEnabled")
        if path.endswith("/liveStreams"):
            d = json.loads(text); assert d["cdn"] == {"ingestionType": "rtmp", "frameRate": "variable", "resolution": "variable"}
            d |= {"id": "s1", "cdn": {"ingestionInfo": {"streamName": "k1", "rtmpsIngestionAddress": f"rtmp://127.0.0.1:{port + 1}/live2"}}}; doors.append(d); return self.out(d)
        if path.endswith("/liveBroadcasts"):
            d = json.loads(text); assert d["snippet"]["scheduledStartTime"].endswith("Z") and d["contentDetails"]["enableAutoStop"] is False
            d["id"] = f"v{len(shows) + 1}"; d["status"]["lifeCycleStatus"] = "created"; shows[d["id"]] = d; return self.out(d)
        s = shows.get(q.get("id"))
        if not s: return self.bad("liveBroadcastNotFound", 404)
        if path.endswith("/bind"): assert q["streamId"] == "s1"; s["bound"] = True; s["status"]["lifeCycleStatus"] = "ready"; return self.out(s)
        if path.endswith("/transition"):
            if q["broadcastStatus"] == "complete" and s["status"]["lifeCycleStatus"] != "live": return self.bad("invalidTransition")
            s["status"]["lifeCycleStatus"] = q["broadcastStatus"]; return self.out(s)
        self.out({}, 404)
    def do_PUT(self):
        d = json.loads(self.body())
        if self.me(): assert d["snippet"]["title"] and d["snippet"]["categoryId"]; shows[d["id"]]["words"] = d["snippet"]["description"]; self.out(d)
    def do_DELETE(self):
        if self.me(): shows.pop(self.parts()[1]["id"], None); self.out(None, 204)
if box: threading.Thread(target=receive, daemon=True).start()
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
