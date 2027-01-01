import sys
from sp import *
import sp_prompts as prompts
zone,take=sys.argv[1],sys.argv[2];T=prompts.R3 if take.startswith('r3') else prompts.R2B if take=='r2-2' else prompts.R2 if take.startswith('r2') else prompts.MB0 if zone=='sill0' else getattr(prompts,'T'+take) if take.isdigit() else prompts.ALT;q=ZONE[zone]
src=S+('clean-in.png' if len(sys.argv)<4 else sys.argv[3]);call(zone,take,cv2.imread(src)[q[1]:q[3],q[0]:q[2]],T[zone])
