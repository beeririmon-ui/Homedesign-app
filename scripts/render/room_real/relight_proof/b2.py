"""Take 2 back into the frame (shelf-2, then table-2): the objects with a 5 px soft patch; the surroundings of v5 stay."""
from rl import *
from back import back
import rl_prompts as p
base=cv2.imread(O+'mb1--v5.png');info={};regs={}
for z,objs in (('shelf',['shelfL','shelfR','lamp']),('table',['pitcher','jar'])):
  q=p.ZONE[z]['crop'];out,reg,i=back(W+f'b-{z}-2.png',q,base,objs,grow=5,fe=2.0);info[z]=i;regs[z]=reg
  d=np.abs(reg[q[1]:q[3],q[0]:q[2]].astype(int)-cv2.imread(O+'mb1--v5.png')[q[1]:q[3],q[0]:q[2]]).mean(2);cv2.imwrite(W+f't_b2diff_{z}.jpg',np.clip(d*6,0,255).astype(np.uint8),[1,85])
  cv2.imwrite(W+f'b2-{z}-reg.png',reg[q[1]:q[3],q[0]:q[2]]);base=out
cv2.imwrite(W+'b2.png',base);print(info);json.dump(info,open(W+'b2-back.json','w'),indent=1)
a=cv2.imread(O+'mb1--v5.png');q=[1230,380,1980,940];cv2.imwrite(W+'t_b2.jpg',np.vstack([cv2.resize(x[q[1]:q[3],q[0]:q[2]],None,fx=1.6,fy=1.6,interpolation=cv2.INTER_CUBIC) for x in (a,base)]),[1,88])
