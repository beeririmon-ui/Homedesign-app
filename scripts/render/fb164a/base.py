"""base.py: the pictures of the rooms without what the new product takes the place of (0 calls)"""
import sys,os; sys.path.insert(0,'/home/user/homedesign-app/scripts/render')
import cv2,numpy as np; import fb158_lib as F
W=os.environ.get('W164','/tmp/claude-0/s/413234451779/scratchpad/fb164a/')
ONTABLE=('table-runner','centerpiece-vase','candle-holders','vase-sprig')
def tableset(f): return ONTABLE+(('bowl',) if f=='dining.modern-country' else ())
def base(f,skip,name):
    b=F.picture(f,skip=skip); cv2.imwrite(W+f'work/{name}.png',np.uint8(np.clip(b,0,255).round())); return b
if __name__=='__main__':
    for s in('modern-country','nordic','warm-modern','japandi','boho'):
        for r in('dining','dining-d2'): base(f'{r}.{s}',tableset(f'{r}.{s}'),f'{r}.{s}-notable')
