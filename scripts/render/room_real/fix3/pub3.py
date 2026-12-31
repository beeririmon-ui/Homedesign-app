"""--v3 files + manifest--v3.json; nothing older is touched"""
from fix import *
import copy
CH={('mb0','cushions','avocado'):'lower edge, right side and lower right corner taken back from mb0--v3.png with a soft edge; lump, grey-blue smudge and steps gone',('mb0','pillowcases','khaki'):'ends under the cushion; no dark red line below it',('mb0','pillowcases','coconut'):'ends under the cushion; no dark red line below it',
('mb0','pouf','cognac'):'cut along the leather; pieces of the default duvet and of the green blanket taken out, sunlit panel whole again, no light strip in the light map',('mb0','bedding','washed'):'duvet carried on to the pouf: pale strip and red/white line gone',('mb0','bedding','gauze'):'duvet carried on to the pouf: pale strip and red/white line gone',
('mb0','throw','green'):'last threads of the blanket moved back from the plate and the pouf; picture unchanged',('mb0','throw','linen'):'left part and pouf side redrawn in the room from the seller photo: weave up to the edge, new fringe, chip and nibbles gone',('mb1','magazine-holder','mag'):'edges taken back from mb1--v3.png: dots along the right post and doubled top edge gone; open gap between cloth and post',('mb1','planter','belly'):'pixels along the rack taken back from mb1--v3.png'}
def pub():
  from pub import crop
  M=copy.deepcopy(MAN);ch=[]
  for (v,s,p),L in ED.items():
    r=[o for o in M['frames'][v]['slots'][s]['options'] if o['product']==p][0];r.update({t:0 for t in('object','dark','light') if t in L})
    for t in('object','dark','light'):
      if t not in L: continue
      old=row(v,s,p)[t];q=full(old,255 if t=='dark' else 0)[...,:4 if t=='object' else 3]
      if np.abs(q-(L[t] if t=='object' else L[t][...,:3])).max()<1: r[t]=old;continue
      c=crop(L[t],t)
      if c is None: r.pop(t);continue
      d=('layers/' if t=='object' else 'relight/')+f'{v}/{s}/';f=d+p+('--v3.png' if t=='object' else f'--{t}--v3.webp');im=(L[t] if t=='object' else L[t][...,:3])[c[0]:c[1],c[2]:c[3]].clip(0,255).round().astype(np.uint8);cv2.imwrite(A+f,im,[cv2.IMWRITE_PNG_COMPRESSION,9] if t=='object' else [cv2.IMWRITE_WEBP_QUALITY,101])
      r[t]=dict(file=f,x=int(c[2]),y=int(c[0]),w=int(c[3]-c[2]),h=int(c[1]-c[0]))
      if t!='object': r[t]['blend']='multiply' if t=='dark' else 'color-dodge'
    ch.append(dict(view=v,slot=s,product=p,change=[x for k,x in CH.items() if k[0]==v and k[1]==s and k[2] in p][0]))
  for v in('mb0','mb1'): cv2.imwrite(A+f'plate-{v}--v3.png',PL[v].clip(0,255).round().astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9]);M['frames'][v]['plate']=f'plate-{v}--v3.png';ch.append(dict(view=v,slot='plate',change='pixels round the changed products taken back from the v3 picture; threads of the green blanket out' if v=='mb0' else 'pixels round the magazine rack taken back from the v3 picture'))
  M['version']='v3';M['replaces']='manifest--v2.json';M['changes']=ch;json.dump(M,open(A+'manifest--v3.json','w'),indent=1,ensure_ascii=False);print(len(ch),[c['slot'] for c in ch])
if __name__=='__main__':
  E_,P_=pickle.load(open(S+'fix.pkl','rb'));ED.update(E_);PL.update(P_);pub()
