/**
 * DYR-R2, `ROOM_DESIGN=mock`: canned answers, so the whole path can be walked with no key, no call and no cost: the
 * tests, and a preview that shows the flow. Honest by construction: the "picture" that comes back is the photo that
 * was sent, untouched, and the products are named "דוגמה". Nothing here can be mistaken for a design.
 *
 * The reader's canned answer is in the model's own wire shape (see.ts: 0..1000, [y, x]) and goes through the real
 * `readSee`, so the mock walks the same conversion a live answer does.
 */
import type { CheckAnswer } from '@hd/shared/room-design/check';
import type { CheckCall, Picture, RenderCall, RoomAnalysis, RoomAnalyzer, RoomChecker, RoomPhoto, RoomRenderer, Spent } from '@hd/shared/room-design/providers';
import { ProviderError } from '@hd/shared/room-design/providers';
import { readSee } from '@hd/shared/room-design/see';
import { ROOM_STYLES } from '@hd/shared/room-design/types';
import { type CatalogFile, type RoomCatalog, loadedOf } from './catalog';
import type { Models } from './providers';

/** a furnished living room, as a reader would list it */
export const MOCK_SEE = {
  photo: 'ok',
  room: 'living',
  objects: [
    { kind: 'sofa', on: 'floor', name: 'the grey three-seat sofa at the far wall', box: [470, 260, 700, 740], mask: [], hidden: false, sure: 97 },
    { kind: 'table', on: 'floor', name: 'the low oak coffee table in front of the sofa', box: [700, 400, 800, 620], mask: [], hidden: false, sure: 93 },
    { kind: 'cushions', on: 'furniture', name: 'the blue cushion at the left end of the sofa', box: [480, 290, 580, 380], mask: [], hidden: false, sure: 90 },
    {
      kind: 'cushions',
      on: 'furniture',
      name: 'the striped cushion at the right end of the sofa',
      box: [480, 620, 580, 710],
      mask: [],
      hidden: false,
      sure: 88,
    },
    { kind: 'floor-lamp', on: 'floor', name: 'the black floor lamp left of the sofa', box: [300, 150, 700, 230], mask: [], hidden: false, sure: 86 },
    { kind: 'rug', on: 'floor', name: 'the beige rug under the coffee table', box: [690, 300, 860, 720], mask: [], hidden: true, sure: 84 },
    { kind: 'small', on: 'surface', name: 'the remote control on the coffee table', box: [705, 470, 725, 520], mask: [], hidden: false, sure: 75 },
  ],
  reference: { kind: 'sofa', a: [700, 262], b: [700, 738] },
  wall: { a: [610, 20], b: [610, 980] },
  light: 'left',
  windows: [[150, 0, 560, 90]],
  floor: 'tile',
  free: [
    { where: 'wall', box: [160, 330, 400, 670] },
    { where: 'corner', box: [450, 780, 700, 900] },
    { where: 'surface', box: [700, 530, 730, 600] },
  ],
  anchors: [],
  light_colour: 'warm',
  tones: { wall: '#EFE9DF', floor: '#C9B79C', sofa: '#8C8C8A' },
  busy: false,
} as const;

export class MockAnalyzer implements RoomAnalyzer {
  readonly id = 'mock-see';
  readonly max_cost_usd_micros = 0;
  async analyze(photo: RoomPhoto): Promise<{ diagnosis: RoomAnalysis } & Spent> {
    const read = readSee(structuredClone(MOCK_SEE), photo);
    if (!read.ok) throw new ProviderError(this.id, 'bad_answer');
    return { diagnosis: read.diagnosis, cost_usd_micros: 0, model: 'mock' };
  }
}
export class MockRenderer implements RoomRenderer {
  readonly id = 'mock';
  readonly max_cost_usd_micros = 0;
  async render(call: RenderCall): Promise<{ image: Picture } & Spent> {
    return { image: call.images[0]!, cost_usd_micros: 0, model: 'mock' };
  }
}
/** says every picture passed: a mock has nothing to judge */
export class MockChecker implements RoomChecker {
  readonly id = 'mock-check';
  readonly max_cost_usd_micros = 0;
  constructor(private readonly answer: (call: CheckCall) => CheckAnswer | unknown = () => null) {}
  async check(call: CheckCall): Promise<{ answer: unknown } & Spent> {
    return { answer: this.answer(call), cost_usd_micros: 0, model: 'mock' };
  }
}
export const mockModels = (): Models => {
  const renderer = new MockRenderer();
  return { analyzer: new MockAnalyzer(), renderer, cleaner: renderer, checker: null };
};

const scores = Object.fromEntries(ROOM_STYLES.map((s) => [s, 8]));
const item = (
  id: string,
  slot: string,
  name_he: string,
  dims: [number, number | null, number],
  price: number,
  words: CatalogFile['products'][number]['words'],
): CatalogFile['products'][number] => ({
  product: {
    id,
    slot,
    name_he,
    dimensions_cm: { width: dims[0], depth: dims[1], height: dims[2] },
    options: null,
    availability: { status: 'available', reason: null },
  },
  variant: { id: `${id}:default`, price_agorot: price, available: true },
  studio: true,
  styles: [...ROOM_STYLES],
  scores,
  shop_rooms: ['living-room'],
  words,
});
/** six made-up products, one of each thing a living room gets: for `mock` when the build's catalog folder is not there */
export const MOCK_FILE: CatalogFile = {
  version: 1,
  products: [
    item('mock-print', 'framed-art', 'דוגמה: הדפס 50×70', [50, null, 70], 6900, {
      name_en: 'Abstract line print',
      material: 'paper',
      colour: 'warm white and black',
      hex: '#F1EBE0',
    }),
    item('mock-lamp', 'floor-lamp', 'דוגמה: מנורה עומדת', [37, 37, 150], 34900, {
      name_en: 'Floor lamp with a linen drum shade on three oak legs',
      material: 'linen and oak',
      colour: 'cream shade, light oak',
      hex: '#E9DEC9',
      kelvin: 2700,
    }),
    item('mock-cushion', 'cushions', 'דוגמה: כרית 50×50', [50, 50, 12], 7900, {
      name_en: 'Square boucle cushion',
      material: 'boucle',
      colour: 'white',
      hex: '#F6F5F2',
    }),
    item('mock-throw', 'throw', 'דוגמה: שמיכה 130×170', [130, 170, 2], 14900, {
      name_en: 'Knitted throw with a fringe',
      material: 'cotton',
      colour: 'sand',
      hex: '#CDB48C',
    }),
    item('mock-basket', 'basket', 'דוגמה: סל קלוע', [35, 35, 40], 9900, {
      name_en: 'Round woven basket with two handles',
      material: 'cotton rope',
      colour: 'warm white',
      hex: '#F1EBE0',
    }),
    item('mock-vase', 'vase', 'דוגמה: אגרטל קרמיקה', [14, 14, 24], 8900, {
      name_en: 'Matte ceramic vase with a narrow neck',
      material: 'ceramic',
      colour: 'cream',
      hex: '#E9DEC9',
    }),
  ],
};
/** a still of nothing: the smallest JPEG's bones, enough for a mock that sends it nowhere */
const BLANK = new Uint8Array([0xff, 0xd8, 0xff, 0xd9]);
export const mockCatalog = (): RoomCatalog => ({ load: async () => loadedOf(MOCK_FILE), still: async () => ({ bytes: BLANK, mime: 'image/jpeg' }) });
