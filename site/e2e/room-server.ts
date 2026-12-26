/**
 * MOCK60: the site with "עצב את החדר שלך" switched on, for the tests: the server's own routes and service
 * (api/src/room-design) in `mock` (canned answers, no key, no call, no cost), in this process and its memory; everything
 * else is the site under test, passed through. `answer` stands in for any one request: a refusal, a slow line, a photo
 * that cannot work.
 */
import { readFileSync } from 'node:fs';
import { type IncomingMessage, type ServerResponse, createServer, request } from 'node:http';
import type { AddressInfo } from 'node:net';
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

export type Site = {
  url: string;
  /** every request to the feature: its method and path, and the size of what was sent */
  asked: string[];
  /** stands in for one request; null: the server answers */
  answer: ((method: string, path: string, n: number) => { status: number; body: unknown } | null) | null;
  /** changes a JSON answer on its way */
  change: ((path: string, body: Record<string, unknown>) => void) | null;
  /** ms before a picture comes back */
  slow: number;
  reset: (o?: { uses?: number }) => void;
  close: () => void;
};
export async function roomSite(base: string): Promise<Site> {
  const [{ loadedOf }, { settingsOf }, { mockModels }, { roomDesign }, { MemoryJobStore }, { kit }, { ownerKey }] = await Promise.all(
    [
      'src/room-design/catalog',
      'src/room-design/config',
      'src/room-design/mock',
      'src/room-design/routes',
      'src/room-design/store',
      'test/room-design-kit',
      'src/room-design/service',
    ].map(api),
  );
  const file = loadedOf(shopFile());
  const start = (uses = 2) => {
    const deps = kit({
      models: mockModels(),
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
  let app = start();
  const counts = new Map<string, number>();
  const site: Site = {
    url: '',
    asked: [],
    answer: null,
    change: null,
    slow: 0,
    reset: (o = {}) => {
      app = start(o.uses);
      site.asked.length = 0;
      site.answer = site.change = null;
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
    if (site.change && got.headers.get('content-type')?.includes('json')) {
      const j = JSON.parse(out.toString()) as Record<string, unknown>;
      site.change(name, j);
      out = Buffer.from(JSON.stringify(j));
    }
    res.writeHead(got.status, Object.fromEntries(got.headers));
    res.end(out);
  };
  const server = createServer((req, res) => {
    if (req.url!.startsWith('/api/room-design')) return void feature(req, res).catch((e) => (console.error(e), res.writeHead(500).end('{}')));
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
