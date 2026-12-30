import cv2,numpy as np
A='/home/user/homedesign-app/assets/renders/';V=A+'room-whole-b1-2026-12-30/';F=A+'fb119-rooms-2026-12-18/'
P={'living':('boho-living-room',A+'living-room/boho/m0b-2026-12-09/plate-PB2.png'),'mb0':('mediterranean-master',F+'master/plate-mediterranean-master-MB0.jpg'),'mb1':('mediterranean-master-mb1',F+'master/plate-mediterranean-master-MB1.jpg'),'b2':('mediterranean-bath',F+'bath-gemini/plate-mediterranean-bath-B2-t0.jpg'),'b1':('mediterranean-bath-b1',F+'bath-gemini/plate-mediterranean-bath-B1-t0.jpg')}
if __name__=='__main__':
    for k,(n,p) in P.items():
        a=cv2.imread(V+n+'.png');b=cv2.imread(p);print(k,a.shape,b.shape);b=cv2.resize(b,(2720,1530),interpolation=cv2.INTER_CUBIC);cv2.imwrite(f'pl-{k}.png',b)
        g=lambda i:cv2.cvtColor(i,6).astype(np.float32)
        for nm,s in(('top',slice(6,70)),('bot',slice(1460,1524))):
            (dx,dy),r=cv2.phaseCorrelate(g(a)[s],g(b)[s]);print('  ',nm,'shift',round(dx,2),round(dy,2),round(r,2))
        o=[]
        for i in(a,b):
            for s in(slice(0,48),slice(1482,1530)): o.append(np.vstack([cv2.resize(i[s,x:x+1360],None,fx=1.5,fy=1.5,interpolation=cv2.INTER_NEAREST) for x in(0,1360)]))
        cv2.imwrite(f'rows-{k}.jpg',np.vstack([o[0],o[2],np.zeros((8,2040,3),np.uint8),o[1],o[3]]))
