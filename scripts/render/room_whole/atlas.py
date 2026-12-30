"""room_whole/atlas.py: several small crops in ONE model call (contact sheet in, contact sheet out).
make(cells, cols, rows, size) -> sheet picture; back(sheet_result, base, cells, cols, rows) -> the canvas with every cell pasted back (hard, unblended: use rw.fit/lay after it).
cells: list of (canvas picture, (x0,y0,x1,y1)); every box must have the cell's aspect ratio (box() helps). A thin white gutter keeps the cells apart."""
import cv2,numpy as np
G=12
def cell(cols,rows,sz=(2752,1536)): return (sz[0]-G*(cols+1))//cols,(sz[1]-G*(rows+1))//rows
def box(cx,cy,w,cols,rows,sz=(2752,1536),W=2720,H=1530):
    cw,ch=cell(cols,rows,sz);h=w*ch/cw;x0=int(np.clip(cx-w/2,0,W-w));y0=int(np.clip(cy-h/2,0,H-h));return x0,y0,x0+int(w),y0+int(round(h))
def pos(i,cols,rows,sz=(2752,1536)): cw,ch=cell(cols,rows,sz);r,c=divmod(i,cols);return G+c*(cw+G),G+r*(ch+G),cw,ch
def make(cells,cols,rows,sz=(2752,1536)):
    s=np.full((sz[1],sz[0],3),255,np.uint8)
    for i,(im,b) in enumerate(cells):
        x,y,w,h=pos(i,cols,rows,sz);s[y:y+h,x:x+w]=cv2.resize(im[b[1]:b[3],b[0]:b[2]].clip(0,255).astype(np.uint8),(w,h),interpolation=cv2.INTER_LANCZOS4)
    return s
def back(res,base,i,b,cols,rows,sz=(2752,1536)):
    k=res.shape[1]/sz[0];x,y,w,h=[int(round(v*k)) for v in pos(i,cols,rows,sz)];o=base.copy()
    o[b[1]:b[3],b[0]:b[2]]=cv2.resize(res[y+3:y+h-3,x+3:x+w-3],(b[2]-b[0],b[3]-b[1]),interpolation=cv2.INTER_AREA if w>b[2]-b[0] else cv2.INTER_CUBIC);return o
