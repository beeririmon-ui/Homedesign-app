import importlib;from go import *
exec(open(S+'67.py').read().split('\n',1)[1])
G='The glow on the wall is exactly as it is in image 1: small, close round the shade, no second patch under it, none on the ledge.'
run('wall-L','n4.png',1,extra=G,sub=[('The lamp throws a small warm glow on the wall behind it.','')])
