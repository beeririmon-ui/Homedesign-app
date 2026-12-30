from lib import *
def go(n):
  call('mb0-uni-'+n,[S+'p3.png'],"Edit image 1: a photo of a bohemian bedroom in which a few parts were pasted. Return exactly the same picture, same camera, same framing, every object in exactly the same place, size, shape, pattern and colour, as one real photograph in which everything stood in the room when it was taken. Change only this: "
  "(1) seams and tone patches on the clay wall behind the floor lamp and at the right side wall: one even plaster, with one soft shadow. "
  "(2) the leather pouf at the lower right stands with its weight on the dark floor boards: narrow dark contact line, soft shadow to the right; it keeps its place and its large size, its lower edge almost touches the bottom of the picture. "
  "(3) the seagrass basket at the right edge stays cut by the picture edge, stands on the boards in the room corner with a soft shadow. "
  "(4) the olive cushion and the two rust pillows rest with their weight in the soft duvet, with natural folds; the fold of the duvet under them is one clean cloth. "
  "(5) the green gauze blanket: its upper edge lies softly on the duvet, a little uneven, with a thin soft shadow under it, not a clean cut. "
  "(6) the white vase on the window sill: soft natural edges, stands on the sill board with a soft shadow toward the room. "
  "LIGHT everywhere: one low warm sun from the window on the left, soft shade on sides facing right. The slanted sun patch with its fine slat bars on the niche, the straw plate and the headboard stay exactly as they are. No magazine rack, nothing added, nothing removed, no text. No cut edges, no halos, no outlines. Sharp, photographic, natural contrast, not HDR.")
go(sys.argv[1])
