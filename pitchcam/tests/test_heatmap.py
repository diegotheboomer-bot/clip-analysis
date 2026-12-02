import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class HeatmapTest(unittest.TestCase):
    def test_header_only_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"positions.csv").write_text("frame,time_s,track_id,role,x_m,y_m,estimated\n")
            script = Path(__file__).resolve().parents[1]/"heatmap_data.py"
            subprocess.run([sys.executable,str(script),"positions.csv","--length","99","--width","59.2"],cwd=root,check=True)
            data = json.loads((root/"data.json").read_text())
            self.assertEqual(data["players"],[])
            self.assertIsNone(data["shape"]["team_b"]["width"])
