"""Rank uncertain ball candidates without changing tracking."""
import argparse
import json
from pathlib import Path
import math


def select(detections, guesses):
    rows=[]
    for frame,candidates in detections.items():
        ranked=sorted(candidates,key=lambda d:-d[4])
        guess=guesses.get(frame,{})
        uncertain=(not ranked or ranked[0][4]<.4 or guess.get("estimated") or
                   (len(ranked)>1 and ranked[1][4]>.8*ranked[0][4] and
                    math.dist(ranked[0][:2],ranked[1][:2])>20))
        if uncertain:
            rows.append({"frame":int(frame),"guess":guess.get("ball") or (ranked[0][:2] if ranked else None)})
    return sorted(rows,key=lambda r:r["frame"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("detections",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--guesses",type=Path);p.add_argument("--fps",type=float,required=True)
    a=p.parse_args()
    a.out.write_text(json.dumps({"fps":a.fps,"frames":select(json.loads(a.detections.read_text()),
                      json.loads(a.guesses.read_text()) if a.guesses else {})}))
