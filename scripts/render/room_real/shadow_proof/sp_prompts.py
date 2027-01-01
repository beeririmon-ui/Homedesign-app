"""FB174 wording: the light once, the state of the thing (open shade / sun patch), no shadow order for any object."""
LIGHT=("Light in this room: late-afternoon sun enters through ONE window in the left wall and travels from left to right, slightly toward the bed wall, "
 "falling at about 35 degrees. Direct sun reaches only a few patches; everything else is lit by the soft, broad skylight of that same window. "
 "The wall lamps are weak and warm; in this daylight they add a glow to the plaster next to them and nothing more. ")
KEEP=("Keep every object exactly as it is: same shape, size, position, colour and texture, pixel for pixel. Keep the framing, the plaster texture, the wood and the textiles. "
 "Change only how the surfaces around the named objects receive the light.")
T1=dict(
 shelf="This is a crop of a photograph of a bedroom; the window is outside the crop, to the left. "+LIGHT+
  "In this crop the direct sun is: the warm streak on the plaster at the far left, the bright spot at the left end of the plaster ledge, and the bright patch on the wooden headboard under it. "
  "The two ceramic vases stand on the plaster ledge in open shade, outside every sun patch, a few centimetres in front of the wall. "
  "The picture was assembled, and the plaster and the ledge around the two vases are still flat and unlit, as if the vases were not there. "
  "Finish the photograph: show the ledge and the wall around the two vases as a camera would record them in this light. "+KEEP,
 right="This is a crop of a photograph of a bedroom; the window is outside the crop, far to the left, beyond the bed. "+LIGHT+
  "No direct sun reaches this corner: the bed, the pillows and the headboard stand between the window and the bedside table. "
  "The clay pitcher, the small clay jar and the two flat black iron plates stand on the wooden bedside table in open shade, about 15 cm in front of the plaster wall. "
  "The picture was assembled, and the table top and the wall around these objects are still flat and unlit, as if the objects were not there. "
  "Finish the photograph: show the table top and the wall around them as a camera would record them in this light. "+KEEP,
 left="This is a crop of a photograph of a bedroom with its window. "+LIGHT+
  "The white amphora stands on the window sill in the direct sun that comes in through the glass behind it, like the sunlit wooden shutter next to it with the branch shadows on it. "
  "The small sculptural vase stands on a wooden tray on the bedside table, behind the sheer curtain, in open shade. "
  "The picture was assembled, and the sill around the amphora and the tray, the table and the wall around the small vase are still flat, as if the objects were not there. "
  "Finish the photograph: show these surfaces as a camera would record them in this light. "+KEEP)
# the ONE alternative after right-1 painted two silhouette copies on the wall: the sun's direction is not mentioned at all for a zone in open shade
# (in take 1 "travels from left to right" was read as a beam across this corner), the light is described by its quality, and the crop is wider.
SHADE=("Light in this part of the room: no direct sun reaches it. It is lit only by daylight that has already bounced around the white room from a window far away on the left: "
 "soft, diffuse and nearly shadowless, like the light of an overcast day, a little brighter on the side that faces the window. "
 "The lamps are weak and warm; in this daylight they add a small glow to the plaster next to them and nothing more. ")
ALT=dict(
 rightw="This is a crop of a photograph of a bedroom. "+SHADE+
  "The clay pitcher, the small clay jar and the two flat black iron plates stand on the wooden bedside table in this open shade, about 15 cm in front of the plaster wall. "
  "The picture was assembled, and the table top and the wall around these objects are still flat, as if the objects were not there. "
  "Finish the photograph: show the table top and the wall around them as a camera would record them in this diffuse light. "+KEEP,
 shelf="This is a crop of a photograph of a bedroom. "+SHADE+
  "The only direct sun in this crop is the warm streak on the plaster at the far left, the bright spot at the left end of the plaster ledge and the bright patch on the headboard under it. "
  "The two ceramic vases stand on the plaster ledge in the open shade, a few centimetres in front of the wall. "
  "The picture was assembled, and the plaster and the ledge around the two vases are still flat, as if the vases were not there. "
  "Finish the photograph: show the ledge and the wall around the two vases as a camera would record them in this diffuse light. "+KEEP)
# MB0, the one zone that cannot be carried over from MB1 (the sill is a 15 px sliver there, the shutter is another plane). No rough shadow in the input:
# the painted sill of MB0 does not lie on the plan's sill plane, so a projection along the sun vector does not land on it.
MB0=dict(
 sill0="This is a crop of a photograph of a bedroom with its window at the left. "+LIGHT+
  "The white amphora stands on the deep window sill in the direct sun that comes in through the glass behind it, like the sunlit patch of the sill next to it and the sunlit wooden shutter with the branch shadows on it. "
  "The picture was assembled, and the sill and the shutter around the amphora are still flat, as if the amphora were not there. "
  "Finish the photograph: show the sill and the shutter around the amphora as a camera would record them in this light. "
  "The small vase on the bedside table behind the sheer curtain stands in open shade and is already finished. "+KEEP)
# ---- round 2 (2027-01-01, second cap $0.70) ----
# right table: the wall of rightw-alt is kept; only the table top is asked for. The defect is named ("as if pasted"), no shadow is ordered.
R2=dict(
 rightw="This is a crop of a photograph of a bedroom. "+SHADE+
  "The clay pitcher, the small clay jar and the two flat black iron plates stand on the wooden bedside table in this open shade, about 15 cm in front of the plaster wall. "
  "They are heavy, rough-bottomed pieces that rest with their whole base on the wood. "
  "The picture was assembled. The wall behind them is already finished; keep it as it is. The table top under and between the objects is still evenly lit, as if they had been pasted on it. "
  "Finish the photograph: show the table top around their bases as a camera would record it in this diffuse light. "+KEEP,
 sill0="This is a crop of a photograph of a bedroom with its window at the left. "+LIGHT+
  "The sun is low and reaches the window through the branches of an olive tree and old glass, so it is a little diffused: what it casts is clear next to the object and loses its edge within a hand's width. "
  "The white amphora stands on the deep window sill in this direct sun that comes in through the glass behind it, like the sunlit patch of the sill next to it and the sunlit wooden shutter with the blurred branch shadows on it. "
  "The picture was assembled, and the sill and the shutter around the amphora are still flat, as if the amphora were not there. "
  "Finish the photograph: show the sill and the shutter around the amphora as a camera would record them in this light. "
  "The small vase on the bedside table behind the sheer curtain stands in open shade and is already finished. "+KEEP,
 sconces="This is a crop of a photograph of a living room. Light in this room: late-afternoon sun enters through the balcony door far to the left. On this wall the direct sun reaches only the dappled patch low at the left, below the left wall lamp, and the lower part of the wall under the picture frames. "
  "The upper part of the wall, where the two rattan wall lamps hang, is in open shade: soft, diffuse daylight. Both lamps are switched on and give a small warm glow on the plaster right around their shades. "
  "The picture was assembled, and the plaster around the two lamps is still flat, as if the lamps were not there. "
  "Finish the photograph: show the plaster around the two lamps as a camera would record it in this light. "+KEEP)
R2['shelf']=("This is a crop of a photograph of a bedroom; the window is outside the crop, to the left. "+LIGHT+
  "In this crop the direct sun is: the warm streak on the plaster at the far left, the bright spot at the left end of the plaster ledge, and the bright patch on the wooden headboard under it. "
  "The two ceramic vases stand on the plaster ledge in open shade, outside every sun patch, a few centimetres in front of the wall. "
  "The picture was assembled. The rustic vase on the left and the plaster around it are already finished; keep them as they are. "
  "The plaster and the ledge around the white vase on the right are still flat and unlit, as if the vase were not there. "
  "Finish the photograph: show the ledge and the wall around the white vase as a camera would record them in this light, the same light that the left vase stands in. "+KEEP)
# sill, take 2 of round 2: r2-1 gave a softer edge but a complete same-size outline of the amphora with both handles on the shutter.
# Added: where the shutter stands relative to the sun (the light rakes along it), still no word about the shadow itself.
R2B=dict(sill0=R2['sill0'].replace("The picture was assembled,","The shutter leaf is folded back against the window reveal, about 25 cm behind the amphora and to its right, nearly parallel to the sun's path, so the low sun only rakes along its boards at a flat angle. The picture was assembled,"))
# ---- round 3 ----
R3=dict(mag="This is a crop of a photograph of a bedroom; the window is far outside the crop, to the left. "+LIGHT+
  "In this crop the direct sun is only the warm patch on the floor tiles along the bottom edge. "
  "The black iron magazine holder with the woven cane sides stands on the terracotta tiles next to the wall in open shade, above that patch. "
  "The picture was assembled, and the tiles under the holder and around its feet are still a flat smear without joints, as if the holder were not there. "
  "Finish the photograph: show the tiles and their joints under and around the feet of the holder as a camera would record them in this open shade. "+KEEP)
