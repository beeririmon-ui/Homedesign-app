/** FB134 and FB137: the page's words, in one place. Short, no promise of what is not there yet. */
import type { Check } from '@hd/shared/room-design/crosscheck';
import type { PhotoFault } from '@hd/shared/room-design/photo-check';
import type { Note, Unmet } from '@hd/shared/room-design/pick';
import { rugFor } from '@hd/shared/room-design/place';
import type { RowNote } from '@hd/shared/room-design/questionnaire';
import type { CameraFrom } from '@hd/shared/room-design/scale';
import type { Action, Budget, Mount, ObjectKind, RefKind, RoomStyle, RoomType, SizeCm } from '@hd/shared/room-design/types';
import type { PhotoIssue } from './image';
import type { CameraIssue } from './Camera';

export const ROOM_HE: Record<RoomType, string> = {
  living: 'סלון',
  dining: 'פינת אוכל',
  bedroom: 'חדר שינה',
  kids: 'חדר ילדים',
  work: 'חדר עבודה',
  entrance: 'כניסה',
};
export const STYLE_HE: Record<RoomStyle, string> = {
  nordic: 'נורדי',
  'warm-modern': 'מודרני חם',
  japandi: "ג'אפנדי",
  'modern-country': 'כפרי מודרני',
  boho: 'בוהו',
  mediterranean: 'ים תיכוני',
};
export const OBJECT_HE: Record<ObjectKind, string> = {
  sofa: 'ספה',
  armchair: 'כורסה',
  table: 'שולחן',
  bed: 'מיטה',
  shelf: 'מדף או ארון',
  tv: 'טלוויזיה',
  rug: 'שטיח',
  curtain: 'וילון',
  'floor-lamp': 'מנורה עומדת',
  'table-lamp': 'מנורת שולחן',
  'ceiling-light': 'מנורת תקרה',
  'wall-light': 'מנורת קיר',
  art: 'תמונה',
  cushions: 'כריות',
  throw: 'שמיכה',
  planter: 'עציץ',
  vase: 'אגרטל',
  bowl: 'קערה',
  candles: 'נרות',
  basket: 'סל',
  small: 'חפצים קטנים',
};
/** the kinds the visitor picks from when they point at a thing, the ones we can do something about first */
export const TAP_KINDS: readonly ObjectKind[] = [
  'cushions',
  'throw',
  'art',
  'floor-lamp',
  'ceiling-light',
  'wall-light',
  'vase',
  'planter',
  'basket',
  'small',
  'sofa',
  'table',
  'armchair',
  'bed',
  'rug',
  'curtain',
  'shelf',
  'tv',
];
export const ACTION_HE: Record<Action, string> = { keep: 'להשאיר', replace: 'להחליף', remove: 'להוריד' };
export const BUDGET_HE: Record<Budget, string> = { b500: 'עד ₪500', b1500: 'עד ₪1,500' };

export const REF_HE: Record<RefKind, { name: string; the: string; ask: string; where: string; note: string }> = {
  sofa: {
    name: 'ספה',
    the: 'הספה',
    ask: 'מה רוחב הספה?',
    where: 'שני הקצוות על הרצפה, מתחת לשתי הפינות הקדמיות של הספה.',
    note: 'מקצה לקצה, כולל הידיות.',
  },
  table: {
    name: 'שולחן',
    the: 'השולחן',
    ask: 'מה רוחב השולחן?',
    where: 'שני הקצוות על הרצפה, ליד שתי הרגליים הקדמיות של השולחן.',
    note: 'הצד שפונה למצלמה, מקצה לקצה.',
  },
  wall: {
    name: 'קיר',
    the: 'הקיר',
    ask: 'מה רוחב הקיר?',
    where: 'שני הקצוות בשתי הפינות של הקיר, במקום שבו הוא פוגש את הרצפה.',
    note: 'מפינה לפינה. אפשר גם רק חלק מהקיר, אם מסמנים בדיוק אותו.',
  },
  door: { name: 'דלת', the: 'הדלת', ask: 'מה רוחב הדלת?', where: 'שני הקצוות על הרצפה, בשני צדי פתח הדלת.', note: 'רק הפתח, בלי המשקוף. ברוב הבתים: 80 ס״מ.' },
  bed: { name: 'מיטה', the: 'המיטה', ask: 'מה רוחב המיטה?', where: 'שני הקצוות על הרצפה, מתחת לשתי הפינות של קצה המיטה.', note: 'רוחב המזרן.' },
  tile: { name: 'אריח', the: 'האריח', ask: 'מה רוחב האריח?', where: 'שני הקצוות על שתי פינות סמוכות של אריח אחד ברצפה.', note: 'צלע אחת של אריח אחד.' },
};
export const FROM_HE: Record<CameraFrom, string> = { chest: 'בעמידה, בגובה החזה', eyes: 'בעמידה, בגובה העיניים', seated: 'בישיבה או בכריעה' };

export const PHOTO_ISSUE_HE: Record<PhotoIssue, string> = {
  heic: 'זו תמונת HEIC, והדפדפן הזה לא פותח אותה. שומרים אותה כ-JPG (או מצלמים מסך שלה), ומעלים שוב.',
  type: 'הקובץ הזה לא תמונה שאפשר לפתוח כאן. מתאימים: JPG, ‏PNG ו-WebP.',
  size: 'הקובץ גדול מ-30MB. בוחרים תמונה קטנה יותר.',
  small: 'התמונה קטנה מדי, ולא רואים בה מספיק כדי למדוד. צריך לפחות 640 פיקסלים בצד הארוך.',
  broken: 'לא הצלחנו לפתוח את התמונה. ייתכן שהקובץ פגום. מנסים תמונה אחרת.',
};
/** spec §4: a photo that cannot work is stopped with one clear thing to do */
export const FAULT_HE: Record<PhotoFault, { title: string; fix: string }> = {
  dark: { title: 'התמונה חשוכה מדי', fix: 'מדליקים אור או פותחים תריס, ומצלמים שוב.' },
  blurry: { title: 'התמונה לא חדה', fix: 'מחזיקים את הטלפון יציב, נוגעים במסך כדי למקד, ומצלמים שוב.' },
};
export const CAMERA_ISSUE_HE: Record<CameraIssue, string> = {
  denied: 'אין לדף הרשאה למצלמה. אפשר לאשר אותה בהגדרות הדפדפן, או פשוט להעלות תמונה.',
  none: 'לא נמצאה מצלמה במכשיר הזה. מעלים תמונה במקום.',
  busy: 'המצלמה תפוסה באפליקציה אחרת. סוגרים אותה ומנסים שוב, או מעלים תמונה.',
};

export const cm = (n: number): string => String(Math.round(n * 10) / 10);
const metres = (n: number): string => (Math.round(n / 10) / 10).toFixed(1).replace(/\.0$/, '');
/** a product's size in a line: "רוחב 37, גובה 158 ס״מ", or its two sides when it lies */
export const sizeHe = (p: { mount: Mount; size: SizeCm }): string =>
  p.mount === 'textile'
    ? `${cm(p.size.w)} × ${cm(p.size.d ?? 0)} ס״מ`
    : p.size.h
      ? `רוחב ${cm(p.size.w)}, גובה ${cm(p.size.h)} ס״מ`
      : `רוחב ${cm(p.size.w)} ס״מ`;

/** a row's small line, when there is something to say (the designer's lines for furniture, a rug and a curtain) */
export function rowNoteHe(note: RowNote | null, o: { sofa_cm: number | null; sample: boolean }): string | null {
  switch (note) {
    case 'furniture':
      return 'רהיטים יצטרפו כשיהיו בחנות.';
    case 'rug': {
      const r = o.sofa_cm ? rugFor(o.sofa_cm) : null;
      return `שטיחים עוד לא נמכרים אצלנו.${r && o.sofa_cm ? ` לספה של ${cm(o.sofa_cm)} ס״מ כדאי ${r.d}×${r.w}.` : ''}`;
    }
    case 'curtain':
      return 'וילונות יש בחנות, אבל הדף עוד לא יודע למדוד חלון.';
    case 'no_product':
      return o.sample ? 'בחדר הדוגמה אין לזה חלופה.' : 'אין לנו עדיין מוצר כזה בסגנון הזה.';
    case 'unsure':
      return 'לא בטוחים מה זה, ולכן נשאר.';
    case 'full':
      return 'עד 6 מוצרים בהדמיה אחת.';
    default:
      return null;
  }
}
/** why a line of the plan has no frame on the photo, or what is unusual about it (the review §3.7: only then) */
export const NOTE_HE: Record<Note, string> = {
  no_table: 'לא סומן שולחן בתמונה, ולכן בלי מסגרת.',
  no_seat: 'לא סומנה ספה בתמונה, ולכן בלי מסגרת.',
  taken: 'שני הצדדים תפוסים, ולכן ברשימה בלבד.',
  needs_art: 'מנורת קיר נתלית בזוג, משני צדי תמונה. בלי תמונה היא ברשימה בלבד.',
  lies: 'מונח על הרהיט, ולכן בלי מסגרת.',
  no_size_yet: 'בלי מידה אין מסגרת.',
};
export const UNMET_HE: Record<Unmet['why'], string> = {
  none: 'אין לנו עדיין מוצר מתאים בסגנון הזה.',
  no_fit: 'לא מצאנו מוצר שנכנס במקום הזה.',
  budget: 'לא נכנס בתקציב שבחרתם.',
  cap: 'עד 6 מוצרים בהדמיה אחת.',
};
/** spec §5.3: the one question, with the number ("לפי המידה יצא שהתקרה בגובה 3.4 מ'. זה נכון?") */
export function doubtHe(c: Check): string {
  const m = `${metres(c.implied_cm)} מ׳`;
  switch (c.kind) {
    case 'door':
      return `לפי המידה יצא שהדלת בגובה ${m}. זה נכון?`;
    case 'ceiling':
      return `לפי המידה יצא שהתקרה בגובה ${m}. זה נכון?`;
    case 'ceiling_min':
      return `לפי המידה יצא שהתקרה גבוהה מ-${m}. זה נכון?`;
    case 'tile':
      return `לפי המידה יצא שהאריחים ברוחב ${Math.round(c.implied_cm)} ס״מ. זה נכון?`;
    case 'socket':
      return `לפי המידה יצא שהשקע בגובה ${Math.round(c.implied_cm)} ס״מ מהרצפה. זה נכון?`;
  }
}
export const pieces = (n: number): string => (n === 1 ? 'מוצר אחד' : `${n} מוצרים`);

/**
 * The words that several SKUs of one product share ("הדפס 1 בודד, 50×70 ס״מ, בלי מסגרת" and its second and third:
 * "50×70 ס״מ, בלי מסגרת"): what a line of three different prints says of all of them.
 */
export function sharedHe(labels: readonly (string | null)[]): string | null {
  const parts = labels.map((l) => (l ?? '').split(/,\s*/).filter(Boolean));
  const first = parts[0] ?? [];
  const same = first.filter((x) => parts.every((p) => p.includes(x)));
  return same.length ? same.join(', ') : null;
}
