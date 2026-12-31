from view import *
M=json.load(open(S+'pub/manifest.json'));g=lambda s,n:[r['product'] for r in M['frames']['mb1']['slots'][s]['options'] if r['product']!=M['frames']['mb1']['slots'][s]['default']][n]
A0=pic(M,'mb0',{'bedding':g('bedding',0),'pillowcases':g('pillowcases',0)});A1=pic(M,'mb1',{'bedding':g('bedding',0),'pillowcases':g('pillowcases',0)});B0=rd('room-1-mb0.png');D0=pic(M,'mb0',{});D1=pic(M,'mb1',{})
show('a.jpg',A0[960:1130,600:1400],A1[930:1330,900:1600],A1[680:900,1180:1700],B0[1050:1400,300:900],D0[740:960,1130:1640],D1[680:900,1180:1700],z=1.7,cols=2)
show('b.jpg',*[cv2.resize(i,None,fx=.68,fy=.68,interpolation=3) for i in(D0,D1)],cols=1)
