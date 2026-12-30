from bl import *
import numpy as np
def inp(b,r):
    x0,y0,x1,y1=r;L=cv2.GaussianBlur(b[y0:y1,x0-9:x0].mean(1,keepdims=True),(1,9),0);Q=cv2.GaussianBlur(b[y0:y1,x1:x1+9].mean(1,keepdims=True),(1,9),0)
    w=x1-x0;t=np.linspace(0,1,w)[None,:,None];tex=b[y0:y1,x1+2:x1+2+w]-cv2.GaussianBlur(b[y0:y1,x1+2:x1+2+w],(0,0),4)
    n=L.reshape(-1,1,3)*(1-t)+Q.reshape(-1,1,3)*t+tex;a=np.ones((y1-y0,w,1),np.float32);a[-1]=.3;a[-2]=.7;b[y0:y1,x0:x1]=b[y0:y1,x0:x1]*(1-a)+n*a;return b
# only removes the loose cable ends the model invented under the lamp shades
R={'m-living.png':[(1262,662,1290,708),(2136,620,2152,656)],'m-mb0.png':[(782,580,800,604)],'m-mb1b.png':[(1964,462,1982,494)]}
if __name__=='__main__':
    for f,rs in R.items():
        b=B.load(f)
        for r in rs:b=inp(b,r)
        S(f.replace('m-','n-').replace('mb1b','mb1'),b)
    S('n-b2.png',B.load('m-b2.png'))
    b=B.load('r-b1-t2.png');b=B.load('m-b1b.png');P0='1285,1392 1505,1308 1825,1418 1600,1536 1560,1536'
    b=put(b,'e-T2d-t1.png',J['T2d'][1],P0,9,tone=False);S('n-b1.png',b)
