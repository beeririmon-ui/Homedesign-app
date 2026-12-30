import sys,cv2;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_whole_b1');from mk import *
R='/home/user/homedesign-app/assets/renders/';A=R+'fb119-rooms-2026-12-18/'
P={'living-room':R+'living-room/boho/m0b-2026-12-09/plate-PB2.png','master':A+'master/plate-mediterranean-master-MB0.jpg','master-mb1':A+'master/plate-mediterranean-master-MB1.jpg','bath':A+'bath-gemini/plate-mediterranean-bath-B2-t0.jpg','bath-b1':A+'bath-gemini/plate-mediterranean-bath-B1-t0.jpg'}
for k,p in P.items(): cv2.imwrite(f'w-{k}-plate.png',towork(cv2.imread(p)));cv2.imwrite(f'w-{k}-before.png',towork(cv2.imread(k+'-before.png')))
