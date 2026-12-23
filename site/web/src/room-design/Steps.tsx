/** FB134, R0: the steps before the result: the photo, the room and the style, one known width, the wall's line, the wait. */
import { useEffect, useRef, useState } from 'preact/hooks';
import { CAMERA_HEIGHTS, type CameraFrom, REF_WIDTHS, widthLooksRight } from '@hd/shared/room-design/scale';
import { REF_KINDS, ROOM_STYLES, ROOM_TYPES, type RoomStyle } from '@hd/shared/room-design/types';
import { mediaUrl } from '../media';
import { announce } from '../state/ui';
import { Camera, type CameraIssue, cameraAllowed } from './Camera';
import { floorGrid, wallRule } from './frames';
import { CAMERA_ISSUE_HE, FROM_HE, PHOTO_ISSUE_HE, REF_HE, ROOM_HE, STYLE_HE, cm } from './he';
import { ACCEPT, loadPhoto } from './image';
import { EXAMPLE } from './example';
import { JobError, STAGES, type Stage, type StageState, runJob } from './job';
import { Choices, Head } from './parts';
import { PhotoStage } from './PhotoStage';
import {
  back,
  forget,
  from,
  go,
  marks,
  moveMark,
  photo,
  rangeAt,
  refKind,
  room,
  scale,
  scope,
  startMarks,
  style,
  takePhoto,
  unknown,
  wallLine,
  wallOk,
  width,
  widthText,
} from './state';

const at = (n: number): string => `שלב ${n} מתוך 4`;

// ---------- 1. the photo ----------
export function PhotoStep() {
  const [issue, setIssue] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState(false);
  // a phone's own camera app, or a live camera on a computer whose page may use it (decided in the browser)
  const [touch] = useState(() => matchMedia('(pointer: coarse)').matches);
  const canLive = !touch && cameraAllowed();
  const shoot = useRef<HTMLInputElement>(null);
  const pick = useRef<HTMLInputElement>(null);
  const turn = useRef(0);
  const p = photo.value;

  const take = async (file: File | undefined) => {
    if (!file) return;
    const mine = ++turn.current;
    setIssue(null);
    setBusy(true);
    const r = await loadPhoto(file);
    // another file chosen meanwhile, or the opening cancelled
    if (mine !== turn.current) return;
    setBusy(false);
    if ('issue' in r) return setIssue(PHOTO_ISSUE_HE[r.issue]);
    takePhoto(r.photo);
    announce('התמונה נפתחה.');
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

  return (
    <div onDragOver={(e) => e.preventDefault()} onDrop={drop}>
      <Head at={p ? at(1) : undefined} title={p ? 'רואים רצפה וקיר?' : 'עצב את החדר שלך'} noBack>
        <p class="dr-lead">
          {p
            ? 'לחישוב הגודל צריך לראות את הרצפה, ואת המקום שבו היא פוגשת את הקיר.'
            : 'מצלמים את החדר, נותנים מידה אחת, ורואים אילו מוצרים מתאימים ואיך הגודל שלהם נראה אצלכם.'}
        </p>
        {!p && EXAMPLE ? (
          <button type="button" class="dr-link" data-to="example" onClick={() => go('example')}>
            לראות דוגמה
          </button>
        ) : null}
      </Head>

      {live ? (
        <Camera
          onPhoto={(x) => {
            setLive(false);
            takePhoto(x);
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
          {EXAMPLE ? (
            <figure>
              <img src={EXAMPLE.before(touch)} alt="סלון שצולם נכון: רואים את הקיר שמאחורי הספה ואת הרצפה שלפניה" width={1920} height={1080} />
              <figcaption>כך כדאי לצלם</figcaption>
            </figure>
          ) : null}
          <ul>
            <li>עומדים רחוק מהקיר, כדי שייראו הקיר והרצפה שלפניו.</li>
            <li>מחזיקים את הטלפון ישר, בגובה החזה, בלי זום ובלי 0.5x.</li>
            <li>מצלמים ביום, בלי אנשים בתמונה.</li>
          </ul>
        </div>
      )}

      {issue ? (
        <p class="dr-issue" role="alert">
          {issue}
        </p>
      ) : null}
      {busy ? (
        <p class="dr-busy" role="status">
          פותחים את התמונה…{' '}
          <button
            type="button"
            class="dr-link"
            onClick={() => {
              turn.current++;
              setBusy(false);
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
          {p ? (
            <>
              <button type="button" class="btn btn-primary" onClick={() => go('room')}>
                המשך
              </button>
              <button type="button" class="btn btn-ghost" onClick={() => (touch ? shoot : pick).current?.click()}>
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
            </>
          )}
        </div>
      )}
      <p class="dr-private">
        <strong>התמונה נשארת במכשיר שלכם.</strong> היא נפתחת רק בדף הזה, לא נשלחת ולא נשמרת, ונמחקת כשסוגרים אותו.
      </p>
      {p ? null : <p class="dr-small">הדף בניסוי: הגדלים והמוצרים אמיתיים, ותמונת ההדמיה עצמה עוד לא פעילה.</p>}
    </div>
  );
}

// ---------- 2. the room and the style ----------
/** each style's two base colours and its accent, from its Design Bible */
const SWATCH: Record<RoomStyle, readonly string[]> = {
  nordic: ['#F4F1EC', '#E6DCCB', '#A7B09A', '#C8A27A'],
  'warm-modern': ['#ECE5DA', '#CDC2B3', '#A0663A', '#6B4A33'],
  japandi: ['#EFE9DF', '#CDC3B4', '#A39D93', '#2B2825'],
  'modern-country': ['#F3ECDF', '#E3D7C3', '#B9BCA8', '#B8895A'],
  boho: ['#F0E7D8', '#D9C4A1', '#B8653F', '#7A5536'],
  mediterranean: ['#F1EBE0', '#E2D3BC', '#B4683F', '#3F5E7E'],
};
/** each style's own living room in the tour: a file every build with the tour ships */
const STYLE_PICTURE: Record<RoomStyle, [string, number]> = {
  nordic: ['tour/living-room/nordic/still', 1920],
  'warm-modern': ['tour/living-room/warm-modern/M0-W/zoom', 2720],
  japandi: ['tour/living-room/japandi/still', 1920],
  'modern-country': ['tour/living-room/modern-country/still', 1920],
  boho: ['tour/living-room/boho/still', 1920],
  mediterranean: ['tour/living-room/mediterranean/still', 1920],
};
export function RoomStep() {
  const [ask, setAsk] = useState(false);
  const s = style.value;
  return (
    <>
      <Head at={at(2)} title="החדר והסגנון" />
      <Choices
        name="dr-room"
        legend="איזה חדר זה?"
        value={room.value}
        options={ROOM_TYPES.map((id) => ({ id, label: ROOM_HE[id] }))}
        onPick={(id) => {
          room.value = id;
          // a wall is there in every room; a sofa is the living room's
          if (id !== 'living' && refKind.value === 'sofa') startMarks(id === 'dining' ? 'table' : 'wall');
        }}
      />
      <Choices
        name="dr-style"
        legend="איזה סגנון רוצים?"
        class="dr-styles"
        value={s}
        options={ROOM_STYLES.map((id) => ({ id, label: STYLE_HE[id], swatch: SWATCH[id] }))}
        onPick={(id) => {
          style.value = id;
          setAsk(false);
        }}
      />
      {s ? (
        <figure class="dr-style-pic">
          <img key={s} src={mediaUrl(...STYLE_PICTURE[s])} alt={`הסלון שלנו בסגנון ${STYLE_HE[s]}`} width={1920} height={1080} />
          <figcaption>הסלון שלנו בסגנון {STYLE_HE[s]}</figcaption>
        </figure>
      ) : null}
      <Choices
        name="dr-scope"
        legend="מה משנים?"
        class="dr-scope"
        value={scope.value}
        options={[
          { id: 'accessories', label: 'מוסיפים ומחליפים אביזרים', note: 'הרהיטים שלכם נשארים.' },
          { id: 'furniture', label: 'גם רהיטים', note: 'ייפתח כשיהיו בחנות רהיטים מישראל.', off: true },
        ]}
        onPick={(id) => (scope.value = id)}
      />
      {ask ? (
        <p class="dr-issue" role="alert">
          בוחרים סגנון, וממשיכים.
        </p>
      ) : null}
      <div class="dr-bar">
        <button type="button" class="btn btn-primary" onClick={() => (style.value ? go('size') : setAsk(true))}>
          המשך
        </button>
      </div>
    </>
  );
}

// ---------- 3. one known width ----------
export function SizeStep() {
  const [tried, setTried] = useState(false);
  const p = photo.value!;
  const m = marks.value!;
  const kind = refKind.value;
  const w = width.value;
  const s = scale.value;
  const [l, r] = m.a.x <= m.b.x ? (['a', 'b'] as const) : (['b', 'a'] as const);
  // metres written where cm are asked ("2.2")
  const metres = w !== null && w >= 0.4 && w < 13 ? Math.round(w * 100) : null;
  const bad = s && 'issue' in s ? s.issue : null;
  const error =
    !unknown.value && w === null
      ? 'כותבים את הרוחב בס״מ, או מסמנים "לא יודעים".'
      : bad === 'short'
        ? 'שני הקצוות קרובים מדי. גוררים אותם לשני הצדדים.'
        : bad
          ? 'המידה לא מסתדרת עם הסימון. בודקים שהקצוות על הרצפה, ושהמספר בס״מ.'
          : null;
  const move = (end: 'a' | 'b') => (axis: 'x' | 'y', v: number) => {
    const size = axis === 'x' ? p.w : p.h;
    moveMark(end, { ...m[end], [axis]: (Math.min(100, Math.max(0, v)) / 100) * size });
  };
  return (
    <>
      <Head at={at(3)} title="מידה אחת מהחדר" tool />
      <Choices
        name="dr-ref"
        legend="מה מודדים?"
        class="dr-inline"
        value={kind}
        options={REF_KINDS.map((id) => ({ id, label: REF_HE[id].name }))}
        onPick={startMarks}
      />
      <p class="dr-where" id="dr-where">
        {REF_HE[kind].where}
      </p>
      <PhotoStage
        photo={p}
        label="התמונה שלכם, עם קו המידה"
        handles={[
          { id: r, at: m[r], label: `הקצה הימני של ${REF_HE[kind].the}. חצים מזיזים` },
          { id: l, at: m[l], label: `הקצה השמאלי של ${REF_HE[kind].the}. חצים מזיזים` },
        ]}
        onHandle={(id, to) => moveMark(id as 'a' | 'b', to)}
        over={
          <span
            class="dr-measure num"
            aria-hidden="true"
            style={{ left: `${((m.a.x + m.b.x) / 2 / p.w) * 100}%`, top: `${((m.a.y + m.b.y) / 2 / p.h) * 100}%` }}
          >
            {unknown.value ? '?' : w ? `${cm(w)} ס״מ` : '? ס״מ'}
          </span>
        }
      >
        <g class="dr-line">
          <line class="case" x1={m.a.x} y1={m.a.y} x2={m.b.x} y2={m.b.y} />
          <line x1={m.a.x} y1={m.a.y} x2={m.b.x} y2={m.b.y} />
        </g>
      </PhotoStage>

      <div class="dr-width">
        <label for="dr-w">{REF_HE[kind].ask}</label>
        <div>
          <input
            id="dr-w"
            type="text"
            inputMode="decimal"
            autocomplete="off"
            dir="ltr"
            disabled={unknown.value}
            value={widthText.value}
            aria-describedby="dr-w-note"
            aria-invalid={tried && !!error}
            onInput={(e) => (widthText.value = e.currentTarget.value.replace(/[^\d.,]/g, '').slice(0, 6))}
          />
          <span aria-hidden="true">ס״מ</span>
          <label class="dr-check">
            <input type="checkbox" checked={unknown.value} onChange={(e) => (unknown.value = e.currentTarget.checked)} />
            לא יודעים
          </label>
        </div>
        <p id="dr-w-note" class="dr-small">
          {unknown.value
            ? `נחשב לפי רוחב נפוץ, ${REF_WIDTHS[kind].typical} ס״מ, והתוצאה תהיה פחות מדויקת.${kind === 'door' ? '' : ' אם יש דלת פנים בתמונה, כדאי למדוד אותה: רוב הדלתות ברוחב דומה.'}`
            : metres
              ? null
              : w !== null && !widthLooksRight(kind, w)
                ? `${cm(w)} ס״מ זה לא רגיל ל${REF_HE[kind].name}. אם זו המידה, ממשיכים.`
                : REF_HE[kind].note}
          {!unknown.value && metres ? (
            <button type="button" class="dr-link" onClick={() => (widthText.value = String(metres))}>
              התכוונתם ל-{metres} ס״מ?
            </button>
          ) : null}
        </p>
      </div>
      <details class="dr-numbers">
        <summary>הזזה במספרים, בלי גרירה</summary>
        <div>
          {([r, l] as const).map((end, n) => (
            <fieldset key={n}>
              <legend>{n ? 'הקצה השמאלי' : 'הקצה הימני'}</legend>
              <PctInput label="מצד שמאל, באחוזים" value={(m[end].x / p.w) * 100} onValue={(v) => move(end)('x', v)} />
              <PctInput label="מלמעלה, באחוזים" value={(m[end].y / p.h) * 100} onValue={(v) => move(end)('y', v)} />
            </fieldset>
          ))}
        </div>
      </details>
      {tried && error ? (
        <p class="dr-issue" role="alert">
          {error}
        </p>
      ) : null}
      <div class="dr-bar">
        <button
          type="button"
          class="btn btn-primary"
          onClick={() => {
            setTried(true);
            if (!error && s && !('issue' in s)) go('wall');
          }}
        >
          המשך
        </button>
      </div>
    </>
  );
}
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

// ---------- 4. the wall's line ----------
/** a phone held for a room's photo is tilted less than this (17°): more says that a mark or the number is off */
const TILTED = 0.3;
export function WallStep() {
  const [tried, setTried] = useState(false);
  const p = photo.value!;
  const s = scale.value;
  const solved = s && !('issue' in s) && s.line ? { ...s, line: s.line } : null;
  useEffect(() => {
    // the width was taken back since (the browser's forward): the step before asks again
    if (!scale.value) back();
  }, []);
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
  if (!solved)
    return (
      <>
        <Head at={at(4)} title="הקו שבין הקיר לרצפה" tool />
        <p class="dr-issue" role="alert">
          המידה והסימון לא מסתדרים עם הגובה הזה. בוחרים איך צילמתם, או חוזרים שלב ובודקים את המידה.
        </p>
        {how}
      </>
    );
  const line = solved.line;
  const ok = wallOk.value;
  const grid = solved.wall ? floorGrid(solved.camera, solved.wall) : [];
  const rule = solved.wall ? wallRule(solved.camera, solved.wall) : null;
  const set = (end: 'a' | 'b', to: { x: number; y: number }) => (wallLine.value = { ...line, [end]: to });
  const share = rangeAt(solved, { x: (line.a.x + line.b.x) / 2, y: (line.a.y + line.b.y) / 2 });
  return (
    <>
      <Head at={at(4)} title="הקו שבין הקיר לרצפה" tool>
        <p class="dr-lead">גוררים את הקו למקום שבו הקיר פוגש את הרצפה, ואת הקצוות לפינות הקיר אם רואים אותן. כל ריבוע הוא 50×50 ס״מ.</p>
      </Head>
      <PhotoStage
        photo={p}
        label="התמונה שלכם, עם קו הקיר ורשת על הרצפה"
        handles={[
          { id: 'b', at: line.b, label: 'הקצה הימני של קו הקיר. חצים מזיזים' },
          { id: 'a', at: line.a, label: 'הקצה השמאלי של קו הקיר. חצים מזיזים' },
        ]}
        onHandle={(id, to) => set(id as 'a' | 'b', to)}
        over={rule?.ticks
          .filter((t) => t.z % 100 === 0 && t.a.y > 0)
          .map((t) => (
            <span key={t.z} class="dr-tick num" aria-hidden="true" style={{ left: `${(t.b.x / p.w) * 100}%`, top: `${(t.b.y / p.h) * 100}%` }}>
              {t.z / 100} מ׳
            </span>
          ))}
      >
        <g class="dr-grid">
          {grid.map(([a, b], n) => (
            <line key={n} x1={a.x} y1={a.y} x2={b.x} y2={b.y} />
          ))}
        </g>
        {rule ? (
          <g class="dr-line dr-ruler">
            <line class="case" x1={rule.line[0].x} y1={rule.line[0].y} x2={rule.line[1].x} y2={rule.line[1].y} />
            <line x1={rule.line[0].x} y1={rule.line[0].y} x2={rule.line[1].x} y2={rule.line[1].y} />
            {rule.ticks.map((t) => (
              <line key={t.z} x1={t.a.x} y1={t.a.y} x2={t.b.x} y2={t.b.y} />
            ))}
          </g>
        ) : null}
        <g class="dr-line">
          <line class="case" x1={line.a.x} y1={line.a.y} x2={line.b.x} y2={line.b.y} />
          <line x1={line.a.x} y1={line.a.y} x2={line.b.x} y2={line.b.y} />
        </g>
      </PhotoStage>
      <p class="dr-small">הסרגל על הקיר הוא 2 מטר, בערך הגובה של דלת. אם הוא נראה גבוה או נמוך מדי, משנים את גובה הצילום.</p>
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
      {how}
      {!ok && (tried || wallLine.value) ? (
        <p class="dr-issue" role="alert">
          הקו נמצא לפני {REF_HE[solved.input.ref.kind].the}. מעלים אותו עד המקום שבו הקיר פוגש את הרצפה.
        </p>
      ) : (
        <p class="dr-small">
          דיוק משוער ליד הקיר: ±{Math.max(1, Math.round(share * 100))}%.
          {Math.abs(solved.camera.pitch) > TILTED ? ' לפי הסימון, הטלפון הוטה מאוד. אם צילמתם ישר, כדאי לחזור ולבדוק את הקצוות ואת המידה.' : ''}
        </p>
      )}
      <div class="dr-bar">
        <button
          type="button"
          class="btn btn-primary"
          onClick={() => {
            setTried(true);
            if (ok) go('work');
          }}
        >
          לתוצאה
        </button>
      </div>
    </>
  );
}

// ---------- the wait ----------
const STAGE_HE: Record<Stage, string> = {
  measure: 'מחשבים את הגדלים בחדר',
  products: 'טוענים את המוצרים שבמכירה',
  pick: 'בוחרים לפי הסגנון והמקום הפנוי',
  render: 'הדמיה בתמונה שלכם',
};
const JOB_ISSUE_HE = {
  scale: 'חסרה מידה, או שקו הקיר לא במקומו. חוזרים שלב ומתקנים.',
  network: 'לא הצלחנו לטעון את המוצרים. בודקים את החיבור ומנסים שוב.',
  empty: 'לא מצאנו מוצרים שמתאימים גם לסגנון וגם למקום הפנוי. אפשר לבחור סגנון אחר, או לתקן את המידה.',
} as const;
export function WorkStep() {
  const [states, setStates] = useState<Record<Stage, StageState>>({ measure: 'wait', products: 'wait', pick: 'wait', render: 'wait' });
  const [issue, setIssue] = useState<keyof typeof JOB_ISSUE_HE | null>(null);
  const [run, setRun] = useState(0);
  useEffect(() => {
    const stop = new AbortController();
    setIssue(null);
    setStates({ measure: 'wait', products: 'wait', pick: 'wait', render: 'wait' });
    runJob((s, state) => setStates((now) => ({ ...now, [s]: state })), stop.signal).then(
      // "back" from the result lands on the wall's line, not on this wait
      () => (stop.signal.aborted ? undefined : go('result', 'replace')),
      (e: unknown) => {
        if (!stop.signal.aborted) setIssue(e instanceof JobError ? e.why : 'network');
      },
    );
    return () => stop.abort();
  }, [run]);
  return (
    <>
      <Head title="רגע, בודקים את החדר" noBack />
      <ol class="dr-stages" aria-live="polite">
        {STAGES.map((s) => (
          <li key={s} data-state={states[s]}>
            <span class="dr-stage-dot" aria-hidden="true" />
            {STAGE_HE[s]}
            <small>{states[s] === 'done' ? 'מוכן' : states[s] === 'off' ? 'עוד לא פעילה' : states[s] === 'now' && !issue ? 'עכשיו' : ''}</small>
          </li>
        ))}
      </ol>
      {issue ? (
        <p class="dr-issue" role="alert">
          {JOB_ISSUE_HE[issue]}
        </p>
      ) : null}
      <div class="dr-bar">
        {issue === 'network' ? (
          <button type="button" class="btn btn-primary" onClick={() => setRun(run + 1)}>
            ניסיון נוסף
          </button>
        ) : null}
        <button type="button" class="btn btn-ghost" onClick={back}>
          {issue ? 'חזרה' : 'ביטול'}
        </button>
      </div>
    </>
  );
}
