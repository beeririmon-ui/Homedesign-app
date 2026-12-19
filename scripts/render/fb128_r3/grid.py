import sys, os, cv2, numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)
import wheel_fb128 as W
fr,out,box=sys.argv[1],sys.argv[2],list(map(int,sys.argv[3].split(',')))
sc=float(sys.argv[4]) if len(sys.argv)>4 else 0.4
c=W.load_cfg(f'{SCR}/fb128/{fr}/cfg.json')
B=[k for k,v in c['steps'].items() if v['slot']=='bedding']; T=[k for k,v in c['steps'].items() if v['slot']=='throw']
rows=[]
for b in B:
    r=[]
    for t in T:
        sw={'bedding':b,'throw':t}; im=W.lit(c,W.all_defaults(c,sw),sw)[box[1]:box[3],box[0]:box[2]]
        im=cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA); cv2.putText(im,b+' x '+t,(8,22),0,0.6,(0,0,255),2); r.append(im)
    rows.append(np.hstack(r))
cv2.imwrite(out,np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,85])
