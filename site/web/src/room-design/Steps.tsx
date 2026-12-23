/**
 * FB134 and FB137 (spec 0.2 §3): the steps before the plan. The photo (and the look at it, on the device); the things
 * of the room, pointed at while no model reads a photo; the questionnaire, one screen; and one yes or no about the
 * wall's line, only when the page is not sure of it.
 */
import { useEffect, useRef, useState } from 'preact/hooks';
import { SHORTCUTS } from '@hd/shared/room-design/diagnosis';
import type { PhotoFault } from '@hd/shared/room-design/photo-check';
import { MAX_PICKS, ROOM_MIN, groupsOffered, roomOpen } from '@hd/shared/room-design/pick';
import { actionOf, addOn, asked } from '@hd/shared/room-design/questionnaire';
import { CAMERA_HEIGHTS, type CameraFrom, widthLooksRight } from '@hd/shared/room-design/scale';
import { type Action, BUDGETS, type Budget, type ObjectKind, type Px, ROOM_STYLES, ROOM_TYPES, type RefKind } from '@hd/shared/room-design/types';
import { loadShopExtra, shopExtraReady } from '../catalog';
import { mediaUrl } from '../media';
import { announce } from '../state/ui';
import { Camera, type CameraIssue, cameraAllowed } from './Camera';
import { ACTION_HE, BUDGET_HE, CAMERA_ISSUE_HE, FAULT_HE, FROM_HE, OBJECT_HE, PHOTO_ISSUE_HE, REF_HE, ROOM_HE, TAP_KINDS, cm, doubtHe, rowNoteHe } from './he';
import { ACCEPT, faultOf, loadPhoto } from './image';
import { Choices, Crop, Head, Meter, StylePicker } from './parts';
import { PhotoStage } from './PhotoStage';
import { candidates } from './products';
import { loadSample } from './sample';
import {
  addThing,
  adds,
  answers,
  ask,
  asksWall,
  back,
  budget,
  doubt,
  dropThing,
  forget,
  from,
  go,
  marks,
  mode,
  moveMark,
  photo,
  refKind,
  room,
  scale,
  setAnswer,
  setStyle,
  shop,
  solved,
  startMarks,
  style,
  sureOf,
  takePhoto,
  takeSample,
  targets,
  things,
  wallLine,
  wallOk,
  width,
  widthText,
} from './state';

/** the guide's picture: our own living room, the wall behind the sofa and the floor before it in the frame */
const GUIDE = 'tour/living-room/warm-modern/M0-W/base';

// ---------- 1. the photo ----------
export function PhotoStep() {
  const [issue, setIssue] = useState<string | null>(null);
  const [fault, setFault] = useState<PhotoFault | null>(null);
  const [busy, setBusy] = useState<'photo' | 'sample' | null>(null);
  const [live, setLive] = useState(false);
  // a phone's own camera app, or a live camera on a computer whose page may use it (decided in the browser)
  const [touch] = useState(() => matchMedia('(pointer: coarse)').matches);
  const canLive = !touch && cameraAllowed();
  const shoot = useRef<HTMLInputElement>(null);
  const pick = useRef<HTMLInputElement>(null);
  const turn = useRef(0);
  const p = mode.value === 'mine' ? photo.value : null;
  const ready = shopExtraReady.value;
  // the shop's products, for what the rooms and the styles can offer: fetched while the visitor looks at the photo
  useEffect(() => void (p ? loadShopExtra() : undefined), [!!p]);

  const take = async (file: File | undefined) => {
    if (!file) return;
    const mine = ++turn.current;
    setIssue(null);
    setFault(null);
    setBusy('photo');
    const r = await loadPhoto(file);
    // another file chosen meanwhile, or the opening cancelled
    if (mine !== turn.current) return;
    setBusy(null);
    if ('issue' in r) return setIssue(PHOTO_ISSUE_HE[r.issue]);
    // spec §4: looked at here, before anything else: a photo that cannot work is stopped with one thing to do
    const f = faultOf(r.photo);
    takePhoto(r.photo);
    setFault(f);
    announce(f ? FAULT_HE[f].title : 'התמונה נפתחה.');
  };
  const onFile = (e: Event) => {
    const el = e.currentTarget as HTMLInputElement;
    void take(el.files?.[0]);
    // the same file may be chosen again after a mistake
    el.value = '';
  };
  // a file input that is closed with nothing chosen: said, so the page does not look stuck
  useEffect(() => {
    const els = [shoot.current, pick.current];
    const off = () => announce('לא נבחרה תמונה.');
    for (const el of els) el?.addEventListener('cancel', off);
    return () => {
      for (const el of els) el?.removeEventListener('cancel', off);
    };
  }, []);
  const drop = (e: DragEvent) => {
    e.preventDefault();
    void take(e.dataTransfer?.files[0]);
  };
  const example = async () => {
    const mine = ++turn.current;
    setIssue(null);
    setBusy('sample');
    try {
      const s = await loadSample(!matchMedia('(max-width: 900px)').matches);
      if (mine !== turn.current) return;
      takeSample(s);
      go('ask');
    } catch {
      if (mine === turn.current) setIssue('לא הצלחנו לטעון את הדוגמה. בודקים את החיבור ומנסים שוב.');
    } finally {
      if (mine === turn.current) setBusy(null);
    }
  };
  const again = () => (touch ? shoot : pick).current?.click();
  const open = (r: (typeof ROOM_TYPES)[number]) => r !== 'kids' || (ready && roomOpen(r, candidates(), ROOM_STYLES));

  return (
    <div onDragOver={(e) => e.preventDefault()} onDrop={drop}>
      <Head at={p && !fault ? 'שלב 1 מתוך 4' : undefined} title={fault ? FAULT_HE[fault].title : p ? 'רואים רצפה וקיר?' : 'עצב את החדר שלך'} noBack>
        {fault ? (
          <p class="dr-lead" role="alert">
            {FAULT_HE[fault].fix}
          </p>
        ) : p ? (
          <p class="dr-lead">כדי למדוד צריך לראות את הרצפה, ואת המקום שבו היא פוגשת את הקיר.</p>
        ) : (
          <>
            <p class="dr-lead">מצלמים את החדר כמו שהוא, מסמנים מה להחליף, נותנים מידה אחת, ורואים את המוצרים שלנו בגודל האמיתי אצלכם.</p>
            <p class="dr-trial">
              <strong>בניסוי:</strong> רואים מוצרים ומידות בחדר שלכם. ההדמיה עצמה תגיע בהמשך.
            </p>
            <Meter at="first" />
          </>
        )}
      </Head>

      {live ? (
        <Camera
          onPhoto={(x) => {
            setLive(false);
            const f = faultOf(x);
            takePhoto(x);
            setFault(f);
          }}
          onIssue={(i: CameraIssue) => {
            setLive(false);
            setIssue(CAMERA_ISSUE_HE[i]);
          }}
          onCancel={() => setLive(false)}
        />
      ) : p ? (
        <PhotoStage photo={p} label="התמונה שבחרתם" />
      ) : (
        <div class="dr-guide">
          <figure>
            <img
              src={mediaUrl(GUIDE, touch && !__ARTIFACT__ ? 1280 : 1920, 'webp')}
              alt="סלון שצולם נכון: רואים את הקיר שמאחורי הספה ואת הרצפה שלפניה"
              width={1920}
              height={1080}
            />
            <figcaption>כך כדאי לצלם</figcaption>
          </figure>
          <ul>
            <li>מחזיקים את הטלפון לרוחב, ישר, בגובה החזה. בלי זום ובלי 0.5x.</li>
            <li>עומדים רחוק מהקיר, כדי שייראו הקיר והרצפה שלפניו.</li>
            <li>לא צריך לסדר, רק שיראו את הרצפה ליד הספה.</li>
            <li>מצלמים ביום, בלי אנשים בתמונה.</li>
          </ul>
        </div>
      )}

      {p && !fault ? (
        <Choices
          name="dr-room"
          legend="איזה חדר זה?"
          value={room.value}
          options={ROOM_TYPES.map((id) => ({ id, label: ROOM_HE[id], ...(open(id) ? {} : { off: true, note: 'ייפתח כשיהיו לו 4 מוצרים' }) }))}
          onPick={(id) => {
            room.value = id;
            startMarks(id === 'living' ? 'sofa' : id === 'dining' || id === 'work' ? 'table' : id === 'entrance' ? 'wall' : 'bed');
          }}
        />
      ) : null}

      {issue ? (
        <p class="dr-issue" role="alert">
          {issue}
        </p>
      ) : null}
      {busy ? (
        <p class="dr-busy" role="status">
          {busy === 'sample' ? 'טוענים את חדר הדוגמה…' : 'פותחים את התמונה…'}{' '}
          <button
            type="button"
            class="dr-link"
            onClick={() => {
              turn.current++;
              setBusy(null);
            }}
          >
            ביטול
          </button>
        </p>
      ) : null}

      <input ref={shoot} type="file" accept="image/*" capture="environment" hidden data-file="camera" onChange={onFile} />
      <input ref={pick} type="file" accept={ACCEPT} hidden data-file="gallery" onChange={onFile} />
      {live ? null : (
        <div class="dr-bar">
          {fault ? (
            <>
              <button type="button" class="btn btn-primary" onClick={again}>
                {touch ? 'צילום מחדש' : 'תמונה אחרת'}
              </button>
              {/* the blur's measure is not calibrated on real phones yet: the visitor may know better */}
              {fault === 'blurry' ? (
                <button type="button" class="dr-link" data-anyway="" onClick={() => setFault(null)}>
                  התמונה חדה, להמשיך איתה
                </button>
              ) : null}
            </>
          ) : p ? (
            <>
              <button type="button" class="btn btn-primary" onClick={() => go('mark')}>
                המשך
              </button>
              <button type="button" class="btn btn-ghost" onClick={again}>
                {touch ? 'צילום מחדש' : 'תמונה אחרת'}
              </button>
              <button
                type="button"
                class="dr-link"
                onClick={() => {
                  forget();
                  announce('התמונה נמחקה מהזיכרון.');
                }}
              >
                מחיקה
              </button>
            </>
          ) : (
            <>
              {touch ? (
                <button type="button" class="btn btn-primary" onClick={() => shoot.current?.click()}>
                  צילום החדר
                </button>
              ) : null}
              <button type="button" class={`btn ${touch ? 'btn-ghost' : 'btn-primary'}`} onClick={() => pick.current?.click()}>
                {touch ? 'תמונה מהגלריה' : 'העלאת תמונה'}
              </button>
              {canLive ? (
                <button
                  type="button"
                  class="btn btn-ghost"
                  onClick={() => {
                    setIssue(null);
                    setLive(true);
                  }}
                >
                  צילום במצלמת המחשב
                </button>
              ) : null}
              <button type="button" class="btn btn-ghost" data-to="example" disabled={busy === 'sample'} onClick={() => void example()}>
                לראות דוגמה
              </button>
            </>
          )}
        </div>
      )}
      <p class="dr-private">
        <strong>התמונה נשארת במכשיר שלכם.</strong> היא נפתחת רק בדף הזה, לא נשלחת ולא נשמרת, ונמחקת כשסוגרים אותו.
      </p>
    </div>
  );
}

// ---------- 2. what is in the room (while no model reads the photo) ----------
const ZONES: { id: string; he: string; at: [number, number] }[] = [
  { id: 'tl', he: 'למעלה משמאל', at: [0.2, 0.25] },
  { id: 'tc', he: 'למעלה באמצע', at: [0.5, 0.25] },
  { id: 'tr', he: 'למעלה מימין', at: [0.8, 0.25] },
  { id: 'ml', he: 'באמצע משמאל', at: [0.2, 0.55] },
  { id: 'mc', he: 'באמצע', at: [0.5, 0.55] },
  { id: 'mr', he: 'באמצע מימין', at: [0.8, 0.55] },
  { id: 'bl', he: 'למטה משמאל', at: [0.2, 0.82] },
  { id: 'bc', he: 'למטה באמצע', at: [0.5, 0.82] },
  { id: 'br', he: 'למטה מימין', at: [0.8, 0.82] },
];
export function MarkStep() {
  const p = photo.value!;
  const [at, setAt] = useState<Px | null>(null);
  const byHand = useRef<HTMLDetailsElement>(null);
  const [kind, setKind] = useState<ObjectKind>('cushions');
  const [zone, setZone] = useState('mc');
  const list = things.value;
  const sheet = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (at) sheet.current?.querySelector<HTMLElement>('button')?.focus({ preventScroll: true });
  }, [at]);
  const add = (k: ObjectKind, where: Px) => {
    addThing(k, where);
    setAt(null);
    announce(`סומן: ${OBJECT_HE[k]}`);
  };
  return (
    <>
      <Head at="שלב 2 מתוך 4" title="מה מחליפים או מורידים?" tool>
        <p class="dr-lead">נוגעים בתמונה בכל דבר שרוצים להחליף או להוריד, ואומרים מה הוא. מה שלא סומן נשאר כמו שהוא.</p>
        <p class="dr-trial">
          <strong>הזיהוי האוטומטי עוד לא פעיל.</strong> כשיופעל, המערכת תמצא לבד מה יש בחדר.
        </p>
      </Head>
      <PhotoStage
        photo={p}
        label={`התמונה שלכם. ${list.length ? `סומנו ${list.length} דברים` : 'עוד לא סומן דבר'}`}
        tapLabel="סימון דבר בתמונה. במקלדת: Enter פותח את הסימון בלי נגיעה"
        onTap={(where) => {
          if (where) return setAt(where);
          // asked for from the keyboard: the form that needs no touch of the photo
          if (byHand.current) byHand.current.open = true;
          byHand.current?.querySelector('select')?.focus();
        }}
        over={
          <>
            {list.map((t, n) => {
              // its name stays inside the photo: a thing by the edge is named from the edge inward
              const x = ((t.box[0] + t.box[2] / 2) / p.w) * 100;
              const side = x < 22 ? { left: '4px', '--tx': '0%' } : x > 78 ? { right: '4px', '--tx': '0%' } : { left: `${x}%`, '--tx': '-50%' };
              return (
                <span key={t.id} class="dr-pin" data-pin={t.id} style={{ ...side, top: `${((t.box[1] + t.box[3] / 2) / p.h) * 100}%` }} aria-hidden="true">
                  <b>{n + 1}</b>
                  {OBJECT_HE[t.kind]}
                </span>
              );
            })}
            {at ? <span class="dr-pin" data-new="" style={{ left: `${(at.x / p.w) * 100}%`, top: `${(at.y / p.h) * 100}%` }} aria-hidden="true" /> : null}
          </>
        }
      />
      {at ? (
        <div class="dr-kinds" ref={sheet} role="group" aria-label="מה סימנתם?">
          <p>מה זה?</p>
          <div>
            {TAP_KINDS.map((k) => (
              <button key={k} type="button" class="dr-chip" data-kind={k} onClick={() => add(k, at)}>
                {OBJECT_HE[k]}
              </button>
            ))}
          </div>
          <button type="button" class="dr-link" onClick={() => setAt(null)}>
            ביטול
          </button>
        </div>
      ) : null}
      {list.length ? (
        <ol class="dr-marked">
          {list.map((t, n) => (
            <li key={t.id}>
              <Crop photo={p} box={t.box} label={`מה שסימנתם: ${OBJECT_HE[t.kind]}`} />
              <span>
                <b class="num">{n + 1}</b> {OBJECT_HE[t.kind]}
              </span>
              <button type="button" class="dr-link" aria-label={`הסרת הסימון: ${OBJECT_HE[t.kind]}`} onClick={() => dropThing(t.id)}>
                הסרה
              </button>
            </li>
          ))}
        </ol>
      ) : (
        <p class="dr-hint">לא חייבים לסמן. בלי סימון נציע רק מה להוסיף במקומות הפנויים.</p>
      )}
      {/* the way without a touch of the photo: what it is, and about where */}
      <details class="dr-numbers" ref={byHand}>
        <summary>סימון בלי לגעת בתמונה</summary>
        <div class="dr-byhand">
          <label class="dr-num">
            <span>מה זה?</span>
            <select value={kind} onChange={(e) => setKind(e.currentTarget.value as ObjectKind)}>
              {TAP_KINDS.map((k) => (
                <option key={k} value={k}>
                  {OBJECT_HE[k]}
                </option>
              ))}
            </select>
          </label>
          <label class="dr-num">
            <span>איפה בתמונה?</span>
            <select value={zone} onChange={(e) => setZone(e.currentTarget.value)}>
              {ZONES.map((z) => (
                <option key={z.id} value={z.id}>
                  {z.he}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            class="btn btn-ghost"
            onClick={() => {
              const z = ZONES.find((x) => x.id === zone)!;
              add(kind, { x: z.at[0] * p.w, y: z.at[1] * p.h });
            }}
          >
            הוספה
          </button>
        </div>
      </details>
      <div class="dr-bar">
        <button type="button" class="btn btn-primary" onClick={() => go('ask')}>
          המשך
        </button>
      </div>
    </>
  );
}

// ---------- 3. the questionnaire: one screen ----------
/** the designer's fix 8: a small picture of where the two ends go */
const EndsHint = ({ kind }: { kind: RefKind }) => (
  <svg class="dr-ends" viewBox="0 0 120 64" role="img" aria-label={`דוגמה: ${REF_HE[kind].where}`}>
    <rect x="0" y="0" width="120" height="40" fill="#e9e2d6" />
    <rect x="0" y="40" width="120" height="24" fill="#c9b79c" />
    {kind === 'wall' ? null : kind === 'tile' ? (
      <path d="M30 46h60M24 56h72M48 40l-8 24M72 40l8 24" stroke="#a8946f" fill="none" />
    ) : kind === 'door' ? (
      <rect x="44" y="6" width="32" height="38" fill="#b9a58a" />
    ) : (
      <rect x="24" y="24" width="72" height="26" rx="6" fill="#f4efe6" stroke="#b9a58a" />
    )}
    {kind === 'wall' ? <path d="M6 40h108" stroke="#1d1b18" stroke-width="2" /> : null}
    {(kind === 'wall' ? [6, 114] : kind === 'door' ? [44, 76] : kind === 'tile' ? [47, 73] : [24, 96]).map((x) => (
      <circle
        key={x}
        cx={x}
        cy={kind === 'wall' ? 40 : kind === 'door' ? 44 : kind === 'tile' ? 46 : 50}
        r="4.5"
        fill="#1d1b18"
        stroke="#fff"
        stroke-width="1.5"
      />
    ))}
  </svg>
);

function PctInput({ label, value, onValue }: { label: string; value: number; onValue: (n: number) => void }) {
  return (
    <label class="dr-num">
      <span>{label}</span>
      <input
        type="number"
        min={0}
        max={100}
        step={0.5}
        value={Math.round(value * 10) / 10}
        onChange={(e) => {
          const n = Number(e.currentTarget.value);
          if (e.currentTarget.value !== '' && Number.isFinite(n)) onValue(n);
        }}
      />
    </label>
  );
}

export function AskStep() {
  const p = photo.value!;
  const q = ask.value;
  const sampleRoom = mode.value === 'sample';
  const [tried, setTried] = useState(false);
  const [full, setFull] = useState(false);
  // on the visitor's own photo the two ends are theirs to place; on a room we know, they are placed already
  const [fixing, setFixing] = useState(!sampleRoom);
  // what can take a thing's place depends on the style: a visitor who came with none chooses it first, and it stays
  // where they met it
  const [styleFirst] = useState(() => !style.value);
  const kind = refKind.value;
  const m = marks.value;
  const w = width.value;
  const s = scale.value;
  const question = doubt.value;
  useEffect(() => void loadShopExtra(), []);
  useEffect(() => {
    if (!marks.value) startMarks(refKind.value);
  }, []);

  const n = q ? asked(q, answers.value, adds.value) : 0;
  const mark = (id: string, a: Action, was: Action) => {
    if (a === 'replace' && was !== 'replace' && n >= MAX_PICKS) return setFull(true);
    setFull(false);
    setAnswer(id, a);
  };
  const toggle = (group: string, on: boolean, size: number) => {
    if (on && n + size > MAX_PICKS) return setFull(true);
    setFull(false);
    adds.value = { ...adds.value, [group]: on };
  };
  // metres written where cm are asked ("2.2")
  const metres = w !== null && w >= 0.4 && w < 13 ? Math.round(w * 100) : null;
  const bad = s && 'issue' in s ? s.issue : null;
  const error =
    w === null
      ? `כותבים את ${REF_HE[kind].the === 'הקיר' ? 'רוחב הקיר' : `הרוחב של ${REF_HE[kind].the}`} בס״מ. לא יודעים? מודדים דלת (80) או אריח.`
      : bad === 'short'
        ? 'שני קצות הקו קרובים מדי. גוררים אותם לשני הצדדים.'
        : bad
          ? 'המידה לא מסתדרת עם הקו שעל התמונה. בודקים שהקצוות על הרצפה, ושהמספר בס״מ.'
          : !style.value
            ? 'בוחרים סגנון, וממשיכים.'
            : null;
  const next = () => {
    setTried(true);
    if (error || !solved.value || question) return;
    go(asksWall.value ? 'wall' : 'plan');
  };
  const rows = q?.rows ?? [];
  const act = rows.filter((r) => r.options.length > 1);
  const stay = rows.filter((r) => r.options.length === 1);
  const sofa_cm = kind === 'sofa' ? w : null;
  const [l, r] = m && m.a.x > m.b.x ? (['b', 'a'] as const) : (['a', 'b'] as const);
  const move = (end: 'a' | 'b') => (axis: 'x' | 'y', v: number) => {
    if (!m) return;
    const size = axis === 'x' ? p.w : p.h;
    moveMark(end, { ...m[end], [axis]: (Math.min(100, Math.max(0, v)) / 100) * size });
  };
  // a style is offered for a room only when the catalog has the room's fewest products in it (the kids' room: four)
  const styles = shopExtraReady.value ? ROOM_STYLES.filter((x) => groupsOffered(room.value, x, shop.value).length >= ROOM_MIN[room.value]) : ROOM_STYLES;
  const pickStyle = (
    <>
      <StylePicker value={style.value} onPick={setStyle} only={sampleRoom ? (['warm-modern'] as const) : styles} />
      {sampleRoom ? <p class="dr-small">בחדר הדוגמה: מודרני חם בלבד. בחדר שלכם בוחרים מכל ששת הסגנונות.</p> : null}
    </>
  );
  const shortcuts = SHORTCUTS[kind];
  const others = targets.value.filter((t, i, all) => all.findIndex((x) => x.kind === t.kind) === i);

  return (
    <>
      <Head at={sampleRoom ? 'דוגמה' : 'שלב 3 מתוך 4'} title={sampleRoom ? 'מה מצאנו בחדר' : 'מה משנים בחדר'}>
        {sampleRoom ? (
          <p class="dr-lead">
            <span class="dr-tag-in">דוגמה</span> חדר מהבית שלנו, ולכן האבחון שלו מוכן מראש. הסימונים לפי הכללים: מאשרים, או משנים.
          </p>
        ) : (
          <p class="dr-lead">הסימונים מוכנים לפי הכללים. מאשרים, או משנים.</p>
        )}
      </Head>

      {!sampleRoom ? null : (
        <PhotoStage photo={p} label="חדר הדוגמה, לפני" class="dr-stage-small" over={<span class="dr-tag">דוגמה</span>}>
          {rows.map((row) => {
            const [x, y, bw, bh] = row.object.box;
            return <rect key={row.object.id} class="dr-found" data-act={actionOf(row, answers.value)} x={x} y={y} width={bw} height={bh} />;
          })}
        </PhotoStage>
      )}

      {styleFirst ? pickStyle : null}
      {q ? null : (
        <p class="dr-hint" data-needs-style="">
          בוחרים סגנון, ואז רואים מה אפשר להחליף ומה להוסיף.
        </p>
      )}

      {act.length ? (
        <section class="dr-rows" aria-labelledby="dr-rows-h">
          <h2 id="dr-rows-h">{sampleRoom ? 'מחליפים או מורידים' : 'מה שסימנתם'}</h2>
          <ul>
            {act.map((row) => {
              const name = row.object.label_he ?? OBJECT_HE[row.object.kind];
              const now = actionOf(row, answers.value);
              const note = rowNoteHe(row.note, { sofa_cm, sample: sampleRoom });
              return (
                <li key={row.object.id} data-row={row.object.id} data-act={now}>
                  <Crop photo={p} box={row.object.box} label={`מהתמונה שלכם: ${name}`} />
                  <fieldset class="dr-seg">
                    <legend>{name}</legend>
                    <div>
                      {row.options.map((a) => (
                        <label key={a} data-on={now === a ? '' : undefined}>
                          <input type="radio" name={`dr-act-${row.object.id}`} value={a} checked={now === a} onChange={() => mark(row.object.id, a, now)} />
                          <span>{ACTION_HE[a]}</span>
                        </label>
                      ))}
                    </div>
                    {note ? <small>{note}</small> : null}
                  </fieldset>
                </li>
              );
            })}
          </ul>
        </section>
      ) : null}

      {stay.length ? (
        <section class="dr-stay" aria-labelledby="dr-stay-h">
          <h2 id="dr-stay-h">נשארים במקום</h2>
          <ul>
            {stay.map((row) => (
              <li key={row.object.id} data-row={row.object.id}>
                <Crop photo={p} box={row.object.box} label={`מהתמונה שלכם: ${row.object.label_he ?? OBJECT_HE[row.object.kind]}`} />
                <span>{row.object.label_he ?? OBJECT_HE[row.object.kind]}</span>
              </li>
            ))}
          </ul>
          {[...new Set(stay.map((row) => rowNoteHe(row.note, { sofa_cm, sample: sampleRoom })).filter(Boolean))].map((t) => (
            <p key={t} class="dr-small">
              {t}
            </p>
          ))}
        </section>
      ) : null}

      {q?.adds.length ? (
        <fieldset class="dr-adds">
          <legend>מה להוסיף</legend>
          <div>
            {q.adds.map((a) => {
              const on = addOn(a, adds.value);
              return (
                <label key={a.group.id} data-on={on ? '' : undefined}>
                  <input
                    type="checkbox"
                    name={`dr-add-${a.group.id}`}
                    checked={on}
                    onChange={(e) => toggle(a.group.id, e.currentTarget.checked, a.group.n ?? 1)}
                  />
                  <span>{a.group.name_he}</span>
                </label>
              );
            })}
          </div>
        </fieldset>
      ) : q && !act.length && !shopExtraReady.value ? (
        <p class="dr-busy" role="status">
          טוענים את המוצרים…
        </p>
      ) : null}
      {full ? (
        <p class="dr-issue" role="alert">
          עד {MAX_PICKS} מוצרים בהדמיה אחת. מבטלים סימון אחר, ואז מסמנים.
        </p>
      ) : null}

      <section class="dr-measure-box" aria-labelledby="dr-w-h">
        <h2 id="dr-w-h">מידה אחת</h2>
        <div class="dr-width">
          <label for="dr-w">{REF_HE[kind].ask}</label>
          <div>
            <input
              id="dr-w"
              type="text"
              inputMode="decimal"
              autocomplete="off"
              dir="ltr"
              value={widthText.value}
              aria-describedby="dr-w-note"
              aria-invalid={tried && w === null}
              onInput={(e) => (widthText.value = e.currentTarget.value.replace(/[^\d.,]/g, '').slice(0, 6))}
            />
            <span aria-hidden="true">ס״מ</span>
            {shortcuts.map((c) => (
              <button key={c.cm} type="button" class="dr-chip" data-cm={c.cm} aria-pressed={w === c.cm} onClick={() => (widthText.value = String(c.cm))}>
                {c.he} <span class="num">{c.cm}</span>
              </button>
            ))}
          </div>
          <p id="dr-w-note" class="dr-small">
            {metres ? (
              <button type="button" class="dr-link" onClick={() => (widthText.value = String(metres))}>
                התכוונתם ל-{metres} ס״מ?
              </button>
            ) : w !== null && !widthLooksRight(kind, w) ? (
              `${cm(w)} ס״מ זה לא רגיל ל${REF_HE[kind].name}. אם זו המידה, ממשיכים.`
            ) : sampleRoom ? (
              'בחדר הדוגמה הספה תלת-מושבית, 220 ס״מ.'
            ) : (
              REF_HE[kind].note
            )}
          </p>
        </div>
        <Choices
          name="dr-ref"
          legend="יודעים מידה אחרת?"
          class="dr-inline"
          value={kind}
          options={others.map((t) => ({ id: t.kind, label: REF_HE[t.kind].name }))}
          onPick={(k) => {
            startMarks(k);
            setFixing(!sampleRoom || k !== 'sofa');
          }}
        />
        {m ? (
          <>
            <div class="dr-where">
              <EndsHint kind={kind} />
              <p id="dr-where">{REF_HE[kind].where}</p>
            </div>
            <PhotoStage
              photo={p}
              label={`התמונה, עם הקו שנמדד: ${REF_HE[kind].name}`}
              class="dr-stage-small"
              handles={
                fixing
                  ? [
                      { id: r, at: m[r], label: `הקצה הימני של ${REF_HE[kind].the}. חצים מזיזים` },
                      { id: l, at: m[l], label: `הקצה השמאלי של ${REF_HE[kind].the}. חצים מזיזים` },
                    ]
                  : []
              }
              onHandle={(id, to) => moveMark(id as 'a' | 'b', to)}
              over={
                <span
                  class="dr-measure num"
                  aria-hidden="true"
                  style={{ left: `${((m.a.x + m.b.x) / 2 / p.w) * 100}%`, top: `${((m.a.y + m.b.y) / 2 / p.h) * 100}%` }}
                >
                  {w ? `${cm(w)} ס״מ` : '? ס״מ'}
                </span>
              }
            >
              <g class="dr-line">
                <line class="case" x1={m.a.x} y1={m.a.y} x2={m.b.x} y2={m.b.y} />
                <line x1={m.a.x} y1={m.a.y} x2={m.b.x} y2={m.b.y} />
                {fixing ? null : [m.a, m.b].map((e, i) => <circle key={i} cx={e.x} cy={e.y} r={p.w * 0.008} />)}
              </g>
            </PhotoStage>
            {fixing ? (
              <details class="dr-numbers">
                <summary>הזזה במספרים, בלי גרירה</summary>
                <div>
                  {([r, l] as const).map((end, i) => (
                    <fieldset key={i}>
                      <legend>{i ? 'הקצה השמאלי' : 'הקצה הימני'}</legend>
                      <PctInput label="מצד שמאל, באחוזים" value={(m[end].x / p.w) * 100} onValue={(v) => move(end)('x', v)} />
                      <PctInput label="מלמעלה, באחוזים" value={(m[end].y / p.h) * 100} onValue={(v) => move(end)('y', v)} />
                    </fieldset>
                  ))}
                </div>
              </details>
            ) : (
              <button type="button" class="dr-link" data-fix-ends="" onClick={() => setFixing(true)}>
                הקו לא במקום? להזיז את הקצוות
              </button>
            )}
          </>
        ) : null}
        {/* asked when the visitor goes on, not at every digit they type */}
        {tried && question && solved.value ? (
          <div class="dr-doubt" role="alert" data-doubt={question.kind}>
            <p>{doubtHe(question)}</p>
            <div>
              <button type="button" class="btn btn-ghost" onClick={() => (sureOf.value = `${kind}:${widthText.value}`)}>
                כן, זה נכון
              </button>
              <button type="button" class="btn btn-ghost" onClick={() => document.getElementById('dr-w')?.focus()}>
                לא, לתקן את המידה
              </button>
            </div>
          </div>
        ) : null}
      </section>

      {styleFirst ? null : pickStyle}

      <Choices
        name="dr-budget"
        legend="תקציב (לא חובה)"
        class="dr-inline"
        value={budget.value ?? 'none'}
        options={[
          ...(Object.keys(BUDGETS) as Budget[]).map((id) => ({ id: id as Budget | 'none', label: BUDGET_HE[id] })),
          { id: 'none' as const, label: 'בלי הגבלה' },
        ]}
        onPick={(id) => (budget.value = id === 'none' ? null : id)}
      />

      {tried && error ? (
        <p class="dr-issue" role="alert">
          {error}
        </p>
      ) : null}
      <div class="dr-bar">
        <button type="button" class="btn btn-primary" data-next="" onClick={next}>
          לתוכנית
        </button>
      </div>
    </>
  );
}

// ---------- 4. the wall's line: a yes or no (the designer's fix 1) ----------
export function WallStep() {
  const [moving, setMoving] = useState(false);
  const [tried, setTried] = useState(false);
  const p = photo.value!;
  const s = solved.value;
  useEffect(() => {
    // the width was taken back since (the browser's forward): the step before asks again
    if (!scale.value) back();
  }, []);
  // asked only when the numbers do not work out: how the photo was taken
  const how = (
    <Choices
      name="dr-from"
      legend="איך צילמתם?"
      value={from.value}
      options={(Object.keys(CAMERA_HEIGHTS) as CameraFrom[]).map((id) => ({ id, label: FROM_HE[id] }))}
      onPick={(id) => {
        from.value = id;
      }}
    />
  );
  if (!s?.line)
    return (
      <>
        <Head at="שלב 4 מתוך 4" title="המידה לא מסתדרת" tool />
        <p class="dr-issue" role="alert">
          המידה והקו לא מסתדרים עם גובה הצילום. בוחרים איך צילמתם, או חוזרים ובודקים את המידה.
        </p>
        {how}
      </>
    );
  const line = s.line;
  const ok = wallOk.value;
  const set = (end: 'a' | 'b', to: Px) => (wallLine.value = { ...line, [end]: to });
  return (
    <>
      <Head at="שלב 4 מתוך 4" title="הקו יושב בתחתית הקיר?" tool>
        <p class="dr-lead">כאן נגמר הקיר ומתחילה הרצפה.</p>
      </Head>
      <PhotoStage
        photo={p}
        label="התמונה שלכם, עם הקו שבין הקיר לרצפה"
        handles={
          moving
            ? [
                { id: 'b', at: line.b, label: 'הקצה הימני של קו הקיר. חצים מזיזים' },
                { id: 'a', at: line.a, label: 'הקצה השמאלי של קו הקיר. חצים מזיזים' },
              ]
            : []
        }
        onHandle={(id, to) => set(id as 'a' | 'b', to)}
      >
        <g class="dr-line dr-wall-line">
          <line class="case" x1={line.a.x} y1={line.a.y} x2={line.b.x} y2={line.b.y} />
          <line x1={line.a.x} y1={line.a.y} x2={line.b.x} y2={line.b.y} />
        </g>
      </PhotoStage>
      {moving ? (
        <>
          <p class="dr-hint">גוררים את שני הקצוות למקום שבו הקיר פוגש את הרצפה.</p>
          <details class="dr-numbers">
            <summary>הזזה במספרים, בלי גרירה</summary>
            <div>
              {(['b', 'a'] as const).map((end) => (
                <fieldset key={end}>
                  <legend>{end === 'a' ? 'הקצה השמאלי' : 'הקצה הימני'}</legend>
                  <PctInput
                    label="מצד שמאל, באחוזים"
                    value={(line[end].x / p.w) * 100}
                    onValue={(v) => set(end, { ...line[end], x: (Math.min(100, Math.max(0, v)) / 100) * p.w })}
                  />
                  <PctInput
                    label="מלמעלה, באחוזים"
                    value={(line[end].y / p.h) * 100}
                    onValue={(v) => set(end, { ...line[end], y: (Math.min(100, Math.max(0, v)) / 100) * p.h })}
                  />
                </fieldset>
              ))}
            </div>
          </details>
        </>
      ) : null}
      {!ok && (tried || moving) ? (
        <p class="dr-issue" role="alert">
          הקו נמצא לפני {REF_HE[s.input.ref.kind].the}. מעלים אותו עד המקום שבו הקיר פוגש את הרצפה.
        </p>
      ) : null}
      <div class="dr-bar">
        <button
          type="button"
          class="btn btn-primary"
          data-wall-yes=""
          onClick={() => {
            setTried(true);
            if (ok) go('plan');
            else setMoving(true);
          }}
        >
          {moving ? 'הקו במקום, לתוכנית' : 'כן, לתוכנית'}
        </button>
        {moving ? null : (
          <button type="button" class="btn btn-ghost" data-wall-move="" onClick={() => setMoving(true)}>
            להזיז את הקו
          </button>
        )}
      </div>
    </>
  );
}
