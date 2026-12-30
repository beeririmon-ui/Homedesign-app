import sys; sys.path.insert(0,'.')
from flat import *; from lmap import M
import json
for i in sorted(set(M.values())):
    q=json.load(open(S+f'out/{i}.json'))
    if q['rmax']<=.462 or q['centre'][1]<.45: continue
    k=.458/q['rmax']; o=np.load(S+f'out/{i}.npy').astype(np.float32); m=cv2.imread(S+f'out/{i}-mask.png',0); T=np.float32([[k,0,512*(1-k)],[0,k,512*(1-k)]])
    o=cv2.warpAffine(o-1,T,(1024,1024),flags=cv2.INTER_AREA)+1; m=cv2.warpAffine(m,T,(1024,1024))>127; np.save(S+f'out/{i}.npy',o.astype(np.float16)); save(o,S+f'out/{i}.png'); cv2.imwrite(S+f'out/{i}-mask.png',m.astype(np.uint8)*255); check(i,o,m)
