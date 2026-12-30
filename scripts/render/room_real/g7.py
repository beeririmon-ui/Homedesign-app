from g5 import *
P=("Edit image 1: a photo of a bohemian bedroom in which some parts were pasted. Return exactly the same picture, same camera, same framing, every object in the same place, size and shape, as one real photograph where everything was standing in the room when it was taken. Change only this: "
"(1) the leather pouf of image 2: whole and square down to its bottom, standing flat on the floor boards in the floor's perspective; remove the leftover of an older pouf under it; ONE white seam in the middle of each side; the sun patch from the window crosses its left side and top, its right side is in warm shade, soft shadow to the right. "
"(2) the bedside table right of the bed: one piece of dark brown walnut from top to floor, no step, no lighter leftover; remove the pink tint on the wall round the candlesticks; wall is plain warm-grey plaster. "
"(3) on the tray left of the bed stand only two things, the tall cream vase with fine HORIZONTAL ribs and one small shallow cream dish; remove the cup. "
"(4) the green blanket: a slightly deeper olive green, same thin crinkled gauze. "
"(5) both wall lamps are the product of image 3: flat round pale wood base, short chrome joint, thick pale wooden neck, round open bamboo lattice globe; soft glow and a faint lattice shadow on the plaster. "
"(6) the vase on the sill is the product of image 4, slim matt white wrinkled clay with a slanted pinched mouth, backlit by the window, soft edges, soft shadow over the sill board toward the room. "
"LIGHT everywhere: one low warm sun from the window on the left; its window-shaped patches run over niche, straw plate, headboard, pillows, cushion, bed, pouf and floor; sides facing right are in soft shade; shadows fall to the right, soft, dark only at the contact line. The straw plate stays exactly as it is. Images 2 to 4 only show how the products look. No cut edges, no halos, nothing floating, nothing added, no text. Sharp, photographic.")
def mb0():
  A=R+'assets/renders/room-whole-boho-master-2026-12-30/mb0--v2.png';i=cropto(A,(1040,200,1680,560),'in-p0.png')
  call('mb0-plate-'+sys.argv[2],[i,r+'plate-1.img'],"Edit image 1, a niche wall. Replace the round straw wall plate by the real product of image 2 in exactly the same place and the same size: a round flat plate of chunky braided corn husk in a spiral, pale natural ivory. It hangs flat on the plaster; the edge of the window-shaped sun patch crosses it exactly where it crosses it now, left part in warm sun, the rest in soft shade, with the braid throwing tiny shadows; thin soft shadow along its lower right rim."+T)
def uni(): call('mb1-u'+sys.argv[2],[S+'c5.png',r+'pouf-1.img',r+'sconce-0.img',r+'sill-2.img'],P)
globals()[sys.argv[1]]()
