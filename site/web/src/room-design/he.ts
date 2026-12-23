/** FB134 and FB137: the page's words, in one place, and no promise of what is not there yet. MOCK50 (FB138): twelve words
 *  on a screen at most (e2e/design-your-room.spec.ts counts them); what needs more is behind the "?". */
import type { Check } from '@hd/shared/room-design/crosscheck';
import type { PhotoFault } from '@hd/shared/room-design/photo-check';
import type { Note } from '@hd/shared/room-design/pick';
import type { Mount, ObjectKind, RefKind, RoomStyle, SizeCm } from '@hd/shared/room-design/types';
import type { PhotoIssue } from './image';
import type { CameraIssue } from './Camera';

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
/** what is measured, as the page asks for it: "כמה רחבה הספה?" */
export const REF_HE: Record<RefKind, { name: string; the: string; ask: string }> = {
  sofa: { name: 'ספה', the: 'הספה', ask: 'כמה רחבה הספה?' },
  table: { name: 'שולחן', the: 'השולחן', ask: 'כמה רחב השולחן?' },
  wall: { name: 'קיר', the: 'הקיר', ask: 'כמה רחב הקיר?' },
  door: { name: 'דלת', the: 'הדלת', ask: 'כמה רחבה הדלת?' },
  bed: { name: 'מיטה', the: 'המיטה', ask: 'כמה רחבה המיטה?' },
  tile: { name: 'אריח', the: 'האריח', ask: 'כמה רחב האריח?' },
};

export const PHOTO_ISSUE_HE: Record<PhotoIssue, string> = {
  heic: 'הדפדפן לא פותח HEIC. שומרים כ-JPG ומנסים שוב.',
  type: 'זו לא תמונה. מתאימים JPG, ‏PNG ו-WebP.',
  size: 'התמונה גדולה מ-30MB.',
  small: 'התמונה קטנה מדי. צריך 640 פיקסלים לפחות.',
  broken: 'התמונה לא נפתחה. מנסים אחרת.',
};
/** spec §4: a photo that cannot work is stopped with one clear thing to do */
export const FAULT_HE: Record<PhotoFault, { title: string; fix: string }> = {
  dark: { title: 'חשוך מדי', fix: 'מדליקים אור ומצלמים שוב' },
  blurry: { title: 'התמונה מטושטשת', fix: 'מייצבים ומצלמים שוב' },
};
export const CAMERA_ISSUE_HE: Record<CameraIssue, string> = {
  denied: 'אין הרשאה למצלמה. אפשר להעלות תמונה.',
  none: 'לא נמצאה מצלמה. אפשר להעלות תמונה.',
  busy: 'המצלמה תפוסה. אפשר להעלות תמונה.',
};
/** behind the "?" of the first screen: the privacy, how to photograph, and what is not there yet */
export const ABOUT_HE = [
  'התמונה נפתחת רק בדף הזה. היא לא נשלחת ולא נשמרת, ונמחקת כשסוגרים אותו.',
  'מצלמים ביום, מרחוק וישר, כך שרואים גם קיר וגם רצפה. לא צריך לסדר. בלי אנשים בתמונה.',
  'בניסוי: רואים מוצרים מהחנות בגודל אמיתי בחדר שלכם. ההדמיה עצמה תגיע בהמשך.',
] as const;

export const cm = (n: number): string => String(Math.round(n * 10) / 10);
const metres = (n: number): string => (Math.round(n / 10) / 10).toFixed(1).replace(/\.0$/, '');
/** a product's size in a line: "רוחב 37, גובה 158 ס״מ", or its two sides when it lies */
export const sizeHe = (p: { mount: Mount; size: SizeCm }): string =>
  p.mount === 'textile'
    ? `${cm(p.size.w)} × ${cm(p.size.d ?? 0)} ס״מ`
    : p.size.h
      ? `רוחב ${cm(p.size.w)}, גובה ${cm(p.size.h)} ס״מ`
      : `רוחב ${cm(p.size.w)} ס״מ`;

/** why a line of the plan has no frame on the photo, or what is unusual about it (the review §3.7: only then) */
export const NOTE_HE: Record<Note, string> = {
  no_table: 'לא סומן שולחן בתמונה, ולכן בלי מסגרת.',
  no_seat: 'לא סומנה ספה בתמונה, ולכן בלי מסגרת.',
  taken: 'שני הצדדים תפוסים, ולכן ברשימה בלבד.',
  needs_art: 'מנורת קיר נתלית בזוג, משני צדי תמונה. בלי תמונה היא ברשימה בלבד.',
  lies: 'מונח על הרהיט, ולכן בלי מסגרת.',
  no_size_yet: 'בלי מידה אין מסגרת.',
};
/** spec §5.3: the room's own sizes do not agree with the width: the one number that says it ("תקרה מעל 3.4 מ׳?") */
export function doubtHe(c: Check): string {
  const m = `${metres(c.implied_cm)} מ׳`;
  switch (c.kind) {
    case 'door':
      return `דלת בגובה ${m}?`;
    case 'ceiling':
      return `תקרה בגובה ${m}?`;
    case 'ceiling_min':
      return `תקרה מעל ${m}?`;
    case 'tile':
      return `אריח של ${Math.round(c.implied_cm)} ס״מ?`;
    case 'socket':
      return `שקע בגובה ${Math.round(c.implied_cm)} ס״מ?`;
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
