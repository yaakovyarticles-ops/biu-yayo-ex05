import onnx,onnxruntime as ort, json, numpy as np,soundfile as sf
from onnx import helper as h
from pathlib import Path
sr=22050
idmap=json.load(open('noa.onnx.json'))['phoneme_id_map']
model=onnx.load('noa.onnx')
ort.set_seed(4571)
so=ort.SessionOptions();so.intra_op_num_threads=3;so.log_severity_level=3
def get_sess(m):return ort.InferenceSession(m.SerializeToString(),so,providers=['CPUExecutionProvider'])
dur='/Ceil_output_0'
model.graph.output.append(h.make_tensor_value_info(dur,1,[1,1,'time']))
talk=get_sess(model)
model.graph.output.pop()
node=next(n for n in model.graph.node if n.op_type=='Ceil')
model.graph.node.remove(node)
model.graph.input.append(h.make_tensor_value_info(dur,1,[1,1,'time']))
sing=get_sess(model)
def prep(p,sc=.55):
 chars='^_'+'_'.join(p)+'_$'
 data={'input':np.array([[idmap[k][0] for k in chars]],dtype=np.int64),'input_lengths':np.array([len(chars)],dtype=np.int64),'scales':np.array([sc,1.,.15],dtype=np.float32),'sid':np.array([0],dtype=np.int64)}
 audio,d=talk.run(None,data)
 return chars,data,d.ravel(),audio.ravel()
