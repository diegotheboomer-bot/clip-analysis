"""Optional review flags on a calibrated ball path. Never modifies positions."""
import argparse
import csv
import json
import math
from pathlib import Path


def flags(ball, players, fps=30, max_speed=40, near_radius=3):
    if ball.get("coordinates")!="pitch_metres":
        raise ValueError("Physics checks require calibrated metre coordinates")
    if fps<=0:
        raise ValueError("FPS must be positive")
    by_frame={}
    for player in players:
        by_frame.setdefault(int(player["frame"]),[]).append(player)
    points=sorted(ball["frames"],key=lambda p:(p.get("half",1),p["frame"]))
    output=[]
    def elapsed(a,b):
        if a.get("half",1)!=b.get("half",1):
            return 0
        return (b["frame"]-a["frame"])/fps
    for i,point in enumerate(points):
        if i==0:
            continue
        a=points[i-1]
        dt=elapsed(a,point)
        if not 0<dt<=.5:
            continue
        velocity=[(point[k]-a[k])/dt for k in ("x_m","y_m")]
        speed=math.hypot(*velocity)
        reasons=[]
        if speed>max_speed:
            reasons.append("speed_above_limit")
        if i+1<len(points):
            b=points[i+1];dt2=elapsed(point,b)
            if 0<dt2<=.5:
                next_velocity=[(b[k]-point[k])/dt2 for k in ("x_m","y_m")]
                norm=speed*math.hypot(*next_velocity)
                angle=math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(velocity,next_velocity))/norm)))) if norm else 0
                nearby=any(math.hypot(float(p["x_m"])-point["x_m"],float(p["y_m"])-point["y_m"])<=near_radius
                           for p in by_frame.get(point["frame"],[]) if int(p.get("half",point.get("half",1)))==point.get("half",1))
                if angle>60 and speed>2 and not nearby:
                    reasons.append("direction_change_without_nearby_player")
                if all(p.get("z_m") is not None for p in (a,point,b)):
                    if point["z_m"]<.4 and a["z_m"]>point["z_m"] and b["z_m"]>point["z_m"]:
                        reasons.append("probable_bounce")
        if reasons:
            output.append({"frame":point["frame"],"half":point.get("half",1),"flags":reasons,
                "speed_m_s":round(speed,3),"uses_estimated_positions":any(p.get("estimated",False) for p in points[max(0,i-1):i+2])})
    return {"flags":output,"note":"Review candidates only. Missing player detections and ball projection errors can trigger flags."}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("ball",type=Path);p.add_argument("players",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--fps",type=float,required=True)
    a=p.parse_args()
    with a.players.open() as source:
        result=flags(json.loads(a.ball.read_text()),list(csv.DictReader(source)),a.fps)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False))
