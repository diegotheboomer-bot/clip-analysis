"""Descriptive match statistics from calibrated positions, with provenance."""
import csv
import html
import json
import math
from collections import defaultdict
from pathlib import Path
import statistics


def metric(value, estimated=False):
    return {"value":value,"uses_estimated_positions":bool(estimated)}


def read_positions(folder):
    session=json.loads((folder/"session.json").read_text())
    details=session.get("match",{})
    rows=[]
    for raw in csv.DictReader((folder/"pano.positions.csv").open()):
        row=dict(raw)
        for key in ("time_s","x_m","y_m"):
            row[key]=float(row[key])
            if not math.isfinite(row[key]):
                raise ValueError(f"Nonfinite {key}")
        row["frame"]=int(row["frame"])
        row["estimated"]=bool(int(row["estimated"]))
        row["half"]=int(row.get("half") or details.get("half",1))
        rows.append(row)
    if not details.get("length") or not details.get("width"):
        raise ValueError("session.json needs match.length and match.width in metres")
    return rows,details


def build(rows, details, ball=None):
    players=defaultdict(list)
    snapshots=defaultdict(list)
    for r in rows:
        players[(r["half"],r["track_id"])].append(r)
        snapshots[(r["half"],r["frame"])].append(r)
    result={"pitch":{"length":details["length"],"width":details["width"]},"players":[],
            "shape":[],"ball_proximity":[],"methods":{
                "max_gap_s":1,"sprint_threshold_m_s":6,"high_intensity_threshold_m_s":4,
                "sprint_definition":"Contiguous sampled speed intervals above 6 m/s",
                "ball_proximity":"Within 2 metres; proximity does not establish possession"}}
    for (half,tid),points in sorted(players.items()):
        points.sort(key=lambda r:r["time_s"])
        distance=high=top=0.
        sprints=0
        sprint=False
        estimated=False
        seconds=0.
        for a,b in zip(points,points[1:]):
            dt=b["time_s"]-a["time_s"]
            if not 0<dt<=1:
                sprint=False
                continue
            d=math.hypot(b["x_m"]-a["x_m"],b["y_m"]-a["y_m"])
            v=d/dt
            estimated |= a["estimated"] or b["estimated"]
            distance+=d
            top=max(top,v)
            high+=d if v>4 else 0
            seconds+=dt if v>4 else 0
            if v>6 and not sprint:
                sprints+=1
            sprint=v>6
        result["players"].append({"half":half,"id":tid,"role":points[0]["role"],
          **{k:metric(round(v,3),estimated) for k,v in {
              "distance_m":distance,"top_speed_m_s":top,"sprints":sprints,
              "high_intensity_m":high,"high_intensity_s":seconds}.items()}})
    for half in sorted({r["half"] for r in rows}):
        for suffix in ("A","B"):
            keepers=[r for r in rows if r["half"]==half and r["role"]=="Keeper "+suffix]
            defend=statistics.median(r["x_m"] for r in keepers) if keepers else None
            sign=None if defend is None or abs(defend)<details["length"]*.1 else (1 if defend>0 else -1)
            widths=[];depths=[];lines=[];estimated=any(r["estimated"] for r in keepers)
            for (h,_),frame in snapshots.items():
                team=[r for r in frame if r["role"]=="Team "+suffix]
                if h!=half or len(team)<2:
                    continue
                xs=[r["x_m"] for r in team];ys=[r["y_m"] for r in team]
                widths.append(max(ys)-min(ys));depths.append(max(xs)-min(xs))
                if sign:
                    back=sorted(xs,reverse=sign>0)[:min(4,len(xs))]
                    lines.append(details["length"]/2-sign*statistics.mean(back))
                estimated |= any(r["estimated"] for r in team)
            avg=lambda xs: round(statistics.mean(xs),3) if xs else None
            result["shape"].append({"half":half,"team":suffix,"defends":sign,
                "width_m":metric(avg(widths),estimated),"depth_m":metric(avg(depths),estimated),
                "line_height_m":metric(avg(lines),estimated),"samples":len(widths)})
    if ball is not None:
        if ball.get("coordinates")!="pitch_metres":
            result["ball_note"]="Pixel ball paths require verified ground-plane projection before proximity statistics."
        else:
            counts=defaultdict(lambda:[0,0,False])
            for point in ball["frames"]:
                frame=snapshots.get((int(point.get("half",details.get("half",1))),point["frame"]),[])
                if point.get("airborne") or point.get("x_m") is None:
                    continue
                for r in frame:
                    key=(r["half"],r["track_id"])
                    counts[key][1]+=1
                    counts[key][0]+=math.hypot(r["x_m"]-point["x_m"],r["y_m"]-point["y_m"])<=2
                    counts[key][2]|=r["estimated"] or point.get("estimated",False)
            result["ball_proximity"]=[{"half":h,"id":tid,"near_samples":metric(c[0],c[2]),
                                      "observed_samples":c[1]} for (h,tid),c in counts.items()]
    else:
        result["ball_note"]="No calibrated ball path supplied"
    return result


def write_report(folder):
    rows,details=read_positions(folder)
    path=folder/"pano.ball-path.json"
    data=build(rows,details,json.loads(path.read_text()) if path.exists() else None)
    (folder/"report.json").write_text(json.dumps(data,indent=2,allow_nan=False))
    def table(records):
        if not records:
            return "<p>No data available</p>"
        keys=list(records[0])
        def cell(v):
            if isinstance(v,dict) and "value" in v:
                return html.escape(str(v["value"]))+(" *" if v["uses_estimated_positions"] else "")
            return html.escape(str(v))
        return "<div class=scroll><table><tr>"+"".join("<th>"+html.escape(k.replace("_"," "))+"</th>" for k in keys)+"</tr>"+"".join("<tr>"+"".join("<td>"+cell(r[k])+"</td>" for k in keys)+"</tr>" for r in records)+"</table></div>"
    title=html.escape(details.get("team_a","Team A")+" vs "+details.get("team_b","Team B"))
    page="""<!doctype html><meta name=viewport content="width=device-width"><title>Match report</title>
<style>body{background:#101112;color:#eee;font:16px system-ui;margin:0;padding:clamp(16px,4vw,48px)}
main{max-width:1200px;margin:auto}h1{letter-spacing:-.04em}h2{color:#f28c28}
section{background:#ffffff08;border:1px solid #ffffff20;border-radius:20px;padding:20px;margin:20px 0}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:12px;border-bottom:1px solid #333;white-space:nowrap}p{color:#bbb}</style><main>"""
    page+="<h1>"+title+"</h1><p>* Figure uses estimated positions. Speeds are sampled interval averages. All accuracy requires confirmation on real footage.</p>"
    for name,key in [("Players","players"),("Team shape","shape"),("Ball proximity","ball_proximity")]:
        page+="<section><h2>"+name+"</h2>"+table(data[key])+"</section>"
    page+="<p>"+html.escape(data.get("ball_note",""))+"</p></main>"
    (folder/"report.html").write_text(page)
    return data
