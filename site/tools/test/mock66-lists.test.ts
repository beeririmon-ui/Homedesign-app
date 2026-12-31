/** MOCK66 (2026-12-30): QA's lists of rounds 18-22 and the owner's colours, in the frames the site draws */
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { changes66, isOpen, LEFT_OUT, LISTS, openIn, productOf, replaced66, ROOMS_HELD, WAITING, type Change66 } from '../lib/mock66';
import { repoPath, sitePath } from '../lib/paths';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
type Opt = { position: number; variant: string; card_id: string | null; price_agorot: number | null; hide_with?: string[] };
type Frame = {
  slots: {
    id: string;
    fixed: boolean;
    sale?: { state: string; why_he?: string };
    options: Opt[];
    atlas_opts?: Record<string, unknown[]>;
    anchors: [number, number][];
  }[];
  lights?: { slot: string | null; pos?: number }[];
};
const frame = (f: string) => read<Frame>(sitePath('.generated', `tour.${f}.json`));
const slot = (f: string, s: string) => frame(f).slots.find((x) => x.id === s)!;

describe('MOCK66: the lists', () => {
  it('every row that goes in is in its wheel, at its own SKU, with its files', () => {
    let n = 0;
    for (const e of changes66()) {
      if (!isOpen(e) || !/^(add|replace_product|set_variant)$/.test(e.action)) continue;
      // a card of the shared pool has no page: it waits (make-fb148-rooms NO_PAGE)
      if (e.product.startsWith('pool-cj-acacia-notched-')) continue;
      const s = slot(e.frame, e.slot);
      expect(
        s?.options.some((o) => o.variant === productOf(e.product, e.sku)),
        `${e.frame} ${e.slot} ${e.step} ${productOf(e.product, e.sku)}`,
      ).toBe(true);
      if (e.action !== 'set_variant') for (const p of [e.layer, e.shadow!]) expect(existsSync(repoPath(p)), p).toBe(true);
      n++;
    }
    // MOCK69: while the rooms are held (FB167), the four corrected SKUs alone
    if (ROOMS_HELD) expect(n).toBe(4);
    else expect(n).toBeGreaterThan(200);
  });
  it.runIf(ROOMS_HELD)('MOCK69 (FB167): held, no picture the lists bring is in any frame, and what they replace is still there', () => {
    const dir = sitePath('tools/tour/fb148');
    const drawn = readdirSync(dir)
      .map((n) => readFileSync(`${dir}/${n}`, 'utf8'))
      .join('\n');
    const pins = readdirSync(sitePath('tools/tour'))
      .filter((n) => n.endsWith('.pin.json'))
      .map((n) => readFileSync(sitePath('tools/tour', n), 'utf8'))
      .join('\n');
    const all = LISTS.flatMap((f) => read<{ entries: Change66[] }>(repoPath(f)).entries);
    let n = 0;
    for (const e of all) {
      if (!/^(add|replace|replace_product)$/.test(e.action) || !e.layer || e.layer === e.old_layer) continue;
      expect(`${drawn}${pins}`.includes(`"${e.layer}"`), `${e.frame} ${e.layer}`).toBe(false);
      n++;
    }
    expect(n).toBeGreaterThan(300);
  });
  it('nothing waits any more; the jug that stands on the nightstand is not on the shelf too', () => {
    expect(Object.keys(WAITING)).toEqual([]);
    for (const k of LEFT_OUT)
      expect(
        frame(k.split('/')[0]!).slots.some((s) => s.id === k.split('/')[1]),
        k,
      ).toBe(false);
  });
  it('the green blankets are sold as green (the four rows sold as beige until MOCK66)', () => {
    const rows = changes66().filter((e) => e.action === 'set_variant');
    expect(rows).toHaveLength(4);
    for (const e of rows)
      expect(
        slot(e.frame, e.slot).options.some((o) => /matcha-green/.test(o.variant)),
        e.frame,
      ).toBe(true);
  });
  it.skipIf(ROOMS_HELD)('a new default leads its wheel; the last list wins', () => {
    const lead = new Map<string, string>();
    for (const e of changes66())
      if (isOpen(e) && e.default && /^(add|set_default|replace_product)$/.test(e.action)) lead.set(`${e.frame}/${e.slot}`, e.product);
    expect(lead.size).toBeGreaterThan(20);
    for (const [k, p] of lead) expect(slot(k.split('/')[0]!, k.split('/')[1]!).options[0]!.card_id, k).toBe(p);
  });
  it('a file replaced twice goes to the last one, and never to itself', () => {
    for (const e of changes66()) if (e.action === 'replace' && isOpen(e) && e.old_layer) expect(replaced66(replaced66(e.old_layer)!.layer)).toBeNull();
  });
  it.skipIf(ROOMS_HELD)('two bowls hide the fixed pears, and nothing else is hidden', () => {
    const rows = changes66().filter((e) => isOpen(e) && e.hide_with?.length);
    expect(rows.map((e) => e.frame).sort()).toEqual(['dining-d2.japandi', 'dining.japandi']);
    for (const e of rows) {
      const o = slot(e.frame, e.slot).options.find((x) => x.variant === productOf(e.product, e.sku))!;
      expect(o.hide_with).toEqual(['bowl-pears']);
      expect(slot(e.frame, 'bowl-pears').fixed).toBe(true);
    }
  });
  it.skipIf(ROOMS_HELD)('a lamp’s option shines with its own light, and only while it is chosen', () => {
    const lit = changes66().filter((e) => e.light && isOpen(e) && e.action === 'add' && !e.default);
    expect(lit.length).toBeGreaterThan(8);
    for (const e of lit) {
      const f = frame(e.frame);
      const n = slot(e.frame, e.slot).options.findIndex((o) => o.variant === productOf(e.product, e.sku)) + 1;
      if (n < 2) continue;
      expect(f.lights!.filter((l) => l.slot === e.slot && l.pos === n).length, `${e.frame} ${e.slot} ${n}`).toBeGreaterThan(0);
      expect(
        f.lights!.some((l) => l.slot === e.slot && !l.pos),
        `${e.frame} ${e.slot}: a light at every option`,
      ).toBe(false);
    }
  });
  it('a lamp without a declared CE is held in the children’s rooms only', () => {
    for (const n of readdirSync(sitePath('.generated')).filter((x) => /^tour\.[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(x) && !/styles|fixture/.test(x))) {
      const f = n.slice(5, -5);
      for (const s of frame(f).slots)
        if (/(sconces?|picture-lights|pendant|lamp|ceiling-lights?)$/.test(s.id) && !/^(boy|girl)\./.test(f))
          expect(`${s.sale?.state} ${s.sale?.why_he ?? ''}`, `${f} ${s.id}`).not.toMatch(/blocked .*CE/);
    }
  });
  it('the frames the lists name are the tour’s', () => {
    for (const e of changes66()) expect(existsSync(sitePath('.generated', `tour.${e.frame}.json`)), e.frame).toBe(true);
    expect(openIn('girl.boho').length).toBeGreaterThan(0);
    if (!ROOMS_HELD) expect(openIn('girl.nordic').length).toBeGreaterThan(3);
  });
  it('a pair of lamps has a mark on each', () => {
    for (const [f, s] of [
      ['master.boho', 'bedside-sconces'],
      ['master-mb1.boho', 'bedside-sconces'],
      ['bath.japandi', 'vanity-sconces'],
    ] as const)
      expect(slot(f, s).anchors, f).toHaveLength(2);
  });
});

describe('MOCK69 (FB163): the lamps whose mains voltage nobody confirmed', () => {
  it('the travertine dome is "בקרוב" by its card, so in every frame and in the shop; the fabric cubes are off sale', () => {
    const cards = read<{ cards: Record<string, { state: string }> }>(sitePath('tools/tour/holds.json')).cards;
    expect(cards['wall-sconce-cj-travertine-dome-15-alt']?.state).toBe('soon');
    for (const c of ['wall-sconce-cj-white-fabric-cube-15-hall', 'bedside-sconces-cj-white-fabric-cube-15']) expect(cards[c]?.state, c).toBe('unsold');
  });
});

describe('FB160: the silk pumpkin lantern in the children’s rooms', () => {
  it('is sold there at the shop’s price, and it alone: every other lamp without CE stays held', () => {
    let sold = 0;
    for (const r of ['boy', 'girl'])
      for (const st of ['warm-modern', 'boho', 'japandi', 'mediterranean', 'modern-country', 'nordic'])
        for (const s of frame(`${r}.${st}`).slots)
          if (s.sale?.state === 'blocked' && s.id !== 'roman-blind')
            for (const o of s.options as (Opt & { for_sale?: true })[]) {
              const lantern = o.card_id === 'pendant-cj-silk-pumpkin-lantern-30';
              if (lantern) {
                expect(o.for_sale, `${r}.${st}`).toBe(true);
                expect(o.price_agorot).toBeGreaterThan(0);
                sold++;
              }
            }
    // MOCK69: while the rooms are held, the lantern hangs in the two rooms it had
    expect(sold).toBeGreaterThanOrEqual(ROOMS_HELD ? 2 : 4);
  });
});
