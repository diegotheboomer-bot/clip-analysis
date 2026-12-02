"""Measure batching and independent execution on a generated arithmetic graph."""
import concurrent.futures
import json
from pathlib import Path
import tempfile
import time
import numpy as np
import onnxruntime as ort
from onnx import helper,TensorProto,save


def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"arithmetic.onnx"
        inp=helper.make_tensor_value_info("x",TensorProto.FLOAT,["N",3,64,64])
        out=helper.make_tensor_value_info("y",TensorProto.FLOAT,["N",3,64,64])
        graph=helper.make_graph([helper.make_node("Mul",["x","x"],["y"])],"fixture",[inp],[out])
        save(helper.make_model(graph,ir_version=9,opset_imports=[helper.make_opsetid("",13)]),path)
        options=ort.SessionOptions();options.intra_op_num_threads=1
        session=ort.InferenceSession(str(path),sess_options=options,providers=["CPUExecutionProvider"])
        rng=np.random.default_rng(42)
        x=rng.random((64,3,64,64),dtype=np.float32)
        def run(batch):
            start=time.perf_counter()
            for _ in range(50):
                result=np.concatenate([session.run(None,{"x":x[i:i+batch]})[0] for i in range(0,len(x),batch)])
            return time.perf_counter()-start,result
        serial,a=run(1);batched,b=run(8)
        np.testing.assert_array_equal(a,b)
        start=time.perf_counter()
        run(8);run(8)
        independent_serial=time.perf_counter()-start
        start=time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            outputs=list(pool.map(run,[8,8]))
        parallel=time.perf_counter()-start
        for _,value in outputs:
            np.testing.assert_array_equal(value,b)
        return {"fixture":"elementwise square, 64 RGB 64px tiles repeated 50 times, CPU",
                "batch1_s":serial,"batch8_s":batched,"two_jobs_serial_s":independent_serial,
                "two_jobs_parallel_s":parallel,"arrays_identical":True}


if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2))
