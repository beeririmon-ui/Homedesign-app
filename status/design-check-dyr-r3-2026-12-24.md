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
