"""Reproducible position, ball and persistent identity evaluation."""
import csv
import hashlib
import json
from pathlib import Path
import statistics
import time
import numpy as np
from scipy.optimize import linear_sum_assignment


def position_score(predictions, truth, radius=2, identities=False):
    found=total=extra=switches=role_ok=0
    errors=[]
    previous={}
    for frame,targets in sorted(truth.items()):
        mine=predictions.get(frame,[])
        total+=len(targets)
        matched=0
        if targets and mine:
            distances=np.array([[np.hypot(t["x"]-p["x"],t["y"]-p["y"]) for p in mine] for t in targets])
            cost=np.where(distances<=radius,distances,1e6)
            a,b=linear_sum_assignment(cost)
            for i,j in zip(a,b):
                if distances[i,j]>radius:
                    continue
                found+=1;matched+=1;errors.append(float(distances[i,j]))
                role_ok+=targets[i].get("role")==mine[j].get("role")
                if identities:
                    key=targets[i]["id"]
                    if key in previous and previous[key]!=mine[j]["id"]:
                        switches+=1
                    previous[key]=mine[j]["id"]
        extra+=len(mine)-matched
    return {"truth":total,"found":found,"extra":extra,"role_correct":role_ok,
            "median_error_m":statistics.median(errors) if errors else None,
            "id_switches":switches if identities else None}


def convert_key(key, folder, points):
    if key.get("coordinates")=="pitch_metres":
        return {r["frame"]:r["players"] for r in key["frames"]}
    from .pitchmap import Geometry, calibrate, ROLE_NAMES
    import cv2
    if points is None:
        raise ValueError("Pixel player keys require --points")
    geo=Geometry(folder/"pano.geometry.npz")
    taps=json.loads(points.read_text())["points"]
    Hs,_,_=calibrate({k:v for k,v in taps.items() if v},geo,cv2.imread(str(folder/"pano.background.jpg")))
    result={}
    for frame in key["frames"]:
        out=[]
        for x,y,role in frame["dots"]:
            seen=geo.to_camera([(x,y)])[0]
            if seen:
                projected=[Hs[c]@np.r_[p,1] for c,p in seen]
                x,y=np.mean([p[:2]/p[2] for p in projected],axis=0)
                out.append({"x":float(x),"y":float(y),"role":ROLE_NAMES.get(role,role)})
        result[frame["frame"]]=out
    return result


def evaluate(folder, player_key=None, ball_key=None, id_key=None, points=None, min_frame=0):
    from .balltrack import track,score
    if not any((player_key,ball_key,id_key)):
        raise ValueError("Supply at least one answer key")
    if min_frame<0:
        raise ValueError("min-frame must be nonnegative")
    result={"created_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
            "min_frame":min_frame,"keys":{}}
    source_hash=hashlib.sha256()
    with (folder/"pano.positions.csv").open("rb") as source:
        for chunk in iter(lambda:source.read(1024*1024),b""):
            source_hash.update(chunk)
    result["positions_sha256"]=source_hash.hexdigest()
    predictions={}
    with (folder/"pano.positions.csv").open() as source:
        for row in csv.DictReader(source):
            predictions.setdefault(int(row["frame"]),[]).append({"id":row["track_id"],
                "x":float(row["x_m"]),"y":float(row["y_m"]),"role":row["role"]})
    for label,path in (("players",player_key),("identities",id_key)):
        if path:
            key=json.loads(path.read_text())
            truth=convert_key(key,folder,points)
            truth={f:v for f,v in truth.items() if f>=min_frame}
            result[label]=position_score(predictions,truth,identities=label=="identities")
            result["keys"][label]=hashlib.sha256(path.read_bytes()).hexdigest()
    if ball_key:
        data=json.loads(ball_key.read_text())
        key={r["frame"]:r["ball"] for r in data["frames"] if r["frame"]>=min_frame}
        dets=json.loads((folder/"pano.ball.json").read_text())
        path=track(dets)
        result["ball"]=score(path,{str(k):dets.get(str(k),[]) for k in key},key)
        result["keys"]["ball"]=hashlib.sha256(ball_key.read_bytes()).hexdigest()
    runs=folder/"evaluations"
    runs.mkdir(exist_ok=True)
    out=runs/(time.strftime("%Y%m%dT%H%M%S")+"-"+str(time.time_ns())+".json")
    out.write_text(json.dumps(result,indent=2,allow_nan=False))
    print("Metric                         Value")
    for section,values in result.items():
        if section not in ("players","identities","ball"):
            continue
        for key,value in values.items():
            print(f"{section+'.'+key:30} {value}")
    print("Saved",out)
    return result
