from b3 import *
bx=(1190,765,1570,945);show('s1.jpg',V3['mb0'],comp('mb0'),comp('mb0',{'pillowcases':'khaki'}),comp('mb0',off=('cushions',)),box=bx,z=2.6,cols=2)
bx=(2190,1210,2500,1530);show('s2.jpg',V3['mb1'],comp('mb1'),comp('mb1',off=('magazine-holder',)),box=bx,z=2.4,cols=3)
bx=(380,1010,980,1480);show('s3.jpg',V3['mb0'],comp('mb0',{'throw':'linen'}),comp('mb0',{'throw':'linen','bedding':'washed'}),comp('mb0',{'throw':'muslin'}),box=bx,z=1.5,cols=2)
bx=(2180,1220,2480,1530);q={'bedding':'washed'};show('s4.jpg',V3['mb0'],comp('mb0',q),comp('mb0',{**q,'pouf':'knit'}),comp('mb0',{**q,'throw':'linen'}),comp('mb0',q,off=('pouf',)),comp('mb0',q,off=('pouf','throw')),box=bx,z=2.4,cols=3)
wr('lin.png',comp('mb0',{'throw':'linen'}));wr('l-s.jpg',cv2.resize(comp('mb0',{'throw':'linen'}),None,fx=.6,fy=.6,interpolation=3))
