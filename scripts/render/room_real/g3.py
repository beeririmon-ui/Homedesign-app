from patch import *
B=S+'b2.png';A=R+'assets/renders/room-whole-boho-master-2026-12-30/mb0--v2.png';r=S+'ref/'
cv2.imwrite(B,cv2.resize(cv2.imread(S+'mb1-b2.png'),(2720,1530),interpolation=cv2.INTER_CUBIC))
T=" Keep the camera, framing, light direction (low warm sun from the window on the left, shadows fall to the right, soft, dark only at the contact line) and everything not named exactly as it is. One real photograph: no cut edges, no halos, nothing floating, nothing added, no text. Use the other images only for the look of the thing named, never their background."
X={'n':((1500,780,2140,1140+0),None),}
J={
'night':((1540,790,2260,1195),[S+'crop-table.png',r+'pouf-1.img',r+'pouf-2.img',r+'candle-4.img'],
 "Edit image 1, a corner of a bedroom. Replace the bedside table by the one of image 2, seen from this side: same place, same height and width as now, very dark brown wood, rounded top corners, one flat drawer above an open shelf. The wall behind it is plain warm-grey plaster down to the skirting: no pink. Replace the leather pouf by the real product of images 3 and 4, same place and size: soft square cushion of cognac leather with slightly bulging sides, ONE white seam down the middle of each side, white piping, on top a round medallion with a snowflake flower in a ring of stitched honeycomb shapes and a small flower motif in each corner; it presses softly on the floor boards and the sun patch crosses it. The two candlesticks become image 5: aged bronze, ribbed saucer, ribbed cup, scroll handle, no candle, both standing flat on the table top."),
'win':((100,0,940,473*1),[r+'sill-2.img'],None),
}
J['win']=((60,0,1000,529),[cropto(A,(0,0,400,1000),'crop-win.png'),r+'sill-2.img'],
 "Edit image 1, a window in the left wall of a bedroom. Image 2 shows the same window from the foot of the bed: it has no wooden shutters but two dark brown glazed casements that open into the room, three panes each. Replace both solid wooden shutters by these glazed casements, opened inward, attached to the same frame, about as wide as the shutters are now, seen in the correct perspective, daylight falling through their panes. Keep the reed roller blind, the opening, the sill board and the wall.")
J['sill']=((420,560,800,774),[r+'sill-2.img'],
 "Edit image 1, a window sill. Make the vase the real product of image 2: 30 cm high, slim, matt white clay with hand-pressed vertical wrinkles, a slanted pinched mouth with a dark opening; same place and height as now, standing flat on the sill board. The bright window is behind it, so its room side is in soft shade with a light rim, and it throws a soft shadow over the sill toward the viewer and right.")
J['left']=((800,440,1200,665+0),[r+'sconce-0.img',cropto(A,(560,760,860,1010),'crop-lt.png'),r+'dish-0.img'],
 "Edit image 1, the left bedside corner. On the wooden tray stand only two things: the tall cream vase with fine horizontal ribs of image 3 and one small shallow greyish cream stoneware dish, 8 cm wide; remove any third thing. The tray lies flat on the dark bedside table. The wall lamp becomes image 2, same place and size: flat round pale wood base on the wall, short chrome joint, wooden neck, round open bamboo lattice globe with a warm bulb, soft glow and a faint lattice shadow on the plaster to its right.")
J['blanket']=((300,860,1580,1530),[cropto(A,(420,1000,1700,1440),'crop-bl.png'),r+'throw-0.img'],
 "Edit image 1, a bed. The green blanket under the mustard throw must be the one of image 2: thin crinkled cotton gauze in fresh olive green with small irregular crinkles and a short frayed fringe, not a thick knitted waffle; image 3 shows the same cloth in another colour, how thin it is and how it falls. Same place, same outline as now, lying with natural weight on the tufted bedding, with the window-shaped sun patches bending over its folds. Keep the mustard throw, the bedding and the bench.")
J['rsc']=((1780,480,2100,660),[r+'sconce-0.img'],
 "Edit image 1. The wall lamp becomes the real product of image 2, same place and size: flat round pale wood base on the wall, short chrome joint, pale wooden neck, round open bamboo lattice globe with a warm bulb, a soft glow and a faint lattice shadow on the plaster.")
if __name__=='__main__':
  k=sys.argv[1];box,refs,p=J[k];x0,y0,x1,y1=box;y1=y0+round((x1-x0)*9/16)
  if y1>1530: y0-=y1-1530;y1=1530
  i=cropto(sys.argv[3] if len(sys.argv)>3 else B,(x0,y0,x1,y1),f'in-{k}.png');print(k,(x0,y0,x1,y1));call(f'mb1-{k}-{sys.argv[2]}',[i]+refs,p+T)
