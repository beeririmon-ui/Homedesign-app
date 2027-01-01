"""Measurements, object vs surroundings: python3.12 measure.py <name> <image> <masks.npz>  ->  relight/m-<name>.json"""
from rl import *
name,img,mz=sys.argv[1:4];a=cv2.imread(img);M={k:v>0 for k,v in np.load(mz).items()};out={}
ex=np.zeros(a.shape[:2],bool)
if len(sys.argv)>4:
  for v in np.load(sys.argv[4]).values(): ex|=v>0          # every other product of the frame
for k,m in M.items():
  oth=ex&~m
  for j,o in M.items():
    if j!=k: oth|=o
  out[k]=measure(a,m,oth);print(name,k,out[k])
json.dump(out,open(W+f'm-{name}.json','w'),indent=1)
