"""Generate ten-minute tiny footage and measure a real processing attempt."""
import json
from pathlib import Path
import subprocess
import sys
import time
import resource

def timed(command, folder):
    start=time.monotonic()
    run=subprocess.run(command,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    return {"seconds":round(time.monotonic()-start,3),"returncode":run.returncode,
            "peak_child_rss_kib":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            "log":run.stdout[-1500:]}

if __name__=="__main__":
    root=Path(sys.argv[1]).resolve();root.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc2=size=320x180:rate=25",
        "-t","600","-c:v","libx264","-threads","1","-preset","ultrafast","-crf","40",str(root/"cam0.mp4")],check=True)
    import shutil
    shutil.copyfile(root/"cam0.mp4",root/"cam1.mp4")
    (root/"session.json").write_text(json.dumps({"first_frame_us":[1000,1000],"match":{"length":100,"width":64}}))
    (root/"hauk.json").write_text(json.dumps({"stitch":["--lens","none","--width","640"],"player":str(root/"fixture.onnx")}))
    # The fixture has no trained parameters and exercises only runtime overhead.
    from onnx import helper,TensorProto,numpy_helper,save
    import numpy as np
    data=np.array([[[160],[90],[20],[40],[.8]]],np.float32)
    inp=helper.make_tensor_value_info("image",TensorProto.FLOAT,[1,3,64,64])
    out=helper.make_tensor_value_info("boxes",TensorProto.FLOAT,data.shape)
    graph=helper.make_graph([helper.make_node("Constant",[],["boxes"],value=numpy_helper.from_array(data))],"fixture",[inp],[out])
    save(helper.make_model(graph,ir_version=9,opset_imports=[helper.make_opsetid("",13)]),root/"fixture.onnx")
    result={"process":timed([str(Path(sys.executable).with_name("hauk")),"process",str(root)],root)}
    result["detect_fixture"]=timed([sys.executable,"-m","pitchcam.infer",str(root/"cam0.mp4"),
        "--player",str(root/"fixture.onnx")],Path(__file__).resolve().parent.parent)
    (root/"profile.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
