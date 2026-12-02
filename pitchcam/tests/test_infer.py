import json
import tempfile
import unittest
from pathlib import Path
import cv2
import numpy as np
from onnx import TensorProto, helper, numpy_helper, save
from pitchcam.infer import detect, letterbox, nms, Tracker


def constant_detector(path, size):
    head = np.array([[[size/2],[size/2],[size/8],[size/8],[.8]]],np.float32)
    inp = helper.make_tensor_value_info("image",TensorProto.FLOAT,[1,3,size,size])
    out = helper.make_tensor_value_info("boxes",TensorProto.FLOAT,head.shape)
    graph = helper.make_graph([helper.make_node("Constant",[],["boxes"],value=numpy_helper.from_array(head))],
                              "fixture",[inp],[out])
    save(helper.make_model(graph,ir_version=9,opset_imports=[helper.make_opsetid("",13)]),path)


class TestInfer(unittest.TestCase):
    def test_letterbox(self):
        image, scale, pad = letterbox(np.zeros((3,5,3),np.uint8),(10,9))
        np.testing.assert_equal(scale,[2]*4)
        np.testing.assert_equal(pad,[0,1,0,1])
        self.assertTrue((image[1:7]==0).all())
        self.assertTrue((image[7:]==114).all())
    def test_nms(self):
        boxes = np.array([[0,0,10,10],[1,1,9,9],[10,10,20,20]])
        np.testing.assert_equal(nms(boxes,np.array([.7,.9,.6])),[1,2])
    def test_low_score_association(self):
        t = Tracker()
        box = np.array([[5.,5.,15.,15.]])
        self.assertEqual(t.update(0,box,np.array([.8])),[1])
        self.assertEqual(t.update(2,box+1,np.array([.2])),[1])
    def test_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for size in (64,1280):
                constant_detector(root/f"{size}.onnx",size)
            video = root/"test.avi"
            w = cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*"MJPG"),25,(720,480))
            for _ in range(3):
                w.write(np.zeros((480,720,3),np.uint8))
            w.release()
            detect(video,root/"64.onnx",root/"1280.onnx")
            rows = [json.loads(s) for s in video.with_suffix(".tracks.jsonl").read_text().splitlines()]
            self.assertEqual([r["frame"] for r in rows],[0,2])
            self.assertEqual([r["people"][0]["id"] for r in rows],[1,1])
            balls = json.loads(video.with_suffix(".ball.json").read_text())
            self.assertEqual([b[:4] for b in balls["2"]],[[320,320,80,80],[400,320,80,80]])
