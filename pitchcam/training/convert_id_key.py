"""Convert explicitly named pitch-metre CSV observations into a persistent key."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path


def convert(source):
    frames=defaultdict(list)
    for r in csv.DictReader(source):
        frames[int(r["frame"])].append({"id":r["person_id"],"x":float(r["x_m"]),
            "y":float(r["y_m"]),"role":r["role"]})
    return {"coordinates":"pitch_metres","frames":[{"frame":f,"players":v} for f,v in sorted(frames.items())]}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("csv",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args()
    with a.csv.open() as source:
        a.out.write_text(json.dumps(convert(source),indent=2))
