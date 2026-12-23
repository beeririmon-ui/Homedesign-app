# SRC-LAST: בריף חיפוש ל-AliExpress (master-designer, 2026-12-23)

הפסיקות: `status/design-rulings-src-last-2026-12-23.json`. כל המידות בס"מ.

## מצב
- מתוך 87 ברירות המחדל שלא נמצאו: **6 נסגרו** במוצרים קיימים, **3 הן לא פער**, ו-**78 נשארו**. הן מופיעות כאן, יחד עם 16 עמדות שהמועמד שלהן נפסל: **94 בסך הכול**.
- **32 מתוך 94 אפשר לוותר עליהן** בלי שהחדר ייראה ריק (פרק 6). נשארות **62**, שמתחלקות ל-**35 חיפושים**: S1–S35. ‏S36 הוא תוספת, לשיפור ברירת מחדל זמנית.
- אין לחפש יותר: פח רחצה ופח עבודה נורדיים, עציצי חדר ההורים והעבודה הכפריים, ההדפס השני בעבודה הים-תיכונית.

## כללים לכל חיפוש
1. **המידה קודמת.** בלי מידה בדף אין כרטיס. חריגה עד 10% נכנסת כ"גבולי"; מעל זה פסול.
2. **לא לקנות חתימה של סגנון אחר:** ראטן וכיפה קלועה = בוהו; פנס נייר או משי = ג'אפנדי; טרקוטה עם ידיות, ברזל מחושל ועץ זית = ים-תיכוני; קפלים עם שפה גלית, ערבה וקנקן חלב = כפרי; רצועות עץ מכופף ולבנה = נורדי; אגוז עם קפלים וטרוורטין = מודרני חם.
3. **פסילה מיידית:** כרום, זהב מבריק, הדפס עץ, פלסטיק במראה ראטן, טקסט על המוצר, העתק של עיצוב מוכר, תמונות AI בלבד, ומוצר בלי צילום של המק"ט שנבחר.
4. **תאורה:** ‏220V ותקע EU, או חיבור לקיר; 2700K; הנורה לא נראית. ברחצה IP44 ומעלה. ‏CE רושמים אם מוצהר.
5. **לפני הרצה:** ‏`data/sources/aliexpress/queries/` כבר מלא בניסוחים כלליים (bohemian X, ‏bamboo X, ‏oak wood X, ‏IP44 opal glass, ‏wooden doll pram, ‏terracotta table lamp). קודם קוראים את התוצאות השמורות מול המידות כאן, ורק אז מריצים ניסוח חדש. הביטויים בטבלאות נכתבו כדי לא לחזור עליהם.
6. להביא עד 4 מועמדים לכל S, ולסרוק את כל המק"טים של כל מוצר: שש עמדות נסגרו היום בגוון אחר של כרטיס קיים.

## 1. עדיפות ראשונה: חוסמים את פריים הגיבור

| # | עמדות | מה מחפשים | מידה | לפסול | ביטויים |
| --- | --- | --- | --- | --- | --- |
| S1 | נורדי, כניסה: table-lamp (חוסם את H0) | בסיס קרמיקה מט לבן-חם או אלון בהיר, אהיל תוף או קונוס רך בפשתן שיבולת | h ‏45–55, אהיל 20–26, בסיס עד 14 | בסיס מתכת צבועה, אגוז, קפלים, אהיל מעל 26 | `small ceramic table lamp off white linen drum shade 48cm EU plug` · `matte white pottery bedside lamp fabric shade 25cm` · `light ash wood base table lamp linen shade 50cm` |
| S2 | כפרי, רחצה: זוג vanity-sconces (חוסם את B2) ו-wall-sconce אחת מאותו דגם | זכוכית אופל בצורת טוליפ או פעמון קטן על פליז עתיק | w ‏10–16, h ‏18–26, בליטה עד 12, IP44 | זהב מבריק, כדור גדול, פס LED | `vintage opal glass bell bathroom sconce aged brass IP44 12cm` · `milk glass schoolhouse vanity wall lamp bronze waterproof` · `traditional bathroom wall light white glass shade IP44` |
| S3 | בוהו, רחצה: זוג vanity-sconces (חוסם את B2) ו-wall-sconce אחת מאותו דגם | קרמיקה או גבס ידני בגוון חול או חמרה שטופה, אור מוסתר | כמו S2 | ראטן וכל קליעה, שחור, נירוסטה | `handmade clay wall lamp bathroom IP44 sand` · `textured plaster ceramic up down wall light IP54 beige` · `terracotta colour ceramic half round wall light waterproof` |

אם S2 או S3 לא נמצאים ב-IP44: לבדוק את אותו דגם במרחק מחוץ לאזור הרחצה, לפני שמוותרים.

## 2. משפחות: מוצר אחד לכמה עמדות

### עציצים (S4–S6): דגם אחד בשלושה גוונים, חימר-סיבים קל
| # | עמדות | גוון | מידות בקוטר × גובה | ביטויים |
| --- | --- | --- | --- | --- |
| S4 | טרקוטה לא מזוגגת. **מדף רחצה:** ים-תיכוני, כפרי. **רצפת רחצה:** כפרי, בוהו. **כניסה:** ים-תיכוני, כפרי | #B4683F עד #B98C7A, לא ורוד | מדף 11–14 × 11–14; רצפת רחצה 26–30 × 30–36; כניסה 22–26 × 34–40 | `unglazed terracotta plant pot tall 24x36` · `real red clay flower pot rim 13cm` · `lightweight terracotta fibre pot 28cm indoor` |
| S5 | נורדי: ledge-planter ו-floor-planter ברחצה | לבן-חם או ערפל מט #E9E4DA | 11–14 × 11–14; 26–30 × 30–36 | `matte off white cylinder planter 28cm fiberclay` · `plain warm white ceramic pot 13cm no logo` |
| S6 | ג'אפנדי: floor-planter ברחצה, planter בעבודה | דיו או פחם מט, לא שחור מלא | 26–30 × 30–36; 34–38 × 36–42 | `charcoal textured cement planter 36cm indoor` · `dark grey rough stoneware floor pot 28cm` |

לפסול בכולם: מבריק, צלעות, כיתוב, רגליים, משקל מעל 6 ק"ג (המשלוח אוכל את הרווח). כניסה, מועמד קיים לבדיקה בעין: `planter-cj-mgo-terracotta-rim-pot-38x40` במק"ט `tall-square-26x40`.

### סולם מגבות (S7–S8)
| # | עמדות | מה | מידה | ביטויים |
| --- | --- | --- | --- | --- |
| S7 | נורדי (אלון בהיר), כפרי (אלון דבש, C3) | סולם נשען, 4–5 שלבים עגולים, עץ מלא | w ‏40–50, h ‏150–170 | `solid oak leaning towel ladder 160cm` · `freestanding wood quilt ladder 5 rung natural oil` |
| S8 | בוהו (עץ כהה חם), ים-תיכוני (זית או ערמון) | אותו סולם, נמוך, מקל לא מושלם | w ‏30–45, h ‏130–135 | `rustic teak branch towel ladder 130cm` · `reclaimed wood small leaning ladder bathroom` |

לפסול: במבוק, מתכת, מדפים, הרכבה לקיר בלבד.

### שרפרפים (S9–S10)
| # | עמדות | מה | מידה | ביטויים |
| --- | --- | --- | --- | --- |
| S9 | shower-stool: נורדי, כפרי, ים-תיכוני; gallery-stool: נורדי (באפר או לבנה, אותו דגם) | שרפרף עץ מלא, מושב עגול או מלבן רך, עמיד ללחות | w ‏28–34, h ‏42–46 | `round solid ash stool 30cm seat 45cm high` · `small teak spa stool 30x30x45 oiled` · `solid wood plant stool side table 32cm bath safe` |
| S10 | ג'אפנדי: shower-stool ו-bath-bucket (J10); וגם bath-mat זול יותר | הינוקי או ארז בהיר, סט אחד אם יש | שרפרף w ‏28–32, h ‏20 (המעטפת: 30 × 20); דלי d ‏22–28, h ‏13–17; משטח 40–45 × 60–70 | `japanese sauna wooden stool and bucket set cedar` · `hinoki onsen stool low 20cm` · `cedar slatted bath mat 60x40` |

לפסול: במבוק, רגלי מתכת, ידית פלסטיק, רוחב מעל 36.

### קרמיקת אחסון (S11–S13)
| # | עמדות | מה | מידה | ביטויים |
| --- | --- | --- | --- | --- |
| S11 | canisters: בוהו, ים-תיכוני | 3 צנצנות חרס בגבהים יורדים, מכסה שיטה או זית, גליזורה מט חול או טרקוטה | h ‏18–24, 14–20, 11–16; d ‏8–15 | `stoneware kitchen canister acacia lid set of 3 graduated sand` · `rustic clay storage jar wooden lid large 20cm` |
| S12 | ים-תיכוני: utensil-crock | כד חרס פתוח, לא מזוגג מבחוץ | h ‏16–20, d ‏12–14 | `rough clay utensil holder 18cm` · `handmade earthenware kitchen crock beige` |
| S13 | ג'אפנדי: bedside-carafe. אם אותו דגם קיים בשמנת, חול ולבן, הוא ממלא גם בוהו, כפרי ונורדי | קנקן חרס אטום עם כוס שיושבת כמכסה | h ‏20–26, d ‏9–12 | `stoneware sake style water bottle with cup lid 22cm` · `ceramic night water jug cup set matte black` |

לפסול: זכוכית שקופה, לבן מבריק, כיתוב (Sugar, Tea), צנצנות באותו גובה.

### מתקן עיתונים (S14)
| # | עמדות | מה | מידה | ביטויים |
| --- | --- | --- | --- | --- |
| S14 | master: ג'אפנדי (עץ כהה או בד דיו), כפרי (ערבה או עץ צבוע). אותו מוצר נכנס גם בעבודה | מתקן נמוך שעומד על הרצפה | w ‏30–35, d ‏20–22, h ‏32–40 (מתאים לשני החדרים) | `dark walnut wood magazine rack floor 32cm` · `linen sling magazine stand wooden frame black` · `willow magazine basket handle 34cm` |

לפסול: צינור מתכת מבריק, אקריל, פליז, זכוכית.

## 3. תאורה נוספת

| # | עמדות | מה | מידה | לפסול | ביטויים |
| --- | --- | --- | --- | --- | --- |
| S15 | בוהו: table-lamp בכניסה ו-desk-lamp בעבודה, דגם אחד | בסיס עץ מחוספס או חרס, אהיל פשתן גס או רפיה | h ‏45–50, אהיל 20–22, בסיס עד 14, תקע EU | לבן חלק, קפלים, שחור | `carved wood table lamp raffia shade 48cm` · `rustic clay bedside lamp jute shade small` · `natural wood bead base lamp linen shade 22cm` |
| S16 | בוהו, הורים: floor-lamp | רגל עץ או במבוק עבה, אהיל קלוע | אהיל 35–40, h ‏150–160, בסיס עד 30 | חצובה רחבה, מקרמה תלויה | `woven rattan shade standing lamp wood pole 155cm` · `seagrass floor lamp bedroom slim base` |
| S17 | ים-תיכוני, הורים: floor-lamp | ברזל שחור דק, אהיל פשתן קונוס | כמו S16 | סלסולים, אגוז, קפלים | `thin black iron floor lamp linen cone shade 150cm` · `forged metal standing lamp natural linen` |
| S18 | ים-תיכוני, ילדים: wall-sconce (בן ובת, מוצר אחד) | זרוע ברזל עם אהיל פשתן קטן (M7) | זרוע 30–45, אהיל 12–16 | טרוורטין, ראטן, זרוע קפיצית | `black iron swing arm bedside wall lamp small linen shade 40cm` · `wall mounted reading lamp plug in fabric shade 14cm` |
| S19 | נורדי: pendant בחדרי הילדים (2 שורות). אם הדגם שטוח, גם בעבודה | תוף קטן מפורניר לבנה (N6) או פשתן על טבעת אלון, מפזר תחתון | Ø עד 28, h עד 25 (עבודה: עד 18) | נייר, משי, קפלים, פסטל | `birch veneer pendant lamp shade 25cm` · `wood strip drum hanging lamp small 26cm` · `linen drum pendant 25cm wooden top` |

## 4. כניסה ומטבח

| # | עמדות | מה | מידה | לפסול | ביטויים |
| --- | --- | --- | --- | --- | --- |
| S20 | בוהו: umbrella-stand בכניסה ו-floor-vase במטבח, משפחה אחת בשני גבהים | סל גבוה צר מקש ים או ראטן, דופן קשיחה | מטריות d ‏20–24, h ‏45–50; מטבח d ‏25–32, h ‏50–65 | סל רך שמתמוטט, חבל כותנה | `tall narrow seagrass basket 50cm rigid` · `slim rattan floor vase 60cm diameter 28` |
| S21 | כפרי: umbrella-stand (C11) | כד אבנית בשמנת, גלילי | d ‏20–24, h ‏45–50 | ציור, כחול-לבן, מבריק | `cream stoneware umbrella stand crock 46cm` · `tall ceramic cylinder floor vase 22cm wide` |
| S22 | ים-תיכוני: umbrella-stand | גליל טרקוטה או ברזל שחור דק | d ‏20–24, h ‏45–50 | רשת מתכת עם עיטור | `terracotta tall cylinder vase 48cm` · `slim iron umbrella holder round 22cm` |
| S23 | ים-תיכוני: wall-hooks (M7) | לוח או מוט ברזל מחושל עם ווים פשוטים | אורך 40–80, ‏3–5 ווים, בליטה עד 8 | עץ, פליז, צורות חיה | `hand forged iron coat hook rail 60cm` · `blacksmith wall hook rack black 5 hooks` |
| S24 | בוהו: hanging-planter (B7) | כד טרקוטה על רצועת עור או חבל ישר, כסט אחד | כד Ø15–20, h ‏14–18 | מקרמה, PU, מתלה בלי כד | `terracotta hanging planter leather strap 17cm` · `ceramic wall hanging pot leather cord` |
| S25 | בוהו: bench-cushion | כותנה ארוגה או קילים, חלודה וחול, כיסוי נשלף | 110–116 × 34–38 × 3–5 (להזמין מידה) | שניל, קפיטונאז', ויניל | `custom size bench cushion woven cotton 115x36` · `kilim bench pad 114cm` |
| S26 | כפרי: storage-boxes | ערבה עם מכסה ובטנת פשתן | זוג 26–34 × 20–30 × 20–35, או אחת 55–68 × 25–30 × 20–30 | יקינתון, חבל, רצועות דמוי עור | `wicker hamper with lid pair 30x24` · `natural willow bench basket 60cm lid` |

## 5. פריטים קטנים

| # | עמדות | מה | מידה | לפסול | ביטויים |
| --- | --- | --- | --- | --- | --- |
| S27 | בוהו, רחצה: candle; ובעבודה desk-candle | נר בכלי חרס גס, טרקוטה או חול; גודל אחד לכל חדר | רחצה d ‏8–10, h ‏8–10; עבודה d ‏14–19, h ‏6–10 | זכוכית, תווית גדולה, קליעה | `candle in rustic terracotta bowl 16cm` · `clay pot soy candle 9cm no label` · `3 wick candle earthenware bowl` |
| S28 | בוהו, רחצה: bin ו-storage-basket | עץ מלא או חרס, **בלי קליעה** | פח d ‏20–24, h ‏28–32; אחסון 40–44 × 30–34 × 20–23 | קש, חבל, אגוז מכופף מודרני | `acacia wood round waste bin 22cm` · `mango wood storage crate 42x32` · `linen lined wooden box bathroom` |
| S29 | בוהו, רחצה: toilet-brush ו-toilet-paper-stand | מברשת בכלי חרס חול או חמרה עם ידית עץ; מעמד מעץ כהה או פליז ישן | מברשת d ‏8–10, h ‏34–40; מעמד h ‏60–72, בסיס 16–20 | שחור, נירוסטה, מברשת מובנית במעמד | `toilet brush ceramic holder wood handle beige` · `wooden freestanding toilet roll holder 65cm acacia` |
| S30 | ים-תיכוני, רחצה: מגש מעץ זית (M4) | עץ זית אמיתי, עורק נראה | 22–26 × 12–14 × 2–3; חלופה: סבונייה 11–14 × 8–10 × 2–3 | "olive color", במבוק, שיטה | `genuine olive wood small tray 24cm bathroom` · `olivewood rectangular dish handmade 12cm` |
| S31 | בוהו, ילדים: soft-toy (בן ובת, 2 דגמים או 2 צבעים) | בובה סרוגה או מפשתן בחלודה, אוכרה וחול | h ‏25–35 | ניאון, דמות מוכרת, עיניים רופפות | `linen lion stuffed toy rust 30cm` · `cotton crochet fox doll earthy 28cm` |
| S32 | ג'אפנדי, ילדים: floor-cushion (J5, בן ובת) | זבוטון פשתן או קנבס, אבן ודיו | 55 × 59, גובה 6–10 | קש, עגול, רקמה, דמוי עור | `japanese floor cushion linen square 55x60` · `flat meditation cushion cotton canvas grey 55cm` |
| S33 | כפרי, חדר הבת: doll-pram | ערבה עם גג, גלגלי עץ, צבע טבעי או שמנת | 30–34 × 45–50 × 45–52 | ורוד, פלסטיק, 3 ב-1 | `rattan doll carriage vintage hood 48cm` · `wicker toy stroller cream wooden wheels` |
| S34 | ים-תיכוני, הורים: framed-art-2 ו-shelf-vase-left | הדפס רוחבי של סיד, זית או ים בגוני הסדרה 802890; אגרטל חרס שטוף סיד | הדפס 40 × 30 בלי מסגרת; אגרטל d ‏18–22, h ‏28–35 | הדפס לאורך, כחול חזק, אגרטל שחור | `landscape olive tree wall print unframed 40x30 beige` · `whitewashed clay vase 32cm rustic round` |
| S35 | נורדי: nightstand-tray; אותו דגם קטן גם כאפשרות ב-desk-tray | אלון או אפר בהיר, פינות רכות, שפה נמוכה | 28–34 × 20–28 × 1.5–3 | שיטה, אגוז, אדמדם | `light oak tray rounded corners 30x22 low rim` · `ash wood serving tray minimal 32cm` |
| S36 | כפרי, רחצה: window-sill-vase, קנקן C2 קטן (במקום הקנקן הלבן המבריק 28) | קנקן אבנית בשמנת או מרווה, ידית ופיה, סאטן | h ‏18–24, d עד 13 | לבן מבריק, ציור, כיתוב | `small cream stoneware pitcher 20cm satin` · `sage green ceramic jug 22cm farmhouse vase` |

### משלימים לברירות מחדל זמניות, רק אם נשאר זמן
- ים-תיכוני, מטבח: קרש זית גבוה 42–48 (`olive wood board with handle 45cm live edge`); אמפורת טרקוטה h ‏45–55, Ø ‏30–32, זולה מ-₪959 (`two handle terracotta floor urn 50cm`); בוטיחו 25–30 (`spanish botijo clay water jug`).
- וילונות רחצה בירידה 240 ומעלה, 4 סגנונות (`extra long linen shower curtain 180x240`). כל ה-180×200 נפסלו לרינדור.
- נורדי, עבודה: קופסאות ליבנה (N2) ‏28–32 × 20–24 × 12–18 (`birch bark storage box with lid`), במקום הלבד הזמני.
- בוהו, רחצה: מגבת חמאם 40 × 60 עם פרנזים (`turkish hand towel fringe 40x60 rust`).

## 6. אפשר לוותר (32), והחדר לא ייראה ריק

| עמדה | סגנונות | למה | אם נשאר זמן |
| --- | --- | --- | --- |
| ceiling-light ברחצה (3) | בוהו, ים-תיכוני, כפרי | נראית רק במעבר; בג'אפנדי כבר אין | `plain plaster flush ceiling light IP44 30cm` |
| reed-diffuser (3) | בוהו, ים-תיכוני, כפרי | קבוצת המדף מלאה בנר ובעציץ. h ‏10–14, d ‏6–8 | `ceramic reed diffuser bottle empty 12cm` |
| storage-basket ברחצה (1) | ג'אפנדי | הריק הוא חלק מהסגנון | — |
| floor-cushion (2) | כפרי, ילדים | השטיח ממלא. פוף פשתן d ‏45–55, h ‏20–35 | `linen piped pouf 50cm` |
| night-light (4) | בוהו, כפרי | זעיר, ומנורת הקיר דולקת | `ceramic night light moon small CE` |
| skateboard (3) | בוהו, ים-תיכוני, כפרי | אביזר; המכוניות והסל נותנים את הילד | `natural maple cruiser board cream wheels` |
| doll-pram (2) | ג'אפנדי, ים-תיכוני | הבובה והסל מספיקים | — |
| door-mat (2) | כפרי, נורדי | נראה רק בפריים הדלת | `plain coir mat 60x90 no print` |
| exterior-wall-light (2) | בוהו, כפרי | כנ"ל; להשאיר את המנורה בקליפה, לא למכירה | `aged brass outdoor cylinder light IP44` |
| picture-lights (2) | בוהו, נורדי | התמונות עובדות בלי; כך גם במודרני החם | — |
| step-stool (2) | בוהו, ים-תיכוני | המפרט עצמו מסמן אותו ראשון להורדה | `solid wood kitchen step stool 2 step 45cm` |
| bedside-carafe (3) | בוהו, כפרי, נורדי | השידה מלאה: אגרטל, מגש ומנורה | להשלים דרך S13 |
| magazine-holder בעבודה (2) | ג'אפנדי, כפרי | רצפה נקייה עדיפה | להשלים דרך S14 |
| pendant בעבודה (1) | נורדי | מנורת הקיר ומנורת השולחן מאירות | להשלים דרך S19 |

**לא לוותר:** מנורות S1–S3 (בלעדיהן שלושה פריימי גיבור כהים), העציצים (הירוק היחיד ברוב החדרים), סולם המגבות בנורדי ובכפרי, מנורות הרצפה S16–S17, ומעמדי המטריות.

## 7. סדר עבודה
1. שש שאלות מידה לספקים קיימים (פרק H בקובץ הפסיקות). הן עשויות לסגור או לאשר עמדות בלי חיפוש.
2. S1–S3, ואז משפחות S4–S14, ואז S15–S26, ואז S27–S36.
3. כל מועמד חוזר עם: מידה מהדף, צילום של המק"ט, מלאי, משלוח לישראל, ומחיר לפי הנוסחה (40%, רצפה 25%).
