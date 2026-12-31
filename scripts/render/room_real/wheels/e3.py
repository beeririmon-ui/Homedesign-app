from e1 import E,Z
from lib import *
from concurrent.futures import ThreadPoolExecutor as T
def b0(): call('mb0-eb-1',[S+'E0a.png'],E+"Take out: 1. the green blanket with its fringe that lies across the bed: the cream duvet under it shows whole, one continuous cloth from the folded top edge down to the foot: its tufted cream lines go on under the place of the blanket, the curved tufted arches on the upper part and the vertical tufted lines on the front, all of the same cream, and the same window-shaped sun patches lie on it; 2. the wooden tray on the left bedside table (the bare table top); 3. the woven basket at the right edge (the wall corner, skirting and dark floor boards)."+Z)
def b1(): call('mb1-eb-1',[S+'E1a.png'],E+"Take out: 1. the thin wooden tray on the left bedside table behind the bed (the bare table top); 2. the woven basket at the lower right (the wall corner, the skirting and the floor boards); 3. the thin yellow strip beside the right side of the right bedside table (plain wall, skirting and floor); 4. the small wooden stick that touches the right side of the round lamp foot (the lamp and its round wooden foot stay, the foot is a whole clean disc). The floor lamp, bed, bench and both bedside tables stay."+Z)
if __name__=='__main__':
  with T(2) as t: list(t.map(lambda f:f(),[b0,b1]))
