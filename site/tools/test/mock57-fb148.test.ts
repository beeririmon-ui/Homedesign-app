/**
 * MOCK57 (2026-12-25, FB148): the new rooms are what the QA gate lets in, and nothing else. MOCK58 (2026-12-26): the halls'
 * and the work rooms' twelve frames, the layers QA's third and fourth rounds let in, and the stills (`scope: "still"`).
 * MOCK63 (2026-12-29, FB150): eleven more: the Nordic house whole, the modern-country bedroom and the two country and
 * boho bathrooms, with what QA's rounds 5-9 let in. MOCK64 (2026-12-29): the Japandi bathroom and bedroom, whole, and
 * rounds 10-11.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, normalize } from 'node:path';
import { describe, expect, it } from 'vitest';
import { TOYS } from '@hd/shared/sale-hold';
import type { PublicSafety } from '@hd/shared/safety';
import { safetyLinesHe } from '@hd/shared/safety-lines';
import { kidsNotes } from '../lib/contents';
import { repoPath, sitePath } from '../lib/paths';
import { changes66, GONE, isOpen, LEADS, openIn, replaced66 } from '../lib/mock66';
import { AUDIT, changeOf, CODEFIX, entries, fixes, GATE, gateRows, LIST, passed, waits as held, WITHDRAWN, type Finals } from '../lib/layer-gate';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
type GateRow = {
  on_site_allowed?: boolean;
  superseded?: string;
  layer: string;
  verdict: string;
  replaces?: string;
  scope?: string;
  still?: string;
  card_id: string;
};
type M = { layers: { slot: string; product: string; layer: string }[]; wheels: Record<string, { sets: Record<string, { layer: string }> }> };
const dir = sitePath('tools/tour/fb148');
const all = readdirSync(dir).map((n) => ({ n, m: read<M>(join(dir, n)) }));
/** MOCK66: the files QA's lists after round 17 bring in, and the ones they take out (tools/lib/mock66.ts) */
const in66 = new Set(changes66().flatMap((e) => (isOpen(e) && /^(add|replace|replace_product)$/.test(e.action) ? [e.layer] : [])));
const gone66 = (f: string) =>
  !!replaced66(f) ||
  [...GONE].some((c) => f.includes(`/${c}`)) ||
  changes66().some(
    (e) => isOpen(e) && /^(replace_product|remove_option)$/.test(e.action) && (e.old_layer === f || (e.action === 'remove_option' && e.layer === f)),
  );
const files = (m: M) => [...m.layers.map((l) => l.layer), ...Object.values(m.wheels).flatMap((w) => Object.values(w.sets).map((s) => s.layer))];
/** MOCK69: the gate the rooms are built from (held: as the preview on air read it); the stills' rows are today's */
const gate = gateRows() as GateRow[];
const today = read<{ rows: GateRow[] }>(repoPath(GATE)).rows;
type Opt = { for_sale?: true; variant: string; card_id: string | null; contents_he?: string; price_agorot: number | null };
type Frame = { slots: { id: string; sale?: { state: string; label_he: string }; options: Opt[] }[] };
const frames = read<{ frames: Record<string, Frame> }>(sitePath('.generated/tour.styles.json')).frames;
const slot = (f: string, s: string) => frames[f]!.slots.find((x) => x.id === s);

describe('MOCK57: the FB148 rooms and their gate', () => {
  it('the tour files are the gate’s of today (make-fb148-rooms --check)', () => {
    execFileSync(sitePath('node_modules/.bin/tsx'), [sitePath('tools/make-fb148-rooms.ts'), '--check'], { cwd: sitePath(), stdio: 'pipe' });
  }, 60_000);
  it('fifty frames, every FB148 layer passed, every passed layer is in', () => {
    expect(all).toHaveLength(50);
    const used = new Set(all.flatMap((x) => files(x.m)));
    for (const f of used) if (f.includes('/fb148-2026-12-25/')) expect(passed(f) || in66.has(f), f).toBe(true);
    // a layer whose card is still in the pool waits for a page (make-fb148-rooms NO_PAGE);
    // the recoloured options wait for the owner (status/wheel-color-*.json); an earlier take gave way to its later one
    // (`…--v2.png`), in its folder or repaired beside it
    const stem = (f: string) => f.replace(/^.*\/(layers\/.*?)(?:-?-v\d+)?\.png$/, '$1');
    const later = new Map([...used].map((f) => [`${/\/([a-z-]+)\/layers\//.exec(f)?.[1]}/${stem(f)}`, f]));
    // MOCK64: a file the frame's manifest no longer lists, or QA's code fix replaced (`changeOf`), is an earlier take too
    const listed = new Set(
      all.flatMap((x) => {
        const src = (x.m as unknown as { source: string }).source;
        const dir = src.replace(/\/[^/]+$/, '');
        return Object.values(read<{ wheels: Record<string, { layer: string }[]> }>(repoPath(src)).wheels).flatMap((w) => w.map((r) => `${dir}/${r.layer}`));
      }),
    );
    const waits = (f: string) =>
      gone66(f) ||
      (f.startsWith('assets/renders/fb148-2026-12-25/') && !listed.has(f)) ||
      !!changeOf(f) ||
      held(f) ||
      /-v\d+\.png$/.test(later.get(`${/\/([a-z-]+)\/layers\//.exec(f)?.[1]}/${stem(f)}`) ?? '');
    // MOCK66 (FB159): the owner approved the recoloured options; only the ones on the list are in
    for (const f of used) if (/--wc-/.test(f)) expect(in66.has(f), f).toBe(true);
    for (const r of gate)
      if (r.scope !== 'still' && !r.replaces && !waits(r.layer) && passed(r.layer) && !/\/pool-(aliexpress-satin-gold|cj-acacia-notched)-/.test(r.layer))
        expect(used.has(r.layer), `${r.layer} passed and is not in`).toBe(true);
  });
  it('the repaired layers: 49, each with its files, none QA kept out', () => {
    const f = fixes();
    expect(f.size).toBe(49);
    for (const x of f.values()) for (const p of [x.layer, x.shadow]) expect(existsSync(repoPath(p)), p).toBe(true);
    for (const r of gate) if (r.replaces && !/^pass/.test(r.verdict)) expect(f.has(normalize(r.replaces)), r.replaces).toBe(false);
  });
  it('a failed default gives its place to the option that passed; without one the slot is not there', () => {
    for (const f of ['bath--mediterranean', 'bath-b1--mediterranean'])
      expect(slot(f, 'shower-dispensers')!.options.map((o) => o.card_id)).toEqual([
        'shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3',
        'shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3',
        // MOCK65
        'shower-dispensers-cj-sand-ribbed-ceramic-pump-bottle',
      ]);
    // MOCK63: the country bedroom's curtain at the foot of the bed, the country bathroom's pots
    // MOCK64: round 10 let their defaults in, so both bedroom frames open with the same curtain (MOCK63-L3)
    for (const f of ['master--modern-country', 'master-mb1--modern-country'])
      expect(
        slot(f, 'curtains')!.options.map((o) => o.card_id),
        f,
      ).toEqual([
        'curtains-aliexpress-natural-linen-curtains-84-784378',
        'curtains-aliexpress-natural-linen-s-fold-613202',
        // MOCK65: the third passed at the foot of the bed too, and the ruffled one in both
        'curtains-cj-japanese-linen-half-shade',
        'curtains-cj-ruffled-edge-cream-150x300',
      ]);
    expect(slot('bath-b1--modern-country', 'ledge-planter')!.options.map((o) => o.card_id)).toEqual([
      'ledge-planter-aliexpress-terracotta-rim-pot-4pk-14x12',
      'herb-pots-cj-fern-print-terracotta-pot-11-pair',
    ]);
    for (const [f, s] of [
      ['bath-b1--boho', 'towel-ladder'],
      ['bath-b1--boho', 'bath-towels'],
    ] as const)
      expect(slot(f, s), `${f} ${s}`).toBeUndefined();
  });
  it('MOCK63: what rounds 5-9 repaired is in its room, and the layer it replaces is not', () => {
    const file = (f: string, s: string) => all.find((x) => x.n === `${f.replace('--', '.')}.manifest.json`)!.m.layers.find((l) => l.slot === s)!.layer;
    for (const [f, s] of [
      ['master--nordic', 'floor-lamp'],
      ['master--nordic', 'magazine-holder'],
      ['work--mediterranean', 'curtains'],
      ['work--nordic', 'chair-throw'],
      ['master-mb1--nordic', 'planter'],
    ] as const)
      expect(file(f, s), `${f} ${s}`).toMatch(/\/fb148-2026-12-25\//);
    // the old lamp's light goes with it; a lamp that stays keeps its own
    const lights = read<{ light: { slot: string; file: string }[] }>(join(dir, 'master.nordic.manifest.json')).light;
    expect(lights.map((l) => l.slot)).toContain('bedside-sconces');
    for (const l of lights) if (l.slot === 'floor-lamp') expect(l.file).toMatch(/\/fb148-2026-12-25\//);
    // the rug of no product is shown, never sold
    expect(slot('master-mb1--nordic', 'rug')).toMatchObject({ sale: { state: 'soon' }, options: [{ card_id: null }] });
  });
  it('the fifty frames hold the wheels QA closed for MOCK65 (final_wheels) with MOCK66’s lists over them, each opening on its default', () => {
    const final = read<{ final_wheels: Finals }>(repoPath(LIST)).final_wheels;
    expect(Object.keys(final)).toHaveLength(50);
    for (const [f, ws] of Object.entries(final)) {
      const m = all.find((x) => x.n === `${f}.manifest.json`)!.m;
      const got = Object.fromEntries(m.layers.map((l) => [l.slot, new Set([l.layer, ...Object.values(m.wheels[l.slot]?.sets ?? {}).map((s) => s.layer)])]));
      const want = Object.fromEntries(
        Object.entries(ws).flatMap(([s, os]) => {
          // the boho tray's second option waits for a page of its own (make-fb148-rooms NO_PAGE)
          const stay = os.filter((o) => !held(o.layer) && !/\/pool-cj-acacia-notched-/.test(o.layer)).map((o) => o.layer);
          return stay.length ? [[s, new Set(stay)]] : [];
        }),
      );
      // MOCK66: the lists over them, file by file
      const open = openIn(f);
      for (const [s, set] of Object.entries(want)) want[s] = new Set([...set].filter((x) => !gone66(x) || replaced66(x)).map((x) => replaced66(x)?.layer ?? x));
      for (const e of open) if (/^(add|replace_product)$/.test(e.action)) (want[e.slot] ??= new Set()).add(replaced66(e.layer)?.layer ?? e.layer);
      const old = (s: string, x: string) => open.some((e) => e.action === 'replace_product' && e.slot === s && x.includes(`/${e.old_product}`));
      for (const [s, set] of Object.entries(want))
        want[s] = new Set([...set].filter((x) => !/\/pool-cj-acacia-notched-/.test(x) && !old(s, x) && ![...GONE].some((c) => x.includes(`/${c}`))));
      expect(got, f).toEqual(want);
      for (const l of m.layers) {
        const lead = open
          .filter((e) => e.slot === l.slot && (e.action === 'set_default' || ((e.action === 'add' || e.action === 'replace_product') && e.default)))
          .pop();
        if (lead) expect(l.layer, `${f} ${l.slot}`).toBe(replaced66(lead.layer)?.layer ?? lead.layer);
        if (lead || [...GONE].some((c) => ws[l.slot]?.some((o) => o.default && o.layer.includes(`/${c}`)))) continue;
        const d = ws[l.slot]!.find((o) => o.default);
        // FB173: a default that sold out gave its place to an option of its own wheel
        const sub = LEADS.find((x) => x.frame === f && x.slot === l.slot);
        if (sub) {
          expect(l.layer, `${f} ${l.slot}`).toBe(ws[l.slot]!.find((o) => o.layer.includes(`/${sub.to}`))!.layer);
          continue;
        }
        // the coordinator's five after the list are read below
        if (d && !(/\.boho$/.test(f) && /^(candle-holders|sill-vase)$/.test(l.slot)))
          expect(l.layer, `${f} ${l.slot}`).toBe(replaced66(d.layer)?.layer ?? d.layer);
      }
    }
    // the coordinator, 2026-12-29: the boho bedroom and kitchen open with the swan chambersticks, the bedroom with the tall vase
    for (const f of ['dining--boho', 'master--boho', 'master-mb1--boho']) expect(slot(f, 'candle-holders')!.options[0]!.card_id, f).toMatch(/swan/);
    for (const f of ['master--boho', 'master-mb1--boho']) expect(slot(f, 'sill-vase')!.options[0]!.card_id, f).toMatch(/tall/);
  });
  it('MOCK65: what waited is out unless MOCK66’s list brings it, at the right SKU', () => {
    const used = new Set(all.flatMap((x) => files(x.m)));
    const out = entries().filter((e) => held(e.layer));
    expect(out).toHaveLength(7);
    for (const e of out) expect(used.has(e.layer), e.layer).toBe(in66.has(e.layer));
  });
  it('MOCK65 (FB155): the short pair in a Roman blind’s place is a curtain, and is sold; the blinds beside it are not', () => {
    for (const f of ['boy--boho', 'girl--nordic']) {
      const s = slot(f, 'roman-blind')!;
      const pair = s.options.filter((o) => /short-linen-sheer-pair/.test(o.card_id ?? ''));
      expect(pair, f).toHaveLength(1);
      expect(pair[0]).toMatchObject({ for_sale: true, price_agorot: 21900 });
      for (const o of s.options) if (o !== pair[0]) expect(o.price_agorot, `${f} ${o.card_id}`).toBeNull();
    }
    expect(all.find((x) => x.n === 'girl.nordic.manifest.json')!.m.layers[0]!.slot).toBe('roman-blind');
  });
  it('MOCK64: the Japandi bathroom and bedroom keep the manifest’s cut order', () => {
    const order = all.find((x) => x.n === 'bath-b1.japandi.manifest.json')!.m.layers.map((l) => l.slot);
    expect(order.indexOf('bath-towels')).toBeLessThan(order.indexOf('shower-curtain'));
  });
  it('MOCK64: the country boy’s baskets are the repaired ones, together', () => {
    const m = all.find((x) => x.n === 'boy.modern-country.manifest.json')!.m;
    const of = (s: string) => Object.values(m.wheels[s]!.sets).map((x) => x.layer.replace(/^.*\//, ''));
    expect(of('toy-basket')).toEqual(['toy-basket-cj-jute-rope-cylinder--f14.png', 'toy-basket-cj-rattan-lined-34x34x35--v2.png']);
    // MOCK66: and what QA's later lists put there, by their own names
    expect(of('bedspread')[0]).toMatch(/^bedspread-cj-muslin-grid-gauze-sage-160x220/);
    expect(of('bedspread').length).toBeGreaterThanOrEqual(2);
  });
  it('FB157: what the perspective audit fails is in no frame; the pair by the Japandi bed is sold (MOCK66)', () => {
    // FB157: what the perspective audit fails and what is withdrawn is in no frame; a slot with nothing left has no mark
    const audit = read<{ objects: { layer: string; verdict: string }[] }>(repoPath(AUDIT)).objects.filter((o) => o.verdict === 'fail');
    expect(audit.length).toBeGreaterThan(80);
    const used = new Set(all.flatMap((x) => files(x.m)));
    for (const f of [...audit.map((o) => o.layer), ...Object.keys(WITHDRAWN)]) expect(used.has(f), f).toBe(false);
    // MOCK65: the slots the audit had emptied are back, each with a layer that passed since
    for (const [f, s] of [
      ['master-mb1--japandi', 'trinket-dish'],
      ['bath-b1--nordic', 'candle'],
      ['bath-b1--mediterranean', 'candle'],
      ['work--japandi', 'shelf-vase'],
      ['work--japandi', 'shelf-object'],
      ['work--mediterranean', 'candle-holder'],
      ['work--modern-country', 'desk-tray'],
      ['work--nordic', 'desk-tray'],
    ] as const)
      expect(slot(f, s), `${f} ${s}`).toBeDefined();
    expect(slot('bath-b1--japandi', 'ledge-planter')!.options.map((o) => o.card_id)).toEqual([
      'ledge-planter-aliexpress-pebble-flowerpot-geometry-flower-167228',
      'ledge-planter-aliexpress-ribbed-stoneware-pot-13x11-302453',
    ]);
    // the lidded boxes lead the country work room's shelf
    expect(slot('work--modern-country', 'shelf-boxes')!.options.map((o) => o.card_id)).toEqual([
      'shelf-boxes-aliexpress-seagrass-lidded-box-32x22-pair',
      'shelf-boxes-cj-lined-straw-basket-28x21x17-pair',
    ]);
    // QA's code fixes: every one of a frame on the site is in, but the recoloured options; the Nordic vase and dish together
    const changes = read<{ site_changes: { new_layer: string; frame_on_site: boolean }[] }>(repoPath(CODEFIX)).site_changes.filter((c) => c.frame_on_site);
    expect(changes.length).toBeGreaterThan(15);
    // MOCK65: some gave way to a later take since
    for (const c of changes)
      expect(used.has(c.new_layer), c.new_layer).toBe(
        in66.has(c.new_layer) || (!/--wc-/.test(c.new_layer) && passed(c.new_layer) && !changeOf(c.new_layer) && !gone66(c.new_layer)),
      );
    // MOCK66 (FB77 in every room but a child's): the pair by the Japandi bed is sold
    for (const f of ['master--japandi', 'master-mb1--japandi']) expect(slot(f, 'bedside-sconces')!.sale, f).toBeUndefined();
  });
  it('MOCK58: a still QA failed is nowhere; one it passed is the picture of a product that had none', () => {
    const stills = today.filter((r) => r.scope === 'still');
    const rows = read<{ rows: { job?: string; products: { card_id: string }[] }[] }>(sitePath('.generated/stills.rows.json')).rows;
    const shown = new Set(rows.map((r) => r.job));
    for (const r of stills) if (r.still && r.verdict !== 'pass') expect(shown.has(`FB148-${r.still}`), r.still).toBe(false);
    expect(rows.filter((r) => r.job?.startsWith('FB148-')).length).toBeGreaterThan(30);
  });
  it('what is not sold says why: placeholders, blinds, a child’s lamps without CE; a toy is held for no standard (FB163)', () => {
    for (const [id, f] of Object.entries(frames))
      if (all.some((x) => x.n === `${id.replace('--', '.')}.manifest.json`))
        for (const s of f.slots) {
          if (s.options[0]!.card_id === null) expect(s.sale, `${id} ${s.id}`).toMatchObject({ state: 'soon', label_he: 'כמו בחדר, בקרוב' });
          if (/^(toy-cars|soft-toy|doll|toys)$/.test(s.id)) expect(s.sale, `${id} ${s.id}`).toBeUndefined();
          if (s.id === 'roman-blind') expect(s.sale?.state, `${id} ${s.id}`).toBe('blocked');
        }
    // MOCK66: a lamp without a declared CE is held in a child's room and nowhere else
    expect(slot('entry-h0--nordic', 'wall-sconce')!.sale).toBeUndefined();
    expect(slot('boy--modern-country', 'pendant')!.sale?.state).toBe('blocked');
  });
  it('FB163: a toy on sale says its age beside the price, and its page that no standard is declared; a soft bear like a maker’s own is off', () => {
    const notes = kidsNotes();
    let sold = 0;
    for (const [id, f] of Object.entries(frames))
      for (const s of f.slots)
        if (TOYS.has(s.id))
          for (const o of s.options) {
            if (o.card_id?.endsWith('curly-teddy-548628')) expect(o.price_agorot, id).toBeNull();
            if (!o.price_agorot) continue;
            sold++;
            expect(o.contents_he, `${id} ${o.card_id}`).toContain(notes[o.card_id!]!);
            expect(notes[o.card_id!], o.card_id!).toMatch(/^מגיל \d/);
          }
    expect(sold).toBeGreaterThan(5);
    const shop = read<{ products: { source_path: string; safety: PublicSafety | null; availability: { status: string } }[] }>(
      sitePath('.generated/catalog.tour-rooms.full.json'),
    ).products;
    let pages = 0;
    for (const p of shop)
      for (const card of Object.keys(notes))
        if (p.source_path.endsWith(`/${card}.json`)) {
          const lines = safetyLinesHe(p.safety).map((l) => l.text);
          expect(lines[0], card).toBe('אין תקינה מוצהרת');
          expect(lines.join(' '), card).not.toMatch(/EN ?71|\bCE\b|תקן צעצועים/);
          pages++;
        }
    expect(pages).toBeGreaterThan(3);
  });
  it('sold as a pair where one is drawn', () => {
    for (const [f, s] of [
      ['bath-b1--mediterranean', 'vanity-sconces'],
      ['boy--modern-country', 'bookends'],
      ['girl--modern-country', 'bookends'],
    ] as const)
      expect(slot(f, s)!.options[0]!.contents_he, `${f} ${s}`).toBe('נמכר כזוג');
    expect(slot('entry-h0--modern-country', 'wall-sconce')!.options.find((o) => o.card_id?.startsWith('accent-sconces'))?.contents_he).toBe('נמכר כזוג');
  });
  it('MOCK63: the picture outside the room is the colour in the room, never the card’s other one', () => {
    const still = (f: string, key: string) =>
      read<{ used: Record<string, { still: string | null }> }>(sitePath(`.generated/studio-used.${f}.json`)).used[key]!.still;
    expect(still('work.nordic', 'bookends:1')).toMatch(/-7$/);
    // MOCK64 (FB157): the Mediterranean work room keeps its stepped arches; the beech ones are the boy's
    expect(still('work.mediterranean', 'bookends:1')).toMatch(/stepped-arch/);
    expect(still('boy.mediterranean', 'bookends:1')).toMatch(/-7$/);
    expect(still('work.nordic', 'chair-throw:1')).toMatch(/-light-gray$/);
    for (const f of ['master.nordic', 'master-mb1.nordic']) expect(still(f, 'pillowcases:1')).toMatch(/rain-and-dew-hemp$/);
  });
  // the layer's colour (the FB148 manifest's option) is the SKU that goes to the cart
  it('the colour in the room is the colour in the cart', () => {
    const skus = read<Record<string, Record<string, Record<string, string>>>>(sitePath('.generated/tour-skus.json'));
    expect(skus['entry-h0--modern-country']!['bench-cushion']!['1']).toMatch(/off-white/);
    for (const [f, s, n, colour] of [
      ['bath--mediterranean', 'bath-towels', 2, /green/],
      ['bath--mediterranean', 'hand-towel', 2, /moss-green/],
      ['boy--mediterranean', 'cushions', 1, /earthy-orange/],
      ['boy--boho', 'bedspread', 2, /green/],
      ['boy--japandi', 'cushions', 1, /dark-grey/],
      ['boy--mediterranean', 'cushions', 2, /rust-red/],
      ['boy--mediterranean', 'pillowcase', 1, /olive-green/],
      // natural beech (SKU 7), never the card's walnut default
      ['boy--mediterranean', 'bookends', 1, /:7$/],
      ['girl--mediterranean', 'bookends', 1, /:7$/],
      ['boy--boho', 'bedspread', 1, /deep-chestnut/],
      ['girl--japandi', 'bedspread', 1, /beige-khaki/],
      ['bath-b1--mediterranean', 'toilet-brush', 2, /stripes-cream-sand/],
      ['girl--japandi', 'cushions', 1, /dusty-pink/],
      // MOCK58: the beech cup and the white throw were sold as walnut and khaki
      ['boy--nordic', 'desk-organizer', 1, /beech/],
      ['girl--nordic', 'desk-organizer', 1, /beech/],
      ['entry-h0--nordic', 'bench-throw', 1, /white/],
      ['entry-ht--japandi', 'bench-cushion', 1, /off-white/],
      ['entry-ht--japandi', 'bench-throw', 2, /matcha/],
      ['entry-hdx--boho', 'bench-throw', 1, /deep-chestnut/],
      ['entry-hdx--boho', 'bench-throw', 2, /beige/],
      ['work--modern-country', 'chair-throw', 1, /beige-khaki/],
      ['entry-ht--mediterranean', 'bench-throw', 1, /red/],
      ['entry-hc--boho', 'gallery-stool', 1, /walnut/],
      ['work--boho', 'chair-throw', 1, /pecan/],
      // MOCK63: the card's own SKU is another colour than the one drawn
      ['work--nordic', 'bookends', 1, /:7$/],
      ['work--nordic', 'chair-throw', 1, /light-gray/],
      ['master--nordic', 'throw', 2, /light-gray/],
      ['master-mb1--nordic', 'bench-throw', 1, /white/],
      ['bath-b1--nordic', 'bin', 1, /willow/],
      ['bath-b1--modern-country', 'bin', 1, /willow/],
      ['bath-b1--boho', 'bath-mat', 2, /olive-green/],
      ['bath--modern-country', 'toothbrush-cup', 1, /flowing-clouds/],
      ['bath--boho', 'toothbrush-cup', 1, /luminous/],
      ['bath--boho', 'hand-towel', 1, /terracota/],
      ['bath--modern-country', 'hand-towel', 1, /linen/],
      // MOCK64: the Japandi bathroom and bedroom
      ['bath--japandi', 'hand-towel', 1, /linen/],
      ['bath-b1--japandi', 'vanity-sconces', 1, /black.*12w/],
      ['bath-b1--japandi', 'bath-towels', 1, /coffee/],
      ['bath-b1--japandi', 'candle', 1, /black/],
      ['bath-b1--japandi', 'candle', 2, /grey/],
      ['bath-b1--japandi', 'toilet-brush', 2, /dark/],
      ['master--japandi', 'pillowcases', 2, /dark-grey/],
      ['master--japandi', 'cushions', 1, /dark-grey/],
      ['master--japandi', 'cushions', 3, /ultimate-dark-gray/],
      ['master--japandi', 'throw', 1, /matcha/],
      ['master--japandi', 'trinket-dish', 3, /style-b/],
      ['bath--modern-country', 'bath-mat', 1, /beige/],
    ] as const)
      expect(skus[f]?.[s]?.[String(n)], `${f} ${s} ${n}`).toMatch(colour);
  });
});
