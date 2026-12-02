"""Run one local ONNX analysis on sampled frames and stream JSON results."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
import onnxruntime as ort


def run(video, manifest, output):
    spec = json.loads(manifest.read_text())
    model = manifest.parent / spec["model"]
    session = ort.InferenceSession(str(model),providers=[
        p for p in ("CUDAExecutionProvider","CPUExecutionProvider") if p in ort.get_available_providers()])
    inp, = session.get_inputs()
    size = spec["size"]
    every = spec["every"]
    if len(size)!=2 or min(size)<1 or not isinstance(every,int) or every<1:
        raise ValueError("Expected positive [width,height] and frame interval")
    tmp = output.with_suffix(".tmp")
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError(f"Cannot open {video}")
    try:
        with tmp.open("w") as out:
            n = 0
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                if n % every == 0:
                    rgb = cv2.resize(frame,tuple(size))[:,:,::-1]
                    tensor = np.ascontiguousarray(rgb.transpose(2,0,1)[None],dtype=np.float32)/255
                    values = session.run(None,{inp.name:tensor})
                    result = {key.name:value.tolist() for key,value in zip(session.get_outputs(),values)}
                    out.write(json.dumps({"frame":n,"outputs":result},allow_nan=False)+"\n")
                n += 1
            if n == 0:
                raise ValueError("Empty video")
        tmp.replace(output)
    finally:
        cap.release()
        tmp.unlink(missing_ok=True)


if __name__=="__main__":
    ap = argparse.ArgumentParser()
    for arg in ("video","manifest","output"):
        ap.add_argument(arg,type=Path)
    run(**vars(ap.parse_args()))
