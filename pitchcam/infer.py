"""Local ONNX inference for raw YOLO detection heads and end-to-end NMS exports."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

if __package__:
    from .byte_tracker import Tracker, overlap
else:
    from byte_tracker import Tracker, overlap


def letterbox(image, size):
    width, height = size
    h, w = image.shape[:2]
    scale = min(width/w, height/h)
    nw, nh = max(1, round(w*scale)), max(1, round(h*scale))
    x, y = (width-nw)//2, (height-nh)//2
    canvas = np.full((height, width, 3), 114, np.uint8)
    canvas[y:y+nh, x:x+nw] = cv2.resize(image, (nw, nh))
    return canvas, np.array([nw/w, nh/h]*2), np.array([x,y]*2)


def nms(boxes, scores, threshold=.45):
    order = np.argsort(-scores, kind="stable")
    keep = []
    while len(order):
        i = order[0]
        keep.append(i)
        order = order[1:]
        if len(order):
            order = order[overlap(boxes[i:i+1], boxes[order])[0] <= threshold]
    return np.array(keep, dtype=int)


class Detector:
    def __init__(self, model):
        self.session = ort.InferenceSession(str(model), providers=[
            p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()])
        self.input, = self.session.get_inputs()
        print(f"{Path(model).name}: {self.session.get_providers()}", flush=True)

    def predict(self, image, target, confidence, exact=False):
        _, _, h, w = self.input.shape
        size = (w if isinstance(w,int) else target[0], h if isinstance(h,int) else target[1])
        if exact and size != target:
            raise ValueError(f"Ball model requires a 1280 square input, export has {size}")
        canvas, scale, pad = letterbox(image, size)
        dtype = {"tensor(float)":np.float32, "tensor(float16)":np.float16}[self.input.type]
        tensor = np.ascontiguousarray(canvas[:,:,::-1].transpose(2,0,1)[None], dtype=dtype)/255
        data = self.session.run(None, {self.input.name:tensor})[0][0]
        if data.ndim != 2:
            raise ValueError(f"Unsupported detector head {data.shape}")
        if data.shape[1] == 6 and data.shape[0] != 5:
            boxes, scores = data[:,:4].copy(), data[:,4]
        else:
            if not 5 <= data.shape[0] <= 256:
                raise ValueError(f"Expected raw [4+classes, anchors], got {data.shape}")
            xy, wh = data[:2].T, data[2:4].T
            boxes, scores = np.concatenate((xy-wh/2, xy+wh/2),1), data[4:].max(0)
        boxes = (boxes-pad)/scale
        boxes = boxes.clip(0, [image.shape[1],image.shape[0]]*2)
        valid = (scores >= confidence) & (boxes[:,2:] > boxes[:,:2]).all(1)
        boxes, scores = boxes[valid], scores[valid]
        keep = nms(boxes, scores)
        return boxes[keep], scores[keep]


def origins(length):
    last = max(0, length-640)
    return sorted(set([*range(0,last,640), last]))


def ball_candidates(model, frame):
    boxes, scores = [], []
    for y in origins(frame.shape[0]):
        for x in origins(frame.shape[1]):
            crop = frame[y:y+640,x:x+640]
            # Pad small panoramas before the fixed 2x enlargement.
            tile = cv2.copyMakeBorder(crop,0,640-crop.shape[0],0,640-crop.shape[1],
                                      cv2.BORDER_CONSTANT,value=(114,114,114))
            det, conf = model.predict(tile,(1280,1280),.05,exact=True)
            det = det.clip(0,[crop.shape[1],crop.shape[0]]*2)
            valid = (det[:,2:] > det[:,:2]).all(1)
            boxes.extend(det[valid]+[x,y,x,y])
            scores.extend(conf[valid])
    if not scores:
        return []
    boxes, scores = np.asarray(boxes), np.asarray(scores)
    result = []
    for i in nms(boxes,scores):
        x,y,r,b = boxes[i]
        result.append([(x+r)/2,(y+b)/2,r-x,b-y,float(scores[i])])
    return result


def detect(video, player, ball=None, every=2):
    if every < 1:
        raise ValueError("every must be positive")
    people = Detector(player)
    balls = Detector(ball) if ball else None
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError(f"Cannot open {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    tracker = Tracker()
    tracks = Path(video).with_suffix(".tracks.jsonl")
    ball_path = Path(video).with_suffix(".ball.json")
    from contextlib import ExitStack
    with ExitStack() as stack:
        stack.callback(cap.release)
        out = stack.enter_context(tracks.with_suffix(".jsonl.tmp").open("w"))
        if balls:
            candidates = stack.enter_context(ball_path.with_suffix(".json.tmp").open("w"))
            candidates.write("{")
        n = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if n % every == 0:
                target = tuple(max(32, (v+31)//32*32) for v in frame.shape[:2][::-1])
                boxes, scores = people.predict(frame,target,.1)
                ids = tracker.update(n,boxes,scores)
                rows = [{"id":k,"box":box.round(1).tolist(),"conf":round(float(c),3)}
                        for k,box,c in zip(ids,boxes,scores)]
                out.write(json.dumps({"frame":n,"t":round(n/fps,3),"people":rows})+"\n")
                if balls:
                    candidates.write(("," if n else "") + json.dumps(str(n)) + ":" +
                                     json.dumps(ball_candidates(balls,frame)))
                if n % (every*50) == 0:
                    print(f"Frame {n}", flush=True)
            n += 1
        if not n:
            raise ValueError("Video contained no readable frames")
        if balls:
            candidates.write("}")
    tracks.with_suffix(".jsonl.tmp").replace(tracks)
    if balls:
        ball_path.with_suffix(".json.tmp").replace(ball_path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--player", required=True)
    ap.add_argument("--ball")
    ap.add_argument("--every",type=int,default=2)
    detect(**vars(ap.parse_args()))
