from lib import *
r=lambda n,v:rd(f'room-{n}-{v}.png')
show('a.jpg',*[r(n,'mb0')[700:1080,560:1920] for n in(0,1,2)],z=1.25,cols=1)
show('b.jpg',*[r(n,'mb1')[640:1000,860:2040] for n in(0,1,2)],z=1.4,cols=1)
show('c.jpg',*[x for n in(0,1) for x in(r(n,'mb0')[840:1030,540:860],r(n,'mb0')[900:1030,1900:2220],r(n,'mb1')[700:860,860:1100],r(n,'mb1')[820:960,1760:2060])],z=2.2,cols=4)
show('d.jpg',*[x for n in(0,1) for x in(r(n,'mb0')[500:800,560:860],r(n,'mb0')[500:800,1900:2200],r(n,'mb1')[460:720,880:1140],r(n,'mb1')[460:760,1780:2080])],z=1.6,cols=4)
