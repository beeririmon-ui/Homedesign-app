/**
 * MOCK60: the site with "עצב את החדר שלך" switched on, for the tests: the server's own routes and service
 * (api/src/room-design) in `mock` (canned answers, no key, no call, no cost), in this process and its memory; everything
 * else is the site under test, passed through. `answer` stands in for any one request: a refusal, a slow line, a photo
 * that cannot work.
 */
import { existsSync, readFileSync } from 'node:fs';
import { type IncomingMessage, type ServerResponse, createServer, request } from 'node:http';
import type { AddressInfo } from 'node:net';
import sharp from 'sharp';
import type { PublicProduct } from '../shared/src/catalog';
import type { RoomStyle } from '../shared/src/room-design/types';
import { sitePath } from '../tools/lib/paths';

// the Worker's own code, loaded at run time: its types are the Worker's (api/tsconfig.json), not this folder's
const api = async (rel: string): Promise<any> => import(`../api/${rel}`); // eslint-disable-line @typescript-eslint/no-explicit-any

const read = <T>(rel: string): T => JSON.parse(readFileSync(sitePath(rel), 'utf8')) as T;
/** the shop's own products for a living room's tiles, as the deploy's catalog file would hold them (the words are not said here) */
function shopFile(): unknown {
  const scores = read<{ products: Record<string, Partial<Record<RoomStyle, number>>> }>('.generated/product-styles.json').products;
  const studio = read<Record<string, unknown>>('.generated/studio-by-product.json');
  const slots = ['framed-art', 'floor-lamp', 'cushions', 'throw', 'basket', 'vase', 'bowl', 'candle-holders'];
  return {
    version: 1,
    products: read<{ products: PublicProduct[] }>('.generated/catalog.extra.public.json')
      .products.filter((p) => slots.includes(p.slot) && scores[p.id] && studio[p.id])
      .map((p) => {
        const room = p.options ? (p.options as unknown as { default_variant?: string }).default_variant : undefined;
        return {
          product: p,
          variant: { id: room ?? p.variants[0]!.id, price_agorot: p.price_agorot, available: true },
          studio: true,
          styles: Object.keys(scores[p.id]!),
          scores: scores[p.id]!,
          shop_rooms: ['living-room'],
          words: { name_en: 'A thing for a living room', material: 'as in its picture', colour: 'as in its picture', hex: '#E9DEC9' },
        };
      }),
  };
}

const FIX = 'web/test/fixtures/room-design/';
const LAMPS = ['floor-lamp-wenyun-walnut-tripod-tube-jzjwt'];
const NAMES: Record<string, string> = { lamp: 'מנורת רגליים מאגוז', cushions: 'כרית כותנה רחוצה', basket: 'סל יוטה עגול' };
type SavedLine = { n: number; icon: string; product_id: string; pieces: number[][] };
/** the plan the saved pictures were drawn by, as the page gets it */
function savedPlan(): unknown {
  const p = read<{ lines: SavedLine[]; geometry: unknown; [k: string]: unknown }>(`${FIX}plan.json`);
  return {
    ...p,
    pieces: p.geometry,
    guide: null,
    outs: [],
    soft: ['cushions'],
    lines: p.lines.map((l) => ({
      ...l,
      key: `icon:${l.icon}`,
      variant_id: '',
      name_he: NAMES[l.icon],
      kind: l.icon,
      qty: l.pieces.length,
      total_agorot: 9900,
      ring: [],
    })),
  };
}
type Saved = { status?: number; headers: Record<string, string>; body: Buffer | string };
function savedAnswer(s: NonNullable<Site['saved']>, name: string, run: () => number, look: () => number): Saved | null {
  const job = (tries: number, state = 'done') => ({ id: 'r_saved', state, error: null, tries, counted: tries > 0, expires_at: '2030-01-01T00:00:00Z' });
  const picture = (f: string, tries: number): Saved => ({
    headers: { 'content-type': 'image/jpeg', 'x-room-job': JSON.stringify(job(tries)) },
    body: readFileSync(sitePath(`${FIX}${f}.jpg`)),
  });
  if (name === '/jobs/*/run#clean') return picture('cleaned', 0);
  if (name === '/jobs/*/run') {
    const n = run();
    const f = s.tries[n];
    if (f) return picture(f, n + 1);
    return {
      status: 502,
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ error: 'provider', message_he: '', job: job(n + 1, 'failed') }),
    };
  }
  if (name === '/jobs/*/run#look')
    return {
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ job: job(1), soft: [{ n: 2, fails: [], next: s.look?.[look()] ?? 'show' }], list_only: [], message_he: null }),
    };
  if (name === '/jobs/*/fail') return { headers: { 'content-type': 'application/json' }, body: JSON.stringify({ ...job(2), given_back: true }) };
  return name === '/jobs/*' ? { headers: { 'content-type': 'application/json' }, body: JSON.stringify(job(1, 'rendering')) } : null;
}

export type Site = {
  url: string;
  /** every request to the feature: its method and path, and the size of what was sent */
  asked: string[];
  /** stands in for one request; null: the server answers */
  answer: ((method: string, path: string, n: number) => { status: number; body: unknown } | null) | null;
  /** changes a JSON answer on its way */
  change: ((path: string, body: Record<string, unknown>) => void) | null;
  /**
   * MOCK61: the pilot's own saved answers on our own rendered room (web/test/fixtures/room-design), in place of a mock that
   * gives the photo back: the diagnosis, the plan it was drawn by, the stripped room, and the pictures of the second call in
   * this order. Null: the server's own `mock`
   */
  saved: { tries: ('try-good' | 'try-strangers' | 'photo' | null)[]; look?: string[] } | null;
  /** ms before a picture comes back */
  slow: number;
  reset: (o?: { uses?: number }) => void;
  close: () => void;
};
export async function roomSite(base: string): Promise<Site> {
  const [{ loadedOf }, { settingsOf }, { mockModels, MOCK_SEE }, { roomDesign }, { MemoryJobStore }, { kit }, { ownerKey }, { readSee }] = await Promise.all(
    [
      'src/room-design/catalog',
      'src/room-design/config',
      'src/room-design/mock',
      'src/room-design/routes',
      'src/room-design/store',
      'test/room-design-kit',
      'src/room-design/service',
      '../shared/src/room-design/see',
    ].map(api),
  );
  const file = loadedOf(shopFile());
  const shop = read<{ products: PublicProduct[] }>('.generated/catalog.extra.public.json').products;
  const start = (uses = 2) => {
    const deps = kit({
      models: {
        ...mockModels(),
        analyzer: {
          id: 'e2e-see',
          max_cost_usd_micros: 0,
          analyze: async (photo: unknown) => {
            const got = readSee(site.saved ? read(`${FIX}see.json`) : structuredClone(MOCK_SEE), photo);
            return { diagnosis: got.diagnosis, cost_usd_micros: 0, model: 'e2e' };
          },
        },
      },
      jobs: new MemoryJobStore(),
      catalog: { load: async () => file, still: async () => ({ bytes: new Uint8Array([0xff, 0xd8, 0xff, 0xd9]), mime: 'image/jpeg' }) },
      settings: settingsOf({ ROOM_DESIGN_GUEST_USES: String(uses) }),
      cap_micros: 0,
      now: () => Date.now(),
    });
    const app = roomDesign({
      deps: () => deps,
      who: async () => ({ key: 'g:test', account_id: null }),
      quota: async () => ({
        signed_in: false,
        left: Math.max(0, uses - (await deps.jobs.counted(await ownerKey(deps.secret, 'g:test')))),
        first: uses,
        per_order: 3,
      }),
      countDiagnosis: async () => true,
    });
    // the refusals as the Worker words them (api/src/app.ts)
    app.onError((e: { status?: number; code?: string; messageHe?: string }) =>
      Response.json({ error: e.code ?? 'internal', message_he: e.messageHe }, { status: e.status ?? 500 }),
    );
    return app;
  };
  // a plain thing in the product's own proportions
  const plain = (id: string, still: boolean): Promise<Buffer> => {
    const p = shop.find((x) => x.id === id);
    const [w, h] = !p || p.slot === 'cushions' ? [1, 1] : p.slot === 'throw' ? [50, 20] : [p.dimensions_cm.width ?? 1, p.dimensions_cm.height ?? 1];
    const k = 700 / Math.max(w, h);
    const [thing, ground] = still ? ['#a9774f', '#f1e8dc'] : ['#fff', '#000'];
    const rect = `<rect x="${512 - (w * k) / 2}" y="${512 - (h * k) / 2}" width="${w * k}" height="${h * k}" fill="${thing}"/>`;
    const svg = sharp(
      Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024"><rect width="1024" height="1024" fill="${ground}"/>${rect}</svg>`),
    );
    return (still ? svg.jpeg() : svg.png()).toBuffer();
  };
  let [ran, looked] = [0, 0];
  let app = start();
  const counts = new Map<string, number>();
  const site: Site = {
    url: '',
    asked: [],
    answer: null,
    change: null,
    saved: null,
    slow: 0,
    reset: (o = {}) => {
      app = start(o.uses);
      site.asked.length = 0;
      site.answer = site.change = null;
      site.saved = null;
      [ran, looked] = [0, 0];
      site.slow = 0;
      counts.clear();
    },
    close: () => void server.close(),
  };
  const feature = async (req: IncomingMessage, res: ServerResponse): Promise<void> => {
    const chunks: Buffer[] = [];
    for await (const c of req) chunks.push(c as Buffer);
    const body = Buffer.concat(chunks);
    const path = req.url!.replace('/api/room-design', '').replace(/\/jobs\/[^/]+/, '/jobs/*');
    const stage = /"stage":"(\w+)"/.exec(body.toString('latin1'))?.[1];
    const name = stage ? `${path}#${stage}` : path;
    const n = (counts.get(name) ?? 0) + 1;
    counts.set(name, n);
    site.asked.push(`${req.method} ${name} ${body.length}`);
    if (site.slow && /run|diagnose/.test(path)) await new Promise((ok) => setTimeout(ok, site.slow));
    const kept =
      site.saved &&
      savedAnswer(
        site.saved,
        name,
        () => ran++,
        () => looked++,
      );
    if (kept) {
      res.writeHead(kept.status ?? 200, kept.headers);
      return void res.end(kept.body);
    }
    const stand = site.answer?.(req.method!, name, n);
    if (stand) {
      res.writeHead(stand.status, { 'content-type': 'application/json' });
      return void res.end(JSON.stringify(stand.body));
    }
    const got = await app.request(
      `http://room.test${req.url!.replace('/api/room-design', '')}`,
      { method: req.method!, headers: { ...(req.headers as Record<string, string>) }, ...(body.length ? { body: new Uint8Array(body) } : {}) },
      { ROOM_DESIGN: 'mock' } as never,
    );
    let out = Buffer.from(await got.arrayBuffer());
    if ((site.change || site.saved) && got.headers.get('content-type')?.includes('json')) {
      const j = JSON.parse(out.toString()) as Record<string, unknown>;
      site.change?.(name, j);
      if (site.saved && name === '/jobs') j.plan = savedPlan();
      out = Buffer.from(JSON.stringify(j));
    }
    res.writeHead(got.status, Object.fromEntries(got.headers));
    res.end(out);
  };
  const server = createServer((req, res) => {
    if (req.url!.startsWith('/api/room-design')) return void feature(req, res).catch((e) => (console.error(e), res.writeHead(500).end('{}')));
    // the products' own files, as tools/make-room-design.ts puts them on a site that is switched on
    const asset = /^\/room-design\/(catalog\.json|(stills|cutouts)\/([a-z0-9-]+)\.(jpg|png))$/.exec(req.url!);
    if (asset) {
      const send = (type: string, body: Buffer | string): void => void (res.writeHead(200, { 'content-type': type }), res.end(body));
      if (!asset[3])
        return send('application/json', JSON.stringify({ version: 1, products: LAMPS.map((id) => ({ product: { id }, words: { kelvin: 2700 } })) }));
      const still = asset[2] === 'stills';
      const f = sitePath(still ? `${FIX}${asset[3]}.jpg` : `../assets/room-design/cutouts/${asset[3]}.png`);
      const type = still ? 'image/jpeg' : 'image/png';
      // a product of the tests' larger shop without files of its own: a plain round thing
      const known = existsSync(sitePath(`${FIX}${asset[3]}.jpg`)) && existsSync(sitePath(`../assets/room-design/cutouts/${asset[3]}.png`));
      return known ? send(type, readFileSync(f)) : void plain(asset[3], still).then((b) => send(type, b));
    }
    const to = new URL(req.url!, base);
    const headers: IncomingMessage['headers'] = { ...req.headers, host: to.host };
    if (headers.origin) headers.origin = to.origin;
    req.pipe(
      request(to, { method: req.method, headers }, (r) => {
        res.writeHead(r.statusCode!, r.headers);
        r.pipe(res);
      }).on('error', () => res.writeHead(502).end()),
    );
  });
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok));
  site.url = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  return site;
}
