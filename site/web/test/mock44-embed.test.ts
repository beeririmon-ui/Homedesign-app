/**
 * MOCK44 (2026-12-20, FB-R1, the owner: "קודם כל בואי נטמיע את כל המוצרים שכבר נעשו בחדרים הריקים שיש בסיור ... כולל כל
 * העניין הזה של הסילואטים הלא ברורים שיש על כל מוצר במיקום שלו. יש מסביב כמו הילה כזאת, היא לא יפה").
 *
 *  1. the marker: never the mask's widened edge lit warm (the halo; MOCK45: no line on the product at all); the marks'
 *     dots and the hover outline carry no blurred or spread ring;
 *  2. every frame that got its products (tools/tour/<frame>.<style>.json with a `pool`) is a full product room: its
 *     layers on its pool's pages, a mark (hotspot) on every product, its wheels, its count line, its base on the empty
 *     rooms' sheet, and its room keeps its empty frames beside it;
 *  3. the products per frame are its tour file's slots, every one priced or held by name;
 *  4. the share build stays under the Artifact's 500 files (when it was built here).
 */
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
import { ROOMS_HELD } from '../../tools/lib/mock66';

const url = (rel: string) => new URL(rel, import.meta.url);
const read = <T>(rel: string): T => JSON.parse(readFileSync(url(rel), 'utf8')) as T;

type Data = typeof import('../src/tour/data');
type RoomId = import('../src/tour/data').RoomId;
let D: Data;
let F: typeof import('../src/tour/focus');
beforeAll(async () => {
  Object.assign(globalThis, { __ARTIFACT__: false, __MEDIA_BASE__: '/media/', __HD_PUBLIC__: false });
  D = await import('../src/tour/data');
  F = await import('../src/tour/focus');
});

describe('MOCK44 (FB-R1): a clean marker, no halo round a product', () => {
  it('MOCK45 (FB131) replaced the hairline: the default puts nothing on the product (web/test/mock45-closeup.test.ts)', () => {
    expect(F.LOOK.marker).toBe('none');
    // the hairline stays for the comparison: the mask's iso-line, a device pixel wide, with no spread and no warm light
    const h = F.MARKER_GLSL('hairline');
    expect(h).toMatch(/fwidth\(m\.r\)/);
    expect(h).toMatch(/abs\(m\.r - 0\.5\)/);
    expect(h).not.toMatch(/m\.b|textureLod|texture\(|texelFetch|WARM|\+=/);
    expect(F.MARKER_GLSL('halo')).toMatch(/m\.b \* 2\.2/);
  });
  it('the marks and the hover outline: a 1 px line, no blurred or spread ring', () => {
    const tour = readFileSync(url('../src/styles/tour.css'), 'utf8');
    const blocks = [...tour.matchAll(/([^{}]*\.tour-spot[^{}]*\.mark[^{}]*)\{([^}]*)\}/g)].map((m) => m[2]!);
    expect(blocks.length).toBeGreaterThan(2);
    for (const b of blocks) {
      const sh = /box-shadow:([^;]*);/.exec(b)?.[1] ?? '';
      // every shadow of a mark is a 0-blur ring of 1 px at most (x y blur spread)
      for (const part of sh.split(/,(?![^(]*\))/).filter((x) => x.trim()))
        expect(part.trim(), `.tour-spot .mark box-shadow ${part}`).toMatch(/^0 0 0 (0|1px) /);
      expect(b).not.toMatch(/filter:\s*(?!none)/);
    }
    const room = readFileSync(url('../src/styles/room.css'), 'utf8');
    const path = /\.outlines path \{([^}]*)\}/.exec(room)![1]!;
    expect(path).toMatch(/filter: none;/);
    expect(path).toMatch(/fill: none;/);
    expect(path).toMatch(/stroke-width: 1px;/);
    expect(path).not.toMatch(/drop-shadow/);
    // the idle glint is an outline ring that opens, never a filled spread
    const page = readFileSync(url('../src/tour/TourPage.tsx'), 'utf8');
    const glint = /function glint\(\)[\s\S]*?\n {2}\}/.exec(page)![0];
    expect(glint).not.toMatch(/boxShadow/);
    expect(glint).toMatch(/outlineOffset/);
  });
});

type Cfg = {
  room: string;
  group: string;
  style: string;
  pool?: string;
  wheels: string[];
  hide?: string[];
  slots: Record<string, { card: string | null; sale?: string }>;
};
/** the slots a frame shows: its tour file's, less the ones it hides (MOCK47: `hide`) */
const shown = (c: Cfg) => Object.keys(c.slots).filter((id) => !c.hide?.includes(id));
/** the cards the shop holds back as drafts (data/products: DS API colours and visual weight unfilled) */
const DRAFT = [
  'ceiling-light-aliexpress-semi-circular-natural-handmade-958145',
  // MOCK66: draft cards (colours unfilled), or no stock or shipping on record: the sourcing agent's list
  'curtains-aliexpress-beige-linen-sheer-curtains-554205-work',
  'wall-sconce-cj-linen-cone-black',
  'ceiling-lights-aliexpress-retro-led-bamboo-woven-086617',
  'wall-sconce-aliexpress-rattan-bamboo-wall-lamp-671943',
  'console-vessel-aliexpress-ceramic-wabi-sabi-vase-906575',
  'pendant-aliexpress-rustic-woven-pendant-light-200914',
  'curtains-aliexpress-cotton-linen-curtain-look-902882',
  'desk-lamp-aliexpress-solid-wood-table-lamp-045552',
  // MOCK57 (FB148): no price in data/economics yet
  'table-lamp-aliexpress-solid-wood-table-lamp-045552',
  'ledge-planter-aliexpress-terracotta-rim-pot-4pk-14x12',
  // MOCK59: six of MOCK57's and MOCK58's are priced (data/economics); the rest wait: a draft card, no shipping, one
  // piece or a pair, or a price far above the market (the owner's)
  // MOCK58: no price yet, or a draft card; the reed roll is priced in shekels (an Israeli shop's), the candle held (FB59)
  'gallery-stool-aliexpress-round-solid-wood-stool-875719',
  'bench-cushion-aliexpress-piped-bench-pad-110x40',
  'candle-holder-aliexpress-retro-black-iron-taper-holder-943321',
  'curtains-aliexpress-1pc-japanese-folk-wabi-212463',
  'curtains-decorel-bamboo-roll-pecan',
  'planter-aliexpress-nordic-style-natural-seagrass-839727',
  'shelf-boxes-aliexpress-hyacinth-lidded-28x21x14',
  'bookends-cj-stepped-arch-wood-18',
  // MOCK59: the picture holds one crate and the slot sells a pair: its words first, then its price
  'shelf-boxes-aliexpress-wood-crate-29x20x13',
  'nightstand-objects-foxhome-hiba-ceramic-candle-500g-cream',
  // MOCK63 (FB150): new with the bathrooms, the country rooms and the curtains; not in data/economics yet
  'bath-mat-aliexpress-waffle-bath-mat-rug-487304',
  'bin-aliexpress-wood-veneer-round-bin-23x30',
  'bath-mat-aliexpress-white-hotel-cotton-40x60',
  'towel-ring-aliexpress-walnut-black-ring-14-5',
  'toothbrush-cup-aliexpress-plain-white-ceramic-7-7x10-5',
  'bookends-cj-wooden-squirrel-pair',
  'toy-basket-cj-rattan-lined-34x34x35',
  'curtains-aliexpress-natural-linen-curtains-84-784378',
  'curtains-aliexpress-cotton-linen-curtain-look-902882-work',
  // MOCK64: new with the Japandi bathroom and bedroom; not in data/economics yet (the candlestick's card is the pool's)
  'bath-mat-aliexpress-grey-hotel-cotton-40x60',
  'bath-bucket-aliexpress-sauna-bucket-ladle-4l',
  'vanity-tray-aliexpress-black-walnut-25x17',
  'vanity-tray-cj-walnut-oval-23x18',
  'toothbrush-cup-aliexpress-black-ceramic-7-8x10-5',
  'pool-cj-carbonized-wood-pedestal-candlestick',
  // MOCK69 (FB163): held (tools/tour/holds.json): a bear like a maker's own
  'soft-toy-aliexpress-30cm-lovely-curly-teddy-548628',
  // and no CE anywhere, 36V at most in its listing
  'wall-sconce-cj-white-fabric-cube-15-hall',
  'bedside-sconces-cj-white-fabric-cube-15',
  'wall-sconce-cj-travertine-dome-15-alt',
  // FB65: held (tools/tour/holds.json), an option of the country bedroom's lamps since MOCK65
  'bedside-sconces-aliexpress-ceramic-drum-brass-pair-543696',
  // MOCK65: new with the Mediterranean and the boho kitchens and bedrooms and the wheels' options: a draft card (its colours
  // and visual weight unfilled), a pool card without a page, a price in shekels, or no price or shipping line yet
  'basket-aliexpress-seaweed-wicker-basket-rattan-977022',
  'bedding-aliexpress-boho-3d-tufted-cut-500672',
  'bookends-aliexpress-beech-l-arch-17x12',
  'candle-holders-cj-clay-low-pillar-9-5x7',
  'condiment-set-ikea-intressant-acacia-mill-27',
  'curtains-aliexpress-beige-linen-sheer-curtains-554205',
  'desk-organizer-aliexpress-household-rattan-organizer-chopstick-060819',
  'desk-organizer-aliexpress-rattan-pen-cup-8x9',
  'paper-towel-holder-aliexpress-1pc-bamboo-paper-towel-316063',
  'pool-cj-linen-look-tassel-curtain',
  'pool-cj-travertine-organic-tray-24',
  'pendant-aliexpress-rustic-woven-pendant-light-200914-kids',
  'soap-dispenser-aliexpress-beige-travertine-bathroom-accessorie-528496',
  'table-runner-aliexpress-boho-macrame-table-runners-263532-dining',
  'tableware-set-aliexpress-kiln-corrugated-stoneware-set-300525',
  'waste-basket-aliexpress-hyacinth-taper-19x28',
];
const wholeRooms = read<{ enabled: string[]; rooms: Record<string, { frames: Record<string, string> }> }>('../../tools/tour/whole-rooms.json');
const whole = new Set(wholeRooms.enabled.flatMap((r) => Object.values(wholeRooms.rooms[r]!.frames)));
const cfgs = readdirSync(url('../../tools/tour/'))
  .filter((n) => /^[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(n))
  .map((n) => ({ n, c: read<Cfg>(`../../tools/tour/${n}`) }))
  .filter((x) => !!x.c.pool);

describe('MOCK44 (FB-R1): the QA-passed products in the styles’ rooms', () => {
  it('the eleven frames of FB128 / FB130 have their tour files, in their style’s pool', () => {
    expect(
      cfgs
        .filter((x) => x.c.pool === 'm44')
        .map((x) => `${x.c.room}--${x.c.style}`)
        .sort(),
    ).toEqual(
      [
        'bath--nordic',
        'bath-b1--nordic',
        'boy--nordic',
        'entry-c0--nordic',
        'entry-h0--nordic',
        'girl--nordic',
        'master--modern-country',
        'master--nordic',
        'master-mb1--modern-country',
        'master-mb1--nordic',
        'work--nordic',
      ].sort(),
    );
    // one pool for the eleven (the Artifact's file limit: the pages of two styles share their space)
    // MOCK57 (FB148): the twelve new frames share a pool of their own; MOCK58: and the halls' and the work rooms' twelve
    // MOCK63: and the country and boho bathrooms' four
    // MOCK64: and the Japandi bathroom's and bedroom's four
    expect(cfgs.filter((x) => x.c.pool === 'm57')).toHaveLength(40);
    for (const { c } of cfgs) expect(['m44', 'm57']).toContain(c.pool);
  });
  // MOCK69 (FB169): a room of the whole-room form has pictures of its own; its products, prices and marks are held the same
  for (const { n, c } of cfgs.filter((x) => whole.has(`${x.c.room}--${x.c.style}`)))
    it(`${n}: the whole-room form: every option on its own pages, a mark on every product, priced or held by name`, () => {
      const id = `${c.room}--${c.style}` as RoomId;
      const r = D.ROOMS[id];
      expect(r.form).toBe('whole');
      expect(D.isEmptyRoom(id)).toBe(false);
      for (const w of ['1280', '1920', String(r.widths.hi)]) {
        const pages = r.atlas![w]!;
        for (const p of [...pages.product, ...pages.shadow]) {
          expect(p.src.startsWith(`tour/whole/${id}/`), p.src).toBe(true);
          expect(existsSync(url(`../public/media/${p.src}.${w}.webp`)), `${p.src} ${w}`).toBe(true);
        }
        for (const s of r.slots) {
          expect(s.whole?.[w], `${id} ${s.id}`).toHaveLength(s.options.length);
          // only the first option may be in the plate itself (it draws nothing); every other has its own object
          for (const [i, o] of s.whole![w]!.entries())
            if (o.object) expect(o.object.at[0]).toBeLessThanOrEqual(pages.product.length);
            else expect(i, `${id} ${s.id} ${i + 1}`).toBe(0);
        }
      }
      for (const s of r.slots) {
        expect(s.anchors.length, `${id} ${s.id}: no mark`).toBeGreaterThan(0);
        for (const [u, v] of s.anchors) {
          expect(u).toBeGreaterThan(0);
          expect(u).toBeLessThan(1);
          expect(v).toBeGreaterThan(0);
          expect(v).toBeLessThan(1);
        }
        for (const o of s.options)
          if (!s.sale && !o.sale && !o.price_agorot) expect(DRAFT, `${id} ${s.id} ${o.position}: ${o.card_id} has no price`).toContain(o.card_id);
        if (s.options.length > 1) {
          expect(new Set(s.options.map((o) => o.variant)).size, `${id} ${s.id}: options share a SKU`).toBe(s.options.length);
          expect(r.wheels).toContain(s.id);
        }
      }
      expect(D.forSale(r), id).toBe(r.slots.length);
      expect(r.base.sheet, 'a plate of its own, not the old empty room').toBeUndefined();
      expect(D.framesIn(c.style, D.groupOf(id))).toContain(id);
    });
  for (const { n, c } of cfgs.filter((x) => !whole.has(`${x.c.room}--${x.c.style}`)))
    it(`${n}: its layers, a mark on every product, its wheels and its count`, () => {
      const id = `${c.room}--${c.style}` as RoomId;
      const r = D.ROOMS[id];
      expect(r, id).toBeDefined();
      expect(r.empty_room, id).toBeUndefined();
      expect(D.isEmptyRoom(id)).toBe(false);
      // the products are the tour file's slots, each one drawn from the pool's pages with its mark
      expect(r.slots.map((s) => s.id).sort()).toEqual(shown(c).sort());
      const pages = r.atlas!['1920']!;
      for (const p of [...pages.product, ...pages.shadow]) {
        expect(p.src.startsWith(`tour/pool/${c.pool}/`), p.src).toBe(true);
        expect(existsSync(url(`../public/media/${p.src}.1920.webp`)), p.src).toBe(true);
      }
      for (const s of r.slots) {
        const a = s.atlas?.['1920'] ?? s.atlas_opts?.['1920']?.[0];
        expect(a, `${id} ${s.id}: no place on the pool's pages`).toBeDefined();
        expect(a!.product[0]).toBeLessThanOrEqual(pages.product.length);
        expect(a!.shadow[0]).toBeLessThanOrEqual(pages.shadow.length);
        expect(s.anchors.length, `${id} ${s.id}: no mark`).toBeGreaterThan(0);
        for (const [u, v] of s.anchors) {
          expect(u).toBeGreaterThan(0);
          expect(u).toBeLessThan(1);
          expect(v).toBeGreaterThan(0);
          expect(v).toBeLessThan(1);
        }
        // priced, or held by name (the safety rule, "בקרוב"), or one of the two draft cards the shop cannot price yet
        // (DS API colours unfilled: the sourcing agent's), which the tour shows under its slot's name, without a price
        for (const o of s.options)
          if (!s.sale && !o.sale && !o.price_agorot) expect(DRAFT, `${id} ${s.id} ${o.position}: ${o.card_id} has no price`).toContain(o.card_id);
      }
      // every option is sold as its own card (the wheel's sets name theirs: `variant_cards`), never the slot's default
      // MOCK57: or as another colour of the same card, its own SKU (its variant names the colour)
      for (const sl of r.slots)
        if (sl.options.length > 1) expect(new Set(sl.options.map((o) => o.variant)).size, `${id} ${sl.id}: options share a SKU`).toBe(sl.options.length);
      // the wheels: the manifest's, each of two options at least, every option on the pool's pages
      expect(r.wheels).toEqual(c.wheels);
      for (const w of c.wheels) {
        const s = r.slots.find((x) => x.id === w)!;
        expect(s.options.length, `${id} ${w}`).toBeGreaterThanOrEqual(2);
        expect(s.atlas_opts?.['1920']?.length, `${id} ${w}`).toBe(s.options.length);
      }
      // the count line: the room counts its products
      expect(D.forSale(r), id).toBe(shown(c).length);
      expect(D.roomCount(D.groupOf(id), c.style).total, id).toBeGreaterThan(0);
      // the base is the approved plate's place on the empty rooms' sheet: no second copy
      expect(r.base.sheet?.src).toMatch(/^tour\/empty\//);
      expect(D.baseOf('warm-modern', 'webp', 1920, r).crop).toEqual(r.base.sheet!.rect);
      expect(D.emptyOf(1920, r)?.crop).toEqual(r.base.sheet!.rect);
      // one width: a phone reads the pool's 1920 pages too (the file limit)
      expect(r.widths).toEqual({ lo: 1920, hi: 1920 });
      // the room keeps its empty frames beside it, in the approved order
      expect(D.framesIn(c.style, D.groupOf(id))).toContain(id);
    });
  it('the nordic entrance keeps its door and its corridor beside the frame with products', () => {
    const f = D.framesIn('nordic', 'entry');
    expect(f).toEqual(['entry--nordic', 'entry-h0--nordic', 'entry-c0--nordic']);
    expect(D.isEmptyRoom('entry--nordic' as RoomId)).toBe(true);
    expect(D.isEmptyRoom('entry-h0--nordic' as RoomId)).toBe(false);
    expect(D.isEmptyRoom('entry-c0--nordic' as RoomId)).toBe(false);
  });
  // MOCK63 (FB150): the Nordic house whole and the country bedroom: what QA's rounds 5-9 let in
  it('products per frame (the owner’s count)', () => {
    const counts = Object.fromEntries(
      cfgs.filter((x) => x.c.pool === 'm44').map(({ c }) => [`${c.room}--${c.style}`, D.ROOMS[`${c.room}--${c.style}` as RoomId].slots.length]),
    );
    expect(counts).toEqual({
      'bath--nordic': 13,
      // MOCK65: the ledge candles, the desk tray and the bedroom's lamps are back, drawn again at the right angle (FB157)
      'bath-b1--nordic': 14,
      // MOCK66: a sconce in each child's room, and the console's vessel, once the rooms are not held (FB167)
      'boy--nordic': ROOMS_HELD ? 9 : 10,
      'entry-c0--nordic': 1,
      'entry-h0--nordic': ROOMS_HELD ? 8 : 9,
      'girl--nordic': ROOMS_HELD ? 9 : 10,
      'master--modern-country': 15,
      'master--nordic': 12,
      'master-mb1--modern-country': 13,
      'master-mb1--nordic': 14,
      'work--nordic': 10,
    });
  });
});

describe('MOCK46 (FB132): the key tray, and the felt log carrier’s right picture', () => {
  it('the nordic entrance’s key tray: a wheel of the three trays QA passed, each priced as its own card', () => {
    const s = D.ROOMS['entry-h0--nordic' as RoomId].slots.find((x) => x.id === 'key-tray')!;
    expect(s.options.map((o) => o.card_id)).toEqual([
      'key-tray-aliexpress-travertine-bathroom-dresser-kitchen-122621',
      'key-tray-aliexpress-travertine-marble-jewelry-holder-099989',
      'key-tray-aliexpress-acacia-oval-tray-590290',
    ]);
    for (const o of s.options) {
      expect(o.price_agorot).toBeGreaterThan(0);
      expect(o.studio?.source).toBe('studio');
    }
  });
  it('MOCK63: the nordic bedroom’s magazine holder is back with the take QA passed (MOCK47 had its old layer out); it is sold', () => {
    const r = D.ROOMS['master--nordic' as RoomId];
    expect(r.slots.map((s) => s.id)).toEqual(expect.arrayContaining(['floor-lamp', 'magazine-holder']));
    const m = read<{ layers: { slot: string; layer: string }[] }>('../../tools/tour/fb148/master.nordic.manifest.json');
    expect(m.layers.find((l) => l.slot === 'magazine-holder')!.layer).toMatch(/fb148-2026-12-25/);
    expect(r.slots.find((s) => s.id === 'magazine-holder')!.options[0]!.price_agorot).toBeGreaterThan(0);
  });
  it('a `file` line of tools/studio-exclude.json: that picture is shown in no frame, the FB123 still is', () => {
    const { exclude } = read<{ exclude: { file?: string }[] }>('../../tools/studio-exclude.json');
    expect(exclude.some((x) => x.file?.endsWith('nordic/magazine-holder-cj-felt-log-basket.png'))).toBe(true);
    {
      const u = read<{ used: Record<string, { still: string | null }> }>('../../.generated/studio-used.living-room.nordic.json').used['magazine-holder:1']!;
      expect(u.still).toBe('master/magazine-holder/magazine-holder-cj-felt-log-basket');
    }
  });
});

describe('MOCK44: the share build fits the Artifact', () => {
  const dist = url('../../dist-share/');
  const count = (dir: string): number =>
    readdirSync(dir).reduce((n, f) => {
      const p = join(dir, f);
      return n + (statSync(p).isDirectory() ? count(p) : 1);
    }, 0);
  it.skipIf(!existsSync(dist))('under 500 files', () => {
    expect(count(dist.pathname)).toBeLessThan(500);
  });
});
