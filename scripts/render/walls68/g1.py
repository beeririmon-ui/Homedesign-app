import cv2,numpy as np
# plaid cloth, 45 cm square, our own drawing
N=1024; rng=np.random.default_rng(3)
# bands (cm): green half, white, yellow, purple, green, white, yellow, purple, green, white, yellow, purple, green half
G=(0x7A,0x8C,0x2C); Y=(0xEA,0xBC,0x58); WH=(0xE9,0xE6,0xDA); P=(0x7C,0x66,0x80)
w=[3.6,1.3]+[6.4,1.3,6.4,1.3]*2+[6.4,1.3]; w=w+[45-sum(w)]
cols=[G,WH]+[Y,P,G,WH]*2+[Y,P]+[G]
e=np.cumsum([0]+w)/45*N; a=np.zeros((N,3))
for i,c in enumerate(cols): a[int(e[i]):int(e[i+1])]=c
def yarn(v,ax):
    n=np.cumsum(rng.integers(3,6,400)); x=np.zeros(N)
    j=0
    t=rng.normal(0,13,(N//4+1,N//24+1)).astype(np.float32); t=cv2.resize(t,(N,N),interpolation=cv2.INTER_LINEAR)
    return t if ax else t.T
A=a[None,:,:]+yarn(0,0)[...,None]; B=a[:,None,:]+yarn(0,1)[...,None]
im=np.clip((A+B)/2,0,255); cv2.imwrite('guide/plaid.png',im[...,::-1].astype(np.uint8))
# ring board outline
K=8; M=np.zeros((1024,1024),np.uint8); s=26.; ox,oy=512,512
def pt(x,y): return (ox+(x-8.5)*s, oy+(y-16)*s)
def cr(P,n=30):
    P=np.array(P,float); o=[]
    for i in range(len(P)):
        p0,p1,p2,p3=P[i-1],P[i],P[(i+1)%len(P)],P[(i+2)%len(P)]
        for t in np.linspace(0,1,n,endpoint=False): o.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    return np.array(o)
O=[(3.8,0),(5.6,.45),(7.2,1.05),(9,1.0),(11.8,.95),(14.3,1.3),(15.6,3.2),(16.0,8),(16.5,16),(17,27),(16.7,30),(14.6,31.9),(8.5,32),(2.4,31.9),(.3,30),(0,27),(.5,18),(1.1,9.5),(1.35,7),(.95,5.6),(.7,3.6),(1.5,1.2)]
o=np.array([pt(*q) for q in cr(O)]); cv2.fillPoly(M,[np.int32(np.round(o*16))],255,cv2.LINE_AA,4)
hx,hy=pt(4.0,3.8); cv2.circle(M,(int(hx),int(hy)),int(2.05*s),0,-1,cv2.LINE_AA)
gr=np.float32([0xDB,0xE7,0xF0]); wd=np.float32([0x36,0x62,0x9C]); m=M[...,None]/255.
im=gr*(1-m)+wd*m; cv2.imwrite('guide/ring.png',im.astype(np.uint8))
cv2.imwrite('v/g.jpg',np.hstack([cv2.imread('guide/plaid.png'),cv2.imread('guide/ring.png')]))
