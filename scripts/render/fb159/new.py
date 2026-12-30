"""new.py ($0): new colours for wheels with fewer than 3 options, from the current layer; the shape does not change."""
from lib import *
X=[('dining-d2.mediterranean','tea-towel',0),('entry-h0.nordic','bench-cushion',0),('entry-ht.japandi','bench-cushion',0),('entry-h0.modern-country','bench-cushion',0),('dining.mediterranean','bench-pad',0),('dining-d2.mediterranean','bench-pad',0),('master.nordic','magazine-holder',0),('master-mb1.nordic','magazine-holder',0),('work.nordic','magazine-holder',0),('master.japandi','planter',0),('master-mb1.japandi','planter',0),('boy.nordic','pillowcase',0),('boy.japandi','pillowcase',0),('girl.japandi','pillowcase',0),('boy.mediterranean','pillowcase',0),('girl.mediterranean','pillowcase',0),('master.boho','cushions',0),('dining.boho','table-runner',1),('work.japandi','chair-throw',1)]
import sys
PO={'nh':[(8,1306),(14,1303),(100,1280),(250,1243),(400,1204),(610,1190),(677,1188),(676,1195),(670,1200),(250,1381),(240,1384),(230,1383),(20,1354),(8,1350),(6,1330)],
'ch':[(95,1285),(102,1276),(115,1269),(250,1225),(400,1175),(470,1150),(485,1145),(500,1145),(640,1170),(650,1175),(656,1198),(640,1204),(600,1221),(500,1266),(350,1333),(300,1350),(285,1356),(270,1356),(250,1350),(110,1313),(97,1303)],
'm1':[(777,1262),(782,1254),(790,1250),(900,1212),(1000,1184),(1100,1152),(1200,1120),(1490,1030),(1510,1024),(1540,1025),(1700,1050),(1712,1058),(1713,1090),(1708,1100),(1690,1108),(1000,1400),(990,1399),(785,1325),(772,1300)],
'm2':[(76,1240),(80,1232),(95,1225),(200,1190),(300,1152),(400,1119),(410,1118),(515,1128),(524,1132),(525,1155),(480,1172),(400,1212),(250,1288),(238,1293),(225,1293),(85,1272),(78,1258)]}
# id: index in X, polygon or mode, target L a b, contrast, colour name, sku, axis values
E={'e-tow':(0,'all',(64,2.2,7),.62,'linen','12000059652334994'),
'e-nhw':(1,'nh',(83,1.2,6.5),.62,'rice white','12000045641914323'),
'e-nhg':(1,'nh',(52,1.6,3),1.0,'light gray','12000045641914288'),
'e-chb':(3,'ch',(76,2.2,15),1.05,'beige','12000051878164465'),
'e-m1w':(4,'m1',(76,1.8,9),.7,'rice white','12000045641914328'),
'e-m2w':(5,'m2',(80,1.2,8.5),.7,'rice white','12000045641914328'),
'e-mg0':(6,'felt',(66,.6,4),.55,'light gray','CJYD276054801AZ'),
'e-mg1':(7,'felt',(66,.6,4),.55,'light gray','CJYD276054801AZ'),
'e-mgw':(8,'felt',(66,1.4,4),.55,'light gray','CJYD276054801AZ'),
'e-pl0':(9,'all',(35,.4,1.2),1.0,'grey','CJJT154204203CX'),
'e-pl1':(10,'all',(35,.4,1),1.0,'grey','CJJT154204203CX'),
'e-pmb':(14,'all',(62,3.2,13),.6,'linen','12000048653852345'),
'e-pmg':(15,'all',(62,3.6,14),.6,'linen','12000048653852342'),
'e-cub':(16,'all',(66,3.8,14.5),.65,'linen','12000048653852341'),
'e-run':(17,'all',(38,.6,25),.9,'olive green','12000044133070199')}
def dye(j):
    n,mode,t,k,_,_=E[j];f,s,i=X[n];o0=ST[f]['slots'][s]['opts'][i];L=rd(o0['layer']);q=lab(L);a=L[...,3]>0
    if mode=='all': w=a.astype(np.float32)
    elif mode=='felt':
        c=np.hypot(q[...,1],q[...,2]);m=(blur(q[...,0],1)<50)&(blur(c,1)<9)&a
        m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8));m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
        n_,lb,sc,_=cv2.connectedComponentsWithStats(m);m=np.isin(lb,1+np.nonzero(sc[1:,4]>250)[0]).astype(np.float32);w=np.clip((blur(m,1)-.3)/.5,0,1)*a
    else:
        z=np.zeros((H*4,W*4),np.uint8) if 0 else None
        b=bb(L,4);k4=4;m=np.zeros(((b[3]-b[1])*k4,(b[2]-b[0])*k4),np.uint8);cv2.fillPoly(m,[np.int32([((x-b[0]+.5)*k4,(y-b[1]+.5)*k4) for x,y in PO[mode]])],255)
        w=np.zeros((H,W),np.float32);w[b[1]:b[3],b[0]:b[2]]=cv2.resize(m,(b[2]-b[0],b[3]-b[1]),interpolation=cv2.INTER_AREA)/255.;w=blur(w,.7)*a
    co=(w>.95)&(L[...,3]>250);med=np.median(q[co],0)
    l2=t[0]*(np.maximum(q[...,0],1)/med[0])**k;top=95;l2=np.where(l2>top-8,top-8+8*(1-np.exp(-(l2-top+8)/8)),l2)
    ff=np.clip(l2/t[0],.2,1.25)**.6*np.clip((100-l2)/(100-t[0]),.3,1)**.4
    da=np.clip(blur(q[...,1]-med[1],2),-3,3)*.25;db=np.clip(blur(q[...,2]-med[2],2),-4,4)*.25
    C=bgr(np.dstack([l2,t[1]*ff+da,t[2]*ff+db]))
    o=L.astype(np.float32);o[...,:3]=L[...,:3]*(1-w[...,None])+C*w[...,None];o=np.clip(o+.5,0,255).astype(np.uint8);o[~a]=0
    if mode=='m1':      # the notch and the light scraps along the far edge: one straight edge, closed with the cloth beside it
        b=bb(L,4);m=np.zeros(((b[3]-b[1])*4,(b[2]-b[0])*4),np.uint8);cv2.fillPoly(m,[np.int32([((x-b[0]+.5)*4,(y-b[1]+.5)*4) for x,y in PO[mode]])],255)
        M=np.zeros((H,W),np.float32);M[b[1]:b[3],b[0]:b[2]]=cv2.resize(m,(b[2]-b[0],b[3]-b[1]),interpolation=cv2.INTER_AREA)/255.;M=blur(M,.6)
        core=(cv2.erode((M>.97).astype(np.uint8)*(L[...,3]>250),np.ones((9,9),np.uint8))>0).astype(np.float32);c=o[...,:3].astype(np.float32)
        yy,xx=np.mgrid[0:H,0:W];top=(yy<1262-(xx-775)*.327+30)&(xx>800)&(xx<1500)
        donor=np.roll(np.roll(c,-22,0),70,1) if 0 else c[np.clip(yy+36,0,H-1),xx];good=(core>0)
        fill=(M>.02)&top&~good
        nn=blur(c*core[...,None],5);dd=blur(core,5)[...,None];lo=np.where(dd>1e-4,nn/np.maximum(dd,1e-6),donor)
        dl=blur(donor*(core[np.clip(yy+36,0,H-1),xx])[...,None],5)/np.maximum(blur(core[np.clip(yy+36,0,H-1),xx],5)[...,None],1e-6)
        c=np.where(fill[...,None],lo+(donor-dl)*(core[np.clip(yy+36,0,H-1),xx][...,None]),c)
        al=np.where(top,M*255,o[...,3]);al=np.where((yy<1262-(xx-775)*.327-12)&(xx<1300)|(xx<765),0,al)
        o=np.clip(np.dstack([c,al])+.5,0,255).astype(np.uint8);o[o[...,3]==0]=0
    return f,s,o0,L,o
if __name__=='__main__':
    T=[]
    for j in sys.argv[2:]:
        f,s,o0,L,o=dye(j);S1=rd(o0['shadow']);np.savez_compressed(f'{SC}/v/{j}.npz',o=o,s=S1);b=bb(o,60)
        T+=[tile(crop(f,b,{s:(o0['layer'],S1)}),460,330,j+' '+f+' now'),tile(crop(f,b,{s:(o,S1)}),460,330,E[j][4])]
    sheet(T,4,f'{SC}/v/{sys.argv[1]}.jpg')
