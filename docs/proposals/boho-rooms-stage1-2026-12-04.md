# בוהו: שאר החדרים, שלב 1, גיליון אישור 2 (master-designer, 2026-12-04)

> **הבריף:** `briefs/four-styles-rooms-stage1-2026-12-04.md`. ההחלטה: FB47 ("לעבוד על שאר החדרים בסגנונות העיצוב").
> **המסמכים:** `docs/design-bible/boho.md` 1.0 (פרקים 2–10), הגיליון המאושר של הסלון `docs/proposals/boho-living-stage1-2026-12-01.md` ו-`data/selections/living-room.boho.json` (FB40), תוכנית הבית (6.2–6.8, 0ב.1), `data/slots/*.json`, והתקדים של המודרני החם (`docs/proposals/wm-wheels-round2-2026-12-01.md`).
> **החוקים שחלים כאן:** FB43 (רק מה שבאמת אפשר לקנות; השטיחים "בקרוב" בגלגל), PR1 (הדפס רק עם זכויות בכתב), שער CE לתאורה, IP44 ברחצה, EN 71 ו-EN 13120 בחדרי הילדים (AP2-NEW), BOHO-Q1 (וילון הקנים נמצא קודם כמוצר), ג.7 (מאגר משותף, משפחת תאורה אחת לבית).
> **מעמד:** הצעה, 0 טוקנים. השתנה רק `style_scores.boho` בכרטיסים. אין בחירה רשומה ב-`data/selections/`, ואין שינוי `status` לפני אישור 2. לא נערך אף כרטיס ב-`data/products/curtains/` (סוכן AliExpress כותב שם עכשיו).
> **הסתייגות:** אף תמונה לא נפתחה. הצבע נשפט מהטקסט של הכרטיס ומשמות ה-SKU, וה-HEX בכרטיסים הם אומדן. כל ברירת מחדל מותנית בקריאת תמונה לפני הפלייט, כמו בסלון.

**מקרא לעמודת "לקנייה" (FB43):**
- **כן:** יש מחיר שלא מפסיד ונותן 40% ומעלה (שורה ב-`data/economics/products.json`, או חשבון בהערות הכרטיס).
- **כן↓:** לא מפסיד, אבל מתחת ל-40%. חריג VR1, כמו רוב מה שנמכר היום במודרני החם.
- **כן↑:** "יקר מהשוק" (ה.13).
- **מ"ח:** אותו ליסטינג כבר נמכר במודרני החם, בגוון אחר או באותו גוון.
- **לבדוק:** יש ליסטינג, מחיר ספק ומשלוח לישראל, אבל אין עדיין שורת כלכלה. נבדק ב-0 טוקנים לפני הפלייט; מה שנכשל יוצא מהעמדה.
- **לא:** מפסיד, אקספרס בלבד, או אזל.
- **PR1 / CE / EN 71 / EN 13120 / IP44:** שער תקן או זכויות שפתוח.

## 0. בקצרה
- **כוסו 8 חדרים בשבע תחנות:** מטבח ואוכל, רחצה, שינה, ילד, ילדה, עבודה, והכניסה עם המסדרון (תחנה אחת, ENT20). הסלון לא נגע (FB40).
- **המלאות, בכרטיסים עם 7 ומעלה (בלי ממלאי המקום של השטיחים):**

| תחנה | עמדות בבוהו | עם כרטיס | מתוכן 3 אפשרויות | ריקות | ממלאי מקום (שטיח) |
| --- | --- | --- | --- | --- | --- |
| מטבח ואוכל | 24 | 20 | 7 | 2 | 2 |
| רחצה | 24 | 13 | 4 | 11 | — |
| שינה | 21 | 18 | 8 | 2 | 1 |
| ילד | 19 | 15 | 3 | 3 | 1 |
| ילדה | 19 | 16 | 3 | 2 | 1 |
| עבודה | 20 | 17 | 4 | 2 | 1 |
| כניסה ומסדרון | 20 | 13 | 4 | 5 | 2 |

- **מה חוסם גיבור:**
  1. **וילון הקנים בחדר השינה ובחדר העבודה.** רגע הגיבור בשניהם הוא פסי האור (Bible פרק 7). זה אותו פער של BOHO-Q1 בסלון. הכרטיס `curtains-aliexpress-natural-reed-roller-blind` (8.0, אומדן ראשון של sourcing) נכתב עכשיו. אם הוא נמכר במידות של החלונות (150 ו-120), הוא פותח את הסלון, השינה והעבודה יחד.
  2. **זוג המנורות של הכיור ב-B2 (IP44).** הגיבור של B2 הוא המראה בין שתי המנורות, ואין אף מנורה בוהו שמוגנת למים.
- **מה עובד טוב:** הטקסטיל (שמיכות גזה, מוסלין ופשתן שכבר נמכרים במודרני החם), משפחת התאורה מראטן ובמבוק, הסלים מקש ים, ועץ השיטה במטבח.
- **מה דליל:** הרחצה (קליעה אסורה שם, ורוב הכרטיסים בשחור, בנירוסטה או בטרוורטין), כל ההדפסים (PR1), ומנורות שולחן ורצפה.
- **הבית בסגנון (SPEND2, פרק 9):** צפי **33,200**, תקרה **41,500**. בלי הסלון ובלי קליפי מעבר.

## 1. הדירוג
- **מה דורג:** כל הכרטיסים בתיקיות של שבע התחנות (`dining`, `bath`, `master`, `kids`, `work`, `entrance`, `corridor`), ועוד המאגר המשותף שכבר דורג לבוהו ב-12-01. נכתבו כ-300 ציוני בוהו חדשים, בפורמט `"master-designer 2026-12-04 (<חדר>): ..."`. ‏87 מהם ב-7 ומעלה.
- **לא נכתב ציון:**
  - 15 כרטיסים עם שני מפתחות `style_scores` ברמה העליונה (באג קיים בנתונים; מנתח JSON שומר רק את השני). רובם ברחצה. מוסר למנהל, ולא תוקן כאן;
  - הספסלים והקונסולות של הכניסה, ומדפי הקיר של חדר השינה: קבועים בבוהו (תוכנית ב');
  - כרטיסי `data/products/curtains/` שנכתבים עכשיו. הציונים שלהם בגיליון הם האומדן של sourcing.
- **ציונים שתוקנו:**
  - ציפת הטאפטינג `bedding-aliexpress-boho-3d-tufted-cut-500672`: מ-8.5 של הסינון ל-**8.0**. היא בדיוק "ציפת טאפטינג בקשתות" של ה-Bible, אבל פוליאסטר 100%, ו-Queen ‏228 רחב מעט.
  - כרית הקילים `cushions-cj-handwoven-wool-kilim-45` ‏(8.0), כרית הקשת `cushions-aliexpress-loop-tufted-half-arch-rust` ‏(7.5), הפוף מעור קוניאק (7.0) והפמוט `candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze` ‏(7.0): האומדנים של sourcing אושרו. כרית הקשת לא נבחרה בשום חדר, כי החרדל שלה הוא הדגשה שלישית.
  - פח יקינטון המים ברחצה, `bin-aliexpress-natural-water-hyacinth-waste-basket`: **5.0**, כי קליעה אסורה ברחצה (Bible 2.1, 9.3).
- **וטו שגובר על הציון המשוקלל:** קליעה ברחצה; זכוכית בכל מוצר (הקנקן ליד המיטה, מנורת האופל); מתכת שחורה כצללית מובילה (כל מנורות הזרוע בחדרי הילדים והעבודה, מחזיקי הנייר והמגבות); אפור קר ולבן טהור; פונפונים (סל הקש עם הפונפונים); ורוד בהיר; טרוורטין, שאינו ברשימת החומרים (עד 6).
- **כלל ההקצאה במאגר המשותף (ג.7):** אותו כרטיס יכול להיות אפשרות בכמה חדרים. ברירת מחדל לא חוזרת בשני חדרים שנראים באותו פריים (למשל הכניסה, שרואה את הסלון ב-HDx). משפחת התאורה אחת לכל הבית: ראטן ובמבוק קלועים.

## 2. מטבח ופינת אוכל (D1-B, ‏D2-B)
### 2.1 הבחירה
| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | הציר, ומה עוד | לקנייה |
| --- | --- | --- | --- | --- | --- |
| dining-pendant (גיבור D1) | `dining-pendant-aliexpress-hand-woven-bamboo-wave-pendant` **8.0**, גל במבוק 60×20 | `pendant-aliexpress-rustic-woven-pendant-light-200914` **8.0**, פעמון ראטן | `pendant-aliexpress-dense-woven-rattan-dome-pendant` **7.5** כאן, כיפה 40, קטנה לשולחן Ø120 | צורה. נורת אופל, כי הקליעה הפתוחה מטילה דוגמה (כלל השלולית, פרק 7). CE בהצהרת מוכר בכולן | כן↓ (24%) · לבדוק · לבדוק (74 יום) |
| table-runner | `table-runner-aliexpress-boho-macrame-table-runners-263532-dining` **8.0**, מקרמה עם מרכז יוטה | `table-runner-cj-woven-crochet-coffee-stripe-120` **8.0**, פס קפה וקרושה | `table-runner-aliexpress-french-linen-stonewash-40x140` caramel **7.5**, פשתן חלק | דוגמה וטקסטורה, עם וריאציה חלקה. המקרמה היחידה בפריים | כן↓ · לבדוק · מ"ח |
| centerpiece-vase | `vase-cj-whitewashed-terracotta-amphora-28` **7.0**, אמפורת טרקוטה עם ידיות, ענפי זית | `vase-aliexpress-vintage-distressed-clay-vase-589009` **7.5**, חרס מסורק בשמנת | `vase-cj-white-textured-jar` **7.5**, כד גס בלבן חם | גוון. ב"מ נמוכה בחצי נקודה, כי היא "אמפורת טרקוטה עם ענפי זית" של ה-Bible ונושאת את הטרקוטה על השולחן. **פער 3** | לבדוק · כן↓, מ"ח · כן↓ |
| candle-holders | `candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze` **7.0**, פמוט ידית בפליז-ברונזה מיושן | — | — | פריט הפליז היחיד בפריים. **פער 4** | לבדוק |
| curtains | `pool-cj-linen-look-tassel-curtain` **7.5**, שיבולת שועל עם גדילים | `curtains-decorel-bamboo-roll-pecan` **7.5**, גלילת במבוק בפקאן, 180×160 | `curtains-cj-linen-yarn-sheer-tab` **7.0**, לולאות קדמיות | טקסטורה. במטבח אין שמש, ולכן הבמבוק כאן טקסטורה ולא פסים. משפחת הווילון של הבית (תוכנית 6.9) | כן↓ · לבדוק (מחיר קמעונאי) · כן |
| floor-vase | `pool-cj-terracotta-amphora-floor-51` **7.0**, אמפורת רצפה בטרקוטה-חלודה | — | — | על קו הפינה, עם אקליפטוס מיובש. **פער 5** | כן↓ |
| dining-rug | **ממלא מקום (FB43):** קילים שטוח 200×300, רקע חול עם טרקוטה וחלודה, מטקסט, "בקרוב" | `dining-rug-ikea-lohals-jute-200x300` **7.0**, יוטה חלקה | — | גלגל שמחכה לשותפים. הדוגמה הגדולה של הפריים | ממלא מקום · לבדוק |
| framed-art | `framed-art-aliexpress-boho-palm-arch-pair-658063` **7.5**, קשתות ודקל | `framed-art-aliexpress-frameless-minimalist-wall-art-631735` **7.0**, צורות בחום ובז' | — | מוטיב. נכנס בהומוגרפיה בקוד. **פער 6** | PR1 · PR1 |
| open-shelf-ceramics | `open-shelf-ceramics-cj-patina-clay-pitcher-and-jar` **7.0**, כד חרס עם ידית וצנצנת | — | — | על מדף המנגו השמאלי. **פער 7** | כן↓, מ"ח |
| kitchen-sconce | `kitchen-sconce-aliexpress-bamboo-lantern-wall-lamp-632341` **7.5**, פנס במבוק-ראטן | `kitchen-sconce-aliexpress-rattan-wall-lamp-retro-143381` **7.0**, ראטן רטרו | — | קטנה (0.08% במודרני החם): בלי גלגל | לבדוק (CE) ×2 |
| sink-set | `soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle` **7.0**, קרמיקה מצולעת בחול | — | — | המשאבה השחורה היא פרט ברזל קטן. **פער 8** | כן↓, מ"ח |
| utensil-crock | `desk-organizer-aliexpress-household-rattan-organizer-chopstick-060819` **7.0**, כלי ראטן לכלי עץ | — | — | **פער 9** | כן↓ (37%) |
| cutting-boards | `cutting-boards-cj-acacia-paddle-pair-43-35` **8.0**, זוג משוטי שיטה | `cutting-boards-cj-olive-wood-irregular-paddle` **7.5**, משוט עץ זית | `cutting-boards-aliexpress-acacia-wood-cutting-board-987626` **7.0**, קרש שיטה | צורה. נשענים על החיפוי | כן↓ · לבדוק · לבדוק |
| serving-boards (לרישום) | `cutting-boards-aliexpress-acacia-wood-mini-cutting-130696` **7.0**, שלישיית קרשי שיטה | — | — | קרש האגוז של המודרני החם 6.5 | לבדוק |
| condiment-set | `condiment-set-cj-kiln-stoneware-oil-cruet-trio` **7.5**, בקבוק אבנית עם ידית ופקק | `condiment-set-ikea-intressant-acacia-mill-27` **7.0**, מטחנת שיטה | — | קטן: בלי גלגל | כן↓, מ"ח · לבדוק |
| bowl (משטח) | `bowl-cj-speckled-stoneware-rattan-handle-bowl-19` **8.0**, אבנית עם ידיות ראטן | `bowl-cj-vietnam-rattan-fruit-plate-25` **7.5**, צלחת ראטן | `bowl-aliexpress-kiln-corrugated-raw-rim-bowl-23` **7.0**, אבנית עם שפת חרס | חומר. אגסים (מילוי) | לבדוק ×3 |
| paper-towel-holder | `paper-towel-holder-aliexpress-1pc-bamboo-paper-towel-316063` **7.0**, במבוק | `paper-towel-holder-aliexpress-solid-wood-slotted-paper-towel-stand` **7.0**, ב-SKU שיטה | — | קטן | כן↓ · לבדוק (מ"ח באגוז) |
| tableware-set | `tableware-set-cj-swirl-coarse-pottery-set-23` **8.0**, חרס בזיגוג מערבולת חום-שמנת | `tableware-set-aliexpress-kiln-corrugated-stoneware-set-300525` **7.5**, אבנית גלית | `tableware-set-cj-speckled-oat-stoneware-bowl-13` **7.0** | גוון וטקסטורה, על מדף המנגו הימני | לבדוק · מ"ח · כן↓ |
| mug-set | `mug-set-cj-sandy-stoneware-mug-glazed-rim-set3` **7.0** | `mug-set-cj-speckled-stoneware-mug-raw-rim-set3` (Warm White) **7.0** | — | קטן | כן↓, מ"ח · לבדוק |
| herb-pots | `herb-pots-cj-fern-print-terracotta-pot-11-pair` **7.5**, זוג עציצי טרקוטה | — | — | עשבי תיבול (מילוי) | לבדוק |
| tea-towel | `tea-towel-aliexpress-pure-linen-towel-38x55` (חלודה) **7.5**, פשתן חלק | `tea-towel-cj-herringbone-fringe-cotton-38x60` (Brown) **7.0**, עם פרנזים | — | טקסטורה. לחום אין תמונה | מ"ח · לבדוק |
| kitchen-runner | **ממלא מקום:** ראנר קילים 55×260 | — | — | LOHALS ‏80 רחב מהמעטפה (6.0) | ממלא מקום |
| canisters | **ריקה** | | | פער 1 | |
| step-stool (D2) | **ריקה** | | | BEKVAM בבוק בהיר 5.5. פער 2 | |
| bench-pad | **לא בבוהו** | | | אין ספסל: שולחן מנגו עגול וכיסאות קנה (Bible 2.3) | |
| counter-vessel | **לא בבוהו** | | | עמדה של המודרני החם בלבד | |

### 2.2 נשאי ההדגשה
- **חלודה או טרקוטה:** אמפורת הרצפה ועציצי התבלינים (אפשרות אחת לכל אחד, ולכן בכל שילוב), האמפורה על השולחן, חיפוי הטרקוטה (מעטפת), והשטיח.
- **זית:** ענפי הזית באמפורה ועשבי התבלינים (מילוי, קבועים).
- **סיבים (0.5% ומעלה מהפריים):** התלויה בלבד. הכיסאות מקנה הם רהיט קבוע.
- **מקרמה:** הראנר. **פליז:** הפמוט. **דוגמאות:** השטיח, הראנר וצלחות המערבולת.

### 2.3 בריף הסצנה
- **מצלמה:** נקודה PD ‏(2.80, 3.80, 1.10), ‏24 מ"מ. ‏D1 ב-yaw ‎−56; ‏D2 ב-‎−86, כמו שנרשם במודרני החם (ה-D2 המשותף ‎−91).
- **האדריכלות (DIR2):** טיח חמר-סיד #F0E7D8; קורות 14×20 בעץ כהה #7A5536 מעל פינת האוכל; אריחי מלט מצוירים ודהויים. במטבח: קולט בטיח, מדפי מנגו פתוחים עם LED מתחתם (ב.6), משטח שיטה בשמן, חיפוי טרקוטה מט 10×10 וחזיתות חלקות בחול.
- **קבועים (תוכנית ב', לרישום):** שולחן מנגו עגול Ø120 במקום 160×85 והספסל, וארבעה כיסאות קנה. ב-D1 גב כיסא קנה חתוך בשוליים התחתונים-שמאליים הוא החזית, במקום הספסל.
- **האור:** ‏16:00, בלי שמש (המטבח במזרח). אור שמיים חם דרך החלון, איזון לבן 4,800K. התלויה, מנורת הקיר וה-LED שמתחת למדפים דולקים. אין דוגמה מוטלת על הקיר.
- **רגע הגיבור, D1:** תלויית הבמבוק זוהרת מעל השולחן העגול, על השליש השמאלי. הראנר חוצה את הקוטר, והאמפורה עם ענפי הזית יושבת מחוץ למרכז. הפמוט בצד השני. לפחות שליש מהשולחן ריק.
- **D2:** הקולט על השליש השמאלי. על השליש הימני מדפי המנגו: הכד והצנצנת, ערימת צלחות המערבולת, הספלים. הקרשים נשענים על החיפוי, ובקבוק השמן והכלי לכלי עץ לפניהם.
- **בחלון:** הווילון אסוף לצד, והשמש לא נכנסת.

### 2.4 הפערים
ב-`data/leads/boho-rooms-gaps-2026-12-04.json`, תחת `dining`:
1. צנצנות; 2. שרפרף מדרגה; 3. אמפורת טרקוטה בלי שטיפה; 4. זוג פמוטי פליז; 5. אגרטל רצפה שני; 6. הדפס אדמה; 7. כד וצנצנת בטרקוטה; 8. מברשת כלים ומגש; 9. כלי טרקוטה לכלי עץ.

## 3. רחצה (B1-B, ‏B2-B)
### 3.1 הבחירה
| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | הציר, ומה עוד | לקנייה |
| --- | --- | --- | --- | --- | --- |
| shower-curtain (גיבור B1) | `shower-curtain-aliexpress-beige-tufted-chevron-shower-curtain-with-tassel` **7.5**, טאפטינג בהרינגבון עם גדילים | `shower-curtain-aliexpress-linen-blend-slub-panel-200x270` **7.0**, פשתן מעורב בפס סלאב | `shower-curtain-aliexpress-beige-flax-sheer-panel-200x270` **7.0**, פשתן שקוף | טקסטורה, עם שתי חלקות. ה-180×210 נתלה בשרשרת טבעות עד המסילה | כן↓ (9.5%) · מ"ח · לבדוק |
| bath-towels (זוג) | `bath-towels-cj-striped-peshtemal-cotton-90x180` **8.5**, פשטמל בפסים | `bath-towels-cj-diamond-peshtemal-cotton-90x180` (Dark Orange) **8.0**, פשטמל יהלומים | `bath-towels-cj-honeycomb-waffle-cotton-70x140` (Coffee) **7.5**, ופל חלק | דוגמה. ב"מ ב-SKU החלודה, לא באדום הרווי (לאמת בתמונה) | כן (41.5%) · לבדוק · מ"ח |
| hand-towel | `hand-towel-aliexpress-pure-linen-towel-38x55` (חלודה) **7.5** | — | — | **פער 13** | מ"ח |
| bath-mat | `bath-mat-aliexpress-waffle-bath-mat-rug-487304` (Khaki) **7.5**, ופל עם פרנזים | `bath-mat-aliexpress-waffle-bath-mat-248198` (olive green) **7.5** | `bath-mat-cj-solid-wood-slatted-61x45` **7.5**, דק עץ בשמן | גוון וחומר | כן↓ (33%) · לבדוק · כן↑ |
| shower-stool | `shower-stool-ikea-skogsta-acacia-round-28x45` **8.0**, שרפרף שיטה עגול | `shower-stool-ikea-storedamm-acacia-bench-63x31` **7.0**, ספסל שיטה לרטוב | — | צורה. SKOGSTA לא לרטוב, ולכן עומד בצד היבש עם מגבת מקופלת | לבדוק ×2 |
| shower-dispensers (נישה, 3) | `shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3` **8.5**, טרקוטה מצולעת | `shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3` **7.5**, חרס גס בחול | `shower-dispensers-cj-sand-ribbed-ceramic-pump-bottle` **7.0** | גוון | לבדוק · מ"ח · כן↓ |
| soap-dispenser | `soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle` **7.0** | יחידת טרקוטה מ-`shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3` **8.5** | — | גוון. ב"מ בחול, כדי שלא יעמדו ב-B2 שני מתקני טרקוטה זהים | כן↓, מ"ח · לבדוק |
| toothbrush-cup | `toothbrush-cup-cj-reactive-glaze-tumbler-7` (Luminous) **7.0** | — | — | קטן | לבדוק |
| vanity-vase | `vanity-vase-cj-wood-fired-stoneware-bud-vase-12` **7.5** | `vanity-vase-aliexpress-sand-oat-bud-vase-g-series` **7.0** | — | צורה | מ"ח ×2 |
| vanity-tray (לרישום) | `key-tray-cj-oval-solid-wood-tray-20x12` (acacia) **7.5** | `nightstand-tray-aliexpress-acacia-wood-rectangular-tray-with-low-rim` **7.0** | — | צורה. מגש הטרוורטין של המודרני החם 6.0 | לבדוק · כן (40%, מלאי 4) |
| towel-ring | `towel-ring-aliexpress-antique-brass-towel-ring` **7.0**, פליז מיושן 18 | — | — | פריט הפליז היחיד ברחצה | כן↓ (29%) |
| ledge-planter | `ledge-planter-aliexpress-retro-ceramic-flower-vase-228781` **7.0** | — | — | | מ"ח |
| window-sill-vase (לרישום) | `nightstand-vase-cj-unglazed-white-amphora-26` **7.0**, בקבוק עם ידיות | — | — | | כן |
| vanity-sconces (B2) | **ריקה, חוסמת את גיבור B2** | | | פער 1 | |
| wall-sconce (B1) | **ריקה** | | | פער 2 | |
| floor-planter | **ריקה** | | | קש ים אסור כאן (5.0). פער 3 | |
| towel-ladder | **ריקה** | | | פער 4 | |
| storage-basket | **ריקה** | | | חבל וקש אסורים (5.0). פער 5 | |
| bin | **ריקה** | | | יקינטון 5.0, אגוז 6.0. פער 6 | |
| toilet-paper-stand | **ריקה** | | | כולם שחור או נירוסטה (4.0). פער 7 | |
| toilet-brush | **ריקה** | | | הקרמיקה בפסים 6.5, הגוון לא ידוע. פער 8 | |
| reed-diffuser | **ריקה** | | | מראה טרוורטין 6.0. פער 9 | |
| candle | **ריקה** | | | כוסות הקרמיקה 6.5. פער 10 | |
| ceiling-light (מעבר) | **ריקה** | | | אופל זכוכית 4.0, במבוק קלוע 5.0 כאן. פער 11 | |

### 3.2 נשאי ההדגשה
- **חלודה:** מגבת הידיים (אפשרות אחת), והפסים בפשטמל. בשילוב עם מגבת הופל בקפה, החלודה נשענת על מגבת הידיים ועל הטרקוטה של האריחים והנישה. זה מספיק ברחצה, שבה הטרקוטה היא החומר.
- **זית:** הצמחים באדנית ובאגרטל האדן (מילוי), והשטיחון בזית כאפשרות.
- **בלי קליעה בכלל** (Bible 2.1). **פליז:** טבעת המגבת. **דוגמאות:** הפשטמל והטאפטינג בווילון. האריחים מעטפת.

### 3.3 בריף הסצנה
- **מצלמה:** נקודה CB ‏(3.80, 13.20, 1.15), ‏24 מ"מ. ‏B1 ב-yaw ‎−22; ‏B2 ב-‎−57 (פריים המנוחה).
- **האדריכלות:** אריחי טרקוטה מט 10×10 ברצפה ועד 1.20 בקיר המקלחון, ומעליהם טדלקט בחול עד 20 GU. בלי קורות (2.70). המראה היא מעטפת (U6). החלון המחורץ מואר מאור השטח שבחוץ.
- **קבוע (תוכנית ב'):** ארון כיור מעץ מנגו בשמן עם משטח חלק בחול. לא נמכר.
- **האור:** אור שמיים חם, בלי שמש. איזון לבן 4,800K, של הבית (Bible פרק 7), ולא ה-4,000K של הנורדי. המנורות דולקות כשיש להן מוצר.
- **רגע הגיבור, B1:** וילון הטאפטינג אסוף בפינת ה-L, על השליש הימני, והגדילים נוגעים כמעט ברצפה. זוג הפשטמל מקופל על שרפרף השיטה בצד היבש. שלושת בקבוקי הטרקוטה בנישה.
- **B2:** המראה וארון הכיור בין שתי המנורות (כשיימצאו). על הכיור: מתקן הסבון בחול, אגרטל הניצן עם ענף, כוס הזיגוג ומגש השיטה. מגבת הפשתן בחלודה תלויה על טבעת הפליז.

### 3.4 הפערים
תחת `bath`: 1. זוג מנורות כיור IP44 (חוסם); 2. מנורת קיר IP44; 3. כד טרקוטה לרצפה; 4. סולם מגבות; 5. כלי אחסון לא קלוע; 6. פח; 7. מחזיק נייר; 8. מברשת אסלה; 9. מפזר ריח; 10. כלי לנר; 11. גוף תקרה; 12. אפשרות שנייה לשרפרף ולכוס; 13. מגבת ידיים שנייה.

## 4. חדר השינה (MB0-B, ‏MB1-B)
### 4.1 הבחירה
| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | הציר, ומה עוד | לקנייה |
| --- | --- | --- | --- | --- | --- |
| bedding (גיבור) | `bedding-aliexpress-boho-3d-tufted-cut-500672` (Khaki, Queen) **8.0**, טאפטינג בקשתות ופסים | `bedding-cj-washed-linen-natural-set` (Natural Linen) **7.5**, פשתן רחוץ | `bedding-cj-cotton-linen-gauze-cover-natural-220x240` **7.5**, גזה | טקסטורה, עם שתי חלקות. ה-Queen ‏228 נקפל מתחת למזרן | כן↓ · כן, מ"ח · כן (43%) |
| pillowcases | `pillowcases-aliexpress-french-flax-linen-envelope-50x70` (חלודה) **8.0** | `pillowcases-cj-pure-linen-envelope-pair-48x74` (Light Khaki) **7.0** | `pillowcases-cj-linen-pair-coconut-button` **7.0** | גוון | לבדוק · כן↓, מ"ח · כן↓ |
| cushions | `cushions-cj-handwoven-wool-kilim-45` (R: חלודה, זית ושמנת) **8.0**, קילים צמר ארוג | `cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master` (olive green) **8.5** | `cushions-cj-washed-cotton-frayed` (Rust Orange) **8.0** | דוגמה וטקסטורה. ב"מ הקילים: הדוגמה הקטנה, ושתי ההדגשות בכרית אחת. כרית הקשת `cushions-aliexpress-loop-tufted-half-arch-rust` (7.5) לא נבחרה: החרדל שלה הוא הדגשה שלישית ליד הזית | לבדוק (מעל הטווח) · לבדוק · כן↓ |
| throw | `bedspread-cj-waffle-gauze-fringe-150x200` (Green) **8.0**, "השמיכה בזית" | `sofa-cover-cj-cotton-muslin-fringe` (Clay) **8.0** | `throw-cj-cotton-gauze-fringe-200x230-linen` **8.0**, חול | גוון. Green ו-Clay כבר צולמו במודרני החם | כן · כן↓ · לבדוק |
| framed-art (בתוך הקשת) | `wall-decor-aliexpress-woven-seagrass-leaf-662874` **8.0**, עלי קש ים | `wall-decor-cj-braided-corn-husk-round-40` **7.5** | `wall-decor-cj-water-hyacinth-round-38` **8.0** | צורה. קישוט קלוע ולא הדפס, ולכן בלי PR1. בלי מקרמה, כי מחזיק העיתונים הוא המקרמה של הפריים. לרישום | לבדוק · לבדוק · כן |
| bedside-sconces (זוג) | `wall-sconce-aliexpress-rattan-bamboo-wall-lamp-671943` **7.5**, "זוג כדורי במבוק" | `kitchen-sconce-aliexpress-plug-wall-sconce-handcrafted-159685` **7.5**, כדור במבוק עם תקע | `wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640` **8.0** | צורה | לבדוק (CE) ×3 |
| curtains | `curtains-aliexpress-natural-reed-roller-blind` **8.0** (אומדן של sourcing, הכרטיס נכתב עכשיו) | `curtains-decorel-bamboo-roll-pecan` **7.5**, 150×160 | `pool-cj-linen-look-tassel-curtain` **7.5** | טקסטורה. **חוסם את רגע הגיבור.** ב-v3 אין פסים: וריאציה שמשנה את האור, ובחירה של הלקוח; הגיבור מרונדר עם הקנים | לבדוק (מידה 150) · לבדוק · כן↓ |
| rug (MB1) | **ממלא מקום:** ברבר או קילים 200×300, חול וחלודה | `rug-ikea-lohals-jute-200x300` **7.0** | — | | ממלא מקום · לבדוק |
| planter | `zendrop-2784524` **8.0**, בטן קש ים 45×36 | `planter-zendrop-seagrass-belly-38x34` **8.0** | `planter-aliexpress-nordic-style-natural-seagrass-839727` **7.0** | צורה וגודל | כן↓ · לבדוק · לבדוק |
| pendant (במעבר) | `pendant-aliexpress-handwoven-bamboo-wave-pendant` **8.0** | `pendant-aliexpress-rustic-woven-pendant-light-200914` **8.0** | — | | לבדוק ×2 |
| nightstand-tray | `nightstand-tray-aliexpress-acacia-rect-tray-30x20` **7.5** | `pool-cj-acacia-notched-corner-tray-30x20` **7.0** | — | | לבדוק ×2 |
| nightstand-vase | `nightstand-vase-cj-unglazed-white-amphora-26` **7.0** | `nightstand-vase-cj-wabi-stoneware-flared-23` **7.0** | — | גוון | כן, מ"ח · לבדוק |
| sill-vase | `vase-cj-coarse-sand-white-tall` **7.0** | `vase-cj-textured-white-stoneware` **7.0** | — | עם גבעול (מילוי) | כן↓, מ"ח ×2 |
| trinket-dish | `trinket-dish-aliexpress-retro-raw-rim-dish-8-5` (Style B) **7.0** | — | — | קטן | לבדוק |
| candle-holders | `candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze` **7.0** | — | — | הפליז היחיד בפריים | לבדוק |
| basket | `basket-aliexpress-plant-basket-handles-wicker-464380` **7.0** | — | — | | לבדוק (מלאי 5) |
| magazine-holder (לרישום) | `magazine-holder-aliexpress-macrame-x-frame-rack-547915` **7.5** | — | — | המקרמה של הפריים | לבדוק |
| bench-throw (MB1, לרישום) | `bedspread-cj-muslin-blanket-beige-150x200` **7.5** | `throw-cj-waffle-blanket-200x230-beige` **7.0** | — | בלי הכורכום: עם הזית והחלודה זו הדגשה שלישית בפריים | כן · כן↓ |
| bench-basket (MB1, לרישום) | `bench-basket-cj-two-tone-rope-jute-white-30` **7.0** | `basket-cj-jute-rope-cylinder` **7.5** | — | | כן↓, מ"ח · כן↓ |
| floor-lamp (MB1) | **ריקה** | | | פער 2 (הפער של הסלון) | |
| bedside-carafe | **ריקה** | | | זכוכית אסורה. פער 3 | |
| framed-art-2, ‏shelf-vase-left/right, ‏wall-shelf | **לא בבוהו** | | | הקשת המצוירת עולה עד 1.90, ומדף ב-1.46 היה חותך אותה | |

### 4.2 נשאי ההדגשה
- **חלודה או טרקוטה:** הקשת המצוירת (מעטפת) והשטיח (ממלא מקום) בכל שילוב. בברירות המחדל גם כרית הקילים והציפיות.
- **זית:** הצמח בעציץ והגבעול באגרטל האדן (מילוי) בכל שילוב. בברירת המחדל גם השמיכה.
- **אוכרה:** לא בפריים. **סיבים ב-MB0:** הקישוט בקשת, שתי המנורות, העציץ, הסל ומחזיק העיתונים, 6 בדיוק. וילון הקנים לא נספר, כמו בסלון.
- **מקרמה:** מחזיק העיתונים. **פליז:** הפמוט. **דוגמאות:** השטיח (גדולה), הטאפטינג בציפה (בינונית), הקילים בכרית (קטנה).

### 4.3 בריף הסצנה
- **מצלמה:** ‏MB0 ‏(‎−0.70, 21.05, 1.05), ‏yaw 0, ‏24 מ"מ, חזית סימטרית. ‏MB1 ‏(1.60, 21.20, 1.05), ‏yaw 33.7, תקריב בלחיצה.
- **האדריכלות:** **קשת טרקוטה דהויה מצוירת בסיד** מאחורי המיטה (#C98A68, ‏L כ-60), ברוחב המיטה ועוד 20, עד 1.90 (לרישום, במקום החיפוי והמדף). לוחות אורן ישנים #9A7454. קורות. חלון בכנפי עץ עם 4–6 שמשות ולוח עץ על האדן.
- **קבועים (תוכנית ב'):** מיטה נמוכה מעץ בשמן, שידות מנגו בפינות מעוגלות, וספסל מנגו לרגלי המיטה ב-MB1.
- **האור:** ‏16:00, השמש נכנסת (המצפן ב-220°). וילון הקנים מגולגל עד חצי: פסים רכים ברוחב 4–8 ס"מ חוצים את הציפה ואת השטיח, וצללי עלים על הטיח. מנורות הבמבוק דולקות ב-2,700K, ורק השמש מטילה צל.
- **רגע הגיבור:** הפסים חוצים את ציפת הטאפטינג מתחת לקשת המצוירת, ועלי הקש בתוך הקשת מעל המיטה.
- **איך מונח:** הציפה מקופלת לאחור בשליש. שתי כריות שינה בציפיות, וכרית הקילים לפניהן במרכז. השמיכה בזית על פינת הרגליים הימנית, נופלת עד הרצפה. על כל שידה קבוצה אי-זוגית: מגש, אגרטל ופמוט בשמאל; מגש, צלוחית וקנקן (כשיימצא) בימין.

### 4.4 הפערים
תחת `master`: 1. וילון קנים ל-150 (חוסם); 2. מנורת רצפה; 3. קנקן; 4. זוג פמוטי פליז; 5. סל עיתונים קלוע או בעור; 6. סל שני; 7. מגש שלישי.

## 5. חדר הילד (K-boy-B)
### 5.1 הבחירה
| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | הציר, ומה עוד | לקנייה |
| --- | --- | --- | --- | --- | --- |
| bedding | `bedding-cj-stripe-cotton-single-set-light-brown` **7.0**, פסים בחום בהיר | `bedding-cj-muslin-cotton-duvet-dune` **7.5**, מוסלין בשמנת | — | טקסטורה. ב"מ: הפסים מבדילים מחדר הילדה | כן↓, מ"ח ×2. OEKO-TEX לבדוק |
| bedspread (הגלגל) | `bedspread-cj-waffle-gauze-fringe-150x200` Deep Chestnut **8.0** | אותו כרטיס, Green **8.0** | אותו כרטיס, Coffee **8.0** | גוון. שלושתם צולמו במודרני החם | כן |
| cushions | `cushions-cj-cream-cotton-tassel-45` **8.0** | `cushions-cj-washed-cotton-frayed` (Moss Green) **8.0** | `cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master` (rust red) **8.5** | גוון וטקסטורה. "הכרית בקו גלי" של ה-Bible, כרית הקשת (7.5), לא נבחרה: החרדל שלה הוא הדגשה שלישית | לבדוק · כן↓ · לבדוק |
| pillowcase (לרישום) | `pillowcase-cj-pure-linen-envelope-pair-48x74` **7.0** | — | — | | כן↓ |
| toy-basket | `toy-basket-aliexpress-seagrass-wicker-woven-storage-192174` **7.0**, "סל קש ים" | `toy-basket-cj-jute-rope-cylinder` **7.5** | `basket-aliexpress-seaweed-wicker-basket-rattan-977022` **7.0** | קליעה. כדורגל (מילוי) | לבדוק ×3 |
| pendant | `pendant-aliexpress-joyinled-dia-25-modern-115646` **8.0**, ראטן 25 | `pendant-aliexpress-rustic-woven-pendant-light-200914-kids` **7.5**, "פעמון" | — | צורה | לבדוק, **CE** · כן↓ (5% ב-₪119: לתמחר מחדש), **CE** |
| wall-sconce | `kitchen-sconce-aliexpress-bamboo-wall-lamp-plug-313733` **8.0** | `kitchen-sconce-aliexpress-plug-wall-sconce-handcrafted-159685` **7.5** | — | תקע וכבל קצר | לבדוק, **CE** ×2 |
| framed-prints (גלגל, FB12) | `framed-prints-aliexpress-watercolour-sun-and-rainbow-nursery-prints` (Sand) **7.5**, שמש וקשת | — | — | **פער 1:** עוד 7–11 הדפסים | PR1 |
| bookshelf | `bookshelf-cj-natural-wood-ledge-pair-42-x2` **7.0** | — | — | בעץ הטבעי, לא הלבן | מ"ח |
| bookends (לרישום) | `bookends-aliexpress-bamboo-bookends-897382` **7.0** | — | — | | לבדוק |
| desk-organizer | `desk-organizer-aliexpress-hand-woven-straw-cord-pen-cup` **7.0** | — | — | עפרונות (מילוי) | כן↓ (18%) |
| rug | **ממלא מקום:** קילים 140×200, חול וזית | `rug-foxhome-ariel-cotton-natural-120x180` **7.5**, כותנה עם פרנזים | — | | ממלא מקום · לבדוק (רק עם תחתית מונעת החלקה) |
| floor-cushion (לרישום) | `pouf-cj-moroccan-oiled-leather-cognac-45` **7.0** | — | — | PU לא נשלל | לבדוק |
| under-desk-bin (לרישום) | `under-desk-bin-aliexpress-minimalist-saddle-leather-storage-966693` **7.0** | — | — | | לבדוק |
| roman-blind | `roman-blind-aliexpress-cordless-linen-roman-shades-632151` **7.0**, פשתן בלי חבל | — | — | | לבדוק, **EN 13120** |
| toy-cars | `toy-cars-cj-beech-peg-bus` **7.0**, אוטובוס בוק | — | — | | כן↓, **EN 71** |
| skateboard | **ריקה** | | | הלוח החלק 6.5 (גריפ שחור). פער 4 | |
| soft-toy | **ריקה** | | | פער 5 | |
| night-light (לרישום) | **ריקה** | | | ינשוף הסיליקון 4.5. פער 3 | |
| desk-chair | קבוע (תוכנית ב'): כיסא קנה | | | | |

### 5.2 נשאי ההדגשה
- **זית:** פס הטיח עד 1.25 (מעטפת), והשטיח (ממלא מקום) בכל שילוב. בווריאציות: השמיכה בירוק והכרית בטחב.
- **חלודה:** בשמיכה (Deep Chestnut) ובמותנית החלודה. בשילוב בלי שתיהן, החלודה נשענת על השטיח ועל ההדפס. **פער 1** מחזק את זה.
- **סיבים:** התלויה, סל הצעצועים ומנורת הקיר. **פליז:** אין.

### 5.3 בריף הסצנה
- **מצלמה:** ‏K-boy ‏(1.10, 13.00, 1.00), ‏yaw 33, ‏24 מ"מ, בגובה עין של ילד.
- **האדריכלות:** פס טיח בזית בהיר (L כ-62) עד 1.25 בקירות המזרח והצפון; אורן ישן; קורות; חלון בכנפי עץ.
- **קבועים (תוכנית ב'):** מיטת יחיד נמוכה מעץ בשמן, שולחן מנגו וכיסא קנה.
- **האור:** ‏16:00, השמש נכנסת. **בלי פסי קנים:** וילון רומאי בלי חבל (EN 13120) מורם עד חצי, וכתם שמש רך על השטיח ועל קצה המיטה. זו חריגה מפרק 7 של ה-Bible, בגלל הבטיחות (שאלה 2). התלויה ומנורת הקיר דולקות.
- **רגע הגיבור:** פינת המיטה בחלון. שמיכת הגזה מקופלת לרגלי המיטה בתוך כתם השמש, ותלויית הראטן על השליש השמאלי.

### 5.4 הפערים (ילד וילדה)
תחת `kids`: 1. גלגל ההדפסים, 7–11 נוספים (PR1); 2. תעודות CE לתלויה ולמנורת הקיר; 3. מנורת לילה; 4. סקייטבורד (EN 13613); 5. בובה רכה (EN 71); 6. EN 71 לצעצועים שנבחרו; 7. וילון רומאי: EN 13120, ועוד שתי אפשרויות; 8. מצעי יחיד בגזה או בטאפטינג; 9. מדף ספרים בעץ כהה; 10. אפשרות שנייה לפוף ולסל שמתחת לשולחן.

## 6. חדר הילדה (K-girl-B)
אותה מצלמה פלוס 3.63 ב-Y, ואותה בחירה כמו אצל הילד, חוץ מהשורות האלה:

| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | הציר, ומה עוד | לקנייה |
| --- | --- | --- | --- | --- | --- |
| bedding | `bedding-cj-muslin-cotton-duvet-dune` **7.5** | `bedding-cj-stripe-cotton-single-set-light-brown` **7.0** | — | טקסטורה | כן↓, מ"ח ×2 |
| bedspread (הגלגל) | `bedspread-cj-waffle-gauze-fringe-150x200` Linen Brown **8.0** | אותו כרטיס, Deep Chestnut **8.0** | `bedspread-cj-muslin-blanket-beige-150x200` **7.5**, חלקה | גוון. בלי ה-Pink: ורוד בהיר אסור בבוהו | כן ×3 (שתיים צולמו) |
| cushions | `cushions-cj-cream-cotton-tassel-45` **8.0** | `cushions-cj-washed-cotton-frayed` (Rust Orange) **8.0** | `cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master` (apricot) **8.5** | גוון | לבדוק · כן↓ · לבדוק |
| doll | `doll-aliexpress-cotton-filled-waldorf-doll-512465` **7.0** | — | — | | לבדוק, **EN 71** |
| doll-pram | `doll-pram-bug-hape-sweet-walks-wood` **7.0** | — | — | עגלת Pit Toys בפסטל עם לבבות 5.0 | לבדוק (ישראל), **EN 71** |
| toy-cars, skateboard | **לא בחדר הילדה** | | | | |

- **האדריכלות:** פס טיח בטרקוטה בהירה (L כ-68). ההדגשה העיקרית בחדר: חלודה וטרקוטה, והזית רק בצמח.
- **ההדפסים:** SKU אחר מאותו ליסטינג של השמש והקשת. הארנבים בצבעי מים 6.5 בבוהו.
- **הפלייט:** מהפלייט של הילד, בעריכת צבע אחת (פרק 9).

## 7. חדר העבודה (W0-B)
### 7.1 הבחירה
| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | הציר, ומה עוד | לקנייה |
| --- | --- | --- | --- | --- | --- |
| curtains | `curtains-aliexpress-natural-reed-roller-blind` **8.0** (אומדן) | `curtains-decorel-bamboo-roll-pecan` **7.5**, 120×160 | `pool-cj-linen-look-tassel-curtain` **7.5** | **חוסם את רגע הגיבור** (הפסים על השולחן) | לבדוק (מידה 120) · לבדוק · כן↓ |
| pendant (עד 28, D5) | `pendant-aliexpress-joyinled-dia-25-modern-115646` **8.0** | — | — | היחידה בבוהו עד קוטר 28. פער 3 | לבדוק (CE) |
| wall-sconce | `kitchen-sconce-aliexpress-plug-wall-sconce-handcrafted-159685` **7.5** | `kitchen-sconce-aliexpress-joyinled-e27-rustic-rattan-568607` **7.5** | `kitchen-sconce-aliexpress-bamboo-lantern-wall-lamp-632341` **7.5** | צורה | לבדוק (CE) ×3 |
| framed-art | `framed-art-aliexpress-frameless-minimalist-wall-art-631735` **7.0** | `framed-art-aliexpress-boho-palm-arch-pair-658063` **7.5** | — | בהומוגרפיה | PR1 ×2 |
| rug | **ממלא מקום:** קילים 160×230 | — | — | Connie בכותנה 6.5 | ממלא מקום |
| basket | `basket-zendrop-seagrass-belly-38x34` **8.0** | `basket-cj-jute-rope-cylinder` **7.5** | `basket-aliexpress-seaweed-wicker-basket-rattan-442162` **7.0** | קליעה וצורה | לבדוק · כן↓ · לבדוק |
| waste-basket | `waste-basket-aliexpress-water-hyacinth-bin-19x28-pair-057684` **8.0** | — | — | פער 5 | לבדוק (שני פחים בהזמנה?) |
| planter | `floor-planter-aliexpress-seagrass-straight-planter-basket-30` **7.5** | `planter-aliexpress-nordic-style-natural-seagrass-839727` **7.0** | — | | לבדוק ×2 |
| magazine-holder | `magazine-holder-aliexpress-macrame-x-frame-rack-547915` **7.5** | — | — | המקרמה של הפריים | לבדוק |
| shelf-boxes | `shelf-boxes-aliexpress-seagrass-lidded-box-32x22-pair` **8.0** | — | — | פער 6 | לבדוק |
| bookends | `bookends-aliexpress-bamboo-bookends-897382` **7.0** | — | — | ספרים (מילוי) | לבדוק |
| desk-tray | `desk-tray-cj-acacia-organic-tray-30x20` **8.0** | `pool-cj-acacia-notched-corner-tray-30x20` **7.0** | — | | לבדוק ×2 |
| desk-organizer | `desk-organizer-aliexpress-woven-rattan-pen-cup-8x10` **8.0** | `desk-organizer-aliexpress-hand-woven-straw-cord-pen-cup` **7.0** | — | | לבדוק · כן↓ |
| shelf-vase (לרישום) | `vase-cj-coarse-sand-white-tall` **7.0** | — | — | | כן↓, מ"ח |
| shelf-object (לרישום) | `bowl-cj-vietnam-rattan-fruit-plate-23-living` **7.5** | — | — | | לבדוק |
| desk-vase (לרישום) | `vanity-vase-aliexpress-sand-oat-bud-vase-g-series` **7.0** | — | — | | מ"ח |
| desk-dish (לרישום) | `desk-dish-aliexpress-retro-raw-rim-dish-8-5` **7.0** | — | — | | מ"ח |
| chair-throw (לרישום) | `sofa-cover-cj-cotton-muslin-fringe` Pecan **8.0** | `bedspread-cj-waffle-gauze-fringe-150x200` Coffee **8.0** | `bedspread-cj-six-layer-gauze-quilt` Beige Khaki **7.5** | גוון. Pecan ו-Coffee צולמו | כן↓ · כן · כן |
| desk-lamp | **ריקה** | | | הקרמיקה של Fox Home 6.0–6.5. פער 2 | |
| desk-candle | **ריקה** | | | פער 7 | |

### 7.2 נשאי ההדגשה
- **חלודה:** שמיכת הכיסא (Pecan או Coffee) והשטיח (ממלא מקום). **זית:** הצמח בעציץ ועל המדף (מילוי).
- **סיבים (0.5% ומעלה):** העציץ, הסל, הפח, מחזיק העיתונים וקופסאות הקש, חמישה. **מקרמה:** מחזיק העיתונים. **פליז:** אין.

### 7.3 בריף הסצנה
- **מצלמה:** ‏W0 ‏(‎−0.825, 9.85, 1.10), ‏yaw 0, ‏24 מ"מ, חזית סימטרית. החלון חתוך בשוליים השמאליים.
- **האדריכלות:** אורן ישן, קורות, טיח חמר-סיד. השולחן והמדף מובנים מעץ מנגו כהה בשמן (תוכנית ב'), וכיסא קנה.
- **האור:** ‏16:00. וילון הקנים מגולגל עד חצי, ורצועה אחת של פסים רכים חוצה את השולחן ואת שמיכת הכיסא. תלויית הראטן ומנורת הבמבוק דולקות.
- **רגע הגיבור:** הפסים על השולחן: כוס העטים הקלועה, מגש השיטה וצלוחית החרס, עם קבוצה אי-זוגית על המדף (קופסאות הקש, אגרטל החול, צלחת הראטן).

### 7.4 הפערים
תחת `work`: 1. וילון קנים ל-120 (חוסם); 2. מנורת שולחן; 3. תלויה שנייה עד 28; 4. הדפס שלישי (PR1); 5. פח שני; 6. קופסאות מדף שניות; 7. כלי לנר; 8. אפשרות שנייה לתומכי הספרים ולמחזיק העיתונים.

## 8. הכניסה והמסדרון (תחנה אחת, ENT20, יעד 14–16)
### 8.1 הבחירה
| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | הציר, ומה עוד | לקנייה |
| --- | --- | --- | --- | --- | --- |
| wall-hooks | `wall-hooks-cj-walnut-block-peg-set-of-4` **7.5**, "מתלה יתדות עץ" כהה | `wall-hooks-cj-rattan-oval-frame-3-hooks-40` **7.5**, מסגרת ראטן | `wall-hooks-aliexpress-pine-oval-pegs-4pcs` **7.0**, אורן | חומר וצורה. היתדות ריקות | מ"ח · לבדוק · כן↓ (25%) |
| wall-sconce | `wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640` **8.0** | `kitchen-sconce-aliexpress-natural-woven-bohemian-rattan-778712` **8.0**, על פליז | `wall-sconce-aliexpress-rattan-bamboo-wall-lamp-671943` **7.5** | צורה. מחווטת, התקנת חשמלאי | לבדוק (CE) ×3 |
| bench-throw | `bedspread-cj-waffle-gauze-fringe-150x200` Deep Chestnut **8.0** | `bench-throw-cj-openwork-knit-fringe-throw` (beige) **7.0** | `bedspread-cj-muslin-blanket-beige-150x200` **7.5** | גוון וטקסטורה | כן · לבדוק · כן |
| basket | `zendrop-2883892` **8.0**, בטן קש ים 38 | `basket-cj-two-tone-rope-jute-white-30` **7.0** | `basket-cj-jute-cotton-rope-cylinder-30-hall` (jute) **7.0** | קליעה. ה-38 מעל המעטפה (34): הספסל של הבוהו קבוע, ונרשם עם מעטפה של 38 | כן↓ · כן↓ · לבדוק |
| planter | `planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope` **7.0**, 23×40 | — | — | פער 7 | לבדוק |
| console-vessel | `nightstand-vase-cj-wabi-stoneware-flared-23` **7.0**, "כד חרס" | `vase-cj-white-textured-jar` **7.5** | — | גבעולים (מילוי). גובה 23 גבולי מול 25–35: לבדוק בפריים | לבדוק · כן↓ |
| key-tray | `key-tray-aliexpress-acacia-oval-tray-590290` **7.5**, "מגשי שיטה" | `key-tray-cj-black-walnut-tray-20x13` **7.0** | — | תמיד ריק | לבדוק (מלאי 7) · כן, מ"ח |
| framed-art (מעל הקונסולה, קישוט קלוע) | `wall-decor-cj-braided-corn-husk-round-40` **7.5** | — | — | לא אחד מקישוטי הסלון, כי HDx רואה את הסלון. לרישום | לבדוק |
| runner-rug | **ממלא מקום:** ראנר קילים 70×260, "ראנר קילים על האריחים" | `runner-rug-ikea-lohals-jute-80x250` **7.0** | — | | ממלא מקום · לבדוק |
| ceiling-light (מעבר) | `ceiling-lights-aliexpress-retro-led-bamboo-woven-086617` (יחידה) **8.0** | `ceiling-light-aliexpress-semi-circular-natural-handmade-958145` **7.5** | — | גשר עם המסדרון | כן (52%) · לבדוק |
| door-mat (D0-B, לרישום) | `door-mat-ikea-aebelnaes-coir-60x90` **7.0** | `door-mat-homecenter-kedem-8-arches-coir-45x75` **7.0**, קשתות | — | | לבדוק ×2 |
| gallery-art (מסדרון) | `gallery-art-aliexpress-boho-leaves-abstract-set3-575303` **8.0**, "שלושה הדפסי אדמה" | — | — | בהומוגרפיה. פער 6 | PR1 |
| gallery-stool (מסדרון) | `gallery-stool-cj-cane-seat-round-stool-32x45` (Walnut Color) **8.0**, מושב קנה | — | — | שאר השרפרפים מעץ גנרי 6.0–6.5 | לבדוק |
| ceiling-lights (מסדרון, זוג) | `ceiling-lights-aliexpress-retro-led-bamboo-woven-086617` **8.0** | `ceiling-light-aliexpress-semi-circular-natural-handmade-958145` (זוג) **7.5** | — | | כן · לבדוק |
| runner-rug (מסדרון) | **ממלא מקום:** ראנר קילים | — | — | | ממלא מקום |
| table-lamp | **ריקה** | | | פער 1 | |
| bench-cushion | **ריקה** | | | הכריות במראה פשתן 6.5. פער 2 | |
| umbrella-stand | **ריקה** | | | הדלי המשושה 6.5. פער 3 | |
| exterior-wall-light (D0-B, לרישום) | **ריקה** | | | פער 4 | |
| picture-lights (מסדרון) | **ריקה** | | | השחורות 4.0; ה-satin gold ‏6.5. פער 5 | |
| storage-boxes | קטלוג בלבד | | | אין רצפה של הכניסה בפריים, כמו במודרני החם | |
| console, bench | קבועים (תוכנית ב') | | | | |

**הספירה:** ‏13 מוצרים עם כרטיס, ושני ממלאי מקום. עם חמשת הפערים, 18.

### 8.2 נשאי ההדגשה
- **חלודה או טרקוטה:** הראנר (ממלא מקום) והאריחים המצוירים בכל שילוב, ושמיכת הספסל בברירת המחדל. במסדרון: ההדפסים.
- **זית:** הגבעולים בכד והצמח בעציץ (מילוי).
- **סיבים ב-HDx:** המנורה, הסל, העציץ, הקישוט מעל הקונסולה, ומסגרת הראטן כשנבחרת. **פליז:** רק כשנבחרת מנורת הראטן על הפליז.

### 8.3 בריף הסצנה
- **הפריימים, כמו שנרשמו במודרני החם:** ‏D0-B ‏(7.40, 8.15, 1.20), ‏yaw 90, מבחוץ; ‏HDx-B ‏(2.462, 8.15, 1.20), ‏yaw 25, מנוחה אל הסלון; ‏HT-B ‏(3.60, 8.15, 1.20), תקריב הספסל; ‏HC-B, אל המסדרון. כולם 24 מ"מ.
- **D0-B:** דלת עץ כבדה בלוחות אנכיים בגוון הקורות, ידית ברזל, קיר טיח על אבן, אדנית טרקוטה אחת עם בוגנוויליה (Bible 2.1). בית שגרים בו (FB6): בלי שער מגולף ובלי פנסי מוזאיקה. השטיחון (לרישום) על ציר הדלת. המנורה החיצונית מחכה למוצר, ועד אז הקיר בלי מנורה.
- **HDx-B:** הספסל (מנגו, קבוע) עם שמיכת הגזה ב-Deep Chestnut מקופלת בקצה, יתדות האגוז הריקות מעליו, מנורת הראטן דולקת, וסל הקש מתחת. הקונסולה עם כד החרס והגבעולים ומגש השיטה. ראנר הקילים על האריחים מוביל אל הסלון, שהוא הנקודה הבהירה בפריים (פרק 7).
- **HC-B והמסדרון:** טיח, האריחים ממשיכים, בלי קורות (2.70). שלושת הדפסי האדמה, שרפרף הקנה מתחתם, ושתי מנורות הבמבוק הצמודות.
- **האור:** אור עקיף מחלון הגג, והמנורות דולקות.

### 8.4 הפערים
תחת `entrance`: 1. מנורת שולחן; 2. כרית ספסל; 3. מעמד מטריות; 4. מנורת קיר חיצונית IP44; 5. מנורות תמונה; 6. עוד סט הדפסים לגלריה (PR1); 7. עציץ שני; 8. שרפרף שני.

## 9. התוכנית המתומחרת לבית (SPEND2)
**המחירון:** ‏`docs/proposals/four-styles-plan-2026-12-01.md` ‏§3: פלייט 650, גיבור 650, עריכה 400, תמונת סטודיו כ-320.
**השיטה בכל חדר, כמו M0-N:** פלייט של המעטפת בשעה, גיבור עם רפרנסי ה-SKU וה-clay, עריכות קבוצה, וגלגל לדוגמה אחד: שתי וריאציות כעריכות בתוך ההקשר (800) ושלוש תמונות סטודיו. הדפסים בהומוגרפיה בקוד (0). התקרה של כל חדר היא הצפי ועוד 25%.
**הסדר, לפי FB21:** סלון (כבר בתקציב FB41) ← מטבח ← רחצה ← שינה ← ילד ← ילדה ← עבודה. הכניסה היא ההגעה שלפני הסלון, אבל היא מרונדרת אחרונה, כמו בתוכנית הנורדית: היא תלויה בקונספט הדלת (FB5, ‏FB6). עד אז נכנסים לבית הבוהו בהחלפת סגנון בסלון.

| # | חדר | פריימים | רינדור | הגלגל לדוגמה, ותמונות סטודיו | צפי | תקרה |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | מטבח ואוכל | D1-B, ‏D2-B | 2 פלייטים, 2 גיבורים, 3 עריכות: 3,800 | התלויה: 800 + שלוש תמונות 960 | 5,560 | 6,950 |
| 2 | רחצה | B1-B, ‏B2-B | 3,800 | וילון המקלחת: 800 + 640 (הסלאב כבר צולם) | 5,240 | 6,550 |
| 3 | שינה | MB0-B, ‏MB1-B | 2 פלייטים, 2 גיבורים, 4 עריכות (נאמנות הטאפטינג): 4,200 | השמיכה: 800 + 320 (Green ו-Clay כבר צולמו) | 5,320 | 6,650 |
| 4 | ילד | K-boy-B | 650 + 650 + 2 עריכות: 2,100 | השמיכה: 800 + 0 (שלושתן צולמו) | 2,900 | 3,625 |
| 5 | ילדה | K-girl-B | עריכת צבע לפלייט של הילד 400, גיבור 650, 2 עריכות: 1,850 | השמיכה: 800 + 320 (המוסלין) | 2,970 | 3,713 |
| 6 | עבודה | W0-B | 2,100 | שמיכת הכיסא: 800 + 320 | 3,220 | 4,025 |
| 7 | כניסה ומסדרון | D0-B (עם 2 קונספטים זולים לדלת), HDx-B, ‏HT-B, ‏HC-B | ‏D0: ‏1,300 + 800; ‏HDx: ‏1,300 + 800; ‏HT: ‏650 + 400; ‏HC: ‏1,300. סה"כ 6,550 | שמיכת הספסל: 800 + 640 | 7,990 | 9,988 |
| | **סה"כ** | **12 פריימים** | **24,400** | **8,800** (עריכות 5,600, סטודיו 3,200) | **33,200** | **41,500** |

- **מה חוסכות תמונות הסטודיו של המודרני החם:** ‏11 תמונות בגלגלים של התוכנית הזו (הסלאב ברחצה, Green ו-Clay בשינה, שלוש השמיכות של הילד, שתיים של הילדה, Pecan ו-Coffee בעבודה, ו-Deep Chestnut בכניסה): **כ-3,520**. בגלגלים שיבואו אחר כך (FB28) עוד כ-17 SKU כבר צולמו (אגרטל החרס, החול והלבן, ציפת הפשתן הטבעי, הציפיות, מתקני החול, אגרטלי הניצן, הספלים, הצלחות הגליות, כד הפטינה, יתדות האגוז, מגש האגוז, מדף הספרים, סל הספסל, הצלוחית ועוד): **כ-5,400** נוספים.
- **מה לא בסכום:**
  - קליפי המעבר: תוכנית נפרדת בסקיל `room-transitions`. בנורדי הצפי היה כ-26,100 לכל המסלול וההגעה;
  - תמונות הסטודיו לשאר המוצרים (FB29): בסבבים לפי FB28, באישור נפרד;
  - הסלון: בתוך FB41.
- **הסיכונים:**
  - **הדוגמאות** (הטאפטינג בציפה, הקילים בכרית, הפשטמל, וילון הטאפטינג): כאן המודל ממציא. לכן בדיקת "דוגמה מול SKU" ב-×2, ועריכת נאמנות בתוך התקרה;
  - **הקנים:** בלי וילון קנים שנמכר, השינה והעבודה מחכות, כמו הסלון.
- **השערים:** רינדור רק אחרי אישור 2 לגיליון הזה ואחרי אישור 3 לגיבור הסלון (Bible פרק 11). אישור 3 בשני שערים, כמו בנורדי: (מטבח, רחצה, שינה) ואז (ילדים, עבודה). הכניסה אחרונה, עם קונספט הדלת.

## 10. לרישום אחרי אישור 2 (לא בוצע)
- **מטבח:** שולחן מנגו עגול Ø120 וכיסאות קנה במקום השולחן 160×85 והספסל; `bench-pad` לא בבוהו; ‏`serving-boards` עובר לבוהו.
- **רחצה:** ‏`vanity-tray` ו-`window-sill-vase` עוברות לבוהו.
- **שינה:** הקשת המצוירת במקום החיפוי והמדף; בעמדת `framed-art` קישוט קלוע; ‏`magazine-holder`, ‏`bench-throw` ו-`bench-basket` עוברות לבוהו; ‏`framed-art-2` ואגרטלי המדף לא בבוהו.
- **ילדים:** ‏`pillowcase`, ‏`bookends`, ‏`floor-cushion`, ‏`night-light` ו-`under-desk-bin` עוברות לבוהו.
- **עבודה:** ‏`shelf-vase`, ‏`shelf-object`, ‏`desk-vase`, ‏`desk-dish`, ‏`chair-throw` ו-`desk-candle` עוברות לבוהו; ‏`framed-art-2` לא.
- **כניסה:** ‏`door-mat` ו-`exterior-wall-light` עוברות לבוהו; קישוט קלוע בעמדת `framed-art`; מעטפת הסל מתחת לספסל עד 38.

## 11. לבעלים (3 שאלות)
1. **BOHO-R2, אישור 2 לשאר החדרים בבית הבוהו:** האם לאשר את הבחירה בגיליון הזה, כולל הרישום שבפרק 10?
   - מה שמסומן "לבדוק" עובר בדיקת כלכלה ב-0 טוקנים לפני הפלייט, ומה שנכשל יוצא מהעמדה.
   - **ההמלצה: כן.**
2. **BOHO-KIDS1, האור בחדרי הילדים:** ה-Bible מבקש פסי אור מווילון קנים גם אצל הילדים, אבל בחדר ילדים מותר רק וילון בלי חבל (EN 13120, ‏AP2-NEW). ההצעה: כתם שמש רך דרך וילון רומאי מפשתן בלי חבל, מורם עד חצי.
   - **ההמלצה: כן.** פסי קנים יחזרו רק אם יימצא וילון קנים בלי חבל עם EN 13120.
3. **BOHO-HOUSE1, התקציב לבית (SPEND2):** תקרה אחת של 41,500 (צפי 33,200), חדר אחרי חדר לפי FB21, ותקרת כל חדר היא הצפי ועוד 25%.
   - ההוצאה מתחילה רק אחרי אישור 3 לגיבור הסלון ואחרי שווילון הקנים נמכר.
   - חריגה לא עוברת מחדר לחדר; היא חוזרת לבעלים.
   - **ההמלצה: כן,** עם השחרור אחרי אישור 3 לסלון.
