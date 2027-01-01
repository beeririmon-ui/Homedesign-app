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
