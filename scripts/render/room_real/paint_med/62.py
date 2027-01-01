from go import *
back(S+'m0.png',[0,0,2720,1530],S+'MB0-bed-1.png',S+'n1.png',[[(-50,-50),(2770,-50),(2770,1580),(-50,1580)]],f=2,gainon=False)
a=cv2.imread(S+'n1.png').astype(np.float32);m0=cv2.imread(S+'m0.png').astype(np.float32);a*=np.clip((cv2.GaussianBlur(m0,(0,0),90)+3)/(cv2.GaussianBlur(a,(0,0),90)+3),.88,1.12);cv2.imwrite(S+'n1.png',a.clip(0,255).astype(np.uint8))
# the painted linen of MB1's foot end as the guide for the foot end here
g=cv2.imread(S+'bed-1.png');k=2752/1440.;f=lambda P:np.float32([((x-150)*k,(y-720)*k) for x,y in P])
src=f([(505,978),(1135,1118),(1055,1300),(350,1165)]);dst=np.float32([(430,1225),(2260,1225),(2420,1610),(190,1610)])
t=cv2.warpPerspective(g,cv2.getPerspectiveTransform(src,dst),(2720,1530),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT).astype(np.float32)
Y,X=np.mgrid[:1530,:2720].astype(np.float32);z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32([(470,1262),(560,1235),(1000,1215),(1700,1205),(2100,1240),(2205,1290),(2260,1380),(2330,1530),(260,1530),(330,1420),(400,1330)])],255);w=cv2.GaussianBlur(z,(0,0),12).astype(np.float32)[...,None]/255
lo=lambda i:cv2.GaussianBlur(i,(0,0),170);t*=np.clip((lo(a)/lo(t)).mean(2,keepdims=True),.8,1.2)*.95
o=a*(1-w)+t*w;cv2.imwrite(S+'n1in.png',o.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v2.jpg',o[900:],[1,90])
