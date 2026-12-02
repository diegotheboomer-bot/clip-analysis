"""Generate a parameter-free graph that measures average red, green and blue."""
from pathlib import Path
from onnx import TensorProto, helper, save

rgb = helper.make_tensor_value_info("rgb", TensorProto.FLOAT, [1,3,64,64])
means = helper.make_tensor_value_info("means", TensorProto.FLOAT, [1,3])
node = helper.make_node("ReduceMean", ["rgb"], ["means"], axes=[2,3], keepdims=0)
graph = helper.make_graph([node], "mean_rgb", [rgb], [means])
save(helper.make_model(graph, ir_version=9, opset_imports=[helper.make_opsetid("",13)]),
     Path(__file__).with_name("mean.onnx"))
