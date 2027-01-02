"""One product per call on the whole take (2027-01-02, cap $0.33, 2K). Base = relight/id-base.png (mb1--v8-whole, cast removed). Tight crop, the product replaced by a placeholder: the seller cut blurred 6 px in the
card-true outline and shaded by the take's low-frequency luminance of the object it replaces. python3.12 one.py call <zone> | ret <zone>"""
from room import *
import room as RM, whole as WH, rl_prompts as P
from weave import weave
RM.PRE='FB177-one-';RM.CAP=.33;BASE=W+'id-base.png';KEY=dict(oneLamp='lampR',oneVase='shelfL',oneJar='jar')
LIGHT=("Light: five o'clock in the afternoon at the end of June, a clear dry day. The room has ONE window, far to the left, outside this part of the photograph. None of the places the direct sun reaches is inside this part: "
 "everything here is in open shade, lit by the large soft light of the sky through that window and its bounce off the white walls, cool, broad and gentle, a little brighter on the side that faces the window, with wide soft transitions. "
 "White balance 5000 K. The wall lamp is switched on at 2700 K, weak against the daylight: its shade glows from inside and leaves a small soft faint warm glow on the plaster next to it and nothing more. ")
HEAD="Image 1 is a part of a finished photograph of a whitewashed Mediterranean bedroom; everything in it is finished and stays exactly as it is, except ONE product, which is still a placeholder: a blurred patch with the exact outline, size and place of the product, in its true colours and already in the light of the place. "
DO=("Photograph the real product there, with the same camera and lens as everything around it: it fills the placeholder exactly to the outline, never larger, keeps the light and dark sides the placeholder shows, "
 "and has the same soft focus and fine grain as the objects next to it, never sharper, with edges that meet the plaster the way a real object does. ")
TXT=dict(
 oneLamp=HEAD+LIGHT+DO+"The product is the small wall lamp (image 2), switched on: it is lit from inside, the bulb is seen through the gaps of the weave, the gaps are bright and warm and the strands that face the camera are darker against them; the wooden arm and plate are lit by the room's daylight, not by the lamp. "
  +P.WEAVE+"Image 2 was taken in a studio under flat front light: keep its form, weave, colours and wood grain, never its light. Keep everything else exactly as it is: the plaster wall, the ledge and the shade of the floor lamp.",
 oneVase=HEAD+LIGHT+DO+"The product is the tall clay vase on the plaster ledge (image 2), 29 cm high: a chalky grey-white crust, worn off in distinct irregular rust-brown patches that lie where the placeholder shows them; a short neck and a worn rim; it stands with its whole foot on the ledge. "
  "Image 2 was taken in a studio under flat front light: keep its form, crust, patches and colours, never its light. Keep everything else exactly as it is: the plaster wall, the ledge, the headboard and the pillows.",
 oneJar=HEAD+LIGHT.replace("The wall lamp is switched on","A wall lamp above this part is switched on")+DO+"The product is the small clay jar on the wooden bedside table, right of the clay pitcher and of the same set (image 2), 15 cm high: rough, matt, chalky unglazed clay, cream with a few large mottled rust-brown patches where the placeholder shows them; "
  "a short neck with a wide flared rim, a round belly; it stands with its whole foot on the table. Not smooth, not glossy, not pink. "
  "Image 2 was taken in a studio under flat front light: keep its form, rough surface, patches and colours, never its light. Keep everything else exactly as it is: the pitcher, the two black iron plates, the table and the plaster wall.")
if __name__=='__main__':
  mode,zone=sys.argv[1:3];k=KEY[zone];z=Z['mb1'][zone];q=z['crop'];M=masks('mb1')
  if mode=='call':
    open(f'{WH.PD7}mb1-{zone}-1.txt','w').write(TXT[zone]+'\n')
    call('mb1',zone,1,TXT[zone],[cutref(CUT[k])],[f'$HD_SCRATCH/collage71/cut/{CUT[k]}.png on white'],src=BASE,size='2K',tag='mb1',stage='fb177-one-per-call',appr='owner budget; FB177 one product per call, cap 0.33',pd=WH.PD7)
  out,reg,info=ret('mb1',zone,1,src=BASE);G=gate1(k,reg,'mb1',M,lit=k.startswith('lamp'));r=measure(out,M[k],np.any([M[j] for j in M if j!=k],0));G.update(edge_px=r['edge_px'],grain=r['grain_obj'],dL_window_far=r['dL_window_minus_far'])
  if k.startswith('lamp'):
    ys,xs=np.nonzero(M[k]);B=[xs.min(),ys.min(),xs.max()+1,ys.max()+1];t4=cv2.resize(cv2.imread(f'{W}room-mb1-{zone}-1.png'),((q[2]-q[0])*4,(q[3]-q[1])*4),interpolation=cv2.INTER_AREA);G['weave']=weave(t4,[(B[0]-q[0])*4,(B[1]-q[1])*4,(B[2]-q[0])*4,(B[3]-q[1])*4])
    if not G['weave']['holds']: G['fails'].append('weave')
  print(info);print(G);json.dump(dict(back=info,gate=G),open(f'{W}one-gate-{zone}.json','w'),indent=1);cv2.imwrite(f'{W}one-{zone}.png',out)
  t=cv2.imread(f'{W}room-mb1-{zone}-1.png');x2=cv2.resize(out[q[1]:q[3],q[0]:q[2]],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC);cv2.imwrite(W+f't_{zone}.jpg',np.vstack([cv2.resize(cv2.imread(f'{W}in-room-mb1-{zone}-1.jpg'),(x2.shape[1],x2.shape[0])),cv2.resize(t,(x2.shape[1],x2.shape[0]),interpolation=cv2.INTER_AREA),x2]),[1,86])
