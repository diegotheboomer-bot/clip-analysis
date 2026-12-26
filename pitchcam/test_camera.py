"""Checks of the camera's button, safe switch-off and upload that need no camera: python3 test_camera.py   (about 20 seconds, needs ffmpeg)"""
import contextlib
import http.client
import json
import random
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import box
import liveserver
import remote
import upload


class FakeMatch:
    def __init__(self):
        self.on, self.saving, self.log, self.bad = False, False, [], ""

    def start(self):
        self.log.append("start")
        self.on = True
        return True, ""

    def stop(self):
        if self.on:
            self.log.append("stop")
        self.on = False

    def trouble(self):
        return self.bad


class FakePin:
    v = 0

    def read(self):
        return self.v

    def write(self, on):
        self.v = on


def rig(**k):
    b = box.Box(FakeMatch(), FakePin(), FakePin(), volts=k.get("volts", lambda: None), temperature=k.get("heat", lambda: 50), power_off=lambda: b.match.log.append("off"), clock=lambda: b.t)
    b.t = 100.0
    return b


def run(b, seconds, down=False):
    b.button.v = int(down)
    for _ in range(round(seconds * 50)):
        b.t += .02
        b.step()


def settle(b):
    for _ in range(100):
        if "off" in b.match.log:
            break
        time.sleep(.01)
    return b.match.log


class Button(unittest.TestCase):
    def press(self, b, s):
        run(b, .5), run(b, s, True), run(b, .5)

    def test_short_press_starts_and_never_stops(self):
        b = rig()
        self.press(b, .2)
        self.press(b, .2)
        self.assertEqual(b.match.log, ["start"])

    def test_two_seconds_does_nothing(self):
        b = rig()
        self.press(b, 2)
        self.assertEqual(b.match.log, [])

    def test_hold_switches_off(self):
        b = rig()
        self.press(b, 3.2)
        self.assertEqual(settle(b), ["off"])

    def test_hold_during_match_needs_five_seconds_and_saves_first(self):
        b = rig()
        self.press(b, .2), self.press(b, 4)
        self.assertEqual(b.match.log, ["start"])
        self.press(b, 5.2)
        self.assertEqual(settle(b), ["start", "stop", "off"])

    def test_loose_wire_never_switches_off(self):
        b = rig()
        run(b, 60, True)
        self.assertTrue(b.stuck)
        run(b, 1)
        self.assertEqual(b.match.log, [])

    def test_bouncing_contact(self):
        b = rig()
        for _ in range(20):
            run(b, .02, True), run(b, .02)
        self.assertEqual(b.match.log, [])


class Guard(unittest.TestCase):
    def test_too_hot(self):
        b = rig(heat=lambda: 96)
        run(b, 9)
        self.assertFalse(b.leaving)
        run(b, 7)
        self.assertEqual(settle(b), ["off"])

    def test_empty_battery_but_not_a_short_dip(self):
        v = [14.8]
        b = rig(volts=lambda: v[0])
        run(b, 20)
        v[0] = 12.0
        run(b, 4)
        v[0] = 14.8
        run(b, 60)
        self.assertFalse(b.leaving)
        v[0] = 12.5
        run(b, 60)
        self.assertEqual(settle(b), ["off"])

    def test_percent(self):
        self.assertEqual([box.percent(x) for x in (None, 11, 12.8, 14.4, 17)], [None, 0, 5, 42, 100])


class Store:
    """The website's side, with every fault we can think of."""

    def __init__(self):
        self.up, self.films, self.fail, self.calls, me = {}, {}, lambda n: None, 0, self
        self.asked, self.deleted, self.stills, self.youtube, self.live = [], False, {}, False, []

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def answer(self, code, d):
                t = json.dumps(d).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(t)))
                self.end_headers()
                self.wfile.write(t)

            def go(self):
                me.calls += 1
                body = self.rfile.read(int(self.headers["Content-Length"]))
                f = me.fail(me.calls)
                if f == "cut before":
                    return self.connection.close()
                root, *p = self.path.split("/")[1:]
                if self.headers["Authorization"] != "Bearer " + "c" * 24:
                    return self.answer(401, {})
                if root == "full":
                    if p[0] == "new":
                        d = json.loads(body)
                        p = ["new"]
                        me.asked.append((d["name"], d["file"]))
                    else:
                        p = ["/".join(p[:3])] + p[3:]
                    if me.deleted:
                        return self.answer(409, {})
                if p[0] == "live":
                    me.live.append(json.loads(body))
                    r = 200, {"skip": me.youtube}
                elif p[0] == "new":
                    i = f"{d['camera']}/{d['name']}/{d['file']}" if root == "full" else f"{random.getrandbits(128):032x}"
                    me.up[i] = {}
                    r = 200, {"id": i, "upload": "u1"}
                elif p[0] not in me.up:
                    r = 410, {}
                elif p[1] == "still":
                    me.stills[p[0]] = body
                    r = 200, {}
                elif p[2] == "done":
                    me.films[p[0]] = b"".join(me.up[p[0]][k["partNumber"]] for k in json.loads(body)["parts"])
                    r = 200, {"size": len(me.films[p[0]])}
                else:
                    me.up[p[0]][int(p[2])] = body
                    r = 200, {"etag": "e" + p[2]}
                if f == "cut after":
                    return self.connection.close()
                self.answer(*((f, {}) if isinstance(f, int) else r))
            do_POST = do_PUT = go
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.link = f"http://127.0.0.1:{self.srv.server_port}/#" + "c" * 24


class Website(unittest.TestCase):
    """Go live from the club website: the camera asks for orders (remote.py)."""

    def setUp(self):
        self.tmp, self.answer, self.sent = Path(tempfile.mkdtemp()), {}, []
        m = self.m = FakeMatch()
        m.box = SimpleNamespace(battery=80)
        m.state = lambda: dict(seconds=5, space=100, stream="sending", trouble="", checks=[["Picture", True, ""], ["YouTube", False, "x"]])
        m.up = SimpleNamespace(ask=self.ask)
        self.r = remote.Remote(m, self.tmp / "remote.json")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def ask(self, method, path, body, timeout):
        self.sent.append(json.loads(body))
        return self.answer

    def note(self):
        return upload.read(self.tmp / "remote.json")

    def test_start_and_stop_once(self):
        self.answer = {"id": "a", "on": True, "key": "secret-key"}
        self.r.step()
        self.assertEqual((self.m.log, self.note()["key"]), (["start"], "secret-key"))
        self.answer = {"id": "a", "on": True}
        self.r.step()
        self.r.step()
        self.assertEqual(self.m.log, ["start"])
        self.assertEqual((self.sent[-1]["id"], self.sent[-1]["done"], self.sent[-1]["recording"]), ("a", "", True))
        self.assertNotIn("secret-key", json.dumps(self.sent))
        self.answer = {"id": "a", "on": False}
        self.r.step()
        self.r.step()
        self.assertEqual(self.m.log, ["start", "stop"])
        self.assertEqual(self.sent[-1]["done"], "a")
        self.assertNotIn("key", self.note(), "the key goes when the match is over")

    def test_stopped_on_the_camera(self):
        self.answer = {"id": "a", "on": True, "key": "k"}
        self.r.step()
        self.m.stop()
        self.answer = {"id": "a", "on": True}
        self.r.step()
        self.assertEqual((self.m.log, self.sent[-1]["done"]), (["start", "stop"], "a"), "it must not start again by itself")

    def test_after_a_power_cut(self):
        self.answer = {"id": "a", "on": True, "key": "k"}
        self.r.step()
        again = remote.Remote(self.m, self.tmp / "remote.json")
        self.answer = {"id": "a", "on": True}
        again.step()
        self.assertEqual((self.m.log, self.note()["key"]), (["start"], "k"))

    def test_already_recording(self):
        self.m.on = True
        self.answer = {"id": "a", "on": True, "key": "k"}
        self.r.step()
        self.answer = {"id": "a", "on": False}
        self.r.step()
        self.assertEqual(self.m.log, [], "a match started on the camera is never stopped from the website")
        self.assertIn("already recording", self.sent[-1]["problem"])
        self.assertNotIn("key", self.note())

    def test_camera_does_not_start(self):
        self.m.start = lambda: (False, "Not enough space")
        self.answer = {"id": "a", "on": True, "key": "k"}
        self.r.step()
        self.r.step()
        self.assertEqual((self.sent[-1]["problem"], self.sent[-1]["done"]), ("Not enough space", "a"))


class Upload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.film = Path(tempfile.mkdtemp()) / "follow.mkv"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=12", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-c:v", "libx264", "-preset", "ultrafast",
                        "-b:v", "6M", "-c:a", "aac", "-shortest", str(cls.film)], check=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.film.parent)

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.piece, upload.PIECE = upload.PIECE, 700_000
        self.store, self.busy, self.box = Store(), None, self.tmp / "2026-12-24_10-00-00"
        self.box.mkdir()
        shutil.copy(self.film, self.box / "follow.mkv")
        self.u = self.fresh()
        self.assertTrue(self.u.set_cloud(self.store.link)[0])

    def tearDown(self):
        upload.PIECE = self.piece
        self.store.srv.shutdown()
        self.store.srv.server_close()
        shutil.rmtree(self.tmp)

    def fresh(self):
        """What is left after the camera was switched off and on: only the files."""
        return upload.Uploader(self.tmp, lambda: self.busy, self.tmp / "cloud.json", (.01,))

    def tries(self, most=60):
        for n in range(most):
            try:
                if self.fresh().round():
                    return n
            except Exception as e:
                self.last = e
        self.fail(f"never finished: {self.last}")

    def same(self):
        self.assertEqual(len(self.store.films), 1)
        self.assertTrue(next(iter(self.store.stills.values())).startswith(b"\xff\xd8"), "a picture for the list")
        there, here = self.tmp / "there.mp4", self.box / "match.mp4"
        there.write_bytes(next(iter(self.store.films.values())))
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(there), "-f", "null", "-"], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr), (0, ""), "the film on the website is whole")
        self.assertAlmostEqual(upload.seconds(there), upload.seconds(here), delta=.1)
        self.assertLess(there.stat().st_size, .65 * here.stat().st_size, "about half the size")
        self.assertLess(there.read_bytes().index(b"moov"), 1000, "starts to play before all of it is there")
        self.assertFalse((self.box / "web.mp4").exists(), "the copy for the website does not stay on the camera")

    def test_plain(self):
        self.assertEqual(self.tries(), 0)
        self.same()
        self.assertFalse((self.box / "follow.mkv").exists())
        n = self.store.calls
        self.tries()
        self.assertEqual(self.store.calls, n, "a match that arrived is not sent again")

    def test_every_third_call_fails(self):
        for how in ("cut before", "cut after", 503):
            self.store.fail = lambda n, how=how: how if n % 3 == 0 else None
            (self.box / "upload.json").unlink(missing_ok=True)
            self.store.films.clear()
            self.tries()
            self.same()

    def test_goes_on_where_it_was(self):
        self.store.fail = lambda n: "cut before" if n > 6 else None
        for _ in range(3):
            with self.assertRaises(Exception):
                self.fresh().round()
        self.store.fail, before = lambda n: None, self.store.calls
        self.tries()
        self.same()
        pieces = -(-len(next(iter(self.store.films.values()))) // upload.PIECE)
        self.assertEqual(self.store.calls - before, pieces - 5 + 1 + 1, "the pieces that were missing, done, and the picture")

    def test_website_forgot_it(self):
        self.store.fail = lambda n: "cut before" if n > 4 else None
        with self.assertRaises(Exception):
            self.fresh().round()
        self.store.up.clear()
        self.store.fail = lambda n: None
        self.tries()
        self.same()

    def test_waits_for_the_match(self):
        self.busy = self.tmp / "2026-12-24_12-00-00"
        self.assertFalse(self.fresh().round())
        self.assertEqual(self.store.calls, 0)

    def test_match_starts_while_the_film_is_made_smaller(self):
        real = upload.smaller
        try:
            upload.smaller = lambda *a: (setattr(self, "busy", "now"), real(*a[:2], lambda: True, 300, a[4], (["-re", *a[5][0]], a[5][1])))[1]     # at playing speed, so that it is never done before the match starts
            self.assertFalse(self.fresh().round())
        finally:
            upload.smaller = real
        self.assertEqual(self.store.calls, 0)
        self.busy = None
        self.tries()
        self.same()

    def test_wrong_code_is_said_plainly(self):
        self.u.set_cloud(self.store.link[:-24] + "x" * 24)
        with self.assertRaisesRegex(RuntimeError, "does not know this camera"):
            self.fresh().round()

    def test_links(self):
        for bad in ("http://club.example/#" + "c" * 24, "https://club.example/", "https://club.example/#short", "hello"):
            self.assertFalse(self.u.set_cloud(bad)[0], bad)
        self.assertEqual((self.tmp / "cloud.json").stat().st_mode & 0o777, 0o600)

    def test_pieces_and_a_cut_off_file(self):
        """Power fails in the middle of a match: the file ends anywhere, a second one starts."""
        raw = self.film.read_bytes()
        (self.box / "follow.mkv").write_bytes(raw[:len(raw) * 2 // 3])
        for n in (2, 10):
            (self.box / f"part{n}").mkdir()
            shutil.copy(self.film, self.box / f"part{n}" / "follow.mkv")
        (self.box / "part3").mkdir()
        (self.box / "part3" / "follow.mkv").write_bytes(b"")
        self.assertTrue(upload.pack(self.box))
        self.assertAlmostEqual(upload.seconds(self.box / "match.mp4"), 8 + 12 + 12, delta=1.2)
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(self.box / "match.mp4"), "-f", "null", "-"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)

    def test_killed_while_recording(self):
        """What a real power cut leaves: a file without an end, never closed."""
        f = self.box / "follow.mkv"
        f.unlink()
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-re", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-c:v", "libx264", "-preset", "ultrafast",
                              "-g", "60", "-c:a", "aac", "-flags", "+global_header", "-f", "tee", "-map", "0:v", "-map", "1:a", f"[f=matroska:onfail=ignore]{f}"], stdin=subprocess.DEVNULL)
        time.sleep(7)
        p.kill()
        p.wait()
        self.assertTrue(upload.seconds(f) == 0 and upload.length(f) > 3, (upload.seconds(f), upload.length(f)))
        (self.box / "part2").mkdir()
        shutil.copy(self.film, self.box / "part2" / "follow.mkv")
        want = upload.length(f) + 12
        self.assertTrue(upload.pack(self.box))
        self.assertAlmostEqual(upload.seconds(self.box / "match.mp4"), want, delta=.5)

    def full_match(self):
        """Two recordings per camera, one of them after a power cut, and an empty one."""
        self.names = ["left_000.mkv", "right_000.mkv", "part2-left_000.mkv", "part2-right_000.mkv", "rig.json", "part2-rig.json"]
        for n in self.names:
            f = self.box / n.replace("part2-", "part2/")
            f.parent.mkdir(exist_ok=True)
            f.write_text('{"f": 1}') if f.suffix == ".json" else shutil.copy(self.film, f)
        raw = self.film.read_bytes()
        (self.box / "left_000.mkv").write_bytes(raw[:len(raw) * 2 // 3])
        (self.box / "right_001.mkv").write_bytes(b"")
        self.assertTrue(self.fresh().set_full(True)[0])

    def full_there(self):
        got = {k.rsplit("/", 1)[1]: v for k, v in self.store.films.items() if k.count("/") == 2}
        self.assertEqual(sorted(got), sorted(self.names))
        self.assertFalse((self.box / ".full").exists(), "nothing left behind")
        for n, b in got.items():
            src = self.box / n.replace("part2-", "part2/")
            if src.suffix == ".json":
                self.assertEqual(b, src.read_bytes())
                continue
            f = self.tmp / "got.mkv"
            f.write_bytes(b)
            times = [subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(x)], capture_output=True, text=True).stdout.split() for x in (src, f)]
            a, b = ([round(float(t.strip(",")), 2) for t in sorted(x, key=lambda t: float(t.strip(",")))] for x in times)
            self.assertEqual(a[:len(b)], b, "same picture times: the two cameras are paired by them")
            self.assertLessEqual(len(a) - len(b), 2)

    def test_full_view_is_off_by_itself(self):
        self.full_match()
        self.fresh().set_full(False)
        self.tries()
        self.assertEqual(self.store.asked, [])
        self.assertTrue(self.fresh().set_full(True)[0])
        other = self.store.link.replace("127.0.0.1", "localhost")
        self.fresh().set_cloud(other)
        self.assertFalse(self.fresh().status()["full"], "another website: ask again")
        self.fresh().set_cloud("")
        self.assertFalse(self.fresh().set_full(True)[0])

    def test_full_view(self):
        self.full_match()
        self.tries()
        self.full_there()
        self.assertTrue((self.box / "left_000.mkv").exists(), "the recording stays on the camera")
        n = self.store.calls
        self.tries()
        self.assertEqual(self.store.calls, n)

    def test_full_view_with_bad_internet(self):
        self.full_match()
        for how in ("cut before", "cut after"):
            self.store.fail = lambda n, how=how: how if n % 4 == 0 else None
            (self.box / "full.json").unlink(missing_ok=True)
            self.tries()
            self.full_there()

    def test_full_view_waits(self):
        """Not over a hotspot, and it stops when a match starts."""
        self.full_match()
        real = upload.hotspot
        try:
            upload.hotspot = lambda: True
            self.fresh().round()
            self.assertEqual(self.store.asked, [])
        finally:
            upload.hotspot = real
        u = self.fresh()
        self.store.fail = lambda n: setattr(self, "busy", "now") if self.store.asked else None
        u.round()
        self.assertEqual(len(self.store.asked), 1)
        self.busy, self.store.fail = None, lambda n: None
        self.tries()
        self.full_there()

    def test_deleted_match_is_not_sent(self):
        self.full_match()
        self.store.deleted = True
        self.tries()
        self.assertFalse([k for k in self.store.films if "/" in k])
        self.assertTrue(upload.read(self.box / "full.json")["deleted"])

    def test_deleted_on_the_phone_meanwhile(self):
        self.full_match()
        self.store.fail = lambda n: shutil.rmtree(self.box, ignore_errors=True) if self.store.asked else None
        u = self.fresh()
        u.round()
        self.assertEqual(u.err, "")

    def live(self, lost, folder=None):
        ((folder or self.box) / "live.json").write_text(json.dumps({"pictures": 9000, "not_live": lost}))

    def test_club_keeps_matches_on_youtube(self):
        self.store.youtube = True
        self.live(20)
        self.tries()
        self.assertEqual((self.store.films, len(self.store.live)), ({}, 1))
        self.assertEqual(self.store.live[0]["start"], time.mktime((2026, 12, 24, 10, 0, 0, 0, 0, -1)))
        self.assertTrue(upload.read(self.box / "upload.json")["youtube"])
        self.assertTrue((self.box / "match.mp4").exists())

    def test_youtube_missed_a_part(self):
        """Then the website gets the whole match, or nobody would have it."""
        self.store.youtube = True
        for how in ("a gap", "no note after a power cut", "a second piece that was not live"):
            for f in self.box.iterdir():
                shutil.rmtree(f) if f.is_dir() else f.unlink()
            self.store.films.clear()
            shutil.copy(self.film, self.box / "follow.mkv")
            if how != "no note after a power cut":
                self.live(400 if how == "a gap" else 0)
            if how.startswith("a second"):
                (self.box / "part2").mkdir()
                shutil.copy(self.film, self.box / "part2" / "follow.mkv")
                self.live(9000, self.box / "part2")
            self.tries()
            self.same()
        self.assertEqual(self.store.live, [])

    def test_club_keeps_matches_on_the_website(self):
        self.live(0)
        self.tries()
        self.assertEqual(len(self.store.live), 1)
        self.same()

    def test_makes_room_only_with_what_arrived(self):
        self.full_match()
        self.tries()
        new = self.tmp / "2026-12-25_10-00-00"
        new.mkdir()
        (new / "left_000.mkv").write_bytes(b"x" * 9)
        full = lambda: [f for f in self.tmp.rglob("*.mkv") if f.name.startswith(("left", "right"))]
        u = self.fresh()
        u.room = lambda: len(full()) <= 1                 # there is room once the full view of the old match is gone
        u.tidy()
        self.assertEqual(full(), [new / "left_000.mkv"])
        self.assertTrue((self.box / "match.mp4").exists())
        u.room = lambda: False
        self.busy = new
        u.tidy()
        self.assertTrue(self.box.exists(), "not during a match")
        self.busy = None
        u.tidy()
        self.assertEqual([d.name for d in u.matches()], [new.name], "a match that has not arrived stays, whatever happens")

    def test_does_not_make_room_while_the_full_view_waits(self):
        self.full_match()
        self.store.fail = lambda n: 503 if self.store.asked else None
        u = self.fresh()
        with contextlib.suppress(Exception):
            u.round()
        u.room = lambda: False
        u.tidy()
        self.assertTrue((self.box / "left_000.mkv").exists())

    def test_phone_page_gives_only_the_follow_cam(self):
        self.full_match()
        m = SimpleNamespace(a=SimpleNamespace(out=self.tmp), on=False, saving=False, dir=None)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), liveserver.handler(m))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        def get(path):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port)
            c.request("GET", path)
            r = c.getresponse()
            return r.status, r.read()
        try:
            self.assertEqual([f["name"] for f in json.loads(get("/api/matches")[1])[0]["files"]], ["follow.mkv"])
            self.assertEqual(get(f"/files/{self.box.name}/follow.mkv")[0], 200)
            for bad in ("left_000.mkv", "right_000.mkv", "rig.json", "..%2Fcloud.json", "../cloud.json"):
                self.assertEqual(get(f"/files/{self.box.name}/{bad}")[0], 404, bad)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_broken_match_does_not_hold_up_the_next(self):
        bad = self.tmp / "2026-12-23_10-00-00"
        bad.mkdir()
        (bad / "follow.mkv").write_bytes(b"not a video" * 1000)
        self.fresh().round()
        self.same()


if __name__ == "__main__":
    unittest.main()
