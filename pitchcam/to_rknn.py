"""Our own detectors (.onnx) -> the camera's AI chip (.rknn). Run once on a Linux PC: pip install rknn-toolkit2

    python3 to_rknn.py ball_v2b.onnx ball.rknn --size 1280x1280
    python3 to_rknn.py player_v2.onnx player.rknn --size 544x1600

Kept in 16 bit on purpose: 8 bit is faster, but these models put boxes (0 to 640) and scores (0 to 1) in one list, and
8 bit would round the scores away. Not run yet: check the scores against the .onnx on a few pictures.
"""
import argparse

from rknn.api import RKNN

ap = argparse.ArgumentParser()
ap.add_argument("onnx"); ap.add_argument("out"); ap.add_argument("--size", required=True, help="height x width of the picture it gets")
a = ap.parse_args()
h, w = map(int, a.size.split("x"))
m = RKNN()
m.config(mean_values=[[0, 0, 0]], std_values=[[255, 255, 255]], target_platform="rk3588")
if m.load_onnx(model=a.onnx, inputs=["images"], input_size_list=[[1, 3, h, w]]) or m.build(do_quantization=False) or m.export_rknn(a.out):
    raise SystemExit("conversion failed")
print("saved", a.out)
