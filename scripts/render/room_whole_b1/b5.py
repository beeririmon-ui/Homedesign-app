from bl import *
W={'living':'living-room','mb0':'master','mb1':'master-mb1','b2':'bath','b1':'bath-b1'}
b=B.load('n-mb1.png')
b=put(b,'e-V1-t1.png',J['V1'][1],'245,622 405,622 405,800 245,800',14);b=put(b,'e-V2-t1.png',J['V2'][1],'1770,765 2020,765 2020,945 1770,945',14);S('n-mb1v.png',b)
# one global white balance per room: the median colour of the unchanged plaster goes back to the colour it has in the empty plate (3 gains, luminance kept)
for k,w in W.items():
    b=B.load('n-mb1v.png' if k=='mb1' else f'n-{k}.png');p=B.load(f'w-{w}-plate.png');g=lambda i:cv2.GaussianBlur(i,(0,0),12)
    x,y=g(b),g(p);lx,ly=x@[.114,.587,.299],y@[.114,.587,.299];sat=(y.max(2)-y.min(2))/(y.max(2)+1)
    m=(np.abs(lx-ly)<22)&(ly>90)&(ly<235)&(sat<.22);r=np.median(y[m]/x[m],0);q=np.median(x[m],0);r=r*(q@[.114,.587,.299])/((q*r)@[.114,.587,.299])
    print(k,'plaster px %.2f'%m.mean(),'gains bgr',r.round(3));S(f'w-{k}-final.png',b*r)
