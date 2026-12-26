/**
 * MOCK61: the bench one picture is made on: the photo, the stripped room and the pasted picture as px, and every try the
 * model sent. It lives in the page's worker (pixel-worker.ts), so the wait's own movement never stops; in a browser without
 * an OffscreenCanvas it is the same object on the page itself. Files go in and out; the px stay here.
 */
import type { PxBox } from '@hd/shared/room-design/providers';
import {
  FRAMING_PX,
  type Piece,
  type Rgba,
  type Room,
  type Row,
  type Seat,
  type Shown,
  type Sizes,
  type Try,
  copy,
  gateOf,
  pasteProduct,
  pictureOf,
  seated,
  stripRoom,
} from './paste';
import { jpegOf, opened } from './pixel-io';

/** a product for the paste: our studio picture and the approved mask over it, as the site serves them */
export type ProductFiles = { n: number; kind: Seat['put'][number]['kind']; still: Blob; mask: Blob; lit: boolean };
export type Drawn = { file: Blob; rows: Row[] };
const framed = (how: { ok: boolean; residual_px: number | null }): boolean => how.ok && (how.residual_px ?? Infinity) <= FRAMING_PX;

export class Bench {
  /** until the room is stripped: then its px are in `room`, and a phone has the memory back */
  private photo: Rgba | null = null;
  private size = { w: 0, h: 0 };
  private room!: Rgba;
  private plan!: Room;
  private seat: Seat | null = null;
  private now: Try | null = null;
  private kept: { t: Try; ns: number[] }[] = [];

  /** the very file that was diagnosed, so every px is where the server saw it */
  async start(photo: Blob, plan: Room): Promise<void> {
    this.plan = plan;
    this.photo = this.room = await opened(photo);
    this.size = { w: this.room.w, h: this.room.h };
  }
  /** the first call's picture: the room without what leaves it; null: it does not sit on the photo */
  async strip(raw: Blob): Promise<Blob | null> {
    const { room, how } = stripRoom(this.photo!, await opened(raw, this.size), this.plan.regions);
    if (!framed(how)) return null;
    this.room = room;
    this.photo = null;
    return jpegOf(room);
  }
  /** our products on it, at the plan's sizes: what the model is asked to finish, and where each was really put */
  async paste(products: readonly ProductFiles[], pieces: readonly Piece[]): Promise<{ file: Blob; pasted: { n: number; box: PxBox }[] }> {
    const out = { sent: null as Rgba | null, put: [] as Seat['put'][number][], label: new Uint8Array(this.size.w * this.size.h) };
    // one product's studio picture is open at a time
    for (const p of products) {
      const [still, m] = [await opened(p.still), await opened(p.mask)];
      if (still.w !== m.w || still.h !== m.h) throw new Error('a mask of another picture');
      const mask = new Uint8Array(m.w * m.h);
      for (let i = 0; i < mask.length; i++) mask[i] = m.d[i * 4]! > 127 ? 1 : 0;
      out.sent = pasteProduct(out.sent ?? copy(this.room), this.room, { n: p.n, kind: p.kind, still, mask, lit: p.lit }, pieces, this.plan, out.put, out.label);
    }
    const { sent, put, label } = { ...out, sent: out.sent ?? copy(this.room) };
    this.seat = { room: this.room, sent, put, label, lit: products.filter((p) => p.lit).map((p) => p.n), plan: this.plan };
    return { file: await jpegOf(sent), pasted: put.map((p) => ({ n: p.n, box: p.box })) };
  }
  /** a picture of the second call; false: it does not sit on the room */
  async take(raw: Blob): Promise<boolean> {
    const t = seated(this.seat!, await opened(raw, this.size));
    if (!framed(t.how)) return false;
    this.now = t;
    return true;
  }
  /** the picture as the page would show it now, and the gate's word on every piece */
  async draw(show: Shown, sizes: Sizes | null): Promise<Drawn> {
    const s = this.seat!;
    const l = pictureOf(s, this.now!, show, sizes, this.kept);
    const rows = gateOf(
      s,
      this.now!,
      l,
      show,
      this.kept.flatMap((k) => k.ns),
    );
    return { file: await jpegOf(l.final), rows };
  }
  /** these passed in the picture that is on the bench: whatever a later one draws there, they are shown from this one */
  async keep(ns: number[]): Promise<void> {
    if (ns.length) this.kept.push({ t: this.now!, ns });
  }
}
/** what the page can ask of a bench, wherever it stands */
export type BenchLike = Pick<Bench, 'start' | 'strip' | 'paste' | 'take' | 'draw' | 'keep'> & { end: () => void };
