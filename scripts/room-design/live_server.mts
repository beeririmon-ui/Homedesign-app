/**
 * DYR-R2: the server's own path, run on this machine for live_local.py: the very routes, service and providers of
 * site/api/src/room-design, with an in-memory store in place of D1 and a folder on disk in place of the static assets.
 * It makes exactly the calls the Worker would make. Never run by hand: live_local.py holds the money and the ledger.
 *
 *   site/node_modules/.bin/tsx --tsconfig scripts/room-design/tsconfig.json scripts/room-design/live_server.mts < job.json
 * In:  { mode: 'mock' | 'live', photo, catalog_dir, out_dir, cap_usd, env: { ROOM_DESIGN_RENDERER, ... }, style?, width_cm?,
 *        focal35?, height_cm?, ticks? }. The keys are read from this process's environment and are never printed.
 * Out: one JSON line: what was found, the plan, every call with its cost, and where the picture was written.
 */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
// from the site's own packages, by its path: this folder has none
import { Hono } from "../../site/node_modules/hono/dist/index.js";
import {
  CONSENT_VERSION,
  type DiagnoseView,
  type JobCreated,
  type JobRequest,
} from "../../site/shared/src/room-design/api";
import { ticksOf } from "../../site/shared/src/room-design/icons";
import { jpegSize } from "../../site/shared/src/room-design/jpeg";
import { HttpError } from "../../site/api/src/lib/http";
import { folderCatalog } from "../../site/api/src/room-design/catalog";
import {
  type RoomDesignEnv,
  settingsOf,
} from "../../site/api/src/room-design/config";
import { mockModels } from "../../site/api/src/room-design/mock";
import { providersOf } from "../../site/api/src/room-design/providers";
import { type Wiring, roomDesign } from "../../site/api/src/room-design/routes";
import { type Deps, worstTry } from "../../site/api/src/room-design/service";
import { MemoryJobStore } from "../../site/api/src/room-design/store";

type In = {
  mode: "mock" | "live";
  photo: string;
  catalog_dir: string;
  out_dir: string;
  cap_usd: number;
  env: RoomDesignEnv;
  style?: string;
  width_cm?: number;
  focal35?: number | null;
  height_cm?: number;
  ticks?: string[];
};
const input = JSON.parse(readFileSync(0, "utf8")) as In;
const env: RoomDesignEnv = {
  ...input.env,
  ROOM_DESIGN: input.mode,
  GEMINI_API_KEY: process.env.GEMINI_API_KEY,
  BYTEPLUS_ARK_API_KEY: process.env.BYTEPLUS_ARK_API_KEY,
};
const settings = { ...settingsOf(env), guest_uses: 9 };
const live = providersOf(env);
const jobs = new MemoryJobStore();
const deps: Deps = {
  jobs,
  models: input.mode === "mock" ? mockModels() : live,
  catalog: folderCatalog(async (p) => {
    try {
      return new Uint8Array(readFileSync(join(input.catalog_dir, p)));
    } catch {
      return null;
    }
  }),
  settings,
  cap_micros: input.mode === "mock" ? 0 : Math.round(input.cap_usd * 1e6),
  secret: crypto.randomUUID() + crypto.randomUUID(),
  now: () => Date.now(),
};
const wiring: Wiring = {
  deps: () => deps,
  who: async () => ({ key: "g:live-local", account_id: null }),
  quota: async () => ({ signed_in: false, left: 9, first: 9, per_order: 3 }),
  countDiagnosis: async () => true,
};
const app = new Hono();
app.route("/api/room-design", roomDesign(wiring) as never);
app.onError((err, c) =>
  err instanceof HttpError
    ? c.json({ error: err.code, message_he: err.messageHe }, err.status)
    : c.json(
        { error: "internal_error", what: String((err as Error)?.name) },
        500,
      ),
);

const call = (
  method: string,
  path: string,
  init: RequestInit = {},
  headers: Record<string, string> = {},
): Promise<Response> =>
  app.request(
    `https://local.test/api/room-design/${path}`,
    { method, ...init, headers: { "x-hd-room": "1", ...headers } },
    { ROOM_DESIGN: input.mode },
  );
async function form(
  parts: Record<string, Blob | string>,
): Promise<{ body: ArrayBuffer; headers: Record<string, string> }> {
  const f = new FormData();
  for (const [k, v] of Object.entries(parts)) f.append(k, v);
  const probe = new Response(f);
  const body = await probe.arrayBuffer();
  return {
    body,
    headers: {
      "content-type": probe.headers.get("content-type")!,
      "content-length": String(body.byteLength),
    },
  };
}
const out: Record<string, unknown> = {
  mode: input.mode,
  settings,
  models: live
    ? {
        see: live.analyzer.id,
        render: live.renderer.id,
        clean: live.cleaner.id,
        check: live.checker?.id ?? null,
      }
    : null,
};
// the most a whole run can cost: the diagnosis, and two tries of every pass and the check
out.worst_micros = live
  ? {
      see: live.analyzer.max_cost_usd_micros,
      try: worstTry(live, settings),
      render: live.renderer.max_cost_usd_micros,
      clean: live.cleaner.max_cost_usd_micros,
      check: live.checker?.max_cost_usd_micros ?? 0,
    }
  : null;
const done = (): void => {
  out.calls = jobs.calls;
  out.days = Object.fromEntries(jobs.days);
  process.stdout.write(`${JSON.stringify(out)}\n`);
};
try {
  const bytes = readFileSync(input.photo);
  const size = jpegSize(new Uint8Array(bytes))!;
  const photo = (): Blob => new Blob([bytes], { type: "image/jpeg" });
  let t = Date.now();
  const f1 = await form({
    photo: photo(),
    meta: JSON.stringify({
      consent: true,
      consent_version: CONSENT_VERSION,
      focal35: input.focal35 ?? null,
      style: input.style ?? null,
    }),
  });
  const dres = await call("POST", "diagnose", { body: f1.body }, f1.headers);
  if (!dres.ok)
    throw new Error(
      `diagnose: ${dres.status} ${((await dres.json()) as { error: string }).error}`,
    );
  const v = (await dres.json()) as DiagnoseView;
  out.diagnose = {
    ms: Date.now() - t,
    stop: v.stop,
    room: v.room,
    objects: v.diagnosis.objects.map(
      (o) => `${o.id}:${o.kind}:${Math.round(o.confidence * 100)}`,
    ),
    free: v.diagnosis.free.map((x) => x.kind),
    anchors: v.diagnosis.anchors.map((a) => a.kind),
    light: v.diagnosis.structure.light,
    ask: v.ask,
    style: v.style,
    styles: Object.keys(v.menus),
  };
  if (v.stop) throw new Error(`the diagnosis stops: ${v.stop}`);
  const style = (
    input.style && v.menus[input.style as keyof typeof v.menus]
      ? input.style
      : v.style.id
  ) as JobRequest["style"];
  const menu = v.menus[style]!;
  out.menu = menu.tiles.map(
    (x) => `${x.id}:${x.state}:${x.ticked ? "V" : "-"}:${x.offers}`,
  );
  const request: JobRequest = {
    seal: v.seal,
    photo_sha: v.photo_sha,
    diagnosis: v.diagnosis,
    image: size,
    focal35: input.focal35 ?? null,
    ...(input.height_cm ? { height_cm: input.height_cm } : {}),
    style,
    ticks: input.ticks?.length
      ? (input.ticks as JobRequest["ticks"])
      : ticksOf(menu),
    width:
      input.width_cm && v.diagnosis.reference
        ? { kind: v.diagnosis.reference.kind, cm: input.width_cm }
        : null,
    consent: true,
    consent_version: CONSENT_VERSION,
  };
  const body = JSON.stringify(request);
  const jres = await call(
    "POST",
    "jobs",
    { body },
    {
      "content-type": "application/json",
      "content-length": String(Buffer.byteLength(body)),
    },
  );
  if (!jres.ok)
    throw new Error(
      `jobs: ${jres.status} ${((await jres.json()) as { error: string }).error}`,
    );
  const job = (await jres.json()) as JobCreated;
  out.plan = {
    steps: job.plan.steps,
    guide_mode: job.plan.guide_mode,
    frame: job.plan.frame,
    outs: job.plan.outs.length,
    total_agorot: job.plan.total_agorot,
    unmet: job.plan.unmet,
    lines: job.plan.lines.map((l) => ({
      icon: l.icon,
      from: l.from,
      product_id: l.product_id,
      n: l.n,
      where: l.where,
      note: l.note,
      pieces: l.pieces,
    })),
    regions: job.plan.regions,
  };
  if (job.plan.guide_mode !== "apart")
    throw new Error(
      "the harness draws no guide over the photo: run it with the guide apart",
    );
  mkdirSync(input.out_dir, { recursive: true });
  writeFileSync(
    join(input.out_dir, "plan.json"),
    JSON.stringify(out.plan, null, 1),
  );
  t = Date.now();
  const f2 = await form({ photo: photo() });
  const rres = await call(
    "POST",
    `jobs/${job.id}/run`,
    { body: f2.body },
    { ...f2.headers, "x-room-token": job.token },
  );
  const record = (jobs.jobs.get(job.id) ?? {}) as { verdict?: unknown };
  out.run = {
    ms: Date.now() - t,
    status: rres.status,
    verdict: record.verdict ?? null,
  };
  if (rres.ok) {
    const ext =
      rres.headers.get("content-type") === "image/png" ? "png" : "jpg";
    const file = join(input.out_dir, `result.${ext}`);
    writeFileSync(file, new Uint8Array(await rres.arrayBuffer()));
    Object.assign(out.run as object, {
      job: JSON.parse(rres.headers.get("x-room-job")!),
      picture: file,
    });
  } else Object.assign(out.run as object, { failed: await rres.json() });
} catch (e) {
  out.error = String((e as Error).message).slice(0, 200);
}
done();
