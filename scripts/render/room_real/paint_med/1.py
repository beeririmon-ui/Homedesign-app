from go import *
import shutil;shutil.copy(C71+'med/base-MB1.png',S+'s0.png')
p=PLAN['MB1-bed'];t=p['prompt'].replace('there is no other cloth and no old fringe.','there is no other cloth and no old fringe. The pasted bed linen is blurred and too smooth: photograph it as real washed linen with a fine visible weave, deep soft irregular folds down the foot and the side of the bed, small creases on top, one sewn hem; the towel has its woven cotton weave, slight waves, and lies in soft contact with the linen.')
call('bed',[crop(S+'s0.png',p['crop']),S+'MB1-bed-board.jpg'],t,int(sys.argv[1]))
