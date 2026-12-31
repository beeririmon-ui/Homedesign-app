from b3 import *
P=layers('mb0','pouf','cognac');o=P['object'];a=o[...,3:]/255;g=layers('mb0','throw','green');ga=g['object'][...,3:]/255
f=lambda x,k:x[...,:3]*k+np.float32([255,0,255])*(1-k);b=(2235,1240,2445,1530)
w=layers('mb0','bedding','washed')['object'];l=layers('mb0','throw','linen')
show('q1.jpg',f(o,a),P['dark'][...,:3],P['light'][...,:3]*2,f(g['object'],ga),g['dark'][...,:3],f(w,w[...,3:]/255),fr(A+MAN['frames']['mb0']['plate']),V3['mb0'],box=b,z=2.4,cols=4)
c=layers('mb0','cushions','avocado');k=c['object'][...,3:]/255;pl=layers('mb0','pillowcases','khaki')['object']
show('q2.jpg',f(c['object'],k),c['dark'][...,:3],fr(A+MAN['frames']['mb0']['plate']),f(pl,pl[...,3:]/255),V3['mb0'],box=(1440,850,1570,945),z=6,cols=2)
show('q3.jpg',f(c['object'],k),c['dark'][...,:3],V3['mb0'],box=(1200,770,1470,945),z=4,cols=2)
