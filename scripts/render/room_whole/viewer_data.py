import json,os,re
from PIL import Image
R='/home/user/homedesign-app/';D=R+'assets/renders/room-whole-boho-master-2026-12-30/';O='/tmp/claude-0/s/413234451779/scratchpad/pilot/wh/'
m=json.load(open(D+'manifest.json'));N=json.load(open(R+'data/catalog/names-he.json'));NS=json.dumps(N,ensure_ascii=False)
def nm(c):
  def f(x):
    if isinstance(x,dict):
      if c in x:
        v=x[c]
        return v if isinstance(v,str) else next((v[k] for k in('name','name_he','he','title') if isinstance(v.get(k),str)),None) if isinstance(v,dict) else None
      for y in x.values():
        r=f(y)
        if r: return r
    return None
  return f(N)
SL={'bedding':'מצעים','curtains':'וילון','framed-art':'קיר','bedside-sconces':'מנורות קיר','sill-vase':'אגרטל על האדן','candle-holders':'פמוטים','nightstand-tray':'מגש','planter':'סל','nightstand-vase':'אגרטל שידה','trinket-dish':'צלוחית','pillowcases':'ציפיות','throw':'שמיכה','cushions':'כרית נוי','bench-throw':'שמיכת ספסל','pouf':'פוף','magazine-holder':'מתקן עיתונים'}
n=0;out={};miss=[]
for fr,v in m['frames'].items():
  Image.open(D+v['plate']).convert('RGB').save(O+f'a/{fr}.webp',quality=88);sl=[]
  for s,x in sorted(v['slots'].items(),key=lambda t:t[1]['z']):
    ops=[]
    for o in x['options']:
      h=nm(o['product']) or nm(o.get('card_id') or '');
      if not h: miss.append(o['product'])
      e={'n':h or '', 'l':[]}
      for k in('dark','light','object'):
        if k in o:
          q=o[k];f=f'a/{n}.webp';n+=1;im=Image.open(D+q['file']);im=im if k=='object' else im.convert('RGB');im.save(O+f,quality=90 if k=='object' else 88)
          e['l'].append([f,q['x'],q['y'],q['w'],q['h'],{'dark':'multiply','light':'color-dodge','object':'normal'}[k]])
      ops.append(e)
    sl.append({'s':s,'t':SL[s],'o':ops})
  out[fr]=sl
json.dump(out,open(O+'room.json','w'),ensure_ascii=False,separators=(',',':'))
print(n,'files');print(set(miss));print([(q['t'],[o['n'] for o in q['o']]) for q in out['mb1']])
