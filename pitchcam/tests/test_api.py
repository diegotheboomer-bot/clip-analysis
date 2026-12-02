import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from recorder import Recorder, Settings
from server import make_handler


class ApiTest(unittest.TestCase):
    def test_documented_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec = Recorder(Settings(out=Path(tmp),min_free_gb=.01),simulate=True)
            server = ThreadingHTTPServer(("127.0.0.1",0),make_handler(rec))
            threading.Thread(target=server.serve_forever,daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            with self.assertRaises(HTTPError) as denied:
                urlopen(Request(f"http://127.0.0.1:{server.server_port}/api/start",method="POST"))
            self.assertEqual(denied.exception.code,401)
            def request(path, method="GET"):
                with urlopen(Request(f"http://127.0.0.1:{server.server_port}"+path,method=method,headers={"X-Hauk-Token":rec.pairing_token})) as r:
                    return r.read()
            self.assertFalse(json.loads(request("/api/status"))["recording"])
            self.assertTrue(json.loads(request("/api/quality/standard","POST"))["ok"])
            name = json.loads(request("/api/start","POST"))["message"]
            self.assertTrue(request("/api/preview/0.jpg").startswith(b"\xff\xd8"))
            time.sleep(.4)
            self.assertTrue(json.loads(request("/api/stop","POST"))["ok"])
            request("/api/shutdown","POST")
            self.assertEqual(json.loads(request("/api/recordings"))[0]["state"],"done")
            self.assertIn(b"moof",request("/files/"+name+"/cam0.mp4"))
