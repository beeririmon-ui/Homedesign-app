/**
 * FB45 (2026-12-04, briefs/site-pdp-options-2026-12-04.md, items 2 and 3): the product page's small size guide, text
 * and layout only (no new picture). Curtains get the most care (the owner is adding curtain wheels now): how many
 * panels a rail wants, with the quantity set from it, a pair and double doors; a roll-up blind its own rule; a rug its
 * size against the seating area; bedding the bed sizes. The chosen SKU's size is marked where the guide has it.
 */
import { useState } from 'preact/hooks';
import { FULLNESS, panelsFor, RUG_ROWS, rugRow, type FitKind, type SkuSize } from './axes';

type Props = {
  kind: FitKind;
  /** the chosen SKU's size (null: the card says none) */
  size: SkuSize | null;
  /** pieces in one sale unit of the chosen SKU (a pair: 2) */
  pieces: number;
  /** sets the page's quantity (absent where nothing can be bought) */
  onQty?: (n: number) => void;
  /** unique per page */
  id: string;
};

const TITLE: Record<FitKind, string> = {
  curtain: 'מדריך מידות: וילונות',
  blind: 'מדריך מידות: וילון גלילה',
  rug: 'מדריך מידות: שטיח',
  bedding: 'מדריך מידות: מצעים',
};
const fmt = (n: number) => (Number.isInteger(n) ? String(n) : n.toFixed(1));

/** bed sizes in Israel: the mattress, and the duvet (and its cover) that fits it */
export const BED_ROWS: { bed_he: string; for_he: string; mattress: [number, number]; duvet_he: string; duvet: [number, number][] }[] = [
  {
    bed_he: 'יחיד',
    for_he: 'למיטת יחיד',
    mattress: [90, 190],
    duvet_he: '140×200 עד 160×200',
    duvet: [
      [140, 200],
      [160, 200],
    ],
  },
  { bed_he: 'וחצי', for_he: 'למיטה וחצי', mattress: [120, 190], duvet_he: '160×200 עד 200×200', duvet: [[200, 200]] },
  { bed_he: 'זוגית', for_he: 'למיטה זוגית', mattress: [160, 200], duvet_he: '200×220', duvet: [[200, 220]] },
  { bed_he: 'קינג', for_he: 'למיטת קינג', mattress: [180, 200], duvet_he: '220×240', duvet: [[220, 240]] },
];
const sameSize = (a: [number, number], w: number, h: number) => (a[0] === w && a[1] === h) || (a[0] === h && a[1] === w);
export function bedRow(w: number | null, h: number | null): number {
  if (!w || !h) return -1;
  return BED_ROWS.findIndex((r) => sameSize(r.mattress, w, h) || r.duvet.some((d) => sameSize(d, w, h)));
}

/** the line under the options that says what the chosen size fits (rug, bedding), or null */
export function fitLineHe(kind: FitKind, size: SkuSize | null): string | null {
  if (!size) return null;
  if (kind === 'rug') {
    if (size.one) return `שטיח עגול בקוטר ${fmt(size.one)} ס"מ: מתאים מתחת לשולחן קפה עגול קטן ממנו ב-60 ס"מ לפחות.`;
    const i = rugRow(size.w, size.h);
    return i >= 0 ? `המידה שבחרתם מתאימה ל${RUG_ROWS[i]!.seat_he}.` : null;
  }
  if (kind === 'bedding') {
    const i = bedRow(size.w, size.h);
    return i >= 0 ? `המידה שבחרתם מתאימה ${BED_ROWS[i]!.for_he}.` : null;
  }
  return null;
}

/** what a rail of `rail` cm wants of the chosen curtain: panels, sale units, and the line that says it */
export function curtainNeed(rail: number, size: SkuSize | null, pieces: number): { panels: number; units: number; text: string } | null {
  const w = size?.w ?? null;
  const panels = w ? panelsFor(rail, w) : null;
  if (!w || !panels) return null;
  const units = Math.ceil(panels / Math.max(1, pieces));
  const times = fmt(Math.round(((panels * w) / rail) * 10) / 10);
  const sale = pieces === 2 ? (units === 1 ? 'זוג אחד' : `${units} זוגות`) : pieces > 1 ? `${units} סטים` : `${units} יחידות`;
  return { panels, units, text: `למסילה של ${fmt(rail)} ס"מ: ${panels} יריעות ברוחב ${fmt(w)} ס"מ (פי ${times} מהמסילה), כלומר ${sale}.` };
}

export function SizeGuide({ kind, size, pieces, onQty, id }: Props) {
  const [rail, setRail] = useState('');
  const railCm = Number(rail);
  const need = kind === 'curtain' && railCm >= 40 && railCm <= 2000 ? curtainNeed(railCm, size, pieces) : null;
  const fit = fitLineHe(kind, size);
  return (
    <section class="size-guide" aria-labelledby={`${id}-h`} data-kind={kind}>
      <h2 id={`${id}-h`} class="sr-only">
        {TITLE[kind]}
      </h2>
      {kind === 'curtain' ? (
        <div class="fit-box">
          <p class="fit-hint">{pieces === 2 ? 'כל יחידה היא זוג יריעות. ' : ''}חלון רגיל: זוג, יריעה לכל צד. דלת כפולה: זוג לפחות, יריעה לכל כנף.</p>
          {size?.w ? (
            <div class="panel-calc">
              <label class="calc-label">
                <span>רוחב המסילה (ס"מ)</span>
                <input
                  id={`${id}-rail`}
                  type="number"
                  inputMode="numeric"
                  min={40}
                  max={2000}
                  step={10}
                  placeholder="למשל 240"
                  value={rail}
                  onInput={(e) => setRail((e.currentTarget as HTMLInputElement).value)}
                />
              </label>
              <p class="calc-out" aria-live="polite">
                {need ? need.text : `כדי שהווילון ייראה מלא, רוחב היריעות יחד הוא פי ${FULLNESS} מהמסילה לפחות.`}
              </p>
              {need && onQty ? (
                <button type="button" class="link-btn" onClick={() => onQty(need.units)}>
                  לקבוע כמות {need.units}
                </button>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : kind === 'blind' ? (
        <p class="fit-hint">וילון גלילה: יחידה אחת לכל חלון. לדלת כפולה: שתי יחידות, אחת לכל כנף.</p>
      ) : fit ? (
        <p class="fit-hint">{fit}</p>
      ) : null}
      <details class="guide">
        <summary>{TITLE[kind]}</summary>
        {kind === 'curtain' ? (
          <ul class="guide-list">
            <li>
              <strong>רוחב:</strong> מודדים את המסילה או המוט, לא את החלון. רוחב כל היריעות יחד: פי {FULLNESS} עד 2 מהמסילה.
            </li>
            <li>
              <strong>אורך:</strong> מהווים או מהטבעות ועד 1–2 ס"מ מעל הרצפה. לווילון שנח על הרצפה מוסיפים 5–10 ס"מ.
            </li>
            <li>
              <strong>יריעות לחלון:</strong> חלון רגיל: זוג. חלון רחב (מעל 2.5 מ'): שני זוגות.
            </li>
            <li>
              <strong>דלת כפולה:</strong> זוג לפחות, יריעה לכל כנף, כדי שכל כנף תיפתח לבד. המסילה רחבה מהפתח ב-15–20 ס"מ מכל צד.
            </li>
            <li>
              <strong>וילון גלילה או יריעות?</strong> יריעות נאספות לצדדים ומתאימות לחלון גדול ולדלת. וילון גלילה נגלל למעלה, יחידה לכל חלון, ומתאים לחלון
              שמעליו שולחן או מיטה.
            </li>
          </ul>
        ) : kind === 'blind' ? (
          <ul class="guide-list">
            <li>
              <strong>בתוך המשקוף:</strong> רוחב הפתח פחות 1 ס"מ.
            </li>
            <li>
              <strong>מחוץ למשקוף:</strong> רוחב הפתח ועוד 5–10 ס"מ מכל צד.
            </li>
            <li>
              <strong>אורך:</strong> מהמתקן ועד אדן החלון, או 10 ס"מ מתחתיו.
            </li>
            <li>
              <strong>דלת כפולה:</strong> שתי יחידות, אחת לכל כנף. לדלת הזזה: יחידה רחבה אחת, או יריעות.
            </li>
          </ul>
        ) : kind === 'rug' ? (
          <>
            <p class="guide-p">השטיח רחב מהספה ב-15–20 ס"מ מכל צד, והרגליים הקדמיות של הספה והכורסאות עומדות עליו.</p>
            <table class="guide-table">
              <thead>
                <tr>
                  <th scope="col">פינת הישיבה</th>
                  <th scope="col">מידת השטיח (ס"מ)</th>
                </tr>
              </thead>
              <tbody>
                {RUG_ROWS.map((r, i) => {
                  const here = i === rugRow(size?.w ?? null, size?.h ?? null);
                  return (
                    <tr key={r.seat_he} class={here ? 'is-here' : undefined}>
                      <td>{r.seat_he}</td>
                      <td>
                        {r.size_he}
                        {here ? <span class="here-tag"> · המידה שבחרתם</span> : null}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            <p class="guide-p">שטיח עגול: מתחת לשולחן קפה עגול, בקוטר גדול מהשולחן ב-60 ס"מ לפחות.</p>
          </>
        ) : (
          <>
            <table class="guide-table">
              <thead>
                <tr>
                  <th scope="col">מיטה</th>
                  <th scope="col">מזרן (ס"מ)</th>
                  <th scope="col">שמיכה וציפה (ס"מ)</th>
                </tr>
              </thead>
              <tbody>
                {BED_ROWS.map((r, i) => {
                  const here = i === bedRow(size?.w ?? null, size?.h ?? null);
                  return (
                    <tr key={r.bed_he} class={here ? 'is-here' : undefined}>
                      <td>
                        {r.bed_he}
                        {here ? <span class="here-tag"> · המידה שבחרתם</span> : null}
                      </td>
                      <td>{r.mattress.join('×')}</td>
                      <td>{r.duvet_he}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            <p class="guide-p">סדין עם גומי: לפי מידת המזרן ועומקו, עד 30 ס"מ. ציפית רגילה: 50×70.</p>
          </>
        )}
      </details>
    </section>
  );
}
