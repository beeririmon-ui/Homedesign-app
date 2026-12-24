# DYR-R3: בדיקת מעצב לפני סיבוב שלישי (2026-12-24, master-designer, $0)

**השורה התחתונה:** שולחים, אחרי התיקונים שבסעיף 5. Gemini במעבר אחד הוא הדרך להמשיך בה, אבל היא עוד לא הוכחה. במדריך הנפרד יש סתירה אחת שחייבים לתקן: הטקסט מדבר על "צורה מגנטה מלאה", והקוד מצייר אותה בסגול כהה שכמעט לא נראה.

## 1. סיבוב שני, בעין (על `final.png`)
| תמונה | ציון | מה לקוח רואה |
| --- | --- | --- |
| ניקוי, Seedream | **9** | הכול יצא, והספה שלמה עם כתם השמש. הקיר מימין מעט חלק מדי, רק למי שמחפש |
| מעבר אחד, Seedream | **7** | התמונה היפה ביותר, בלי תפרים. הכריות והסל גדולים בכ-20%. מעל המנורה נשאר כתם חמים מהמנורה הישנה, ומימינה צל עגול עם קצה |
| מעבר אחד, Gemini | **2** כמו שהיא; כ-7 בלי הסימונים | מסגרות ורודות ומספרים; האגרטל נשאר; כתם ורדרד על הקיר מימין למנורה ועל מושב הכורסה. הגדלים והמרקם של הכריות הכי קרובים למוצר |
| הצבה על חדר נקי, Seedream | **5.5** | צל מלבני כהה עם קצה חד על הקיר מימין; סל וכריות גדולים מעט; השאר טבעי |

**שני תיקונים לדוח של סיבוב 2:**
1. **המנורה של Seedream לא קטנה ולא רחוקה. המדידה שגויה:** היא תפסה רק את האהיל, בלי הרגליים. לפי העין, מהאהיל עד הרגל: כ-‎×1.08 במעבר אחד וכ-‎×0.99 בהצבה (ולא ‎×0.69 ו-‎×0.56). גם ה-‎×1.5–1.66 של הסל והכריות בהצבה כולל את הצל: התיבה של הסל מגיעה עד העציץ. בפועל כ-‎×1.2. לכן "שני מעברים החמירו את הגודל" לא הוכח.
2. **הדיוק של Gemini הושג בניסיון שני.** בסוף הפרומפט שלו היו התיקונים "Item 1 came out 1.40 times" ו-"Item 3... 1.16". גם Seedream קיבל תיקון אחד. עוד לא ראינו את Gemini מדייק בניסיון ראשון.

**מסכים להמשיך עם Gemini במעבר אחד:** הגודל והנאמנות למוצר טובים יותר, הוא זול, ומתאים לבקשת הבעלים. Seedream לא נפסל. הוא נשאר חלופה, כי האור והחיבור שלו יפים יותר.

## 2. המדריך כתמונה נפרדת
**הנוסח לא מספיק.** רק משפט אחד הוחלף, ושאר הטקסט עדיין מתאר סימונים שמצוירים על הצילום. ההחלפות חלות רק על `apart`, אחרי `ONE_PASS`; נוסח `over` לא משתנה.

**ת1. `GUIDE_APART.place[1]`** ←
`Image 2 is not a photograph and never the picture to edit. It is a map of image 1: a plain dark sheet of the same shape, on which every point lies at the same place as in image 1. Each magenta outline on it marks the place and the exact size of one product. A filled yellow shape at the foot of an outline marks the piece of floor that product stands on.`

**ת2. `GUIDE_APART.clean[1]`** ←
`Image 2 is not a photograph and never the picture to edit. It is a map of image 1: a plain dark sheet of the same shape, on which every point lies at the same place as in image 1.`

**ת3. משפט הפסים:** `Cyan stripes cover the things that leave the room.` ← `Cyan stripes on it mark the places of the things that leave the room.`

**ת4. משפט "רק מפה", בשלושת המצבים:** מ-`The guide is only a map: nothing drawn on it is copied. The result has no...` ועד סוף אותו משפט ← 
`Nothing of image 2 is seen in the result: no dark sheet, no magenta line, no number in a circle, no stripe and no yellow shape. The result is the photograph of image 1 with only the changes listed below.`

**ת5. `TAKE_OUT`:**
- `Take these {m} things out of image 1, each one covered with cyan stripes in image 2:` ← `Take these {m} things out of image 1. Each one is seen in image 1 at the place that cyan stripes mark in image 2:`
- `A thing without cyan stripes stays, also when it looks alike or stands beside it.` ← `A thing that is not in this list stays, also when it looks alike or stands beside it.`
- לכל שורה ברשימה מוסיפים מקום, מהתיבה של האבחון: `- {name}, at {x1}-{x2}% of the width and {y1}-{y2}% of the height of image 1`. על דף כהה המודל לא רואה מה מתחת לפסים, ובלי זה חפץ קטן ילך לאיבוד שוב.

**ת6. שורת ההוספה:** `one inside each outline, and nothing else:` ← `each at the place and in the size of its outline in image 2, and nothing else:`

**ת7. `PLACE.floor`:** `on the filled magenta shape, no nearer` ← `on the place of the filled yellow shape of image 2, no nearer`. **זו הסתירה:** גם עיגול המספר הוא "מגנטה מלאה", והבסיס עצמו סגול כהה.

**ת8. `PLACE.cushions`:** `no corner and no side crosses the line, and right outside the line the sofa and the wall behind it are seen` ← `no corner and no side reaches past that place, and right beside the cushion the sofa and the wall behind it are seen`

**ת9. מקום במספרים לכל פריט, במקום `NUMBERS`.** היום לשמיכה, לתמונות ולחפץ על שולחן אין מקום במספרים, ולכריות יש רק רוחב. ספרה אחת אחרי הנקודה:
- פריט אחד: `In image 1 it lies at {x1}-{x2}% of the width, counted from the left edge, and {y1}-{y2}% of the height, counted from the top edge.`
- כמה: `In image 1 the pieces lie, from left to right, at {x1}-{x2}% of the width and {y1}-{y2}% of the height; {the same for each next piece}.`

**ת10. `ROOM.angle`:** `the products follow it, as their outlines do` ← `the products are turned with it, inside their outlines`. המסגרות שהקוד מצייר ישרות ולא עוקבות אחרי הקיר.

**ת11. ניסיון חוזר:**
- `AGAIN_MARKS` ← `Marks of image 2 were left in the picture. Image 2 is only a map: no line, no number in a circle, no stripe, no yellow shape and no dark sheet is seen in the result`
- `AGAIN_FRAMING`: `nothing outside the outlines and the stripes may move or change` ← `nothing outside the places marked in image 2 may move or change`

**התמונה עצמה (`guide.ts`):** המסגרת הריקה, הפסים והמספר מחוץ למסגרת טובים. שני שינויים:
- **ת12.** `base: '#57204A'` ← `'#FFD400'`. הסגול כמעט לא נבדל מהרקע `#202020`.
- **ת13.** קו תכלת דק, בעובי המסגרת, סביב כל חפץ שיוצא. היום כרית, כרית ושמיכה שנוגעות זו בזו הופכות לכתם אחד. במדריך שעל הצילום הקו הזה היה.

**תוכנית ב', אם המקום או ההורדה נכשלים:** אותו מדריך על עותק אפור ומעומעם של הצילום, שהדפדפן מצייר. לא עכשיו: הדף הכהה הוא הדרך הבטוחה ביותר נגד סימונים שנשארים.

## 3. הקורא השני (`check.ts`)
השאלות הקיימות נכונות, אבל ארבע מהן ינוסחו מחדש וחסרות חמש. **זה לא מעכב את ההדמיה** (מצב `advise`), אבל כדאי להכניס לפני הסיבוב ולבדוק קודם על ארבע התמונות של סיבוב 2, שהטעויות בהן ידועות.

**לנסח מחדש:**
| שדה | הנוסח החדש | למה |
| --- | --- | --- |
| `marks` | `true when image 2 shows any mark of a drawing: a magenta, pink, cyan or yellow line, outline, stripe or patch, a number in a circle, or a pink or blue tint on a wall or a thing that image 1 does not have. The thin frame of a picture is not a mark.` | הכתם הוורוד; מסגרת של הדפס |
| `room_changed` | `true when something of the room that is not listed below is missing, moved, added, repaired or of another shape or colour. Not a change: the listed things and products, the shadow of a product, the light of a new lamp on the wall beside it, and a small even difference of colour or sharpness over the whole picture.` | היום כל מנורה דולקת תיפסל |
| `gone` | `for each of these things of image 1, in this order: look at its old place in image 2. true when no part of it is left (no edge, foot, cord or stem), no shadow or light without its thing, and no stain, blur or smooth patch where it was. A new product that stands there now is not the old thing.` | כרית חדשה במקום ישנה תיקרא "לא יצאה" |
| `boxes` | `a box around each piece of it, from left to right: the whole piece, a lamp from the top of its shade to its lowest foot, a basket without its handles, never the shadow or the light on the wall.` | בדיוק הטעויות של מדידת סיבוב 2 |

**`same`, להוסיף בסוף:** `90 or more: the same product. 60: the right kind and colour, but a part, the pattern or the proportions differ. 30 or less: another product. A print has no studio photo: 100 when it is a thin plain frame around a blank sheet.` הסף בקוד עולה מ-50 ל-70 אחרי כיול.

**להוסיף, לכל מוצר:**
- `whole: true when no part of it is hidden behind another thing or cut by the edge of the picture.` כשהתשובה לא, הקוד לא פוסל על גודל (הסל מאחורי הכורסה).
- `rests: true when it truly stands, lies or hangs where such a thing would: its feet on the floor, its bottom on the table, its back on the wall, the cushion on the seat. false when it floats, sinks into a thing, or covers a thing of the room that stays.` (טעויות 4 ו-8)
- `pasted: true when it looks cut out and stuck on: a light rim, a hard edge, no contact shadow, or light from another side than in the room.`

**להוסיף, לתמונה כולה:**
- `scale: "small", "right" or "big": next to the sofa, the table and the door, the size the products together seem to have.` (טעות 7: תיבה שמתאימה למסגרת לא מגלה שהמסגרת עצמה שגויה)
- `extra: how many new things are in image 2 that are not in the list of products.`

**בקוד:**
1. **אין בדיקת מקום.** `judgeCheck` משווה רק גודל. להוסיף מרחק מהמסגרת, לפי הספים בסעיף 10.3 במסמך הפרומפט.
2. **ל-`missing` ול-`product` אין משפט לניסיון חוזר,** והם מקבלים בטעות "Keep the exact framing". הנוסח: `Item {k} is missing: it must be at its outline, whole` · `Item {k} is not the product of its studio photo: it has the same shape, parts, colour and surface as in image {img}`.

## 4. האייקונים
**הרשימה נכונה: 8 אריחים, שתי שורות של 4.** שלושה חפצים קטנים לשולחן זה הגבול, לא מוסיפים עוד.
- **חסר, לפי הסדר, ורק כשיהיה מה למכור ולמדוד:** שטיח (משנה סלון יותר מכל פריט אחר), עציץ עם צמח, וילון.
- **תוויות:** רק אחת משתנה: "תמונות" ← **"תמונות קיר"**. בדף שמתחיל בצילום, "תמונות" נקרא כמו הגלריה. השאר טובות.
- **איור:** האגרטל ריק והנר לא דולק, כמו בהדמיה. השמיכה על זרוע ספה, לא מקופלת.

**ה-V המוכן:**
1. **הבסיס:** תמונות קיר (רק אם הקיר ריק), מנורה, כריות, שמיכה. זה חדר שנראה מעוצב: משהו גבוה, אור, ורכות.
2. **התמונות של המבקר נשארות: כן, תמיד.** הן אישיות. מחליפים רק כשהוא מסמן.
3. **כשהן נשארות,** המקום הרביעי הולך לקערה, אם השולחן פנוי. אחרת לסל, אם יש פינה פנויה בצד השני מהמנורה. קערה לפני אגרטל, כי אגרטל ריק נראה שכוח.
4. **סל, אגרטל, קערה ופמוטים שכבר יש בבית: "נשאר" כברירת מחדל.** הם אישיים, משנים מעט, ודווקא חפץ קטן הוא מה שהמודל פספס.
5. **חדר עמוס (`busy`):** עד 3 מסומנים.

**לא הולך יחד:**
- יותר מחפץ אחד לשולחן כברירת מחדל; אם המבקר מוסיף, עד שניים.
- מנורה וסל באותו צד של הספה.
- שמיכה חדשה על קצה שבו כרית של המבקר נשארת. בקוד אין היום בדיקה לטקסטיל. אם "כריות" לא מסומן ויש כרית בקצה הימני: השמיכה בקצה הפנוי, או רק ברשימה.
- כריות עם דוגמה ושמיכה עם דוגמה: אחת מהן חלקה.

**כמה מוצרים: 4 לכל היותר** (עד 8 חפצים: שלוש תמונות, זוג כריות, זוג פמוטים ומנורה). גם אם 6 יימדדו ויעברו, התקרה תהיה 5. זה הבית של המבקר, וכבר יש בו דברים. זה מחליף את ה-6 מהביקורת שלי ב-2026-12-23.

**תקלה בגודל, לפני בתים אמיתיים:** כל חפץ "על משטח" נמדד כאילו הוא בגובה 42 ס"מ, גם על אדן חלון או שידה, ולכן אגרטל שם ייצא בגודל שגוי. עד התיקון: מחליפים רק חפץ שעומד על שולחן הסלון.

## 5. פסיקה לסיבוב 3: **לשלוח, אחרי השינויים האלה**
1. **חובה, נוסח:** ת1–ת8, ת10 ו-ת11.
2. **חובה, קוד קטן:** ת12 (הצבע הצהוב), ת13 (קו תכלת סביב כל חפץ), ת9 (מקום במספרים) והמקום בשורות של ת5.
3. **רצוי, לא חוסם:** סעיף 3. סעיף 4 לא נוגע לסיבוב הזה.

**תנאי ההרצה:**
- `--style nordic --ticks lamp,cushions,throw,basket`, במצב `advise`. בלי שמיכת Pecan: אם היא נבחרת, מורידים את `throw`.
- לפני התשלום המנהלת מסתכלת על הדף הכהה: המסגרות במקום, הבסיס צהוב, החפצים נפרדים.
- הניסיון הראשון נשפט לבדו, בלי משפטי תיקון. זה המספר שעוד אין לנו.
- הגודל נמדד מהאהיל עד הרגליים ובלי צל, ומאושר בעין.
- במסלול של השרת האגרטל שעל האדן לא יוצא. לכן הסיבוב הזה לא יוכיח שבעיית החפץ הקטן נפתרה. לשם כך צריך הרצה עם אותם 8 חפצים.

**עובר:** אפס סימונים וגוון ורוד, כל מה שברשימה יצא, הגדלים בסף, וציון 7.5 ומעלה בעין. **סימון אחד שנשאר גם בניסיון השני:** עוצרים ועוברים לתוכנית ב' או ל-Seedream, לא לעוד נוסח.

לא הרצתי דבר ולא שיניתי קוד. אם השינויים נכנסים כלשונם והבדיקות עוברות, לא צריך לחזור אליי לפני השליחה.

## המשך: שלושה נוסחים להיבריד

### 1. `dim`: עובר, עם שתי החלפות
משפט הפתיחה (`GUIDE_DIM.place[1]` ו-`clean[1]`) **עובר כמו שהוא**. ההחלפה האוטומטית `dark sheet` ← `grey copy` יורדת, ובמקומה ב-`dim`:
- **ה1. `APART_MAP`** ← `Nothing that is drawn on image 2 is seen in the result: no magenta line, no number in a circle, no stripe and no yellow shape, and nothing of its grey, dim look. The colours and the light are those of image 1. The result is the photograph of image 1 with only the changes listed below.`
- **ה2. `AGAIN_MARKS`** ← `Marks of image 2 were left in the picture. Image 2 is only a map: no line, no number in a circle, no stripe, no yellow shape and nothing grey or dimmed is seen in the result`

**למה:** על העותק האפור רואים את החדר עצמו, ולכן "Nothing of image 2 is seen" כבר לא נכון, ו-"no grey copy" לא אומר למודל מה אסור.

### 2. סימונים שקטים: לא עובר כמו שהוא, ארבע החלפות
מגדירים פעם אחת מה זה "outline", וכל שאר המשפטים שאומרים outline נשארים נכונים.
- **ה3. ב-`GUIDE_DIM.place[1]`:** `Each magenta outline on it marks the place and the exact size of one product.` ← `Every four thin magenta corner marks on it belong to one product: the upright rectangle between them is its place and its exact size, and is called its outline below. No line is drawn between the corners and no number stands beside them: the place in percent given with each product tells which outline is its own.`
- **ה4. `units`:** `one inside each of the two outlines numbered 2` ← `one inside each of its two outlines` (ובקוד: `one inside each of its {units} outlines`)
- **ה5. ב-ה1:** `no magenta line, no number in a circle, no stripe` ← `no magenta corner mark, no stripe`
- **ה6. ב-ה2:** `no line, no number in a circle, no stripe` ← `no corner mark, no line, no stripe`

**למה:** הטקסט מפנה למספרים ולקו סגור שלא מצוירים, והמודל עלול להשלים אותם בעצמו.
**בקוד:** `--marks quiet` משנה היום רק את הציור. צריך להעביר אותו גם ל-`buildPrompt`.
**בציור (רצוי, לא חוסם):** במקום העיגולים שהוסרו נשארו חורים עגולים בפסים, מעל המנורה ומעל הסל. למלא אותם בפסים.

### 3. הגודל הישן: לא עובר כמו שהוא
- **ה7. `OLD_SIZE`** ← `The old thing that leaves from this place, "{name}", was bigger. This product does not grow to fill its place: it has only {measures}, and where the old thing reached further only the room behind it is seen`
- **`{measures}`:** רק מידה שהיא 95% ומטה: `{h}% of the old height and {w}% of the old width`, או אחת מהן לבדה. היום הכלל מאפשר לכתוב "not as big: 104% of its height".
- **ל-c1 יוצא:** `The old thing that leaves from this place, "tall floor lamp with pleated cream shade and dark stem", was bigger. This product does not grow to fill its place: it has only 80% of the old height and 65% of the old width, and where the old thing reached further only the room behind it is seen.`
- **המקום:** ראשון ב-`extra`, מיד אחרי `If in doubt, smaller, never larger.`, ולא אחרי כל משפטי האור של המנורה.

**למה:** המירכאות פותרות את ה-"the" החסר ומפרידות את תיאור המנורה הישנה מהמוצר, והמשפט אומר במפורש לא למלא את המקום.

### שלוש השורות בתשלום
**כן, מותר לשלוח אחרי ה1–ה7,** בתנאים האלה:
- **הסדר:** `dim-apart`; שקט רק אם נשאר סימון; הגודל הישן רק אם המנורה עדיין מעל ‎×1.10, ועל המדריך שיצא נקי (ההרצה היבשה `old-f` מוגדרת עם המסגרות המלאות).
- **לפני התשלום:** לבדוק את הטקסט שיישלח בפועל. ההרצה היבשה נבנית ב-`apart`, ולכן קובץ הפרומפט שלה עדיין אומר "plain dark sheet".
- **עצירה:** אם גם בשקט נשאר סימון, עוברים ל-Seedream ולא לעוד נוסח.
- **לבדוק בעין בכל תוצאה:** בהרצה האחרונה Gemini המציא כבל לבן מתחת למנורת הקיר הימנית. אם זה חוזר, זה פוסל.

## המשך: נוסח ההדבקה (composite)

**השורה התחתונה:** הכיוון נכון, אבל עוד לא שולחים. צריך את ד1–ד8 ושני תיקוני חובה בהדבקה (סעיף 3), הכול ב-$0.

### 1. הנוסח: ברור ברובו, עם שש סתירות
- **ד1. `items`, הסתירה המרכזית:** `and do not redraw its shape, its parts, its colour or its pattern.` ← `and keep its shape, its parts, its own colour and its pattern as they are. Only three things about it may change: how light or dark the room's light makes it, its cut edge, and the contact line and shadow at its foot.`
- **ד2. `finish`, קצה פגום:** `no cut-out edge, light rim or pale outline is left around it.` ← `no cut-out edge, light rim or pale outline is left around it. Where the cutting left its edge ragged, bitten or with a scrap of the pale studio backdrop (also between its legs or inside its handles), the edge is made clean and straight as in its studio photo, and the room behind is seen there.`
- **ד3. `finish`, הצל של המנורה:** `a soft shadow that fades out within a third of its height;` ← `a soft shadow that fades out within a third of its height (for a lamp only the thin soft one named in its line);`
- **ד4. שורת המנורה, ב-composite בלבד:** `the shade glows evenly, warm, 2700 K.` ← `the shade glows warm, 2700 K, as it already does in image 1.` בצילום הסטודיו האור לא אחיד, ו-"evenly" מבקש לצייר את האהיל מחדש. ובסוף השורה: `those already in image 1 stay.` ← `those already in image 1 stay, except the cable of a thing that leaves.`
- **ד5. `THE ROOM`:** `the products follow it, as their outlines do.` ← `the products already stand as they should: do not turn them.` אין יותר מסגרות.
- **ד6. המקום באחוזים, בקוד:** לקחת מ-`box` שב-`pasted.json`, לא מ-`outline`. היום כתוב שהסל ברוחב 86.9–94.5%, והוא הודבק ב-87.5–93.9%. זו הזמנה להגדיל אותו ב-17%.
- משפט הכרית ב-`finish` נכנס רק כשיש כרית. בניסיון חוזר, `AGAIN_FRAMING` ו-`againProduct` לא יזכירו outline או stripes.

### 2. השאריות של הישן
- **ד7. `leave`** ← `THE THINGS THAT LEAVE. The pasted products only partly cover these {m} old things. What still shows of them above, beside, below, behind or through a pasted product is not a part of that product: take it out and rebuild the wall, the skirting and the floor that were behind it. A pasted product ends where its studio photo shows it ends, and nothing is joined to it:`
- **ד8. לכל שורה, מה נשאר גלוי** (בקוד: החלק של התיבה הישנה שמחוץ למוצר). כאן:
  - מנורה: `; still seen: its pleated shade and brass stem above the new lamp, and its dark foot and brass base between and below the new lamp's legs. The new lamp has nothing on top of its tube shade: above it is only the bare wall`
  - מתקן: `; still seen: its dark metal frame on both sides of the new basket and through its handles`
- התיבה של המנורה הישנה נגמרת ב-88.7%, והבסיס שלה נראה עד כ-91.5%. להאריך אותה.

### 3. התמונה המודבקת: הגודל טוב, המקום והקצה עוד לא
- **מקום, חובה (הגודל סביר, לא לשנות):** שתי רגליים של המנורה עומדות על הפנל ולא על הרצפה, והרגל השמאלית עולה על זרוע הספה. להזיז כ-25 פיקסלים ימינה וכ-25 למטה, כך שהרגל הקדמית בגובה הבסיס הישן (כ-1050). המודל מתבקש לא להזיז, ולכן הוא לא יתקן את זה.
- **קצה, חובה:** האהיל נגוס למעלה מימין והצד הימני שלו משונן. יש שאריות רקע לבנות בין הרגליים, בידיות הסל ומתחתיו. לאהיל: קצוות ישרים (מלבן עם פינות מעט מעוגלות, מהצילום). לכל השאר: לכווץ את המסכה ב-1–2 פיקסלים, ולהוציא את צבע הרקע מתוך הידיות ומבין הרגליים.
- **רצוי:** להכהות את הסל בכ-15–20%, כי הפינה בצל, ולצייר בקוד קו מגע דק וצל רך. פחות עבודה למודל, פחות סיכוי שיצייר מחדש.

### 4. פסיקה: **כן לשורה אחת בתשלום (מנורה וסל), אחרי ד1–ד8 ושני תיקוני החובה**
לפני התשלום המנהלת מסתכלת על ההדבקה החדשה: הרגליים על הרצפה, האהיל ישר, אין לבן. לא צריך לחזור אליי.
**פוסל, כל אחד לבדו:**
1. נשאר משהו מהישן (אהיל, מוט, בסיס, מסגרת המתקן), או שהוא התחבר למוצר החדש; או כתם או טלאי חלק על הקיר.
2. מוצר זז או שינה גודל ביותר מ-3%, או צויר מחדש: פרופורציית האהיל, שלוש הרגליים, שתי הידיות, הליפופים של החבל.
3. עדיין נראה מודבק: קצה בהיר, קצה משונן, בלי מגע ברצפה, או ריחוף.
4. החדר השתנה: מנורת הקיר הימנית, השמיכה, הסל שליד החלון, או כבל שהומצא.

**עובר:** 7.5 ומעלה בעין. מספר `changed` לבדו לא פוסל, כי התאורה אמורה לשנות אותו. אם נכשל רק ב-1: לנקות את הישן בקריאה נפרדת לפני ההדבקה, לא לנסח שוב.

## המשך: תוצאות הפשטה, הדבקה, הושבה

**השורה התחתונה:** השיטה עובדת לחפצים קשיחים. כריות עוד לא מוצגות ללקוח. המדידות כאן נעשו בעין, על `result.jpg`; התמונה שהדף מרכיב בסוף לא הייתה בתיקיות.

### 1. ציונים
- **k6, מנורה וסל: 8. מותר להציג,** אחרי שרואים את התמונה המורכבת של הדף. הישן יצא, הגודל מדויק, והמוצרים עומדים על הרצפה.
- **k7, עם כריות: 7 כתמונה. אסור להציג.** היא נעימה ולא נראית מודבקת, אבל הכריות אינן המוצר, לא בגודל ולא באריג.

### 2. כריות ושמיכה
- **זו טעות שפוגעת בלקוח.** כרית 50 שנראית 55–59 היא כבר המידה הבאה בחנות. כרית ממולאת גם נראית בפועל מעט *קטנה* מ-50, ולכן הסטייה היא לכיוון הלא נכון.
- **השער טועה בכרית השמאלית:** בעין היא רחבה פי 1.10 בערך, לא 1.33, וכף הרגל כמעט לא זזה. בימנית כ-1.17. הקורא השני (1.11 ו-1.19) צודק. מתקנים את המדידה לפני שקובעים לפיה.
- **סף לכרית:** רוחב ‎−8% עד ‎+5%, גובה ‎−10% עד ‎+3%, הזזה עד 3% מהרוחב. **שמיכה מקופלת:** רוחב ‎±5%, עובי ‎±15%. מעל הסף נכשל, גם אם הקורא השני אישר.
- **הסיבה היא בהדבקה:** בצילום הסטודיו הכרית מסובבת הצידה והתחתית שלה באלכסון. על ספה שנראית מלפנים היא נראית תלויה, והמודל מסובב ומרחיב אותה. **לתקן בקוד:**
  1. ליישר לפי ארבע הפינות למבט חזיתי, ברוחב המלא של התוכנית ובגובה ‎×0.95 (ההישענות).
  2. התחתית מקבילה לקו המושב, נוגעת בו, ושטוחה ב-80% האמצעיים שלה.
  3. לצייר קו מגע דק וצל רך. מה שעומד לפני הכרית (השמיכה בצד ימין) נחתך מעליה בקוד.
- **השם מטעה:** `fine woven diamond texture` ← `milky-white chenille with a small raised check of little squares`. בצילום אלה ריבועים קטנים, ובתוצאה יצא אריג אלכסוני.
- **החזרת הפיקסלים של הכרית: גיבוי, לא ברירת מחדל.** אם גם ההדבקה החדשה נכשלת: צורה ואריג מההדבקה, אור רך (מטושטש) מהתוצאה, והטבעת סביבה מהחדר המופשט ועם הצל שבקוד. זה ייראה מדויק וחד יותר, אבל שטוח מעט ועם סיכון לקצה גזור. אם הקורא השני עונה `pasted`, הכרית נשארת רק ברשימה.

### 3. נוסח ההושבה: שתי החלפות
- **הו1. `finish_cushion`:** ` A cushion leans on the backrest as it was pasted: only where it touches ... stay as pasted.` ← ` A cushion was already turned and leaned by the program. Its four corners stay exactly where they are in image 1: it is not turned to the camera, plumped, filled out or squared up. The one thing more that may change is its lowest edge, which flattens a little where it presses on the seat, with a thin dark line and a soft shadow there. Its width, its height and every row of its pattern stay as pasted.`
- **הו2. `finish_throw`:** ` A throw lies folded as it was pasted: it is not opened ... what it lies on.` ← ` A throw lies folded as it was pasted: the same folds, the same layers, the same width and thickness. It is not opened, spread, draped or hung over anything. Only its lowest edge follows the seat, with a thin dark line and a soft shadow under it.`
- **מקום לשמיכה מקופלת:** שטוחה על המושב, לא על הזרוע ולא על המשענת. הקצה הקדמי 15–20 ס"מ מאחורי שפת המושב ומקביל לה, ו-10 ס"מ מהצד הפנימי של הכרית. היום `from_end: 20` זהה לכרית, והן יעלו זו על זו. רק כשרואים את המושב מלמעלה ויש 60 ס"מ פנויים; אחרת רק ברשימה.

### 4. חפצים קשיחים
- **לפי הרוחב: מאושר לסל ולקערה.** הרוחב הוא של הגוף, בלי ידיות. **אגרטל: לתקן.** כשהגובה מעל ‎×1.3 מהרוחב מודדים לפי הגובה, מהבסיס עד השפה ובלי ענפים, כי טעות קטנה ברוחב צר מנפחת את כולו. מנורה לפי הגובה.
- **הסף 3% ו-2 פיקסלים: מאושר.** אם הם מתחברים, התקרה היא 5%, ולעולם לא פחות מ-2 פיקסלים.
- **הגוון: לתקן.** הסל ב-k7 החשיך ב-17, אחרי שכבר הוכהה בהדבקה, ועבר. הסף: עד 12 בבהירות ועד 5 בגוון.

### 5. מה עוד פוסל
- **מנורת הקיר הימנית, חוסם.** היא *לא* כולה מחוץ לאזור: אזור המנורה הישנה מתחיל ב-x 1569, y 386, והגוף שלה ב-1590–1625, 357–418. הדף יציג חצי עליון כבוי וחצי תחתון דולק. **לתקן:** להוציא מכל אזור את התיבה של מה שנשאר, עם 10 פיקסלים סביבה. **הו3, בסוף `finish` כשיש מנורה:** ` Every other lamp and wall light stays exactly as it is in image 1, lit or not.`
- **צבע הספה ב-k7, לבדוק בתמונה המורכבת:** היא יצאה ורדרדה מהצילום. אם רואים כתם או תפר ליד הכריות, זה פוסל. לתקן בקוד: להתאים את צבע הספה באזור לצילום.
- **הסל, לא פוסל ב-k6:** בצילום הוא דבש חם, ובתוצאה חאקי-אפרפר. להחזיר בקוד את הגוון מההדבקה ולהשאיר את הבהירות מהתוצאה. טוב לכל המוצרים.
- **לא פוסלים:** רגלי המנורה (ב-k6 בהירות מעט, ב-k7 קרובות לאגוז), והצללים. ב-k6 רגל אחת עולה על קצה השמיכה; ב-k7 השמיכה לפניה, וזה הנכון.

### 6. לפני מבקר ראשון
התמונה *המורכבת של הדף* עוברת 7.5 בעין ובשער המתוקן על שלושה צילומי טלפון אמיתיים של חדרים שונים, בניסיון ראשון או שני; עד שהכריות עוברות, מציגים רק חפצים קשיחים.

## המשך: כריות A או B, ומנורה דולקת

**השורה התחתונה:** B היא ברירת המחדל לכריות, אבל רק אחרי תיקון בקוד. כמו שהן היום, לא A ולא B מוצגות ללקוח. נבדק בעין על k8; קואורדינטות לפי `composed.jpg` (רוחב 2048).

### 1. הכריות
- **A: 8 כתמונה, נפסלת כמוצר.** יושבת טוב ורכה, אבל כרית 50 נראית 55–57 והאריג אלכסוני. שלוש הרצות ברצף: לא מנסים עוד נוסח.
- **B: 6. לא מוצגת עדיין.** המידה והריבועים הקטנים נכונים, אבל היא נראית גזורה: קצה משונן, אור שטוח, ובלי מגע במושב. מימין לכל כרית נשאר צל של הכרית הגדולה של המודל: פס ליד השמאלית (x כ-1090) וכתם מנותק ליד הימנית (כ-1557, 822).
- **התיקון, $0, לפי הסדר:**
  1. **רקע:** סביב הכרית ומתחתיה הספה והקיר באים מהחדר המופשט שנשלח, *לפני* הדבקת הכריות, ולא מהתוצאה. זה מוחק את שאריות הצל. מעבר רך של 20–30 פיקסלים אל התוצאה.
  2. **קצה:** להחליק את קו המתאר (3–4 פיקסלים), לכווץ ב-1, לרכך ב-1–1.5, ולנקות מהשוליים את צבע רקע הסטודיו. הפינות נשארות.
  3. **אור:** בהירות מטושטשת מהתוצאה (כ-8% מרוחב הכרית), אחרי שמכווצים אותה לתיבה המודבקת. עליה הצללה: עד ‎−7 L* ב-15% הימניים (החלון משמאל), ועד ‎−8 ב-12% התחתונים, בדעיכה רכה.
  4. **מגע:** קו כהה של 2 פיקסלים, צל רך של 10–14 פיקסלים על המושב, וצל רך על המשענת מימין. **שקע:** די בתחתית שטוחה ובצל; לא מעוותים את הספה.
- **מותר להציג את B** כשהיא מקבלת 7.5 בעין ב-‎×1 וב-‎×2, והקורא השני לא עונה `pasted`. אחרת הכרית רק ברשימה, ולא חוזרים ל-A.

### 2. שער הצבע למנורה דולקת: מאושר, עם תיקונים
- **על מה חל:** רק מוצר שמסומן דולק, ורק האהיל: האזור הרציף הגדול שהודבק ב-L* 75 ומעלה. בסיס בהיר או מנורה כבויה נשפטים כרגיל.
- **גוון:** רק לכיוון חם, עד 14 בסך הכול: b* עולה (ירידה עד 2 היא רעש), a* בין ‎−2 ל-‎+6. מעבר לזה האהיל ירקרק או כתום.
- **בהירות:** עד ‎+12 למעלה, אבל רק עד ‎−8 למטה. אהיל שהחשיך יותר נראה כבוי.
- **הכי בהיר:** ב-10 לפחות מהרגליים והבסיס, מאושר. להוסיף: ב-5 לפחות מהקיר לידו (חציון, בצד שבלי כתם שמש), כי מול רגליים כהות גם אהיל כבוי עובר.
- רגליים ובסיס: 12 בבהירות ו-5 בגוון, כמו כל חפץ.

### 3. הסט של k8: עוד לא להצגה
המנורה והסל עוברים כמוצרים. חוסמים, מעבר לכריות, ושניהם בקוד:
- **הילת המנורה חתוכה:** קו אנכי ישר על הקיר ב-x כ-1790, מ-y כ-515 ומטה. ב-`result.jpg` ההילה רכה, ולכן החיתוך הוא של ההרכבה. להרחיב את האזור על הקיר עד שההפרש מהצילום יורד מתחת ל-1 L*, עם דעיכה של 80 פיקסלים לפחות.
- **קצה השמיכה של המבקר נעלם** מאחורי רגלי המנורה, ונשאר כתם אדמדם על הרצפה (כ-1660–1715, 1045). בצילום הוא יורד עד הרצפה, ב-x כ-1715. להחזיר אותו מהצילום, מאחורי הרגליים; לבדוק גם את ההדבקה, כי הכתם כבר שם.

**ההרצה הבאה בתשלום, אחת:** אותו חדר ואותו מסלול מלא, עם **כרית צבעונית או כהה** במקום הלבנה, ואותם מנורה וסל. הכרית הלבנה מסתירה קצה בהיר, והתיקון נבנה עליה; כרית אחרת תראה אם הוא מחזיק. שולחים רק אחרי שהתיקונים כאן עברו 7.5 על k8 ב-$0. עברה בניסיון ראשון: עוברים לחדר השני. נכשלה רק בכריות: עוברים לחדר השני עם חפצים קשיחים בלבד.

## המשך: כריות טבעיות (FB144)

**השורה התחתונה:** מאשר, המודל מצייר את הכרית. זה מבטל את הו1, הו2 ואת "B היא ברירת המחדל". **הו1 שלי הייתה חלק מהבעיה:** ב-k9b גם הכרית של המודל (`result.jpg`) נראית גזורה, כי ביקשתי ממנו לא למלא אותה ולא לגעת בפינות.

### 1. למה B נראית גזורה
1. **ריבוע שטוח:** צדדים ישרים, בלי בטן ובלי פינות רכות. היא עומדת זקופה ולא נשענת.
2. **אור אחיד:** כתם השמש והצל שעל הספה נעצרים בקצה הכרית, והאריג חד ושווה בכולה.
3. **אין משקל:** התחתית קו ישר, המושב לא שוקע, ועל המשענת מאחור אין צל רך אלא הילה דקה.
4. **הקצה:** הפרנזים של הכרית הירוקה נגוסים, עם נקודות לבנות. הן כבר ב-`composed-input.jpg`, והמודל העתיק אותן. **חובה לנקות בקלט.** בעין גם הירוק בהדבקה מנטה יותר מצילום הסטודיו; למדוד ולתקן לפני התשלום.

### 2. הנוסח לכרית (מחליף את הו1)
- **כ1. `items`, בסוף, רק כשיש כרית או שמיכה:** ` This does not hold for a cushion or a throw: its pasted picture is only a placeholder that shows which product it is, where it lies and how big it is. You draw it anew as a real, soft thing in this room, as told below.`
- **כ2. `finish_cushion`** ← ` A cushion is drawn anew, in the place of its pasted picture: the flat cut-out is gone and a real cushion sits there, photographed together with the sofa. It is well filled: its middle swells softly toward the camera, its sides curve in a little between the corners, and its corners are soft and slightly pinched. It leans back into the backrest, so its top is a little farther away than its base. The seat gives a little under its weight, and its lowest edge sinks slightly into the seat. The backrest behind it carries a soft shadow on the side away from the light, and a darker, narrow one lies under it on the seat. The room's light models it: the side toward the light is brighter, the other side and the lower part fall into soft shade, and where a patch of sun or a shadow crosses the sofa or the wall there, it goes on across the cushion and bends over its swelling. The cloth has a few small natural creases near the corners, and its outline is as soft as the outline of the sofa. What stays is the product of its studio photo: its own colour, its weave or pattern, its seam, piping or fringe. The rows of the weave run the same way across the cloth as in the studio photo, and there are as many of them from side to side: not larger, not coarser and not turned diagonal. It is a square cushion, seen from the front with its base level on the seat, not turned as in the studio photo. There is one cushion at each pasted place and no other. Its size is that of the pasted picture: its widest point, from corner tip to corner tip, is not wider than the pasted cushion, and its top is not higher. The filling makes it fuller toward the camera, never wider.`
- **כ3. סתירות להסיר בשאר הטקסט, כשיש מוצר רך:**
  - `finish`: `Each pasted product was cut out` ← `Each pasted product, other than a cushion or a throw, was cut out`
  - `angle`: `do not turn them.` ← `do not turn them; a cushion or a throw follows the sofa it lies on.`
  - `AGAIN_COMPOSITE.framing`: `and the shadow of the pasted products` ← `and the shadow of the pasted products, and the cushions and throws that are drawn anew in their places`
- **ניסיון חוזר:** גודל: `Item {k} came out {ratio} times as wide as its pasted picture: draw it narrower, no wider than that picture, just as full and soft`. מודבק: `Item {k} still looks like a flat cut-out: draw it anew as a filled, soft cushion that leans on the backrest, sinks a little into the seat and carries the room's light and shadow`. לאריג: `againProduct` הקיים.

### 3. שמיכה מקופלת (מחליף את הו2)
- **כ4. `finish_throw`** ← ` A folded throw is drawn anew in the place of its pasted picture, as a real, soft cloth: its folded edges are round and not quite even, its layers rest on one another with thin soft shadows between them, it follows the seat under it and presses it a little, and the room's light and any patch of sun go on across it. What stays is the product of its studio photo: its colour, its weave and the scale of that weave, its fringe or hem, and the way it is folded. It stays folded and in its place, not opened, spread or hung over anything, and it is no wider and no thicker than its pasted picture. There is one throw at that place and no other.`

### 4. תיקון הגודל בקוד: מאושר, עם שינויים
- **קנה מידה אחיד, לפי הרוחב,** ולא רוחב וגובה בנפרד: מתיחה מעוותת אריג ופינות. מודדים בין קצות הפינות העליונות, בלי צל. אחרי התיקון הגובה צריך להיות ‎×0.90–1.03 מההדבקה; אם לא, ניסיון חוזר.
- **‎×0.95–1.03: לא נוגעים.** ‎×0.85–0.95 ו-‎×1.03–1.25: מתקנים לרוחב ההדבקה. מחוץ לזה, או כשהמסכה של הכרית לא נקייה: ניסיון חוזר.
- **העוגן:** מרכז הבסיס. **כשחפץ מכסה צד של הכרית (כאן השמיכה בימין), העוגן הוא הנקודה שבה הוא פוגש את הבסיס,** אחרת ייפתח רווח ביניהם. החפץ שלפניה מצויר אחרון.
- **הטבעת:** מהחדר המופשט, *כשהצל מוכפל עליה*. הצל הוא היחס המטושטש בין התוצאה לחדר המופשט, רק מה שמחשיך, מוקטן ומוזז עם הכרית. מעבר של 20–30 פיקסלים אל התוצאה. קצה הכרית עצמו מרוכך ב-1–1.5 פיקסלים. **השקע במושב** זז עם הכרית: רצועה של כ-10 פיקסלים מתחת לבסיס באה מהתוצאה.
- **שמיכה:** אותו דבר, ‎×0.90–1.15, והעוגן מרכז הקצה הקדמי.

### 5. הקורא השני, ומתי גיבוי
בודק מול צילום הסטודיו, על התמונה המורכבת *אחרי* תיקון הגודל:
- `same` 70 ומעלה, ובנפרד: `weave: true when the weave or pattern has the same kind, direction and scale as in the studio photo; when it is too small to see, true` ו-`colour: true when the cloth has the same colour, allowing for the light of the room`
- `count`: כרית אחת בכל מקום, ואין נוספת.
- `rests`: יושבת על המושב ונשענת, לא מרחפת.
- `real: true when it looks photographed together with the sofa: filled, with light and shade of this room, a soft outline, a shadow on the backrest and under it. false when it looks like a flat picture stuck on the sofa`

**מה עושים כשנכשל:** (1) רק הצבע, עד 8 בגוון: מחזירים בקוד את הגוון מצילום הסטודיו, והבהירות מהתוצאה. (2) כל השאר: ניסיון חוזר אחד. (3) עדיין רק האריג או הצבע נכשלים: גיבוי בפיקסלים שלנו, ומוצג רק אם גם הוא מקבל `real`. B של k8 ו-k9b לא עוברת את זה. (4) `real`, `rests` או `count` נכשלים, או שגם הגיבוי נכשל: הכרית רק ברשימה, והמקום שלה מהחדר המופשט.

### 6. חפצים קשיחים ב-k9b
**הסל כן, מעט; המנורה כמעט לא.** הסל מואר שווה מכל צד בפינה מוצלת, והמגע שלו ברצפה חלש. להוסיף ב-`finish`, לפני `{cushion}`: ` A hard product keeps its shape but not its studio light: its side away from the light is clearly darker than its side toward it, its lower part takes on the shade of the corner it stands in, and right under its foot the floor is as dark as the darkest gap under the furniture beside it; only the lit shade of a lamp keeps its glow.`

**ההרצה הבאה:** הכרית הירוקה (פרנזים וצבע, המקרה הקשה), אחרי ניקוי הקצה והצבע בקלט. עובר: 7.5 בעין ב-‎×1 וב-‎×2, ואף אחד לא אומר "מודבק".
