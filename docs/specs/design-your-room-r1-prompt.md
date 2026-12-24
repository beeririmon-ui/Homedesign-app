# "עצב את החדר שלך" (FB134): הפרומפט ותמונת המדריך לפיילוט R1 — גרסה 0.6

**0.6 (master-designer, 2026-12-24; הוכנס לקוד ולמסמך באותו יום):** המדריך כתמונה נפרדת, סעיף 11. הנוסח של המדריך שמצויר על הצילום (סעיפים 3 ו-9) לא השתנה. הפסיקה: `status/design-check-dyr-r3-2026-12-24.md`.

**0.5 (master-designer, 2026-12-23):** שלושה ניסוחים בסעיף 3, אחרי הגיליון של הסיבוב השני: מוצר רצפה (המסגרת קובעת את הצדדים, הבסיס המסומן קובע רק את העומק), מנורה (חריג מפורש לכללי האור), וכרית (בלי אזכור של כרית ישנה). הפסיקה: `status/design-check-dyr-r1-2026-12-23.md`, הסעיף האחרון.

**0.4 (master-designer, 2026-12-23):** אחרי ההרצה הראשונה של c1. תוקנו: מחיקת המדריך (סעיפים 3 ו-9), פינות הכרית, הבסיס של מוצר רצפה, והצל והכבל של מנורה (סעיף 3). מה שהקוד עוד צריך לספק, ואיך מודדים גודל ומיקום: סעיף 10. הפסיקה: `status/design-rulings-dyr-a2-sku-2026-12-23.json`.

**0.3 (master-designer, 2026-12-23):** נוסח ההורדה וההחלפה (FB137), סעיף 9. בסעיף 3 תוקנו שלושה משפטים שסתרו חדר מרוהט: רשימת ה-"No plant..." חלה רק על מה שנוסף, רק חפץ שנשאר מסתיר מוצר, ובחדר עמוס נשאר רק מה שלא יוצא. הבדיקה: `status/design-check-dyr-r1-2026-12-23.md`.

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
it is there. The guide is only a map: nothing drawn on it is copied. The result has no magenta line, no number in a circle
and no tinted patch; where image 2 shows one of them, the result shows the room itself or the product.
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
make space. Where a thing that stays stands in front of an outline, it keeps its place in front and hides that part of the
product.
{room_lines}
No people, animals, text or logo are added. No plant, flower, book, cushion, blanket, candle, vase, tray, lamp, rug, curtain
or picture is added other than the things listed above; those already in image 1 stay, unless they are listed as leaving.
The result shows exactly {pieces} new objects.
```

**`{source}`:** ‏`from image {img}`. להדפס: `no reference image`.
**`{size}`:** ‏`{w} cm wide, {d} cm deep and {h} cm tall`. לטקסטיל: שתי הצלעות.
**`{pieces}`:** סך היחידות של כל השורות (זוג = 2, שלושה הדפסים = 3). נר בפמוט לא נספר.
**`{frame}`:** ‏`walnut` במודרני החם ובכפרי, `black` בנורדי וביפני, `light oak` בבוהו ובים-תיכוני.

**`{placement}`, אחד מאלה:**
| סוג | הנוסח |
| --- | --- |
| floor | `It stands on the floor, its base or all its feet on the filled magenta shape, no nearer to the camera and no farther away. That shape shows only how far into the room it stands, not how wide it is: from side to side it stays between the two upright sides of its outline, its middle on the middle of its outline` |
| wall | `It hangs flat on the wall, parallel to it, inside the outline` |
| surface | `It stands on the {table}, its bottom on the outline's lower edge` |
| hang | `It hangs from the ceiling by its own cord, straight up from the outline's top; where the photograph ends, the cord leaves the picture` |
| cushion | `It stands on the seat at the {left/right} end of the sofa, leaning on the backrest, filled and soft, its lower edge pressed a little into the seat. Every cushion fits whole inside its own outline, also its four corners: no corner and no side crosses the line, and right outside the line the sofa and the wall behind it are seen` |
| throw | `It is folded lengthwise and laid over the {left/right} end of the sofa and down its front, inside the outline, in a few loose natural folds; it does not reach the floor` |

**`{extra}`, לפי המוצר:**
| מוצר | הנוסח |
| --- | --- |
| כרית, ציפית | `Its studio photo shows the empty flat cover; here the same cover is on a cushion` (רק אם כך הוא מצולם) |
| שמיכה | `Its studio photo shows it folded in a stack; here the same blanket is in use, the same weave, edge and fringe` |
| הדפס | `A thin plain {frame} frame, 1 cm wide, around a blank warm-white sheet. Nothing is drawn on the sheet`. סט: `{units} equal frames in one row, 6 cm apart` |
| מנורה | `It is switched on: the shade glows evenly, warm, {kelvin} K. In daylight this is a gentle glow, with only a faint warm light on the wall right behind the shade. That glow and that faint light are the one exception to the light rules below (only the light of image 1, no glow around a product); a light rim, a pale outline or a cut-out edge is wrong on the lamp too. Unlike the other products it throws no shadow of itself on the wall: no dark shape of the lamp beside it and no shadow with a sharp edge, only a thin soft one where it touches the floor or the table. No cable, plug or switch of it is seen on its stand, on the wall or on the floor; those already in image 1 stay` |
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
| עמוס או מבולגן | הרבה חפצים על הרצפה או על הרהיטים. עד 4 מוצרים, לא 6 | `The room is full of everyday things. Every one that is not listed as leaving stays, where it is and as it is: clothes, toys, cables, papers. The products stand among them; they do not replace them.` |
| חשוך | ‏L\* ממוצע 20–35 | `The photograph is dark, and it stays as dark. The products are as dim as the things beside them, with little colour and soft edges.` כשיש מנורה: `Only the new lamp gives light: its shade glows, and a small pool of warm light falls on the wall and floor right beside it.` |
| חשוך מדי | ‏L\* ממוצע מתחת ל-20 | לא שולחים. "התמונה חשוכה מדי. פותחים תריס או מדליקים אור, ומצלמים שוב." |
| קיר בזווית | הקיר לא מול המצלמה | `The wall runs away from the camera at an angle: the products follow it, as their outlines do.` |

ספי ה-L\* הם הערכה, ומכיילים אותם בפיילוט. **אף פעם לא מבהירים ולא מסדרים את החדר בשביל התוצאה:** הלקוח צריך לזהות את הבית שלו.

- **הורדה והחלפה של אביזר קיים:** מאז FB137 בפיילוט, לפי סעיף 9 (0.3; מחליף את "מוסיפים בלבד" של 0.2). רהיט לא מוחלף.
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

## 9. מה שיוצא מהתמונה (0.3, ‏FB137)
הנוסח הקובע לשליחה הוא זה שב-`scripts/room-design/prompt.py`; כאן העתק שלו. מה שיוצא מסומן במדריך בפסים בתכלת `#00D4FF`, ומה שנכנס במגנטה.

**`OUT_GUIDE`:** ‏`Cyan stripes cover the things that leave the room.`

**`TAKE_OUT`** (‏`{but}` הוא ` but the products below` במעבר אחד, וריק בהורדה בלבד):
```
THE THINGS THAT LEAVE. Take these {m} things out of image 1, each one covered with cyan stripes in image 2:
{outs}
Each one leaves whole, also where the stripes miss a thin part of it (a foot, a cord, a chain, a fringe, a stem), and with all that belongs to it: what is in it, its shadow on the floor, the wall and the furniture, its reflection in glass, a mirror or a polished surface, and the light it gives. What it lies on, stands on or leans against stays whole, also where the stripes cover a part of it, unless it is in this list too.
In its place the room goes on as it must be there: the wall with its own texture and its skirting, the floorboards or tiles in the same direction with their joints running on, the rug in the same weave, the window and its curtain, the table top, the furniture behind it whole. The part of a sofa, a bed or a chair that was under a cushion or a blanket has the same fabric or wood as the part beside it, with its own seams and without a dent. The sunlight and the shadows of the things that stay run on across the place, with the same softness and the same grain as around it. A thing that stays and stands in front of a leaving one keeps its place and its edge.
No blur, no smooth patch, no stain, no darker spot, no outline and no shadow without its thing is left, and nothing new comes in its place{but}. A thing without cyan stripes stays, also when it looks alike or stands beside it.
```

**`CLEAN`** (הורדה בלבד, המעבר הראשון מתוך שניים):
```
Image 1 is a photograph of a real room, taken with a phone. It is the picture to edit. Keep its exact framing, camera, perspective and size: do not zoom, crop, widen or re-frame it.

Image 2 is a guide drawn over the same photograph. {guide} The guide is only a map: nothing drawn on it is copied. The result has no stripe and no tinted patch; where image 2 shows stripes, the result shows the room itself.

{take_out}

THE ROOM. Everything else in image 1 stays exactly as it is, also what is not pretty: the walls and the marks on them, sockets, cables, the floor, the windows and the view, curtains, rugs, doors, all the other furniture and everything that lies on it or on the floor. Do not tidy, clean, repaint, straighten, brighten or improve the room. Nothing else is moved or removed, and nothing is added.

{room_lines}
No people, animals, text or logo are added.
```

**`ONE_PASS`** (הוצאה והכנסה באותה קריאה): שני משפטים בפרומפט הקבוע מוחלפים.
| במקום | בא |
| --- | --- |
| `The guide is only a map: nothing drawn on it is copied. The result has no magenta line, no number in a circle and no tinted patch; where image 2 shows one of them, the result shows the room itself or the product.` | `Cyan stripes cover the things that leave the room. Where an outline lies over stripes, the striped thing leaves and the product of that outline stands there instead. The guide is only a map: nothing drawn on it is copied. The result has no magenta line, no number in a circle, no cyan stripe and no tinted patch; where image 2 shows one of them, the result shows the room itself or the product.` |
| `Nothing is moved or removed to make space.` | `Nothing is moved or removed but the things listed as leaving. A product is never the old thing in another colour: it has the shape of its own studio photo and the size of its outline, and where the old thing reached past that outline the room behind it is seen.` |

**ניסיון שני, `AGAIN_OUT`:** ‏`The {thing} is still partly there: it must be gone completely, with its shadow, and the wall, the floor or the furniture behind it goes on in its place`

**כלל:** מוצר לא נכנס במקום חפץ שהוא אותו מוצר באותו צבע. אי אפשר לדעת אם הישן יצא, והלקוח לא מקבל שינוי.

## 10. מידות ומיקום (0.4)

### 10.1 מה הקוד צריך לספק
שני המשפטים האלה מאושרים, והקוד ממלא אותם (`NUMBERS` ב-`prompt.py`). מקומם בשורת המוצר, אחרי `{placement}.`:

| למי | הנוסח | המשתנים |
| --- | --- | --- |
| כרית, אחת | `Corner to corner it is {w}% of the width of image 1.` | `w` = ‏100 × רוחב התיבה / רוחב התמונה |
| כריות, שתיים | `Corner to corner the left one is {w1}% of the width of image 1 and the right one {w2}%.` | לפי הסדר בתמונה, משמאל לימין. בפרספקטיבה הרוחבים שונים |
| מוצר שעומד על הרצפה | `The middle of its foot is {x}% from the left edge of image 1, and its top is {y}% from the top edge.` | `x` = מרכז בסיס המוצר (לא מרכז התיבה, אם הם שונים); `y` = קצה התיבה העליון |

ספרה אחת אחרי הנקודה, בכל גודל: ב-2048 פיקסלים, אחוז שלם הוא 20 פיקסלים. אם הבסיס מוסתר, לא כותבים את `x`, והמשפט מתקצר ל-`Its top is {y}% from the top edge of image 1.` בקוד: מוסתר = חפץ שנשאר מכסה רבע מהבסיס או יותר.

### 10.2 איך מודדים
- **כרית: מפינה לפינה,** על הכרית כולה, כולל שפה או פספול, בלי הצל. התיבה מצוירת לפי המידה שנמכרת, וזו מידת הכיסוי מפינה לפינה. רוחב הגוף באמצע צר מזה, ולא משווים אותו לתיבה. כרית נטויה: מודדים לאורך השפה התחתונה שלה.
  - הגבול נשאר ±20%.
  - בקוד אפשר להקטין כרית רק כשיש תמונה של הספה בלעדיה, כלומר בשני מעברים. במעבר אחד אין מה לשים בשוליים שנחשפים.
- **מנורה גבוהה (גובה פי 2.5 מהרוחב ומעלה): נשפטת לפי הגובה,** ±15%. רוחב האהיל הוא הערה, כי האור מטשטש את שוליו; מעל ±20% בודקים בעין מול צילום הסטודיו.

### 10.3 סטייה מותרת במיקום
המרחק נמדד בס"מ, לפי קנה המידה של המוצר באותו מקום בתמונה.

| סוג | עובר | הערה, בודקים בעין | נכשל |
| --- | --- | --- | --- |
| על הרצפה, לצדדים | עד 10 | 10–25 | מעל 25 |
| על הרצפה, קו הבסיס למעלה או למטה | עד 1% מגובה התמונה | 1%–2% | מעל 2% (המוצר עומד קרוב או רחוק יותר, והגודל כבר לא נכון) |
| כרית על הספה, לצדדים | עד 8 | 8–15 | מעל 15, או שלא יושבת על המושב |
| על שולחן או מדף | עד 5 | 5–10 | מעל 10 |
| על הקיר, לכל כיוון | עד 3 | 3–8 | מעל 8 |

**נכשל בכל מרחק:** המוצר מסתיר חפץ שנשאר, חוסם דלת או מעבר, חודר לרהיט, או מרחף.

## 11. המדריך כתמונה נפרדת (0.6, `apart`)
בסיבוב 2 Gemini דייק בגודל ובמקום אבל השאיר בתמונה את קווי המדריך שצוירו על הצילום. לכן השרת שולח את המדריך כדף כהה נפרד באותה צורה (`site/shared/src/room-design/guide.ts`), והנוסח שלמטה מחליף את המשפטים המתאימים **רק במצב הזה**, אחרי `ONE_PASS`. הנוסח הקובע: `site/shared/src/room-design/render-prompt.ts` (`GUIDE_APART`, ‏`APART_MAP`, ‏`APART_WORDS`). **לא נמדד עדיין** (סיבוב 3).

**הדף עצמו:** רקע `#202020`. מסגרת מגנטה `#FF00A8` ריקה לכל פריט שנכנס, והמספר בעיגול מחוץ לה. הבסיס על הרצפה במילוי **צהוב `#FFD400`** (היה סגול כהה שכמעט לא נבדל מהרקע). פסי תכלת `#00D4FF` על מה שיוצא, ו**קו תכלת בעובי המסגרת סביב כל חפץ**, כדי שכרית, כרית ושמיכה שנוגעות לא יהפכו לכתם אחד.

| # | במקום | בא |
| --- | --- | --- |
| ת1 | `Image 2 is a guide drawn over the same photograph: each magenta outline shows where one product goes and exactly how big it is there.` | `Image 2 is not a photograph and never the picture to edit. It is a map of image 1: a plain dark sheet of the same shape, on which every point lies at the same place as in image 1. Each magenta outline on it marks the place and the exact size of one product. A filled yellow shape at the foot of an outline marks the piece of floor that product stands on.` |
| ת2 (ניקוי) | `Image 2 is a guide drawn over the same photograph.` | `Image 2 is not a photograph and never the picture to edit. It is a map of image 1: a plain dark sheet of the same shape, on which every point lies at the same place as in image 1.` |
| ת3 | `Cyan stripes cover the things that leave the room.` | `Cyan stripes on it mark the places of the things that leave the room.` |
| ת4 | `The guide is only a map: nothing drawn on it is copied. The result has no ...` עד סוף המשפט, בשלושת המצבים | `Nothing of image 2 is seen in the result: no dark sheet, no magenta line, no number in a circle, no stripe and no yellow shape. The result is the photograph of image 1 with only the changes listed below.` |
| ת5 | `Take these {m} things out of image 1, each one covered with cyan stripes in image 2:` | `Take these {m} things out of image 1. Each one is seen in image 1 at the place that cyan stripes mark in image 2:` |
| ת5 | `A thing without cyan stripes stays, also when it looks alike or stands beside it.` | `A thing that is not in this list stays, also when it looks alike or stands beside it.` |
| ת5 | `- {name}` | `- {name}, at {x1}-{x2}% of the width and {y1}-{y2}% of the height of image 1` (מהתיבה של האבחון) |
| ת6 | `one inside each outline, and nothing else:` | `each at the place and in the size of its outline in image 2, and nothing else:` |
| ת7 | `on the filled magenta shape, no nearer` | `on the place of the filled yellow shape of image 2, no nearer` |
| ת8 | `no corner and no side crosses the line, and right outside the line the sofa and the wall behind it are seen` | `no corner and no side reaches past that place, and right beside the cushion the sofa and the wall behind it are seen` |
| ת10 | `the products follow it, as their outlines do` | `the products are turned with it, inside their outlines` |
| ת11 | `nothing outside the outlines and the stripes may move or change` | `nothing outside the places marked in image 2 may move or change` |
| ת11 | `The result must show no magenta line, no number in a circle and no cyan stripe: only the room and the products` | `Marks of image 2 were left in the picture. Image 2 is only a map: no line, no number in a circle, no stripe, no yellow shape and no dark sheet is seen in the result` |

**ת9, מקום במספרים לכל פריט** (במקום המשפטים של 10.1, ספרה אחת אחרי הנקודה):
- פריט אחד: `In image 1 it lies at {x1}-{x2}% of the width, counted from the left edge, and {y1}-{y2}% of the height, counted from the top edge.`
- כמה: `In image 1 the pieces lie, from left to right, at {x1}-{x2}% of the width and {y1}-{y2}% of the height; at ...`

**ניסיון חוזר, שני משפטים חדשים (בשני המצבים):** `Item {k} is missing: it must be at its outline, whole` · `Item {k} is not the product of its studio photo: it has the same shape, parts, colour and surface as in image {img}`.

**הקורא השני:** השאלות, כלשונן, ב-`site/shared/src/room-design/check.ts` (`CHECK_PROMPT`): `marks`, ‏`room_changed`, ‏`gone` ו-`boxes` נוסחו מחדש, ל-`same` נוסף סולם, ונוספו `whole`, ‏`rests`, ‏`pasted`, ‏`scale` ו-`extra`. הקוד בודק גם מקום, לפי הספים של 10.3. הסף של `same` נשאר 50 עד הכיול.
