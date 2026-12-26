/** The words of "עצב את החדר שלך", in one place (MOCK60; FB138: as few as there can be, twelve on a screen beside the names
 *  of things). Nothing here promises what is not there. */
import type { DiagnoseView } from '@hd/shared/room-design/api';
import type { PhotoFault } from '@hd/shared/room-design/photo-check';
import { factsOf } from '@hd/shared/room-design/place';
import type { Mount, RefKind, RoomStyle, SizeCm } from '@hd/shared/room-design/types';
import type { PublicProduct } from '@hd/shared';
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
/** what the server's look at the photo stopped on, and the one thing to do (spec §3 "כשנעצרים") */
export const STOP_HE: Record<NonNullable<DiagnoseView['stop']>, { title: string; say?: string }> = {
  people: { title: 'יש אדם בתמונה', say: 'מצלמים שוב, בלי אנשים.' },
  not_a_room: { title: 'לא מצאנו חדר', say: 'מצלמים את הסלון, מרחוק.' },
  dark: { title: 'חשוך מדי', say: 'מדליקים אור ומצלמים שוב.' },
  blurred: { title: 'התמונה מטושטשת', say: 'מייצבים ומצלמים שוב.' },
  too_close: { title: 'קרוב מדי', say: 'צעד אחד אחורה, שיראו רצפה.' },
  room: { title: 'בינתיים מעצבים סלון', say: 'מצלמים את הסלון.' },
  empty: { title: 'לא מצאנו מה להוסיף', say: 'מצלמים את הסלון מזווית רחבה.' },
};

/**
 * The one sentence before the photo is sent (docs/specs/design-your-room.md §9). A change of these words, or of who gets
 * the photo (ROOM_DESIGN_RENDERER=seedream sends it to BytePlus too), is a new CONSENT_VERSION (@hd/shared room-design/api).
 */
export const CONSENT_HE = 'התמונה נשלחת ל-Google לעיבוד ב-AI, ולא נשמרת אצלנו.';
/** behind the "?" beside it: only what §9 states as done */
export const ABOUT_HE = [
  'מה נשלח: התמונה, בלי המיקום ובלי סוג המכשיר.',
  'למה: כדי לזהות מה יש בחדר ולהכין את ההדמיה. לא לשיווק ולא לאימון שלנו.',
  'אצלנו: התמונה לא נשמרת. רשימת החפצים נמחקת בסוף ההדמיה, ורישום בלי תוכן אחרי יום.',
  'אצל Google: אנחנו מבקשים בכל שליחה לא לשמור.',
] as const;

/** the stages of a picture, by what the server really does (§12.1) */
export const STAGE_HE = { clean: 'מפנים את הישן', place: 'מושיבים את המוצרים', check: 'בודקים את התמונה' } as const;
export const SLOW_HE = 'זה לוקח יותר מהרגיל';
/** the words on a picture that is not the visitor's own, or is no design yet */
export const EXAMPLE_HE = 'דוגמה: החדר שלנו';
export const TEST_HE = 'בדיקה: התמונה לא שונתה';

export const cm = (n: number): string => String(Math.round(n * 10) / 10);
/** a product's size in a line: "רוחב 37, גובה 158 ס״מ", or its two sides when it lies */
export const sizeHe = (p: { mount: Mount; size: SizeCm }): string =>
  p.mount === 'textile'
    ? `${cm(p.size.w)} × ${cm(p.size.d ?? 0)} ס״מ`
    : p.size.h
      ? `רוחב ${cm(p.size.w)}, גובה ${cm(p.size.h)} ס״מ`
      : `רוחב ${cm(p.size.w)} ס״מ`;

export const sizeOfProduct = (p: PublicProduct): string | null => {
  const f = factsOf(p);
  return 'why' in f ? null : sizeHe({ mount: f.kind.mount, size: f.size });
};
export const pieces = (n: number): string => (n === 1 ? 'מוצר אחד' : `${n} מוצרים`);
