/** FB134, R0: the page's words, in one place. Short, no promise of what is not there yet. */
import type { CameraFrom } from '@hd/shared/room-design/scale';
import type { RefKind, RoomStyle, RoomType } from '@hd/shared/room-design/types';
import type { Pick1, Why } from '@hd/shared/room-design/pick';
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
export const REF_HE: Record<RefKind, { name: string; the: string; ask: string; where: string; note: string }> = {
  sofa: {
    name: 'ספה',
    the: 'הספה',
    ask: 'מה רוחב הספה?',
    where: 'גוררים את שני הקצוות לרצפה, מתחת לשתי הפינות הקדמיות של הספה.',
    note: 'מקצה לקצה, כולל הידיות.',
  },
  table: {
    name: 'שולחן',
    the: 'השולחן',
    ask: 'מה רוחב השולחן?',
    where: 'גוררים את שני הקצוות לרצפה, ליד שתי הרגליים הקדמיות של השולחן.',
    note: 'הצד שפונה למצלמה, מקצה לקצה.',
  },
  wall: {
    name: 'קיר',
    the: 'הקיר',
    ask: 'מה רוחב הקיר?',
    where: 'גוררים את שני הקצוות לשתי הפינות של הקיר, במקום שבו הוא פוגש את הרצפה.',
    note: 'מפינה לפינה. אפשר גם רק חלק מהקיר, אם מסמנים בדיוק אותו.',
  },
  door: { name: 'דלת', the: 'הדלת', ask: 'מה רוחב הדלת?', where: 'גוררים את שני הקצוות לרצפה, בשני צדי פתח הדלת.', note: 'רק הפתח, בלי המשקוף.' },
};
export const FROM_HE: Record<CameraFrom, string> = { chest: 'בעמידה, בגובה החזה', eyes: 'בעמידה, בגובה העיניים', seated: 'בישיבה או בכריעה' };

export const PHOTO_ISSUE_HE: Record<PhotoIssue, string> = {
  heic: 'זו תמונת HEIC, והדפדפן הזה לא פותח אותה. שומרים אותה כ-JPG (או מצלמים מסך שלה), ומעלים שוב.',
  type: 'הקובץ הזה לא תמונה שאפשר לפתוח כאן. מתאימים: JPG, ‏PNG ו-WebP.',
  size: 'הקובץ גדול מ-30MB. בוחרים תמונה קטנה יותר.',
  small: 'התמונה קטנה מדי, ולא רואים בה מספיק כדי למדוד. צריך לפחות 640 פיקסלים בצד הארוך.',
  broken: 'לא הצלחנו לפתוח את התמונה. ייתכן שהקובץ פגום. מנסים תמונה אחרת.',
};
export const CAMERA_ISSUE_HE: Record<CameraIssue, string> = {
  denied: 'אין לדף הרשאה למצלמה. אפשר לאשר אותה בהגדרות הדפדפן, או פשוט להעלות תמונה.',
  none: 'לא נמצאה מצלמה במכשיר הזה. מעלים תמונה במקום.',
  busy: 'המצלמה תפוסה באפליקציה אחרת. סוגרים אותה ומנסים שוב, או מעלים תמונה.',
};

export const cm = (n: number): string => String(Math.round(n * 10) / 10);
/** a product's size in a line: "37 × 158 ס״מ", or its two sides when it lies */
export const sizeHe = (p: Pick<Pick1, 'mount' | 'size'>): string =>
  p.mount === 'textile'
    ? `${cm(p.size.w)} × ${cm(p.size.d ?? 0)} ס״מ`
    : p.size.h
      ? `רוחב ${cm(p.size.w)}, גובה ${cm(p.size.h)} ס״מ`
      : `רוחב ${cm(p.size.w)} ס״מ`;

/** why a product was chosen, in one short sentence each */
export function whyHe(w: Why, p: Pick<Pick1, 'mount' | 'size'>, style: RoomStyle, ref: { kind: RefKind; width: number } | null): string {
  switch (w.code) {
    case 'style':
      return `מהסגנון שבחרתם, ${STYLE_HE[w.style]}.`;
    case 'near_style':
      return `אין לנו עדיין מוצר כזה בסגנון ${STYLE_HE[style]}. זה מסגנון קרוב, ${STYLE_HE[w.style]}.`;
    case 'beside':
      return `יש לו מקום בצד: רואים שם כ-${w.space_cm} ס״מ של קיר.`;
    case 'over_sofa':
      return w.share < 0.5
        ? `תופס ${Math.round(w.share * 100)}% מרוחב הספה. מעל ספה מומלץ למלא עד שלושה רבעים, למשל בכמה תמונות יחד.`
        : `תופס ${Math.round(w.share * 100)}% מרוחב הספה, עד שלושת הרבעים המומלצים.`;
    case 'on_wall':
      return `נכנס בקיר: רואים שם כ-${w.space_cm} ס״מ.`;
    case 'on_table':
      return `בגודל שמתאים ל${ref ? REF_HE[ref.kind].name : 'שולחן'} ברוחב ${w.space_cm} ס״מ.`;
    case 'no_mark':
      return p.mount === 'textile' ? 'מונח על הרהיט, ולכן בלי מסגרת בתמונה.' : 'לא סומן שולחן בתמונה, ולכן בלי מסגרת.';
    case 'room':
      return 'מתאים לחדר שבחרתם.';
  }
}
