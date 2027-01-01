from go import *
p=PLAN['MB1-pillows'];c=p['crop']
back(S+'s2.png',c,S+'pillows-1.png',S+'s3.png',[[(1075,705),(1725,705),(1725,930),(1670,945),(1560,930),(1440,908),(1180,892),(1070,880)]],f=12)
cv2.imwrite(S+'v.png',crop(S+'s3.png',[1040,640,1800,1060]))
p=PLAN['MB1-wall-L'];c=p['crop']
t=p['prompt'].replace('The vase stands on the white plaster ledge.','The vase stands on the white plaster ledge, its foot a little back from the front edge of the ledge, a soft shadow on the ledge and on the wall to its right.')
call('wall-L',[crop(S+'s3.png',c),S+'MB1-wall-L-board.jpg'],t,1)
