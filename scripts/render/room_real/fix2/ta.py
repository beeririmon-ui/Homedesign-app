import sys;W0='/home/user/homedesign-app/scripts/render/room_real/wheels';sys.path.insert(0,W0)
from build import throwA,wr
import numpy as np
for v in('mb0','mb1'): a=throwA(v);np.save(f'/tmp/claude-0/s/413234451779/scratchpad/fb170d/ta-{v}.npy',a.astype(np.float32));print(a.shape,a.max())
