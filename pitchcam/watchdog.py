"""Independent systemd timer checks that the recorder API responds."""
from urllib.request import urlopen
import json
import subprocess

try:
    with urlopen("http://127.0.0.1:8080/api/status",timeout=8) as response:
        assert "recording" in json.load(response)
except Exception:
    subprocess.run(["systemctl","restart","pitchcam.service"],check=True)
