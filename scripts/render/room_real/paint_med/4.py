from go import *
b=[400,800,1600,1475]
# towel and the linen close round it
poly=[[(425,945),(560,895),(720,868),(840,872),(960,884),(1080,896),(1200,918),(1400,945),(1520,965),(1565,1010),(1590,1095),(1480,1120),(1330,1180),(1270,1260),(1215,1250),(1150,1110),(900,1040),(640,985),(425,965)]]
back(S+'s1.png',b,S+'towel-1.png',S+'s2.png',poly,f=12)
p=PLAN['MB1-pillows'];c=p['crop'];cv2.imwrite(S+'v.png',crop(S+'s2.png',[380,800,1660,1520]))
t=p['prompt'].replace('corners uneven;','corners uneven and soft, each lower edge pressed into the linen so that the linen rises a little round it, a dent in the pillow where the cushion presses, real linen weave and small creases as on the board, no outline around them, no light line under them;')
call('pillows',[crop(S+'s2.png',c),S+'MB1-pillows-board.jpg'],t,1)
