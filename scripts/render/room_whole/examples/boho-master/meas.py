from stack import *
man=json.load(open('/home/user/homedesign-app/assets/renders/room-whole-boho-master-2026-12-30/manifest.json'));D='/home/user/homedesign-app/assets/renders/room-whole-boho-master-2026-12-30/'
for f,F in man['frames'].items():
    for s in('sill-vase','framed-art','planter','candle-holders','nightstand-tray','nightstand-vase','trinket-dish','magazine-holder','pouf','bedside-sconces','cushions','pillowcases'):
        for r in F['slots'].get(s,{'options':[]})['options']:
            a=cv2.imread(D+r['object']['file'],-1)[...,3];n,l,st,_=cv2.connectedComponentsWithStats((a>128).astype(np.uint8));print(f,s,r['product'][-34:],[tuple(int(v) for v in st[i,2:4]) for i in np.argsort(-st[1:,4])[:4]+1 if st[i,4]>150])
O=pickle.load(open('out1.pkl','rb'))
for (f,s,o),q in O.items():
    if 'fixed' in s or 'ridged' in o: a=q['obj'][...,3];n,l,st,_=cv2.connectedComponentsWithStats((a>128).astype(np.uint8));print('first',f,s,o[:20],[tuple(int(v) for v in st[i,2:4]) for i in np.argsort(-st[1:,4])[:2]+1])
# pilot dish by hand-measured crop
c=[cv2.resize(cv2.imread(f+'.png')[y0:y1,x0:x1],None,fx=6,fy=6,interpolation=2) for f,(x0,y0,x1,y1) in(('mb0',(690,940,810,1010)),('mb1',(990,800,1110,870)))];
for i in c:
    for g in range(0,720,60): cv2.line(i,(g,0),(g,20),(0,0,255),1)
cv2.imwrite('v.jpg',np.hstack(c))
