# A stand-in for Google and YouTube, for the checks: python3 google.py PORT. "live" in the path of the address: that channel may not go live yet.
import base64, hashlib, json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse
seen, gone, plain = {}, set(), "plain" in sys.argv
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, d, s=200):
        b = d.encode() if isinstance(d, str) else json.dumps(d).encode()
        self.send_response(s); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path.endswith("/auth"):
            assert q["scope"].endswith("/auth/youtube") and q["code_challenge_method"] == "S256" and q["redirect_uri"].startswith("com.googleusercontent.apps.1-test:/")
            if u.path.startswith("/no/"): return self.out(q["redirect_uri"] + "?" + urlencode({"error": "access_denied", "state": q["state"]}))
            seen["c1"] = q; return self.out(q["redirect_uri"] + "?" + urlencode({"code": "c1", "state": q["state"]}))
        if self.headers.get("Authorization") != "Bearer a1": return self.out({"error": {"errors": [{"reason": "authError"}]}}, 401)
        if u.path.endswith("/yt/channels"): return self.out({"items": [] if u.path.startswith("/none/") else [{"id": "UCtest", "snippet": {"title": "Northvale FC", "thumbnails": {}}}]})
        if u.path.endswith("/yt/liveBroadcasts"): return self.out({"error": {"errors": [{"reason": "liveStreamingNotEnabled"}]}}, 403) if u.path.startswith("/off/") else self.out({"items": []})
        self.out({}, 404)
    def do_POST(self):
        f = {k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode()).items()}
        if self.path.endswith("/revoke"): gone.add(f["token"]); return self.out({})
        if f["grant_type"] == "refresh_token": return self.out({"error": "invalid_grant"}, 400) if f["refresh_token"] in gone else self.out({"access_token": "a1"})
        q = seen.pop(f["code"], None); h = f["code_verifier"] if plain else base64.urlsafe_b64encode(hashlib.sha256(f["code_verifier"].encode()).digest()).decode().rstrip("=")
        if not q or q["code_challenge"] != h or q["redirect_uri"] != f["redirect_uri"]: return self.out({"error": "invalid_grant"}, 400)
        gone.discard("r1"); self.out({"access_token": "a1", "refresh_token": "r1", "scope": "openid" if self.path.startswith("/untick/") else q["scope"]})
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
