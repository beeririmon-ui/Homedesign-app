from g5 import *
def win():
  box=(60,0,1000,940);i=cropto(S+'b2.png',box,'in-win3.png');call('mb1-win3-'+sys.argv[2],[i],K['win2'][2]+T,ar='1:1')
def comp():
  back(S+'b2.png',(300,810,1580,1530),S+'mb1-blanket-1.png','c1.png')
  back(S+'c1.png',(1780,480,2100,660),S+'mb1-rsc-1.png','c2.png',f=12)
  back(S+'c2.png',(60,0,1000,940),S+'mb1-win3-1.png','c3.png',[(110,-40),(860,-40),(860,800),(110,800)])
  back(S+'c3.png',(1660,800,2140,1070),S+'mb1-table-1.png','c4.png',[(1720,892),(2030,892),(2055,925),(2055,1100),(1700,1100),(1700,960)],f=6)
  back(S+'c4.png',(1500,1040,2100,1378),S+'mb1-pouf-1.png','c5.png',[(1590,1160),(1790,1085),(1985,1165),(1985,1340),(1790,1378),(1600,1330)],f=6)
  cv2.imwrite(S+'cv.jpg',cv2.resize(cv2.imread(S+'c5.png'),(1600,900)))
globals()[sys.argv[1]]()
