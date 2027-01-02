"""FB177 step 3: products that fail fidelity in the good whole-frame take are painted again in a WIDE crop of that take (window or sun patch in view), placeholder blurred in outline from the seller cut,
the brief's Light section verbatim, seller references. python3.12 whole_fix.py call <zone> <take> [size] | ret <zone> <take>"""
from room import *
import room as RM, whole as WH
from weave import weave
RM.PRE=WH.PRE7;RM.CAP=WH.CAP7;CURW=W+'whole-cur.png'
SEE=dict(fixR="This photograph shows the right half of the bed wall of that room: the plaster ledge over the headboard, the right bedside table and the floor lamp; the window is outside the frame at the left, and the small sun patch lies on the headboard at the left.",
 # take 2 (fixR-1 drew new dappled sun on the ledge and the headboard and turned the finished white vase into a second jar): the crop says which of the brief's sun places it contains, and what is finished
 fixR2="This photograph shows the right half of the bed wall of that room: the plaster ledge over the headboard, the right bedside table and the floor lamp; the window is outside the frame at the left. "
  "Of the places the direct sun reaches, only ONE is inside this photograph: the small patch on the wooden headboard above the left pillow, exactly as the input shows it. The ledge, the wall, the pillows and the bedside table here are all in the open shade: add no sun patch and no shadow of branches anywhere.",
 fixL="This photograph shows the window corner of that room: the window with its sunlit shutter and sill at the left, the sheer curtain, and behind it the left bedside table under the left end of the plaster ledge. "
  "Of the places the direct sun reaches, these are inside this photograph, exactly as the input shows them: the shutter leaf, the sill, the faint streak on the bed wall next to the curtain and the small spot at the left end of the ledge. Add no other sun patch.")
DONE=dict(fixR2="The white sculptural two-handled vase on the ledge, the pitcher on the bedside table, the wall lamp and the floor lamp are finished: keep them exactly as they are. ",fixL="The window, the view outside, the shutter, the curtain, the ledge, the headboard, the pillows and the bed linen are finished: keep them exactly as they are. ")
OBJ_TXT=dict(
 shelfL="a tall patina clay vase at the left of the plaster ledge (image {n}), 29 cm high: a chalky grey-beige jar with a short neck and a worn rim, with distinct irregular rust-brown patches where the crust has flaked, lying where the placeholder shows them",
 jar="a small clay jar on the right bedside table, right of the pitcher and of the same set (image {n}), 15 cm high: rough, matt, chalky unglazed clay, a short neck with a wide flared rim, a round belly, cream with a few large mottled rust-brown patches; not smooth, not glossy, not pink",
 lampR="a small wall lamp on the wall at the right (image {n}), switched on: "+__import__('rl_prompts').WEAVE.replace("The shade is woven","its shade, 16 cm wide, is woven"),
 lampL="a small wall lamp on the bed wall next to the curtain (image {n}), switched on: "+__import__('rl_prompts').WEAVE.replace("The shade is woven","its shade, 16 cm wide, is woven"),
 sill="a whitewashed terracotta amphora on the window sill, in the direct sun (image {n}), 28 cm high: a matt chalk-white body with tiny speckles, a wide collar and two small ear handles at the shoulder",
 nvase="a small white sculptural vase on the wooden tray on the left bedside table (image {n}), 26 cm high: matt off-white hand-modelled clay, an uneven flared mouth, two small ring handles on the neck, a lumpy belly, a flared foot")
def prompt(zone,take=1):
  objs=Z['mb1'][zone]['objs'];lst='; '.join(OBJ_TXT[k].format(n=i+2) for i,k in enumerate(objs));room=WH.sec('ROOM').split('. ')[0]+". "
  body=(f"{len(objs)} products, which are still placeholders: each is a blurred patch with the exact outline, size and place of the product, in its true colours. Render each one as the real product of its reference, "
   "filling its placeholder exactly to the outline, never larger, photographed in this room's light with the same camera as everything around it, and with the plaster and the surface right around it as the camera records them next to it. They are: "+lst+". "
   "The reference photos were taken in a studio under flat front light: never copy their light or their white ground.")
  end="Every product's colour, shape, proportions, material and pattern exactly as its reference. "+DONE.get(zone,"")+"Keep everything else in the photograph exactly as it is. "+WH.sec('NOT')
  if zone=='fixR' or (zone=='fixL' and int(take)==1):     # first wording: the early head on a crop. fixR-1 drew new sun patches and swapped a finished vase; fixL-1 composed another room
    return '\n\n'.join(["Photorealistic interior photograph made from this render. Keep the camera, the perspective, the room and every edge of the input exactly. "+room+SEE[zone],WH.sec('LIGHT'),"The photograph is finished except for "+body,end])
  # second wording: a part of a finished photograph, not to be composed again; the brief's Light section still verbatim, after saying what of it this part contains
  return '\n\n'.join(["Image 1 is a part of a finished photograph. Do not compose it again: keep its framing, its camera, its perspective and everything in it exactly as it is, pixel for pixel, except the placeholders named below. "+room+SEE[zone],
   "The light of the whole room, of which this part shows only what was just said:\n"+WH.sec('LIGHT'),"Only this is to be done: "+body+(" Each product stands or hangs exactly where its placeholder is, its foot on the surface, and has the same softness of focus and the same fine grain as the photograph around it, never sharper, never cleaner." if zone=='fixL' else ""),end])   # added for fixL-2 after fixR2-1 came back as sharp stickers, the jar afloat
if __name__=='__main__':
  mode,zone,take=sys.argv[1:4];size=sys.argv[4] if len(sys.argv)>4 else '2K';z=Z['mb1'][zone]
  if mode=='call':
    p=prompt(zone,take);open(f'{WH.PD7}mb1-{zone}-{take}.txt','w').write(p+'\n')
    call('mb1',zone,take,p,[cutref(CUT[k]) for k in z['objs']],[f'$HD_SCRATCH/collage71/cut/{CUT[k]}.png on white' for k in z['objs']],src=CURW,size=size,tag='mb1',stage='fb177-whole-brief',appr='owner 2027-01-02 FB177; cap 0.90',pd=WH.PD7)
  out,reg,info=ret('mb1',zone,int(take),src=CURW);M=masks('mb1');G={};q=z['crop'];print(info)
  for k in z['objs']:
    G[k]=gate1(k,reg,'mb1',M,lit=k.startswith('lamp'))
    if k.startswith('lamp'):
      ys,xs=np.nonzero(M[k]);B=[xs.min(),ys.min(),xs.max()+1,ys.max()+1];t4=cv2.resize(cv2.imread(f'{W}room-mb1-{zone}-{take}.png'),((q[2]-q[0])*4,(q[3]-q[1])*4),interpolation=cv2.INTER_AREA);G[k]['weave']=weave(t4,[(B[0]-q[0])*4,(B[1]-q[1])*4,(B[2]-q[0])*4,(B[3]-q[1])*4])
      if not G[k]['weave']['holds']: G[k]['fails'].append('weave')
    print(k,G[k])
  json.dump(dict(back=info,gate=G),open(f'{W}whole-gate-{zone}-{take}.json','w'),indent=1);cv2.imwrite(f'{W}whole-{zone}-{take}-back.png',out)
  t=cv2.imread(f'{W}room-mb1-{zone}-{take}.png');cv2.imwrite(W+f't_{zone}.jpg',cv2.resize(t,(1800,1012),interpolation=cv2.INTER_AREA),[1,86])
