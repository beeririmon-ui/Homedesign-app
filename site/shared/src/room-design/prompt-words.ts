/**
 * DYR-R2: the render's words, to the letter as the pilot sent them (scripts/room-design/prompt.py, and the fixed prompt of
 * docs/specs/design-your-room-r1-prompt.md section 3, version 0.5, its paragraphs joined to one line each). They are the
 * designer's: nothing is reworded here. scripts/room-design/test_live_port.py holds this block equal to prompt.py, and
 * shared/test/room-design-render-prompt.test.ts holds FIXED equal to the document.
 */
/* words:start */
// prettier-ignore
export const WORDS = {
  "FIXED": "Image 1 is a photograph of a real room, taken with a phone. It is the picture to edit. Keep its exact framing, camera, perspective and size: do not zoom, crop, widen or re-frame it.\nImage 2 is a guide drawn over the same photograph: each magenta outline shows where one product goes and exactly how big it is there. The guide is only a map: nothing drawn on it is copied. The result has no magenta line, no number in a circle and no tinted patch; where image 2 shows one of them, the result shows the room itself or the product.\nImages 3 to {last} are our own studio photos of the products. Take only the product itself from them: not the cream backdrop, not the studio light, not the studio shadow and not the studio angle.\n\nAdd these {n} things to image 1, one inside each outline, and nothing else:\n{for each item}\n{k}. {name_en}, {source}: {size}, {material}, {colour words} {hex}, {units}. {placement}. From its lowest to its highest point it is {pct_h}% of the height of image 1 and it ends at its outline. If in doubt, smaller, never larger. {extra}\n{end}\n\nTHE PRODUCTS. Each one is the same object as in its studio photo: the same silhouette, proportions, colour, surface, parts and number of pieces. It is turned to the perspective of the room and seen from the camera of image 1, its upright lines upright.\n\nTHE LIGHT. Only the light that is already in image 1. {light_line} Where sunlight already falls on that place, it falls on the product too. A product is no brighter than the brightest thing near it in the photograph and no darker than the darkest, with the same white balance, the same softness and the same grain as the things beside it. Where it touches the floor, the wall or the furniture there is a thin dark line of contact, and from it a soft shadow that fades out within a third of the product's height. No glow, light rim, pale outline or cut-out edge around a product.\n\nTHE ROOM. Everything else in image 1 stays exactly as it is, also what is not pretty: the walls and the marks on them, sockets, cables, the floor, the windows and the view, curtains, rugs, doors, all the furniture and everything that lies on it or on the floor. Do not tidy, clean, repaint, straighten, brighten or improve the room. Nothing is moved or removed to make space. Where a thing that stays stands in front of an outline, it keeps its place in front and hides that part of the product.\n{room_lines}\nNo people, animals, text or logo are added. No plant, flower, book, cushion, blanket, candle, vase, tray, lamp, rug, curtain or picture is added other than the things listed above; those already in image 1 stay, unless they are listed as leaving. The result shows exactly {pieces} new objects.",
  "PLACE": {
    "floor": "It stands on the floor, its base or all its feet on the filled magenta shape, no nearer to the camera and no farther away. That shape shows only how far into the room it stands, not how wide it is: from side to side it stays between the two upright sides of its outline, its middle on the middle of its outline",
    "wall": "It hangs flat on the wall, parallel to it, inside the outline",
    "surface": "It stands on the {table}, its bottom on the outline's lower edge",
    "hang": "It hangs from the ceiling by its own cord, straight up from the outline's top; where the photograph ends, the cord leaves the picture",
    "cushions": "It stands on the seat at the {left/right} end of the sofa, leaning on the backrest, filled and soft, its lower edge pressed a little into the seat. Every cushion fits whole inside its own outline, also its four corners: no corner and no side crosses the line, and right outside the line the sofa and the wall behind it are seen",
    "throw": "It is folded lengthwise and laid over the {left/right} end of the sofa and down its front, inside the outline, in a few loose natural folds; it does not reach the floor"
  },
  "EXTRA": {
    "cushions": "Its studio photo shows the empty flat cover; here the same cover is on a cushion",
    "throw": "Its studio photo shows it folded in a stack; here the same blanket is in use, the same weave, edge and fringe",
    "art": "A thin plain {frame} frame, 1 cm wide, around a blank warm-white sheet. Nothing is drawn on the sheet",
    "art-row": "{units} equal frames in one row, 6 cm apart",
    "lamp": "It is switched on: the shade glows evenly, warm, {kelvin} K. In daylight this is a gentle glow, with only a faint warm light on the wall right behind the shade. That glow and that faint light are the one exception to the light rules below (only the light of image 1, no glow around a product); a light rim, a pale outline or a cut-out edge is wrong on the lamp too. Unlike the other products it throws no shadow of itself on the wall: no dark shape of the lamp beside it and no shadow with a sharp edge, only a thin soft one where it touches the floor or the table. No cable, plug or switch of it is seen on its stand, on the wall or on the floor; those already in image 1 stay",
    "basket": "Empty, as sold",
    "vase": "Empty: no branch, no flower",
    "candles": "With one plain cream candle, not lit"
  },
  "NUMBERS": {
    "cushion": "Corner to corner it is {w}% of the width of image 1.",
    "cushions": "Corner to corner the left one is {w1}% of the width of image 1 and the right one {w2}%.",
    "floor": "The middle of its foot is {x}% from the left edge of image 1, and its top is {y}% from the top edge.",
    "floor, foot hidden": "Its top is {y}% from the top edge of image 1."
  },
  "LIGHT": {
    "side": "The daylight comes from the {left}: each product is lighter on its {left} side and its shadow falls to the {right}, as soft as the shadows already in the photograph.",
    "back": "The window is behind the products: their side toward the camera is in soft shade, and their shadows fall toward the camera.",
    "front": "The light comes from the camera's side: the products are evenly lit, and their shadows fall behind them.",
    "unknown": "The light has no clear direction: only a small soft shadow under each product."
  },
  "ROOM": {
    "busy": "The room is full of everyday things. Every one that is not listed as leaving stays, where it is and as it is: clothes, toys, cables, papers. The products stand among them; they do not replace them.",
    "dark": "The photograph is dark, and it stays as dark. The products are as dim as the things beside them, with little colour and soft edges.",
    "dark-lamp": "Only the new lamp gives light: its shade glows, and a small pool of warm light falls on the wall and floor right beside it.",
    "angle": "The wall runs away from the camera at an angle: the products follow it, as their outlines do."
  },
  "FRAME": {
    "warm-modern": "walnut",
    "modern-country": "walnut",
    "nordic": "black",
    "japandi": "black",
    "boho": "light oak",
    "mediterranean": "light oak"
  },
  "AGAIN": {
    "size": "Item {k} came out {ratio} times its size: it must end at its outline",
    "room": "The {thing} changed: it stays exactly as in image 1"
  },
  "OUT_GUIDE": "Cyan stripes cover the things that leave the room.",
  "TAKE_OUT": "THE THINGS THAT LEAVE. Take these {m} things out of image 1, each one covered with cyan stripes in image 2:\n{outs}\nEach one leaves whole, also where the stripes miss a thin part of it (a foot, a cord, a chain, a fringe, a stem), and with all that belongs to it: what is in it, its shadow on the floor, the wall and the furniture, its reflection in glass, a mirror or a polished surface, and the light it gives. What it lies on, stands on or leans against stays whole, also where the stripes cover a part of it, unless it is in this list too.\nIn its place the room goes on as it must be there: the wall with its own texture and its skirting, the floorboards or tiles in the same direction with their joints running on, the rug in the same weave, the window and its curtain, the table top, the furniture behind it whole. The part of a sofa, a bed or a chair that was under a cushion or a blanket has the same fabric or wood as the part beside it, with its own seams and without a dent. The sunlight and the shadows of the things that stay run on across the place, with the same softness and the same grain as around it. A thing that stays and stands in front of a leaving one keeps its place and its edge.\nNo blur, no smooth patch, no stain, no darker spot, no outline and no shadow without its thing is left, and nothing new comes in its place{but}. A thing without cyan stripes stays, also when it looks alike or stands beside it.",
  "AGAIN_OUT": "The {thing} is still partly there: it must be gone completely, with its shadow, and the wall, the floor or the furniture behind it goes on in its place",
  "CLEAN": "Image 1 is a photograph of a real room, taken with a phone. It is the picture to edit. Keep its exact framing, camera, perspective and size: do not zoom, crop, widen or re-frame it.\n\nImage 2 is a guide drawn over the same photograph. {guide} The guide is only a map: nothing drawn on it is copied. The result has no stripe and no tinted patch; where image 2 shows stripes, the result shows the room itself.\n\n{take_out}\n\nTHE ROOM. Everything else in image 1 stays exactly as it is, also what is not pretty: the walls and the marks on them, sockets, cables, the floor, the windows and the view, curtains, rugs, doors, all the other furniture and everything that lies on it or on the floor. Do not tidy, clean, repaint, straighten, brighten or improve the room. Nothing else is moved or removed, and nothing is added.\n\n{room_lines}\nNo people, animals, text or logo are added.",
  "ONE_PASS": [
    [
      "The guide is only a map: nothing drawn on it is copied. The result has no magenta line, no number in a circle and no tinted patch; where image 2 shows one of them, the result shows the room itself or the product.",
      "Cyan stripes cover the things that leave the room. Where an outline lies over stripes, the striped thing leaves and the product of that outline stands there instead. The guide is only a map: nothing drawn on it is copied. The result has no magenta line, no number in a circle, no cyan stripe and no tinted patch; where image 2 shows one of them, the result shows the room itself or the product."
    ],
    [
      "Nothing is moved or removed to make space.",
      "Nothing is moved or removed but the things listed as leaving. A product is never the old thing in another colour: it has the shape of its own studio photo and the size of its outline, and where the old thing reached past that outline the room behind it is seen."
    ]
  ],
  "DARK": 35,
  "TOO_DARK": 20
} as const;
/* words:end */
