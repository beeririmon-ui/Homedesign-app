"""assemble.py <base.png> <out.png> <name>[:x0,y0,x1,y1] ... : put accepted crop edits together. Each c/<name>-new.png is the full frame with one region changed; its changed pixels are taken (optionally only inside a rectangle; 'name@base' takes the cleaned empty-room base instead)."""
import sys,cv2,numpy as np
S='/tmp/claude-0/s/413234451779/scratchpad/rwb2/'
import json,os
def go(b,o,ns):
    im=cv2.imread(S+b);ref=im.copy()
    for n in ns:
        n,_,r=n.partition(':');k,_,w=n.partition('@');f=cv2.imread(S+f'c/{k}-{"base" if w else "new"}.png')
        x0,y0,x1,y1=map(int,r.split(',')) if r else json.load(open(S+f'c/{k}-m.json'))['crop']
        a=f[y0:y1,x0:x1];d=(np.abs(a.astype(int)-ref[y0:y1,x0:x1]).max(2)>0);im[y0:y1,x0:x1][d]=a[d]
    cv2.imwrite(S+o,im)
if __name__=='__main__': go(sys.argv[1],sys.argv[2],sys.argv[3:])
