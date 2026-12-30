import sys,cv2,ed;from specs import S
b,o,*n=sys.argv[1:];im=ed.pic(b,0)
for k in n: im=ed.apply(im,k,S[k])
cv2.imwrite(o,im.clip(0,255).round().astype('uint8'))
