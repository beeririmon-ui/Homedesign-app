/**
 * MOCK50 (FB138, spec 0.3 §2a.7): the one width, on the photo: "כמה רחבה הספה?", four widths to touch and one field. Its
 * two ends are points on the photo that are dragged. When the page knows where they are, a touch of a width is all, and
 * the next step opens by itself; on a photo nobody read, the first touch waits for the points to be put in place.
 * The wall's line (WallLine) is asked about only when the width and the room do not agree.
 */
import { useEffect, useRef, useState } from 'preact/hooks';
import { SHORTCUTS } from '@hd/shared/room-design/diagnosis';
import { widthLooksRight } from '@hd/shared/room-design/scale';
import type { Px, RefKind } from '@hd/shared/room-design/types';
import { announce } from '../state/ui';
import { buzz } from './feel';
import { REF_HE, cm, doubtHe } from './he';
import { IconCheck, IconPencil, RefIcon, WidthIcon } from './icons';
import { Head } from './parts';
import { Stage } from './Stage';
import {
  asksWall,
  back,
  check,
  doubt,
  go,
  marks,
  measure,
  mode,
  moveMark,
  photo,
  refKind,
  scale,
  solved,
  sureOf,
  touched,
  wallLine,
  wallOk,
  width,
  widthText,
} from './state';

/** what can be measured in a photo nobody read: what it shows, or a door and a tile, which most people know */
const KINDS: readonly RefKind[] = ['sofa', 'table', 'bed', 'door', 'tile'];

const ends = (m: { a: Px; b: Px }) => (m.a.x > m.b.x ? (['b', 'a'] as const) : (['a', 'b'] as const));

export function Size() {
  const p = photo.value!;
  const kind = refKind.value;
  const m = marks.value;
  const w = width.value;
  const mine = mode.value === 'mine';
  // the points still wait for a hand, or do not work with the width: they call for it
  const [call, setCall] = useState(0);
  const [typing, setTyping] = useState(false);
  // back here with a width already given: the way on is a touch, with nothing to choose again
  const [given] = useState(() => width.value !== null);
  const field = useRef<HTMLInputElement>(null);
  const soon = useRef(0);
  useEffect(() => () => clearTimeout(soon.current), []);

  const next = () => {
    clearTimeout(soon.current);
    // metres written where cm are asked ("2.2")
    if (width.value !== null && width.value >= 0.4 && width.value < 13) widthText.value = String(Math.round(width.value * 100));
    if (width.value === null) return field.current?.focus();
    if (!solved.value) {
      setCall((n) => n + 1);
      return announce('שתי הנקודות לא במקום. מזיזים אותן לקצוות.');
    }
    buzz();
    go(asksWall.value ? 'wall' : 'choose');
  };
  const pick = (n: number) => {
    buzz();
    setTyping(false);
    widthText.value = String(n);
    clearTimeout(soon.current);
    // the number is seen on the line for a moment, and the step goes on by itself
    if (touched.value) soon.current = window.setTimeout(next, 260);
    else setCall((c) => c + 1);
  };
  if (!m) return null;
  const [l, r] = ends(m);
  const known = SHORTCUTS[kind];
  return (
    <div class="dr-size">
      <Stage
        photo={p}
        label={`${mine ? 'התמונה שלכם' : 'חדר הדוגמה'}, עם הקו שנמדד: ${REF_HE[kind].name}`}
        handles={[
          { id: r, at: m[r], label: `הקצה הימני של ${REF_HE[kind].the}. חצים מזיזים` },
          { id: l, at: m[l], label: `הקצה השמאלי של ${REF_HE[kind].the}. חצים מזיזים` },
        ]}
        onHandle={(id, to) => moveMark(id as 'a' | 'b', to)}
        over={
          <>
            {mine ? null : <span class="dr-tag">דוגמה</span>}
            <span
              class="dr-measure num"
              key={w ?? 0}
              data-call={call || undefined}
              aria-hidden="true"
              style={{ left: `${((m.a.x + m.b.x) / 2 / p.w) * 100}%`, top: `${((m.a.y + m.b.y) / 2 / p.h) * 100}%` }}
            >
              {w ? cm(w) : '?'}
            </span>
          </>
        }
      >
        <g class="dr-line">
          <line class="case" x1={m.a.x} y1={m.a.y} x2={m.b.x} y2={m.b.y} />
          <line x1={m.a.x} y1={m.a.y} x2={m.b.x} y2={m.b.y} />
        </g>
      </Stage>
      <Head key={kind} title={REF_HE[kind].ask} at={0} />
      <div class="dr-foot" data-call={call ? '' : undefined}>
        {mine ? (
          <fieldset class="dr-refs">
            <legend class="sr-only">מה מודדים</legend>
            {KINDS.map((k) => (
              <label key={k} data-on={k === kind ? '' : undefined} title={REF_HE[k].name}>
                <input
                  type="radio"
                  name="dr-ref"
                  value={k}
                  checked={k === kind}
                  aria-label={REF_HE[k].name}
                  onChange={() => {
                    buzz();
                    setCall(0);
                    measure(k);
                  }}
                />
                <RefIcon kind={k} />
              </label>
            ))}
          </fieldset>
        ) : null}
        <div class="dr-widths">
          {known.map((n, i) => (
            <button key={n} type="button" data-cm={n} aria-pressed={w === n && !typing} aria-label={`${n} ס״מ`} onClick={() => pick(n)}>
              <WidthIcon kind={kind} at={i} />
              <span class="num">{n}</span>
            </button>
          ))}
        </div>
        <form
          class="dr-width"
          onSubmit={(e) => {
            e.preventDefault();
            next();
          }}
        >
          <label>
            <IconPencil />
            <input
              ref={field}
              type="text"
              inputMode="decimal"
              enterKeyHint="go"
              autocomplete="off"
              dir="ltr"
              aria-label={REF_HE[kind].ask}
              value={typing || (w !== null && !known.includes(w)) ? widthText.value : ''}
              onInput={(e) => {
                clearTimeout(soon.current);
                setTyping(true);
                widthText.value = e.currentTarget.value.replace(/[^\d.,]/g, '').slice(0, 6);
              }}
            />
            <span aria-hidden="true">ס״מ</span>
          </label>
          {/* there only when the step waits for the visitor: a number of their own, or points nobody has placed */}
          <button
            type="submit"
            class="dr-ok"
            data-next=""
            aria-label="המשך"
            disabled={w === null}
            data-wait={w !== null && (typing || given || !touched.value || call > 0) ? '' : undefined}
          >
            <IconCheck />
          </button>
        </form>
        {w !== null && w >= 13 && !widthLooksRight(kind, w) ? <span class="sr-only" role="status">{`${cm(w)} ס״מ זו מידה לא רגילה`}</span> : null}
      </div>
    </div>
  );
}

/** the designer's fix 1, and §2a.7: only when something does not agree: the line where the wall ends, and the number that
 *  looks wrong. "כן" takes both as they are; a drag moves the line; the number's own button goes back to it */
export function WallLine() {
  const p = photo.value!;
  const s = solved.value;
  const [call, setCall] = useState(0);
  // the width was taken back since (the browser's forward): the step before asks again
  useEffect(() => void (scale.value ? undefined : back()), []);
  const line = s?.line ?? { a: { x: p.w * 0.04, y: p.h * 0.6 }, b: { x: p.w * 0.96, y: p.h * 0.6 } };
  const [l, r] = ends(line);
  const c = check.value?.ask ?? null;
  const yes = () => {
    if (!wallOk.value) {
      setCall((n) => n + 1);
      return announce(`הקו נמצא לפני ${REF_HE[refKind.value].the}. מעלים אותו.`);
    }
    buzz();
    // the visitor knows their room: this very number is not asked about again
    if (doubt.value) sureOf.value = `${refKind.value}:${widthText.value}`;
    go('choose');
  };
  return (
    <div class="dr-size">
      <Stage
        photo={p}
        label="התמונה, עם הקו שבין הקיר לרצפה"
        handles={[
          { id: r, at: line[r], label: 'הקצה הימני של קו הקיר. חצים מזיזים' },
          { id: l, at: line[l], label: 'הקצה השמאלי של קו הקיר. חצים מזיזים' },
        ]}
        onHandle={(id, to) => (wallLine.value = { ...line, [id]: to })}
        over={
          <>
            {mode.value === 'mine' ? null : <span class="dr-tag">דוגמה</span>}
            {c ? (
              <span class="dr-doubt" role="status" data-doubt={c.kind}>
                {doubtHe(c)}
              </span>
            ) : null}
          </>
        }
      >
        <g class="dr-line dr-wall-line">
          <line class="case" x1={line.a.x} y1={line.a.y} x2={line.b.x} y2={line.b.y} />
          <line x1={line.a.x} y1={line.a.y} x2={line.b.x} y2={line.b.y} />
        </g>
      </Stage>
      <Head title="כאן נגמר הקיר?" at={0} meter={false} />
      <div class="dr-foot" data-call={call ? '' : undefined}>
        <div class="dr-act">
          <button type="button" class="dr-second" data-fix-width="" aria-label={`תיקון המידה, ${widthText.value} ס״מ`} onClick={back}>
            <IconPencil />
            <span class="num">{widthText.value}</span>
          </button>
          <button type="button" class="dr-go" data-wall-yes="" onClick={yes}>
            כן
            <IconCheck />
          </button>
        </div>
      </div>
    </div>
  );
}
