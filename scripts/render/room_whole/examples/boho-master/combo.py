import sys,json,itertools,cv2,numpy as np
sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_whole');import export as X
D='/home/user/homedesign-app/assets/renders/room-whole-boho-master-2026-12-30';man=json.load(open(D+'/manifest.json'))
def grid(f,slots,box,cols,tw,out):
    w=[[r['product'] for r in man['frames'][f]['slots'][s]['options']] for s in slots];T=[]
    for c in itertools.product(*w):
        im=X.picture(D,man,f,dict(zip(slots,c)));q=im[box[1]:box[3],box[0]:box[2]];T.append(cv2.resize(q,(tw,int(tw*q.shape[0]/q.shape[1])),interpolation=3 if q.shape[1]>tw else 2))
    while len(T)%cols:T.append(np.full_like(T[0],240))
    cv2.imwrite(out,np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)]),[1,88])
if __name__=='__main__':
    grid('mb0',['pillowcases','cushions'],(900,680,1840,1010),4,560,'k1.jpg');grid('mb1',['pillowcases','cushions'],(1070,660,1750,960),4,560,'k2.jpg')
    grid('mb0',['nightstand-tray','nightstand-vase','trinket-dish'],(560,770,870,1030),6,370,'k3.jpg');grid('mb1',['nightstand-tray','nightstand-vase'],(850,690,1110,870),4,560,'k4.jpg')
    grid('mb0',['throw','bedding'],(230,880,2500,1530),3,740,'k5.jpg');grid('mb1',['throw','bench-throw','bedding'],(170,790,1830,1530),5,460,'k6.jpg');grid('mb1',['curtains','sill-vase'],(220,0,900,900),6,370,'k7.jpg')
