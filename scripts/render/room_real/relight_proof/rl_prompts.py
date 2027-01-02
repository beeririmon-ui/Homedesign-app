"""FB175 wording: the object itself is photographed again in the room. No shadow is ordered for any object (FB174)."""
SHADE=("Light in this part of the room: late-afternoon daylight from ONE window far away on the left, outside the crop. Direct sun reaches only the small bright patch on the wooden headboard at the left; "
 "everything else is lit by soft daylight that has bounced around the white room, a little brighter on the side that faces the window. "
 "The lamps are weak and warm; in this daylight they add a small glow to what is right next to them and nothing more. ")
ZONE=dict(both=dict(crop=[1060,385,2180,1015]),
 shelf=dict(crop=[1180,309,2010,776],hold=dict(shelfL='blur',shelfR='flat',lamp='blur')),
 table=dict(crop=[1500,585,2160,956],hold=dict(pitcher='blur',jar='flat')))
def placeholders(img,M,hold):
  "take 2: the pasted object leaves the input, so that the model paints it and does not copy it. 'blur' = the object blurred 6 px inside its own outline (where its colours lie); 'flat' = its mean colour"
  import cv2,numpy as np
  out=img.copy()
  for k,how in hold.items():
    m=M[k];f=m.astype(np.float32)
    if how=='flat': out[m]=img[m].mean(0)
    else: out[m]=(cv2.GaussianBlur(img.astype(np.float32)*f[...,None],(0,0),6)/np.maximum(cv2.GaussianBlur(f,(0,0),6),1e-3)[...,None])[m]
  return out
REFS=dict(both=['shelfL','amph','lamp','jug','jar'],shelf=['shelfL','amph','lamp'],table=['jug','jar'])
TEXT={
 'both-1':"The first image is a crop of a photograph of a bedroom. "+SHADE+
  "The picture was assembled. Five objects in it were cut out of studio product photos and pasted in: the tall patina clay vase and the white sculptural two-handled vase on the plaster ledge, "
  "the woven-rope wall lamp on its wooden arm at the upper right, and the clay pitcher and the small clay jar on the wooden bedside table. "
  "They still carry the flat frontal light of the studio, its hard sharpness and a cut-out edge, so they look pasted on, unlike the pillows and the headboard, which were photographed here. "
  "Photograph these five objects again where they stand, with the same camera and lens as the rest of the room, so that they belong to this room's light: "
  "the side that faces the window a little lighter, the far side and the underside gently deeper, the same softness of focus and the same grain as the pillows and the wood next to them, "
  "and edges that meet the plaster and the wood the way a real object does. The wall lamp is switched on: its woven shade glows from the warm bulb inside it, and its wooden arm and disc are lit by the room. "
  "Each object stays the same product: the same outline, the same size, the same place, the same pattern of patina and of weave, the same colours. "
  "Images 2 to 6 are clean product photos of the five objects, in this order: tall patina vase, white two-handled vase, wall lamp, pitcher, small jar. Use them for identity only; do not copy their light. "
  "Keep everything else in the photograph exactly as it is: the framing, the plaster, the ledge, the headboard, the pillows, the bedside table, the two black iron plates and the shade of the floor lamp.",
 'shelf-2':"The first image is a crop of a photograph of a bedroom. "+SHADE+
  "The photograph is not finished. Three objects are still only placeholders, each a smooth patch with the exact outline, size and place of the object and its overall colours: "
  "a tall patina clay vase at the left of the plaster ledge, a white sculptural two-handled vase in the middle of the ledge, and a woven-rope wall lamp on a wooden arm and disc on the wall at the right. "
  "Photograph the real objects in these three places, with the same camera and lens as the rest of the room. Each one fills its placeholder exactly, to the outline. "
  "They are lit by this room and by nothing else: the side that faces the window a little lighter, the far side and the underside gently deeper, "
  "in the same softness of focus and the same grain as the headboard and the pillows, with edges that meet the plaster the way a real object does. "
  "The wall lamp is switched on: its woven shade glows from the warm bulb inside it, and its wooden arm and disc are lit by the room. "
  "Images 2 to 4 are studio product photos of the three objects, in this order: tall patina vase, white two-handled vase, wall lamp. They give the form, the surface, the pattern of patina and of weave and the colours, which must stay the same. "
  "They were taken under flat front light: do not copy their light. "
  "Keep everything else in the photograph exactly as it is: the framing, the plaster wall, the ledge, the headboard, the pillows and the shade of the floor lamp.",
 'table-2':"The first image is a crop of a photograph of a bedroom. "+SHADE.replace("Direct sun reaches only the small bright patch on the wooden headboard at the left; ","No direct sun reaches this corner; ")+
  "The photograph is not finished. Two objects on the wooden bedside table are still only placeholders, each a smooth patch with the exact outline, size and place of the object and its overall colours: "
  "a clay pitcher with one handle, and to its right a small round clay jar with a wide rim. "
  "Photograph the real objects in these two places, with the same camera and lens as the rest of the room. Each one fills its placeholder exactly, to the outline. "
  "They are lit by this room and by nothing else: the side that faces the window a little lighter, the far side and the underside gently deeper, "
  "in the same softness of focus and the same grain as the pillow and the wood of the table, with edges that meet the plaster and the wood the way a real object does. "
  "Images 2 and 3 are studio product photos of the two objects, in this order: pitcher, small jar. They give the form, the rough surface, the pattern of patina and the colours, which must stay the same. "
  "They were taken under flat front light: do not copy their light. "
  "Keep everything else in the photograph exactly as it is: the framing, the plaster wall, the ledge above, the pillow, the bedside table, the two black iron plates and the pole of the floor lamp.",
}
# ---- round 2 (2027-01-01, cap $0.50): every object a blurred-in-outline placeholder made of the seller cut; the features that must survive are named ----
HOLD=("The photograph is not finished. {n} still only placeholders: each is a blurred patch with the exact outline, size and place of the object, showing its true colours and where its lighter and darker areas lie, but no surface. ")
DO=("Photograph the real {o} in {p}, with the same camera and lens as the rest of the room. Each one fills its placeholder exactly, to the outline, and keeps the colours of its placeholder. "
 "They are lit by this room and by nothing else: the side that faces the window a little lighter, the far side and the underside gently deeper, ")
R2={
 'shelf-1':"The first image is a crop of a photograph of a bedroom. "+SHADE+HOLD.format(n="Two objects on the plaster ledge are")+
  "They are a tall patina clay vase at the left and a white sculptural two-handled vase at the right. "+DO.format(o="objects",p="these two places")+
  "in the same soft focus and fine grain as the headboard and the pillows below them, never sharper than they are, with edges that meet the plaster the way a real object does. "
  "What must survive, as in the product photos (images 2 and 3, in this order: tall vase, white vase): "
  "the tall vase is a chalky grey-beige jar with a short neck and a worn rim, with irregular rust-brown patches where the patina has flaked, the patches where the placeholder shows them; "
  "the white vase is matt off-white hand-modelled clay with an uneven flared mouth, two small ring handles on the neck, a lumpy belly and a flared foot. "
  "The product photos were taken under flat front light: do not copy their light. "
  "Keep everything else in the photograph exactly as it is: the framing, the plaster wall, the ledge, the headboard and the pillows.",
 'table-1':"The first image is a crop of a photograph of a bedroom. "+SHADE.replace("Direct sun reaches only the small bright patch on the wooden headboard at the left; ","No direct sun reaches this corner; ")+
  HOLD.format(n="Two objects on the wooden bedside table are")+"They are a clay pitcher with one handle, and to its right a small clay jar. "+DO.format(o="objects",p="these two places")+
  "in the same soft focus and fine grain as the pillow and the wood of the table, never sharper than they are, with edges that meet the plaster and the wood the way a real object does. "
  "What must survive, as in the product photos (images 2 and 3, in this order: pitcher, small jar): "
  "the pitcher is overall a LIGHT cream-tan, chalky, with rust-brown patches and dark speckles, as light as its placeholder; it has a flared rim with a small pouring lip at the left and one thin handle that leaves the rim and returns to the shoulder at the right; "
  "the small jar has a short neck with a wide flared rim and a round belly, light cream with large irregular mottled rust-brown patches of patina where the placeholder shows them, not an even speckle. "
  "The product photos were taken under flat front light: do not copy their light, but do not make the objects darker or browner than their placeholders either. "
  "Keep everything else in the photograph exactly as it is: the framing, the plaster wall, the ledge above, the pillow, the bedside table, the two black iron plates and the pole of the floor lamp.",
 'lamp-1':"The first image is a crop of a photograph of a bedroom wall in daylight. "+SHADE.replace("Direct sun reaches only the small bright patch on the wooden headboard at the left; ","No direct sun reaches this wall; ")+
  HOLD.format(n="One object is")+"It is a small wall lamp: a round wooden wall plate, a short wooden arm with a black cord wound round it, and a woven paper-rope shade hanging from the cord on a black socket. "
  "Photograph the real lamp in this place, with the same camera and lens as the rest of the room. It fills its placeholder exactly, to the outline: the same size of shade, the same arm and plate. "
  "The lamp is switched on in daylight. The glow is inside the shade: the bulb is seen through the open weave, the gaps between the strands are bright and warm, the strands that face the camera are darker against them. "
  "The wooden arm and plate are not lit by the lamp; they are lit by the room's daylight, the side that faces the window a little lighter, the far side and the underside gently deeper. "
  "On the plaster the lamp leaves only a small, soft, faint warm glow close to the shade, no orange halo. "
  "The lamp has the same soft focus and fine grain as the wall and the lampshade next to it, never sharper, with edges that meet the plaster the way a real object does. "
  "Image 2 is the product photo of this lamp: keep its form, its open weave with the same pattern of strands, its colours, the cord wound four times round the arm and the wood grain of the plate. It was taken under flat front light: do not copy its light. "
  "Keep everything else in the photograph exactly as it is: the framing, the plaster wall and the shade of the floor lamp at the right.",
}
R2['jar-2']=("The first image is a crop of a photograph of a bedroom. "+SHADE.replace("Direct sun reaches only the small bright patch on the wooden headboard at the left; ","No direct sun reaches this corner; ")+
  HOLD.format(n="One object on the wooden bedside table is")+"It is a small clay jar, to the right of the clay pitcher, which is finished and belongs to the same set. "
  "Photograph the real jar in this place, with the same camera and lens as the rest of the room. It fills its placeholder exactly, to the outline. "
  "It is lit by this room exactly as the pitcher next to it is: the side that faces the window a little lighter, the far side and the underside gently deeper, "
  "in the same soft focus and fine grain as the pitcher and the wood of the table, never sharper, with edges that meet the plaster and the wood the way a real object does. "
  "What must survive, as in the product photo (image 2): a short neck with a wide flared rim, a round belly, and the surface of the set: a LIGHT chalky cream ground, as light and as pale as the light parts of the pitcher and of the placeholder, "
  "with a few large irregular mottled rust-brown patches of patina where the placeholder shows them. Not an even speckle, not an orange or pink jar, not darker than the pitcher. "
  "The product photo was taken under flat front light: do not copy its light. "
  "Keep everything else in the photograph exactly as it is: the framing, the plaster wall, the pitcher, the bedside table and the two black iron plates.")
# ---- whole room (2027-01-02, cap $1.25). The surfaces round the objects are photographed with them; no shadow is ordered (FB174) ----
ROUND=("The plaster, the ledge and the wood right around each of them belong to the same exposure: show them as the camera records them next to the object in this light. ")
SOFT=("in the same soft focus and fine grain as the rest of the photograph, never sharper, with edges that meet the plaster and the wood the way a real object does. ")
WEAVE=("The shade is woven of twisted paper rope, exactly as in the product photo: a black socket on top; from it a band of upright rope strands fanning down to a horizontal rope ring at the shoulder; "
 "below the ring, strands that cross diagonally and leave open diamond and triangle gaps; a rope ring closing the bottom rim. The same count and direction of strands and the same open gaps. "
 "The arm is a short round oak stick with a black cord wound four times round it; the wall plate is a round oak disc. ")
LAMP=("Light in this part of the room: late-afternoon daylight from ONE window on the left{w}. {sun}Everything else is lit by soft daylight that has bounced around the white room, a little brighter on the side that faces the window. ")
ROOM={
 'mb1-lampL-1':"The first image is a crop of a photograph of a bedroom wall in daylight. "+LAMP.format(w=", just outside the crop behind the sheer curtain",sun="A faint warm streak of sun lies on the plaster in this crop. ")+
  HOLD.format(n="One object is")+"It is a small wall lamp: a round wooden wall plate, a short wooden arm with a black cord wound round it, and a woven paper-rope shade hanging from the cord on a black socket. "
  "Photograph the real lamp in this place, with the same camera and lens as the rest of the room. It fills its placeholder exactly, to the outline: the same size of shade, the same arm and plate. "
  "The lamp is switched on in daylight. The glow is inside the shade: the bulb is seen through the open weave, the gaps between the strands are bright and warm, the strands that face the camera are darker against them. "
  "The wooden arm and plate are not lit by the lamp; they are lit by the room's daylight, the side that faces the window a little lighter, the far side and the underside gently deeper. "
  "On the plaster the lamp leaves only a small, soft, faint warm glow close to the shade, no orange halo. "+ROUND.replace("each of them","the lamp").replace("the object","it")+"The lamp is "+SOFT+WEAVE+
  "Image 2 is the product photo of this lamp: keep its form, weave, colours and wood grain. It was taken under flat front light: do not copy its light. "
  "Image 3 shows the second lamp of the same pair, already photographed on another part of this wall: the lamp here must look like the same lamp in the same light. Do not copy its surroundings. "
  "Keep everything else in the photograph exactly as it is: the framing, the curtain, the plaster wall and the ledge.",
 'mb1-shelf-1':"The first image is a crop of a photograph of a bedroom. "+SHADE+HOLD.format(n="Two objects on the plaster ledge are")+
  "They are a tall patina clay vase at the left and a white sculptural two-handled vase at the right. "+DO.format(o="objects",p="these two places")+SOFT+ROUND+
  "In this soft shade nothing is stark. The tall vase is a chalky grey-beige jar with a short neck and a worn rim; its irregular rust-brown patches lie where the placeholder shows them but are gentle against the chalky ground, "
  "and its far side is only a little deeper than the side that faces the window. "
  "The white vase is matt off-white hand-modelled clay with an uneven flared mouth, two small ring handles on the neck, a lumpy belly and a flared foot; its volume reads clearly: "
  "every bulge has a lighter side toward the window and a visibly deeper side away from it. "
  "Images 2 and 3 are the product photos, in this order: tall vase, white vase. They were taken under flat front light: do not copy their light. "
  "Keep everything else in the photograph exactly as it is: the framing, the headboard and the pillows.",
 'mb1-rtable-1':"The first image is a crop of a photograph of a bedroom. "+SHADE.replace("Direct sun reaches only the small bright patch on the wooden headboard at the left; ","No direct sun reaches this corner; ")+
  HOLD.format(n="Three objects on the wooden bedside table are")+"They are a small clay jar, to the right of the clay pitcher, and two flat black iron candle plates on small feet in front of them. The pitcher is finished and belongs to the same set as the jar. "+
  DO.format(o="jar and plates",p="these places")+SOFT+ROUND.replace("the ledge and the wood","the table top")+
  "The jar has a short neck with a wide flared rim and a round belly; a chalky cream ground with a few large irregular mottled rust-brown patches of patina where the placeholder shows them, not an even speckle. "
  "It stands in the shade of this corner exactly as the pitcher does: its cream is as quiet and as greyed as the light parts of the pitcher, not pink, not glowing, not brighter than the pitcher. "
  "The plates are matt black iron, shallow, with a low raised rim. "
  "Image 2 is the product photo of the jar, image 3 of a candle plate. They were taken under flat front light: do not copy their light. "
  "Keep everything else in the photograph exactly as it is: the framing, the pitcher, the pillow, the headboard, the ledge above and the pole of the floor lamp.",
 'mb1-left-1':"The first image is a crop of a photograph of a bedroom with its window at the left. Light in this room: late-afternoon sun enters through this ONE window and travels to the right, falling at about 35 degrees; "
  "it reaches the window sill and the wooden shutter, where the blurred shadows of branches lie. Behind the sheer curtain there is no direct sun, only soft daylight, a little brighter on the side that faces the window. "+
  HOLD.format(n="Three objects are")+"They are a white two-handled amphora on the window sill, a small white sculptural two-handled vase on the bedside table behind the curtain, and the shallow wooden tray it stands on. "+
  DO.format(o="objects",p="these places").replace("the side that faces the window a little lighter, the far side and the underside gently deeper, ","")+
  "The amphora stands in the direct sun that comes through the glass, like the sunlit shutter beside it. The small vase and the tray stand in the soft shade behind the curtain. All are "+SOFT+
  "The sill, the shutter, the table top and the plaster right around them belong to the same exposure: show them as the camera records them next to these objects in this light. "
  "The amphora is whitewashed terracotta: a matt chalk-white body with tiny speckles, a wide collar and two small ear handles at the shoulder. "
  "The small vase is matt off-white hand-modelled clay with an uneven flared mouth, two small ring handles on the neck, a lumpy belly and a flared foot. The tray is dark oiled acacia wood, seen almost from the side. "
  "Images 2 and 3 are the product photos, in this order: amphora, small vase. They were taken under flat front light: do not copy their light. "
  "Keep everything else in the photograph exactly as it is: the framing, the window, the curtain, the ledge, the wall lamp above and the bed.",
 'mb1-corner-1':"The first image is a crop of a photograph of a bedroom corner. Light in this part of the room: late-afternoon daylight from ONE window far away on the left, outside the crop. "
  "No direct sun reaches the wall here; low sun lies only on the floor tiles at the very bottom. Everything else is lit by soft daylight that has bounced around the white room, a little brighter on the side that faces the window. "
  "The photograph is not finished. Two things are still only blurred placeholders that show their exact place, size and colours: a floor lamp, and a magazine holder on the tiles to its right. "
  "Photograph them sharp where they stand, with the same camera and lens as the rest of the room, together with the plaster and the tiles right around them, which belong to the same exposure. "
  "The floor lamp: a wide cone shade of off-white linen, switched on, glowing softly from the bulb inside, warmest near the bottom opening; a thin matt black pole; a flat round matt black foot standing on the tiles. Pole and foot are lit by the room, not by the lamp. "
  "The magazine holder is the one in the product photo (image 2): two arched frames of thin matt black iron rod, a sling of natural woven cane webbing with its small open octagon mesh between them, standing on the tiles; it holds two plain cream magazines. "
  "Keep its form, its size, the turn it stands at and the cane mesh. The product photo was taken under flat front light: do not copy its light. "
  "Everything is "+SOFT+
  "Keep everything else in the photograph exactly as it is: the framing, the plaster wall, the ledge, the bedside table at the left, the olive tree and its pot at the right, and the floor tiles.",
}
