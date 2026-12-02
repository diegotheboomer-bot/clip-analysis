"""Export human-corrected detection boxes. Identity decisions remain provenance."""
import argparse
import json
from pathlib import Path
from make_player_tiles import build

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("video",type=Path)
    p.add_argument("corrections",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--identity-decisions",type=Path)
    a=p.parse_args()
    data=json.loads(a.corrections.read_text())
    frames=[r for r in data["frames"] if r.get("reviewed") is True]
    if not frames:
        p.error("No reviewed boxes. Identity swaps alone do not provide detection labels.")
    build(a.video,{"frames":frames},a.output)
    if a.identity_decisions:
        (a.output/"identity-decisions.json").write_text(a.identity_decisions.read_text())
