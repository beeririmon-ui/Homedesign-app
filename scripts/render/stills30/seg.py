import sys,os; S=__import__('os').environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills/'); sys.path[:0]=[S+'seg/pylib',S]
import numpy as np,cv2
_s=None
def key(p): return S+'seg/m_'+os.path.basename(p).rsplit('.',1)[0]+'.png'
def alpha(p):
    global _s
    k=key(p)
    if os.path.exists(k) and os.path.getmtime(k)>os.path.getmtime(p): return cv2.imread(k,0)/255.
    if _s is None:
        import onnxruntime as o   # Apache-2.0 isnet-general-use.onnx (rembg release) in $W_STILLS30/seg
        q=o.SessionOptions(); q.intra_op_num_threads=3; _s=o.InferenceSession(S+'seg/isnet.onnx',q,providers=['CPUExecutionProvider'])
    im=cv2.imread(p)[...,::-1]; h,w=im.shape[:2]; x=cv2.resize(im,(1024,1024),interpolation=cv2.INTER_AREA).astype(np.float32); x=x/max(x.max(),1e-6)-.5
    a=_s.run(None,{'input_image':x.transpose(2,0,1)[None]})[0][0,0]; a=(a-a.min())/(a.max()-a.min()+1e-6); a=cv2.resize(a,(w,h),interpolation=cv2.INTER_LINEAR); cv2.imwrite(k,(a*255).astype(np.uint8)); return a
if __name__=='__main__':
    for p in sys.argv[1:]: alpha(p); print(p,flush=True)
