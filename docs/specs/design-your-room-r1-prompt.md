# "עצב את החדר שלך" (FB134): הפרומפט ותמונת המדריך לפיילוט R1 — טיוטה 0.1

frontend-dev, 2026-12-23. המפרט: `docs/specs/design-your-room.md`. **לא הורץ, ולא נקרא שום מודל.** הטיוטה מחכה ל-master-designer (הנוסח) ולבעלים (3 תמונות, הסכמה וסכום).

## 1. מה נשלח למודל
| # | תמונה | מאיפה |
| --- | --- | --- |
| 1 | החדר: ה-JPEG שהדף מקטין (2048 בצד הארוך), בלי EXIF | `web/src/room-design/image.ts`, ‏`stripJpeg` בשרת |
| 2 | המדריך: אותה תמונה, ועליה תיבה ממוספרת לכל מוצר | סעיף 2 |
| 3 עד N+2 | צילום הסטודיו **שלנו** של כל מוצר, לפי סדר המספרים, 1024×1024 | רק צילום שעבר QA. תמונת ספק לא נכנסת (2026-12-02) |

עד 6 מוצרים בהדמיה. הטקסט באנגלית, כמו בכל העריכות שלנו.

## 2. תמונת המדריך
הצורות מגיעות מהקוד שכבר מצייר את תצוגת הגודל (`scale.ts`, ‏`frames.ts`), ולכן הגודל מחושב ולא מנוחש.
- **צבע אחד שלא קיים בבתים:** מגנטה `#FF00A8`. קו רצוף בעובי 0.3% מהצד הארוך, בלי מילוי.
- **עומד על הרצפה:** מלבן זקוף בגודל המוצר, ומרובע הבסיס שלו על הרצפה במילוי מגנטה 25%.
- **על הקיר:** המלבן במישור הקיר, בפרספקטיבה.
- **על שולחן:** מלבן שהתחתית שלו על גובה המשטח.
- **המספר:** לבן על עיגול מגנטה, מחוץ לתיבה, מעל הפינה השמאלית. אין טקסט אחר על התמונה: מודל נוטה להעתיק טקסט לתוצאה.
- **הגודל נכתב בפרומפט ולא על התמונה:** בס"מ, וגם באחוז מגובה התמונה. האחוז הוא מה שעבד לנו בגלגלים (`status/run-list-2026-12-23.json`).

## 3. הפרומפט הקבוע
הקוד ממלא רק את מה שבסוגריים מסולסלים. הטקסט החופשי של המשתמש לא נכנס לפרומפט, כי אין שדה כזה.

```
Image 1 is a photograph of a real room; it is the picture to edit. Keep its exact framing, camera and size: do not
zoom, crop, widen or re-frame it.
Image 2 is a guide drawn over the same photograph: each magenta outline shows where one product goes and exactly how
big it is there. The outlines, the numbers and the colour magenta never appear in the result.
Images 3 to {last} are our own studio photos of the products, in the order of the numbers.

Add these {n} products to image 1, one inside each outline, and nothing else:
{for each item}
{k}. {name_en}, from image {k+2}: {w} cm wide and {h} cm tall, {material}, {colour words} {hex}. {placement}. From its
   lowest to its highest point it fills its outline: about {pct_h}% of the height of image 1. Not larger, not smaller.
{end}

{placement} is one of:
 - floor:   "It stands on the floor, its base inside the filled magenta shape"
 - wall:    "It hangs flat on the wall, parallel to it, inside the outline"
 - surface: "It stands on the {table}, its bottom on the outline's lower edge"
 - hang:    "It hangs from the ceiling by its own cord, straight up from the outline's top"
 - lamp, added after any of them: "It is switched on, a warm {kelvin} K light, soft on what is right beside it"

Each product is the same object as in its studio photo: the same shape, proportions, colour, texture and number of
pieces. Lit by the room's own light, {light_side}, with a soft contact shadow where it touches, falling the same way as
the shadows already in the photograph. No glow, light rim or pale outline around a product.

Everything else in image 1 stays exactly as it is: the walls, the floor, the windows and the view, the doors, the
furniture, the things on it, the light and the noise of the photograph. Do not tidy, repaint, straighten or improve the
room. Where furniture stands in front of an outline, it stays in front and hides that part of the product.
No people, no animals, no text, no logo. No extra plant, flower, book, cushion, blanket, candle, vase, tray or lamp.
```

- **עציץ וסל נמכרים ריקים.** מוסיפים לשורה של המוצר: "Empty, as sold". אגרטל: "No branch in it".
- **ניסיון שני (אחד בלבד)** מוסיף משפט לפי מה שנכשל: `Item {k} was {ratio}x its size` או `The {thing} changed`.

## 4. ניתוח התמונה (מודל ראייה)
התשובה היא JSON אחד לפי `RoomAnalysisSchema` (`shared/src/room-design/schema.ts`), או כישלון. בפיילוט מודדים רק אם הוא חוסך צעדים: האם קצות הספה וקו הקיר שהוא מציע קרובים לסימון ביד. **הקוד מחשב את הגודל בכל מקרה.**

## 5. אחרי התמונה, בקוד
1. **רישום** אל המקור. הזזה של יותר מ-3 פיקסלים ב-2K, או שינוי מסגור: נכשל.
2. **הדבקה חזרה:** מהתוצאה לוקחים רק את התיבות, עם שוליים של 6% לצל ולאור ועם שפה רכה. כל השאר הוא התמונה המקורית, פיקסל בפיקסל. כך "החדר לא השתנה" הוא תכונה של השיטה. זה חשוב במיוחד ל-Seedream, שמצייר את כל הפריים מחדש.
3. **השער:**
   - מחוץ לתיבות, לפני ההדבקה: ΔE00 חציוני עד 2.
   - גודל כל מוצר: עד ±15% מהתיבה שלו.
   - אין מגנטה בתוצאה.

## 6. הפיילוט
**3 חדרים × 2 סגנונות × 2 מודלים = 12 הדמיות,** באותן תמונות, אותם מוצרים ואותם מדריכים.
- **התמונות:** מהבעלים, שלושה חדרים אמיתיים: סלון עם ספה, פינת אוכל או חדר עבודה, וחדר קשה (חשוך, צפוף, או קיר בזווית). אנכי ואופקי. בלי אנשים, ובלי דברים שלא רוצים לשלוח.
- **אמת למדידה:** בכל חדר הבעלים מודד 3 רוחבים: אחד לסימון, ושניים לבדיקה (דלת, שולחן, תמונה או ארון). שני האחרונים לא נכנסים לחישוב.
- **הסגנונות:** אחד בהיר ואחד כהה או צבעוני, 4–6 מוצרים בכל אחד, מ-`pickProducts`.

| מה מודדים | איך | סף קבלה |
| --- | --- | --- |
| קנה המידה (לפני המודל) | שני הרוחבים שלא סומנו, מול החישוב | עד ±10% בכל אחד. בסימולציה: טעות חציונית 2%, ו-9 מתוך 10 עד 5.4% |
| גודל המוצרים בתמונה | גובה ורוחב מול התיבה | 85% מהמוצרים עד ±15% |
| החדר לא השתנה | ΔE00 מחוץ לתיבות, והזזה, לפני ההדבקה | ΔE00 חציוני עד 2, הזזה עד 3 פיקסלים |
| נאמנות למוצר | master-designer מול צילום הסטודיו: צורה, גוון, מספר יחידות | 85% מהמוצרים עוברים, ואין מוצר שהומצא |
| "מודבק" | מגע ברצפה, כיוון הצל, הסתרה מאחורי רהיט | ציון 4 מתוך 5 לפחות ב-9 מתוך 12 |
| זמן ועלות | שעון ויומן לכל קריאה | עד 60 שניות להדמיה |

**המודל שנבחר:** זה שעובר את כל הספים ביותר הדמיות. בשוויון, הזול. **אם אף אחד לא עובר:** מנסים את דרך הגלגלים, עריכת חיתוך לכל מוצר בנפרד (עלות פי מספר המוצרים), לפני שמוותרים.

## 7. עלות (לפי `measured` ב-`status/run-list-2026-12-23.json`)
| מודל | לקריאה, עם 8 תמונות קלט | 6 הדמיות ראשונות | עם חזרות (×1.28) | הכי יקר, 2 ניסיונות לכל אחת |
| --- | --- | --- | --- | --- |
| Gemini, עריכה 2K | ‎$0.106 (0.101 ועוד הקלט, לפי הנוסחה) | ‎$0.64 | ‎$0.81 | ‎$1.27 |
| Seedream 2K | ‎$0.111 (0.09 ועוד 0.003 לכל תמונה נוספת) | ‎$0.67 | ‎$0.85 | ‎$1.33 |
| **יחד** | | **‎$1.30** | **‎$1.67** | **‎$2.60** |

- הניתוח (3 חדרים, פעמיים) לא נמדד אצלנו. שומרים לו ‎$0.12.
- **התקרה המבוקשת: ‎$3.** המקדם 1.28 נמדד על עריכות של מוצר אחד בחדר שלנו. הדמיה של 4–6 מוצרים בבת אחת לא נמדדה, ויכולה להיכשל יותר.

## 8. מה צריך מהבעלים
1. אישור סכום: עד ‎$3.
2. שלוש תמונות של חדרים, ושלושה רוחבים מדודים בכל אחד.
3. הסכמה שהתמונות יישלחו ל-Google ול-BytePlus לצורך הפיילוט. הן נשמרות רק ב-scratch, לא בריפו, ונמחקות בסוף.
