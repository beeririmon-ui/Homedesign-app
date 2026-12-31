"""python3.13: isnet on a stack of 1024x1024 crops (npy in, npy out); cv2 lives in 3.12, onnxruntime in 3.13"""
import sys,numpy as np,onnxruntime as ort
m,i,o=sys.argv[1:];s=ort.SessionOptions();s.intra_op_num_threads=4;S=ort.InferenceSession(m,s,providers=['CPUExecutionProvider']);n=S.get_inputs()[0].name
np.save(o,np.stack([S.run(None,{n:x[None]})[0].squeeze() for x in np.load(i)]).astype(np.float32))
