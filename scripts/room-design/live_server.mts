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
  type LookResult,
  type JobRequest,
} from "../../site/shared/src/room-design/api";
import { ticksOf } from "../../site/shared/src/room-design/icons";
import { jpegSize } from "../../site/shared/src/room-design/jpeg";
import { HttpError } from "../../site/api/src/lib/http";
import {
  type RoomCatalog,
  folderCatalog,
} from "../../site/api/src/room-design/catalog";
import {
  type RoomDesignEnv,
  settingsOf,
} from "../../site/api/src/room-design/config";
import { mockModels } from "../../site/api/src/room-design/mock";
import { providersOf } from "../../site/api/src/room-design/providers";
import { type Wiring, roomDesign } from "../../site/api/src/room-design/routes";
import { type Deps, worstTry } from "../../site/api/src/room-design/service";
import { MemoryJobStore } from "../../site/api/src/room-design/store";
import { guidePng } from "../../site/shared/src/room-design/guide";
import { itemJobs } from "../../site/shared/src/room-design/items";
import {
  ProviderError,
  type RoomAnalyzer,
  type RoomRenderer,
} from "../../site/shared/src/room-design/providers";
import { readSee } from "../../site/shared/src/room-design/see";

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
  see_answer?: string;
  /**
   * What leaves the photo with no product in its place, px: room.json's `remove`,
   * corrected by eye. The server's own plan takes out only what a ticked icon swaps
   */
  also_out?: {
    id: string;
    kind: string;
    name: string;
    box: [number, number, number, number];
    mask?: { x: number; y: number }[];
  }[];
  /**
   * Pieces moved by hand (live_local.py --nudge): the plan's own outline before, and by how much, px. The server holds a
   * pasted piece to its plan, so the plan moves with it
   */
  moved?: { n: number; box: [number, number, number, number]; by: [number, number] }[];
  /** plan B: the guide drawn over a dimmed copy of the photo (live_local.py draws it): sent as the page would send its own */
  guide_file?: string;
  /** `composite`: pasted.json, where live_local.py really put every piece */
  pasted_file?: string;
  /** `clean-composite`: the stripped room the products were pasted onto, at the photo's size: sent with the seat for the second reader */
  clean_file?: string;
  /** `clean-composite`: 'clean' stops after the first call and writes the stripped room (cleaned.jpg) for the paste */
  stage?: "clean" | "look";
  /** 'look': composed.jpg, the picture the page finally shows (a drawn cushion at its pasted size), for the second reader */
  look_file?: string;
  /** 'look': the soft products this picture shows by their own pasted pixels (the fallback), and each one's measured hue drift */
  look_own?: number[];
  look_drift?: { n: number; dab: number }[];
  /** a second try: the products whose size the page could not put right */
  sizes?: { n: number; ratio: number }[];
  /** a second try: the products it is asked for; what passed in the first is kept by the page from the first picture */
  only?: number[];
  /**
   * What an earlier run of this tool left in its job, in a process that is gone: how many tries were used, and what the
   * last look found wrong with the soft products (the words of the second try are made of it)
   */
  seed?: { tries?: number; soft_fails?: { code: string; n: number }[] };
  /** "הבא": the product the visitor turned an icon to, `icon:<id>` to its product id (a run with another cushion) */
  chosen?: Record<string, string>;
  /** `items`: the folder where live_local.py wrote crop-<n>.jpg (and guide-<n>.jpg when it draws the guide) */
  crops_dir?: string;
  /** the reference of a room of ours, as its room.json has it: its kind and its two ends, in px */
  ref?: {
    kind: string;
    a: { x: number; y: number };
    b: { x: number; y: number };
  };
  /** products let into the chosen style by name, as the pilot's `allow` does (a technical check, never the style's look) */
  allow?: string[];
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
/** a diagnosis that was paid for already (a pilot `see` job's answer.json), read as the server reads a live one: $0 */
const replay: RoomAnalyzer | null = input.see_answer
  ? {
      id: "replay-see",
      max_cost_usd_micros: 0,
      analyze: async (photo) => {
        const read = readSee(
          JSON.parse(readFileSync(input.see_answer!, "utf8")),
          photo,
        );
        if (!read.ok) throw new ProviderError("replay-see", "bad_answer");
        return {
          diagnosis: read.diagnosis,
          cost_usd_micros: 0,
          model: "replay",
        };
      },
    }
  : null;
const picked = input.mode === "mock" ? mockModels() : live;
let calls = 0;
/** what was asked and what came back, kept in the scratch for every call: also of a picture the gate then refuses */
const kept = (r: RoomRenderer): RoomRenderer => ({
  id: r.id,
  max_cost_usd_micros: r.max_cost_usd_micros,
  render: async (asked, signal) => {
    // the fixed text keeps every cable: not when cables are what leaves
    const call =
      asked.mode === "clean" &&
      input.also_out?.some((o) => /\bcables?\b/.test(o.name))
        ? { ...asked, prompt: asked.prompt.replace("sockets, cables,", "sockets,") }
        : asked;
    const n = ++calls;
    mkdirSync(input.out_dir, { recursive: true });
    writeFileSync(
      join(input.out_dir, `call-${n}-${call.mode}.prompt.txt`),
      call.prompt,
    );
    call.images.forEach((im, k) =>
      writeFileSync(
        join(
          input.out_dir,
          `call-${n}-${call.mode}-image-${k + 1}.${im.mime === "image/png" ? "png" : "jpg"}`,
        ),
        im.bytes,
      ),
    );
    const out = await r.render(call, signal);
    if (input.mode === "live")
      writeFileSync(
        join(
          input.out_dir,
          `call-${n}-${call.mode}.${out.image.mime === "image/png" ? "png" : "jpg"}`,
        ),
        out.image.bytes,
      );
    return out;
  },
});
const base = picked && {
  ...picked,
  renderer: kept(picked.renderer),
  cleaner: kept(picked.cleaner),
};
/** the pilot's `allow`, for this run only: a product let into the chosen style by its name, at the lowest score */
function allowed(c: RoomCatalog): RoomCatalog {
  const let_in = new Set(input.allow ?? []);
  if (!let_in.size || !input.style) return c;
  return {
    still: (id) => c.still(id),
    load: async () => {
      const l = await c.load();
      const widen = (list: typeof l.candidates): typeof l.candidates =>
        list.map((x) =>
          let_in.has(x.product.id) && !x.styles.includes(input.style!)
            ? {
                ...x,
                styles: [...x.styles, input.style!],
                scores: { ...x.scores, [input.style!]: 7 },
              }
            : x,
        );
      // both lists: where the page pastes, the server offers from `pasteable`
      return {
        ...l,
        candidates: widen(l.candidates),
        pasteable: widen(l.pasteable),
      };
    },
  };
}
const deps: Deps = {
  jobs,
  models: base && replay ? { ...base, analyzer: replay } : base,
  catalog: allowed(
    folderCatalog(async (p) => {
      try {
        return new Uint8Array(readFileSync(join(input.catalog_dir, p)));
      } catch {
        return null;
      }
    }),
  ),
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
      see: replay ? 0 : live.analyzer.max_cost_usd_micros,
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
    width: input.width_cm
      ? input.ref
        ? {
            kind: input.ref.kind as "sofa",
            cm: input.width_cm,
            a: input.ref.a,
            b: input.ref.b,
          }
        : v.diagnosis.reference
          ? { kind: v.diagnosis.reference.kind, cm: input.width_cm }
          : null
      : null,
    ...(input.chosen ? { chosen: input.chosen } : {}),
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
  for (const m of input.moved ?? []) {
    const plan = jobs.jobs.get(job.id)!.body!.plan;
    const item = plan.items.find((i) => i.n === m.n);
    for (const s of [
      ...(item?.shapes ?? []),
      ...plan.guide.pieces.filter((p) => p.n === m.n),
    ])
      if (s.box.every((v, i) => Math.abs(v - m.box[i]!) < 1)) {
        s.box = [s.box[0] + m.by[0], s.box[1] + m.by[1], s.box[2], s.box[3]];
        const foot = s.foot?.map((f) => ({ x: f.x + m.by[0], y: f.y + m.by[1] }));
        if (foot) s.foot = foot;
      }
  }
  if (input.also_out?.length) {
    // both copies of the plan: the one the run reads (the prompt and the guide's stripes) and the one the page is given
    const plan = jobs.jobs.get(job.id)!.body!.plan;
    const regions = input.also_out.map((o) => ({
      of: "out" as const,
      own: o.box,
      box: o.box,
      keep: [],
    }));
    for (const o of input.also_out) {
      plan.outs.push({ ...o, why: "in_the_way" } as never);
      plan.guide.outs.push({
        box: o.box,
        ...(o.mask ? { mask: o.mask } : {}),
      });
    }
    plan.regions.push(...regions);
    if (job.plan.regions !== plan.regions) job.plan.regions.push(...regions);
    job.plan.outs.push(...input.also_out.map((o) => ({ id: o.id, box: o.box })));
    if (job.plan.steps[0] !== "clean") job.plan.steps.unshift("clean");
  }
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
    crops: job.plan.crops ?? null,
    composed: job.plan.composed ?? null,
    // `composite`: every piece with its base on the floor, and the side the light comes from (for the paste)
    geometry: job.plan.pieces ?? null,
    // what stays and may lie in front of a soft thing that is pasted: a throw, by the first reader's outline (px)
    stays: v.diagnosis.objects
      .filter(
        (o) => o.kind === "throw" && !job.plan.outs.some((x) => x.id === o.id),
      )
      .map((o) => ({ id: o.id, kind: o.kind, box: o.box, mask: o.mask ?? [] })),
    light: jobs.jobs.get(job.id)?.body?.plan.picture.light ?? null,
  };
  if (job.plan.guide_mode !== "apart" && !input.guide_file && !input.crops_dir)
    throw new Error("the guide over the photo needs its drawing: --guide dim");
  mkdirSync(input.out_dir, { recursive: true });
  writeFileSync(
    join(input.out_dir, "plan.json"),
    JSON.stringify(out.plan, null, 1),
  );
  // the sheet the image model is sent as image 2, to be looked at before anything is paid for
  const kept = jobs.jobs.get(job.id)?.body;
  // `composite`: the picture with the products pasted in is live_local.py's to make, from the plan, before the run
  if (job.plan.composed && !input.guide_file && input.stage !== "clean")
    throw new Error("composed needed");
  if (kept && job.plan.crops) {
    // every crop's own sheet (the guide `apart`), and the stop before the run when the crops are not cut yet
    for (const t of itemJobs(kept.plan))
      writeFileSync(
        join(input.out_dir, `sheet-${t.n}.png`),
        await guidePng(t.guide),
      );
    if (!input.crops_dir) throw new Error("crops needed");
  }
  if (kept) {
    writeFileSync(
      join(input.out_dir, "guide.png"),
      await guidePng(kept.plan.guide),
    );
    out.guide = join(input.out_dir, "guide.png");
  }
  t = Date.now();
  const file = (name: string): Record<string, Blob> => {
    try {
      return {
        [name]: new Blob(
          [readFileSync(join(input.crops_dir!, `${name}.jpg`))],
          { type: "image/jpeg" },
        ),
      };
    } catch {
      return {};
    }
  };
  const f2 = await form({
    photo: photo(),
    ...(job.plan.crops ?? []).reduce(
      (all, c) => ({ ...all, ...file(`crop-${c.n}`), ...file(`guide-${c.n}`) }),
      {},
    ),
    ...(input.stage === "clean"
      ? { meta: JSON.stringify({ stage: "clean" }) }
      : job.plan.composed && input.pasted_file
        ? {
            meta: JSON.stringify({
              ...(input.stage === "look"
                ? {
                    stage: "look",
                    ...(input.look_own?.length ? { own: input.look_own } : {}),
                    ...(input.look_drift?.length
                      ? { drift: input.look_drift }
                      : {}),
                  }
                : {
                    ...(input.sizes?.length ? { sizes: input.sizes } : {}),
                    ...(input.only?.length ? { only: input.only } : {}),
                  }),
              pasted: (
                JSON.parse(readFileSync(input.pasted_file, "utf8")) as {
                  n: number;
                  box: [number, number, number, number];
                }[]
              ).map((p) => ({ n: p.n, box: p.box })),
            }),
          }
        : {}),
    ...(input.clean_file && input.stage !== "clean" && job.plan.composed
      ? {
          clean: new Blob([readFileSync(input.clean_file)], {
            type: "image/jpeg",
          }),
        }
      : {}),
    ...(input.stage === "look" && input.look_file
      ? {
          guide: new Blob([readFileSync(input.look_file)], {
            type: "image/jpeg",
          }),
        }
      : input.guide_file &&
          input.stage !== "clean" &&
          (job.plan.guide_mode !== "apart" || job.plan.composed)
        ? {
            guide: new Blob([readFileSync(input.guide_file)], {
              type: "image/jpeg",
            }),
          }
        : {}),
  });
  // 'look': the picture was made by an earlier run of this tool, in a process that is gone: this job is told that it has one
  if (input.stage === "look")
    Object.assign(jobs.jobs.get(job.id)!, {
      state: "done",
      tries: input.seed?.tries ?? 1,
    });
  else if (input.seed && input.stage !== "clean") {
    // a second try: the job is told of its first, and of what the look found
    const row = jobs.jobs.get(job.id)!;
    row.tries = input.seed.tries ?? row.tries;
    if (row.body && input.seed.soft_fails)
      row.body.soft_fails = input.seed.soft_fails as never;
  }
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
  if (rres.ok && input.stage === "look") {
    const look = (await rres.json()) as LookResult;
    Object.assign(out.run as object, {
      job: look.job,
      look: {
        soft: look.soft,
        list_only: look.list_only,
        message_he: look.message_he,
      },
    });
  } else if (rres.ok && rres.headers.get("x-room-parts")) {
    const all = new Uint8Array(await rres.arrayBuffer());
    let at = 0;
    const parts = (
      JSON.parse(rres.headers.get("x-room-parts")!) as {
        n: number;
        rect: number[];
        mime: string;
        bytes: number;
      }[]
    ).map((p) => {
      const f = join(
        input.out_dir,
        `part-${p.n}.${p.mime === "image/png" ? "png" : "jpg"}`,
      );
      writeFileSync(f, all.subarray(at, at + p.bytes));
      at += p.bytes;
      return {
        n: p.n,
        rect: p.rect,
        file: f,
        verdict: (p as { verdict?: unknown }).verdict ?? null,
      };
    });
    Object.assign(out.run as object, {
      job: JSON.parse(rres.headers.get("x-room-job")!),
      parts,
    });
  } else if (rres.ok) {
    const ext =
      rres.headers.get("content-type") === "image/png" ? "png" : "jpg";
    const file = join(
      input.out_dir,
      `${input.stage === "clean" ? "cleaned" : "result"}.${ext}`,
    );
    writeFileSync(file, new Uint8Array(await rres.arrayBuffer()));
    Object.assign(out.run as object, {
      job: JSON.parse(rres.headers.get("x-room-job")!),
      ...(input.stage === "clean" ? { cleaned: file } : { picture: file }),
    });
  } else Object.assign(out.run as object, { failed: await rres.json() });
} catch (e) {
  out.error = String((e as Error).message).slice(0, 200);
}
done();
