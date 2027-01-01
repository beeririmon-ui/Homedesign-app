from go import *
c=PLAN['MB1-wall-L']['crop'];print(json.load(open(C71+'med/boxes.json'))['MB1']['shelf-vase-left'])
back(S+'s3.png',c,S+'wall-L-1.png',S+'s4.png',[[(925,440),(1075,440),(1075,600),(925,600)]],f=22)
z=np.load(S+'vase.npz');ct,al=z['ct'],z['al'].copy();H_,W_=al.shape
for y in range(int(H_*.86),H_):
  xs=np.where(al[y]>0)[0]
  if len(xs): al[y,int(W_*.985)-xs[0]:]=0
b=json.load(open(C71+'med/boxes.json'))['MB1']['shelf-vase-left'];bx=b[next(iter(b))]['box'];x0,y0,x1,y1=bx
s=cv2.imread(S+'s4.png');e=cv2.imread(C71+'empty/MB1.png');r=np.s_[y0-25:y1+30,x0-30:x1+40];s[r]=e[r]
hh=y1-y0;ww=round(hh*W_/H_);v=cv2.resize(ct,(ww,hh),interpolation=cv2.INTER_AREA);a=cv2.resize(al,(ww,hh),interpolation=cv2.INTER_AREA)[...,None];X=(x0+x1-ww)//2;q=np.s_[y0:y1,X:X+ww];s[q]=s[q]*(1-a)+v*a;cv2.imwrite(S+'s4.png',s)
bd=np.full((620,620,3),205,np.uint8);k=540/H_;v=cv2.resize(ct,None,fx=k,fy=k,interpolation=cv2.INTER_AREA);a=cv2.resize(al,(v.shape[1],v.shape[0]))[...,None];x=(620-v.shape[1])//2;q=np.s_[40:40+v.shape[0],x:x+v.shape[1]];bd[q]=bd[q]*(1-a)+v*a;cv2.imwrite(S+'vase-board.png',bd)
t="""Edit image 1, a detail of a photograph of a room. One vase was cut out and roughly pasted on the white plaster ledge: an old-looking clay jar, broad high shoulder, short wide neck, grey-white crust worn off in brown patches, 29 cm high, 18 wide, with a complete round foot. Image 2 only shows what the vase looks like; never copy its grey ground. Photograph this vase again for real, standing on the ledge at EXACTLY the pasted place and size, never larger: a smooth, true round outline on both sides, a round foot seen slightly from above, resting on the ledge, a narrow dark contact line under the foot and one soft shadow that runs to the right on the ledge and faintly on the wall. Lit softly from the window at the left: the left side lighter, the right side in shade. No sunlight patch is added to the wall. Everything else, the lamp, the wall, the ledge, the headboard, stays exactly as it is, same camera, same framing. One real photograph: no cut edge, no halo, nothing floating, nothing added, no text."""
call('wall-L',[crop(S+'s4.png',c),S+'vase-board.png'],t,2,note='retake: the foot and edges of the jar were cut')
