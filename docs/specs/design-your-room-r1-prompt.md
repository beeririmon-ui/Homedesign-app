# "עצב את החדר שלך" (FB134): הפרומפט ותמונת המדריך לפיילוט R1 — גרסה 0.2

frontend-dev, 2026-12-23 (0.1). תוקן על ידי master-designer, 2026-12-23 (0.2); רשימת השינויים ב-`status/design-review-dyr-2026-12-23.md`. המפרט: `docs/specs/design-your-room.md`. **לא הורץ, ולא נקרא שום מודל.** הנוסח מוכן. מחכים לבעלים: 3 תמונות, הסכמה וסכום.

## 1. מה נשלח למודל
| # | תמונה | מאיפה |
| --- | --- | --- |
| 1 | החדר: ה-JPEG שהדף מקטין (2048 בצד הארוך), בלי EXIF | `web/src/room-design/image.ts`, ‏`stripJpeg` בשרת |
| 2 | המדריך: אותה תמונה, ועליה תיבה ממוספרת לכל מוצר | סעיף 2 |
| 3 והלאה | צילום הסטודיו **שלנו** של כל מוצר, 1024×1024. כל שורה בפרומפט אומרת מה מספר התמונה שלה (`{img}`) | רק צילום שעבר QA. תמונת ספק לא נכנסת (2026-12-02) |

- עד 6 מוצרים בהדמיה, ומתוכם עד 3 על הרצפה וקבוצה אחת על הקיר. הטקסט באנגלית, כמו בכל העריכות שלנו.
- **הדפס לא נשלח למודל.** המודל מצייר מסגרת דקה עם דף ריק, והקוד מכניס את ההדפס (סעיף 5.5). מודל מצייר ציור מחדש, וזה כבר לא ההדפס שנמכר.
- **הצבע בפרומפט מגיע מה-SKU שנמכר** (מדידה בצילום הסטודיו שלו), ולא משם המוצר או מהכרטיס. יש שמות שבהם הצבע שגוי: שמיכה בגוון פקאן שנקראת "לבן שנהב", כחול שנקרא "פחם".
- **עציץ לא נכנס לפיילוט.** ריק הוא נראה שכוח, ועם צמח מודדים אותו אחרת.

## 2. תמונת המדריך
הצורות מגיעות מהקוד שכבר מצייר את תצוגת הגודל (`scale.ts`, ‏`frames.ts`), ולכן הגודל מחושב ולא מנוחש.
- **צבע אחד שלא קיים בבתים:** מגנטה `#FF00A8`. קו רצוף בעובי 0.3% מהצד הארוך, בלי מילוי.
- **עומד על הרצפה:** מלבן זקוף בגודל המוצר, ומרובע הבסיס שלו על הרצפה במילוי מגנטה 25%.
- **על הקיר:** המלבן במישור הקיר, בפרספקטיבה.
- **על שולחן:** מלבן שהתחתית שלו על גובה המשטח.
- **על הספה (חדש, היום אין לטקסטיל מקום בקוד):** מחושב מהקו שסומן מתחת לספה.
  - כרית: מלבן במידת הכרית, 20 ס"מ מקצה הספה, 55 ס"מ פנימה מהחזית, מגובה 45 ס"מ. שתיים, אחת בכל קצה.
  - שמיכה: מלבן על חזית הספה בקצה אחד, ברוחב שליש מהצלע הקצרה (כ-50 ס"מ), מגובה 12 עד 60 ס"מ.
- **המספר:** לבן על עיגול מגנטה, מחוץ לתיבה, מעל הפינה השמאלית. אין טקסט אחר על התמונה: מודל נוטה להעתיק טקסט לתוצאה.
- **הגודל נכתב בפרומפט ולא על התמונה:** בס"מ, וגם באחוז מגובה התמונה. האחוז הוא מה שעבד לנו בגלגלים (`status/run-list-2026-12-23.json`).

**מקום פנוי בלבד.** לפני שמציירים תיבה בודקים מה כבר עומד שם. בפיילוט בעין, אחר כך לפי `furniture` בניתוח. מקום תפוס = רהיט או חפץ מכסים יותר מ-10% מהבסיס, או יותר מרבע מהחזית. תפוס: זזים לצד השני, ואם גם הוא תפוס, המוצר נשאר ברשימה בלי תיבה. **פחות מ-3 מקומות פנויים: לא שולחים,** והדף אומר "החדר מלא, ולא מצאנו מקום פנוי להדמיה".

## 3. הפרומפט הקבוע
הקוד ממלא רק את מה שבסוגריים מסולסלים. הטקסט החופשי של המשתמש לא נכנס לפרומפט, כי אין שדה כזה.

```
Image 1 is a photograph of a real room, taken with a phone. It is the picture to edit. Keep its exact framing, camera,
perspective and size: do not zoom, crop, widen or re-frame it.
Image 2 is a guide drawn over the same photograph: each magenta outline shows where one product goes and exactly how big
it is there. The outlines, the numbers and the colour magenta are instructions and never appear in the result.
Images 3 to {last} are our own studio photos of the products. Take only the product itself from them: not the cream
backdrop, not the studio light, not the studio shadow and not the studio angle.

Add these {n} things to image 1, one inside each outline, and nothing else:
{for each item}
{k}. {name_en}, {source}: {size}, {material}, {colour words} {hex}, {units}. {placement}. From its lowest to its highest
   point it is {pct_h}% of the height of image 1 and it ends at its outline. If in doubt, smaller, never larger. {extra}
{end}

THE PRODUCTS. Each one is the same object as in its studio photo: the same silhouette, proportions, colour, surface, parts
and number of pieces. It is turned to the perspective of the room and seen from the camera of image 1, its upright lines
upright.

THE LIGHT. Only the light that is already in image 1. {light_line} Where sunlight already falls on that place, it falls on
the product too. A product is no brighter than the brightest thing near it in the photograph and no darker than the
darkest, with the same white balance, the same softness and the same grain as the things beside it. Where it touches the
floor, the wall or the furniture there is a thin dark line of contact, and from it a soft shadow that fades out within a
third of the product's height. No glow, light rim, pale outline or cut-out edge around a product.

THE ROOM. Everything else in image 1 stays exactly as it is, also what is not pretty: the walls and the marks on them,
sockets, cables, the floor, the windows and the view, curtains, rugs, doors, all the furniture and everything that lies on
it or on the floor. Do not tidy, clean, repaint, straighten, brighten or improve the room. Nothing is moved or removed to
make space. Where something in the room stands in front of an outline, it stays in front and hides that part of the
product.
{room_lines}
No people, no animals, no text, no logo. No plant, flower, book, cushion, blanket, candle, vase, tray, lamp, rug, curtain
or picture other than the things listed above. The result shows exactly {pieces} new objects.
```

**`{source}`:** ‏`from image {img}`. להדפס: `no reference image`.
**`{size}`:** ‏`{w} cm wide, {d} cm deep and {h} cm tall`. לטקסטיל: שתי הצלעות.
**`{pieces}`:** סך היחידות של כל השורות (זוג = 2, שלושה הדפסים = 3). נר בפמוט לא נספר.
**`{frame}`:** ‏`walnut` במודרני החם ובכפרי, `black` בנורדי וביפני, `light oak` בבוהו ובים-תיכוני.

**`{placement}`, אחד מאלה:**
| סוג | הנוסח |
| --- | --- |
| floor | `It stands on the floor, its base inside the filled magenta shape` |
| wall | `It hangs flat on the wall, parallel to it, inside the outline` |
| surface | `It stands on the {table}, its bottom on the outline's lower edge` |
| hang | `It hangs from the ceiling by its own cord, straight up from the outline's top; where the photograph ends, the cord leaves the picture` |
| cushion | `It stands on the seat at the {left/right} end of the sofa, leaning on the backrest, filled and soft, its lower edge pressed a little into the seat` |
| throw | `It is folded lengthwise and laid over the {left/right} end of the sofa and down its front, inside the outline, in a few loose natural folds; it does not reach the floor` |

**`{extra}`, לפי המוצר:**
| מוצר | הנוסח |
| --- | --- |
| כרית, ציפית | `Its studio photo shows the empty flat cover; here the same cover is on a cushion` (רק אם כך הוא מצולם) |
| שמיכה | `Its studio photo shows it folded in a stack; here the same blanket is in use, the same weave, edge and fringe` |
| הדפס | `A thin plain {frame} frame, 1 cm wide, around a blank warm-white sheet. Nothing is drawn on the sheet`. סט: `{units} equal frames in one row, 6 cm apart` |
| מנורה | `It is switched on: the shade glows evenly, warm, {kelvin} K. In daylight this is a gentle glow, with only a faint warm light on the wall right behind the shade. Its cord goes down behind it and out of sight` |
| סל | `Empty, as sold` |
| אגרטל | `Empty: no branch, no flower` |
| פמוט | `With one plain cream candle, not lit` (בדף: "הנר לא כלול") |

**`{light_line}`, לפי `light` בניתוח.** בפיילוט קובעים ביד, מהצללים שבתמונה:
| ערך | הנוסח |
| --- | --- |
| left / right | `The daylight comes from the {left}: each product is lighter on its {left} side and its shadow falls to the {right}, as soft as the shadows already in the photograph.` |
| back (החלון בתמונה, מאחורי המוצרים) | `The window is behind the products: their side toward the camera is in soft shade, and their shadows fall toward the camera.` |
| front | `The light comes from the camera's side: the products are evenly lit, and their shadows fall behind them.` |
| unknown, או תאורת תקרה בלבד | `The light has no clear direction: only a small soft shadow under each product.` |

**`{room_lines}`, רק כשצריך.** בחדר רגיל השורה ריקה:
| מצב | מתי | הנוסח |
| --- | --- | --- |
| עמוס או מבולגן | הרבה חפצים על הרצפה או על הרהיטים. עד 4 מוצרים, לא 6 | `The room is full of everyday things. Every one of them stays, where it is and as it is: clothes, toys, cables, papers. The products stand among them; they do not replace them.` |
| חשוך | ‏L\* ממוצע 20–35 | `The photograph is dark, and it stays as dark. The products are as dim as the things beside them, with little colour and soft edges.` כשיש מנורה: `Only the new lamp gives light: its shade glows, and a small pool of warm light falls on the wall and floor right beside it.` |
| חשוך מדי | ‏L\* ממוצע מתחת ל-20 | לא שולחים. "התמונה חשוכה מדי. פותחים תריס או מדליקים אור, ומצלמים שוב." |
| קיר בזווית | הקיר לא מול המצלמה | `The wall runs away from the camera at an angle: the products follow it, as their outlines do.` |

ספי ה-L\* הם הערכה, ומכיילים אותם בפיילוט. **אף פעם לא מבהירים ולא מסדרים את החדר בשביל התוצאה:** הלקוח צריך לזהות את הבית שלו.

- **החלפה של אביזר קיים** (תמונה, מנורה, כרית): לא בפיילוט, מוסיפים בלבד. אחר כך, רק כשהלקוח סימן את החפץ והתיבה מכסה את כולו: `It takes the place of the {thing} now inside its outline; that one is gone, and the wall or floor behind it continues.` רהיט לא מוחלף.
- **ניסיון שני (אחד בלבד)** מוסיף משפט לפי מה שנכשל: `Item {k} came out {ratio} times its size: it must end at its outline` או `The {thing} changed: it stays exactly as in image 1`.

## 4. ניתוח התמונה (מודל ראייה)
התשובה היא JSON אחד לפי `RoomAnalysisSchema` (`shared/src/room-design/schema.ts`), או כישלון. בפיילוט מודדים אם הוא חוסך צעדים: האם קצות הספה וקו הקיר שהוא מציע קרובים לסימון ביד, האם `light` נכון, והאם `furniture` מוצא את מה שתופס את המקומות. **הקוד מחשב את הגודל בכל מקרה.**

## 5. אחרי התמונה, בקוד
1. **רישום** אל המקור. הזזה של יותר מ-3 פיקסלים ב-2K, או שינוי מסגור: נכשל.
2. **התאמת גוון:** בטבעת שמסביב לכל תיבה משווים את התוצאה למקור. הפרש חציוני עד ΔE00 ‏3 מתקנים בקוד. יותר: נכשל. בלי זה רואים כתם סביב המוצר.
3. **גודל:** סטייה של 5% עד 25% מהתיבה מתקנים בקוד, סביב נקודת המגע (כמו `refit` ב-`room-wheel`). זה פשוט כאן, כי החדר המקורי קיים ולא נשאר חור. העריכות שלנו נוטות לצייר גדול מדי, ‏×1.15 עד ×1.55.
4. **הדבקה חזרה:** כל מה שמחוץ למוצר ולצל שלו הוא התמונה המקורית, פיקסל בפיקסל. כך "החדר לא השתנה" הוא תכונה של השיטה.
   - **הגבול לא עובר על הצל.** שוליים קבועים של 6% חותכים צל ונראים "כמו פוטושופ גרוע" (FB129). לוקחים את האזור שבו התוצאה באמת שונה מהמקור (ΔE00 מעל 1.5) ושמחובר למוצר, עם שפה רכה.
   - **כמה רחוק מותר:** 6% לכל צד; בצד הצל, על הרצפה, עד מחצית מגובה המוצר; סביב אהיל דולק, עד רוחב אהיל אחד. השינוי מגיע עד הגבול: נכשל, לא חותכים.
   - **חדות וגרעיניות:** מתאימים לתמונת הטלפון. היעדים כמו ב-`room-wheel`: ‏SHARP ‏0.85–1.15, ‏GRAIN ‏0.80–1.25.
5. **ההדפס:** נכנס בהומוגרפיה לתוך הדף הריק, מתוך צילום הסטודיו **שלנו** (הדפס אחד בכל פעם), ומוכפל באור שהמודל צייר על הדף. בדף: "נמכר ללא מסגרת, המסגרת להמחשה".
6. **השער:**
   - מחוץ לתיבות, לפני ההדבקה: ΔE00 חציוני עד 2.
   - גודל כל מוצר לפני התיקון: עד ±15% מהתיבה. אחרי התיקון: עד ±5%. בטקסטיל מודדים רק רוחב, עד ±20%.
   - מספר החפצים החדשים הוא בדיוק `{pieces}`.
   - אין מגנטה בתוצאה.

## 6. הפיילוט
**3 חדרים × 2 סגנונות × 2 מודלים = 12 הדמיות,** באותן תמונות, אותם מוצרים ואותם מדריכים.
- **לפני השליחה, $0:** master-designer עובר על 6 המדריכים: המקום פנוי, הגודל סביר, צד האור נכון. מדריך שנפסל לא נשלח.
- **קודם 2 הדמיות:** הסלון, סגנון אחד, בשני המודלים. מודל ששינה את המסגור או התעלם מהתיבות יוצא, ולא מוציאים עליו את השאר. ל-Seedream כבר היו שני הכשלים האלה אצלנו (`room-transitions`, סעיפים 2 ו-3).
- **התמונות:** מהבעלים, שלושה חדרים אמיתיים, כמו שהם, בלי לסדר לפני הצילום: סלון עם ספה, פינת אוכל או חדר עבודה, וחדר קשה שהוא גם עמוס וגם חשוך יחסית. אנכי ואופקי. בלי אנשים, ובלי דברים שלא רוצים לשלוח.
- **אמת למדידה:** בכל חדר הבעלים מודד 3 רוחבים: אחד לסימון, ושניים לבדיקה (דלת, שולחן, תמונה או ארון). שני האחרונים לא נכנסים לחישוב.
- **הסגנונות:** נורדי (לבן על קיר לבן, הקשה לנאמנות) ובוהו (צבע ומרקם). אם לאחד מהם אין 4 מוצרים שנמכרים ביום הפיילוט, מודרני חם במקומו.
- **המוצרים:** 4–6 בכל הדמיה, מ-`pickProducts`. בסלון תמיד יש כריות ושמיכה, כי הן משנות את הספה יותר מכל דבר אחר.

| מה מודדים | איך | סף קבלה |
| --- | --- | --- |
| קנה המידה (לפני המודל) | שני הרוחבים שלא סומנו, מול החישוב | עד ±10% בכל אחד. בסימולציה: טעות חציונית 2%, ו-9 מתוך 10 עד 5.4% |
| גודל המוצרים בתמונה | גובה ורוחב מול התיבה, לפני התיקון בקוד | 85% מהמוצרים עד ±15% |
| החדר לא השתנה | ΔE00 מחוץ לתיבות, והזזה, לפני ההדבקה | ΔE00 חציוני עד 2, הזזה עד 3 פיקסלים |
| נאמנות למוצר | master-designer מול צילום הסטודיו: צורה, גוון, מספר יחידות | 85% מהמוצרים עוברים, ואין מוצר שהומצא |
| "מודבק" | מגע, כיוון הצל, הסתרה מאחורי רהיט, גרעיניות; ב-×1 וב-×2 | ציון 4 מתוך 5 לפחות ב-9 מתוך 12, ואפס צללים חתוכים והילות |
| החדר מזוהה | הבעלים: "זה הבית שלי?" | כן בכל 3 החדרים |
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
- אם מודל אחד יוצא אחרי 2 ההדמיות הראשונות, ההוצאה יורדת בכמחצית.

## 8. מה צריך מהבעלים
1. אישור סכום: עד ‎$3.
2. שלוש תמונות של חדרים, ושלושה רוחבים מדודים בכל אחד.
3. הסכמה שהתמונות יישלחו ל-Google ול-BytePlus לצורך הפיילוט. הן נשמרות רק ב-scratch, לא בריפו, ונמחקות בסוף.
