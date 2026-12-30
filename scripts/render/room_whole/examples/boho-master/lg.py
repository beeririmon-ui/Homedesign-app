from r6 import *
from sheets import go as sheet
from stack import load_all
O=load_all();a,b='mb0','mb1'
def L_(f,s,k):
    q=O[f,s,opt_(f,s,k)];l=np.zeros((H,W,4),np.float32);x0,y0,x1,y1=q['box'];l[y0:y1,x0:x1]=q['obj'];return l
def lamp(base,f,x0,x1,cx,ycut,w):
    l=L_(f,'bedside-sconces',2);l[:,:x0]=0;l[:,x1:]=0;l[ycut:]=0;im=collage(base,[l]);S=8;h=int(.80*w);c=np.zeros((h*S+80,(w+20)*S,4),np.float32);mx=c.shape[1]//2
    R=[(.02,.19),(.34,.44),(.66,.50),(.98,.36)];N=11   # rings: height, half width; squat, widest low
    pt=lambda r,i,back:(int(mx+R[r][1]*w*S*np.sin(np.pi*(i/N-.5))),int(20+R[r][0]*h*S+(-1 if back else 1)*.07*w*S*np.cos(np.pi*(i/N-.5))*R[r][1]*2))
    for back,col in((1,(48,84,120)),(0,(104,158,204))):
        for r in range(3):
            for i in range(N): 
                for A_,B_ in(((r,i),(r+1,i+1)),((r,i+1),(r+1,i))) if (i+r)%2 else (((r,i),(r+1,i)),): cv2.line(c,pt(A_[0],A_[1],back),pt(B_[0],B_[1],back),(*col,255),int(S*w/60*1.6),cv2.LINE_AA)
        for r in range(4):
            for i in range(N): cv2.line(c,pt(r,i,back),pt(r,i+1,back),(*col,255),int(S*w/60*2.2),cv2.LINE_AA)
        if back: cv2.circle(c,(mx,int(20+.48*h*S)),int(.09*w*S),(190,235,255,255),-1,cv2.LINE_AA)
    c=cv2.resize(c,None,fx=1/S,fy=1/S,interpolation=cv2.INTER_AREA);g=np.zeros((H,W,4),np.float32);X,Y=cx-c.shape[1]//2,ycut-3;g[Y:Y+c.shape[0],X:X+c.shape[1]]=c;return collage(im,[g])
def pouf():
    im=collage(p1,[L_(b,'pouf',0)]);S=4;q=np.float32([[1592,1166],[1783,1101],[1968,1169],[1785,1245]]);M_=cv2.getPerspectiveTransform(np.float32([[-.5,.5],[-.5,-.5],[.5,-.5],[.5,.5]]),q)
    T=lambda p:tuple(int(v*S) for v in cv2.perspectiveTransform(np.float32([[p]]),M_)[0,0]);big=cv2.resize(im[1080:1430,1560:2000],None,fx=S,fy=S,interpolation=2);of=lambda p:(T(p)[0]-1560*S,T(p)[1]-1080*S);pol=lambda t,r:(r*np.cos(np.radians(t)),r*np.sin(np.radians(t)))
    cv2.fillPoly(big,[np.int32([of(p) for p in((-.47,.47),(-.47,-.47),(.47,-.47),(.47,.47))])],(38,92,168));I=(196,218,236);ln=lambda p,r,w=6:cv2.line(big,of(p),of(r),I,w,cv2.LINE_AA)
    C_=[pol(t,.2) for t in range(0,361,10)];[ln(C_[i],C_[i+1]) for i in range(36)]
    for k in range(8):
        t=22.5+45*k;e=pol(t,.32);ln(pol(t,.2),e);n_=pol(t+22.5,.40 if k%2 else .36);m=pol(t+45,.32);ln(e,n_);ln(n_,m)
        if k%2: ln(n_,(np.sign(round(n_[0],3))*.5 if abs(n_[0])>.1 else 0,np.sign(round(n_[1],3))*.5 if abs(n_[1])>.1 else 0))
    for t in range(0,360,30): ln(pol(t,.03),pol(t,.15),4);ln(pol(t-8,.12),pol(t+8,.12),4)
    for sx in(-1,1):
        for sy in(-1,1):
            for t in range(0,360,45): d=pol(t,.075);ln((sx*.36,sy*.36),(sx*.36+d[0],sy*.36+d[1]),7)
    o=im.copy();o[1080:1430,1560:2000]=cv2.resize(big,(440,350),interpolation=cv2.INTER_AREA);return o
_,T1=cell('E',3,p1);l=L_(b,'sill-vase',0)
sheet('Z',3,2,[((a,'bedside-sconces',2,'L'),lamp(p0,a,560,800,685,629,96),695,640,330),((a,'bedside-sconces',2,'R'),lamp(p0,a,1960,2140,2051,630,96),2045,640,330),((b,'pouf',0,''),pouf(),1780,1260,520),((b,'bedside-sconces',2,'L'),lamp(p1,b,960,1110,1036,597,60),1050,620,270),((b,'bedside-sconces',2,'R'),lamp(p1,b,1840,2015,1918,611,80),1935,625,320),((b,'sill-vase',0,''),collage(p1,[l]),503,710,260)])
