"""Go live from the club website: the camera asks every few seconds if there is an order, and says how it is.

The website cannot reach the camera at the pitch, so the camera asks. An order has an id and is carried out once. It brings the stream key of
that one match; it is kept in a file until the match is over, so that the stream goes on after a power cut. cloud/golive.js is the other side.
"""
import http.client
import json
import threading
from pathlib import Path

from upload import read, write

NOTE = Path.home() / ".hauk" / "remote.json"          # {"id", "key", "problem"}: the last order from the website


class Remote(threading.Thread):
    def __init__(self, match, note=NOTE, wait=4):
        super().__init__(daemon=True)
        self.match, self.note, self.wait = match, note, wait

    def status(self):
        m, n, s = self.match, read(self.note), self.match.state()
        over = bool(n.get("id")) and (bool(n.get("problem")) or not m.on)
        return dict(id=n.get("id", ""), done=n.get("id", "") if over and not m.saving else "", problem=n.get("problem", ""), recording=m.on, seconds=s["seconds"], space=s["space"],
                    stream=s.get("stream") or "", battery=m.box.battery if m.box else None, trouble=s["trouble"] or next((f"{a}: {t}" for a, ok, t in s["checks"] if not ok and a not in ("Internet", "YouTube")), ""))

    def step(self):
        m, d = self.match, self.status()
        if d["done"] and read(self.note).get("key"):  # the match is over: its key is of no more use
            write(self.note, {"id": d["id"], "problem": d["problem"]}, 0o600)
        r = m.up.ask("POST", "/cam/hello", json.dumps(d).encode(), 10)
        if not r.get("id"):
            return
        if r["id"] != d["id"]:
            if not r.get("on"):
                return
            if m.on or m.saving:
                write(self.note, {"id": r["id"], "problem": "The camera is already recording. Stop it on the camera's own page first."}, 0o600)
                return
            write(self.note, {"id": r["id"], "key": str(r.get("key", ""))}, 0o600)       # first the note, so that a power cut in between does not start it twice
            try:
                ok, why = m.start()
            except Exception as e:                    # a camera that does not start must not end this thread
                ok, why = False, f"The camera could not start. {e}"
            if not ok:
                write(self.note, {"id": r["id"], "problem": why}, 0o600)
        elif not r.get("on") and m.on and not read(self.note).get("problem"):
            m.stop()

    def run(self):
        pause = threading.Event()
        while True:
            wait = self.wait
            try:
                if self.match.up.cloud.exists():
                    self.step()
            except (OSError, http.client.HTTPException, ValueError, KeyError):
                wait = 2 * self.wait                  # no internet
            except Exception:                         # the website does not know us, or is older than this program
                wait = 15 * self.wait
            pause.wait(wait)
