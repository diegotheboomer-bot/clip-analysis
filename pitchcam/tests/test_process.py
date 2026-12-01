import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from pitchcam.process import run


class ResumeTest(unittest.TestCase):
    def test_receipts_and_retries(self):
        old = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            self.addCleanup(os.chdir, old)
            Path("source").write_text("1")
            def flow(cfg):
                for name, source in [("first", "source"), ("second", "first")]:
                    script = Path(name + ".py")
                    if not script.exists():
                        script.write_text(f"open('{name}','w').write(open('{source}').read())")
                    yield name, [source], [], [sys.executable, "-u", str(script)], [name]
            run({}, flow)
            before = Path("second").stat().st_mtime_ns
            run({}, flow)
            self.assertEqual(before, Path("second").stat().st_mtime_ns)
            Path("source").write_text("new input")
            Path("second.py").write_text("raise SystemExit(2)")
            with self.assertRaises(ValueError):
                run({}, flow)
            Path("second.py").unlink()
            run({}, flow)
            self.assertEqual(Path("second").read_text(), "new input")
