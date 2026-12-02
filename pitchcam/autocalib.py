"""Experimental full-boundary pitch proposal. Disabled unless explicitly invoked."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from .pitchmap import white_line_pixels, landmark_xy, calibrate


def propose(image, length, width, geometry=None):
    pixels=white_line_pixels(image).astype(np.float32)
    fallback={"points":{},"confidence":0.0,"manual_required":True}
    if len(pixels)<50:
        return fallback
    hull=cv2.convexHull(pixels)
    polygon=cv2.approxPolyDP(hull,.025*cv2.arcLength(hull,True),True).reshape(-1,2)
    if len(polygon)!=4 or cv2.contourArea(polygon)<image.shape[0]*image.shape[1]*.15:
        return fallback
    # Proposal assumes a complete pitch, far touchline above near touchline.
    top=polygon[np.argsort(polygon[:,1])[:2]]
    bottom=polygon[np.argsort(polygon[:,1])[2:]]
    top=top[np.argsort(top[:,0])];bottom=bottom[np.argsort(bottom[:,0])]
    names=["far_left_corner","far_right_corner","near_right_corner","near_left_corner"]
    corners=np.array([top[0],top[1],bottom[1],bottom[0]],np.float32)
    target=np.float32([landmark_xy(n,length,width) for n in names])
    H=cv2.getPerspectiveTransform(corners,target)
    points={n:p.tolist() for n,p in zip(names,corners)}
    # Four corners alone cannot disambiguate orientation or prove fixed penalty geometry.
    confidence=.6
    result={"points":points,"confidence":confidence,"manual_required":True,
            "homography":H.tolist(),"length":length,"width":width,
            "warning":"Confirm all four corners, team orientation and pitch dimensions manually"}
    if geometry is not None:
        # Keep the existing camera-aware fitter as the refinement path.
        try:
            matrices,L,W=calibrate(points,geometry,image)
            result["camera_homographies"]=[m.tolist() for m in matrices]
            result["fitted_dimensions"]=[float(L),float(W)]
        except (ValueError,SystemExit,cv2.error):
            result["refinement_failed"]=True
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("background",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--length",type=float,required=True);p.add_argument("--width",type=float,required=True)
    a=p.parse_args()
    image=cv2.imread(str(a.background))
    if image is None:
        p.error("Cannot read background")
    a.output.write_text(json.dumps(propose(image,a.length,a.width),indent=2))
