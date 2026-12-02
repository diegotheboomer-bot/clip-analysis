"""Build player tiles from reviewed XYXY boxes. Frames are zero-based."""
import argparse
import json
from pathlib import Path
import random
import cv2
import numpy as np


def origins(length):
    return sorted(set([*range(0,max(1,length-1280),1024),max(0,length-1280)]))


def build(video, annotations, output, split="train", seed=0):
    rng=random.Random(seed)
    output.mkdir(parents=True,exist_ok=False)
    images=output/"images"/split;labels=output/"labels"/split
    images.mkdir(parents=True);labels.mkdir(parents=True)
    cap=cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError("Cannot open clip")
    count=0
    try:
        for record in annotations["frames"]:
            frame=int(record["frame"])
            cap.set(cv2.CAP_PROP_POS_FRAMES,frame)
            ok,image=cap.read()
            if not ok:
                raise ValueError(f"Missing frame {frame}")
            h,w=image.shape[:2]
            boxes=np.asarray(record["boxes"],dtype=float).reshape(-1,4)
            if not np.isfinite(boxes).all() or np.any(boxes[:,2:]<=boxes[:,:2]):
                raise ValueError("Boxes must be finite XYXY rectangles")
            for y in origins(h):
                for x in origins(w):
                    crop=image[y:y+1280,x:x+1280];ch,cw=crop.shape[:2]
                    lines=[]
                    for left,top,right,bottom in boxes:
                        a,b=max(x,left),max(y,top)
                        c,d=min(x+cw,right),min(y+ch,bottom)
                        if c>a and d>b and (c-a)*(d-b)>=.5*(right-left)*(bottom-top):
                            lines.append(f"0 {((a+c)/2-x)/cw:.6f} {((b+d)/2-y)/ch:.6f} {(c-a)/cw:.6f} {(d-b)/ch:.6f}")
                    if not lines and rng.random()>.15:
                        continue
                    variants={"":crop}
                    if split=="train":
                        if rng.random()<.25:
                            variants["_grey"]=cv2.cvtColor(cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR)
                        hsv=cv2.cvtColor(crop,cv2.COLOR_BGR2HSV)
                        hue=rng.uniform(-.5,.5)*180
                        hsv[:,:,0]=((hsv[:,:,0].astype(float)+hue)%180).astype(np.uint8)
                        variants["_hue"]=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)
                    name=f"{frame}_{x}_{y}"
                    for suffix,img in variants.items():
                        if not cv2.imwrite(str(images/(name+suffix+".jpg")),img):
                            raise OSError("Could not save tile")
                        (labels/(name+suffix+".txt")).write_text("\n".join(lines)+("\n" if lines else ""))
                        count+=1
        (output/"provenance.json").write_text(json.dumps({"clip":str(video),"seed":seed,
            "split":split,"frames":[r["frame"] for r in annotations["frames"]]}))
    finally:
        cap.release()
    return count


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("video",type=Path);p.add_argument("boxes",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--split",choices=["train","val"],default="train")
    a=p.parse_args()
    print(build(a.video,json.loads(a.boxes.read_text()),a.output,a.split))
