from go import *
c=[190,50,1060,920]
t=PLAN['MB1-window']['prompt'].replace('the jar stands on the sill at its right end','its folds are uneven and hang softly, gathered small at the rings, with real woven linen texture, and it stands out from the wall with a soft shadow on its right; the jar stands with its whole foot on the sill at its right end, with a soft shadow on the sill towards the room')
t+=' The camera direction, the window, the shutters, the rod, the beams, the bedside table and the lamp are not touched. The white specks on the jar in image 2 are only dust in the photo: do not draw them.'
call('window',[crop(S+'s5.png',c),S+'MB1-window-board.jpg'],t,int(sys.argv[1]),ar='1:1')
