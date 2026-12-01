# QA: סבב גלגלים 1 וצילומי הסטודיו שפורסמו (2026-12-01)

qa-agent, לפי `briefs/qa-wheels-r1-stills-2026-12-01.md`. ‏0 טוקנים, בלי var2. צילומי ה-SKU נשמרו רק ב-scratchpad ונקראו ב-`python3.12 -I`.

**ההיקף:** 11 גלגלים בשבעה פריימים (21 אפשרויות שאינן ברירת מחדל, ב-7 מניפסטים `manifest-wheels-r1.json`), ו-92 צילומי סטודיו: הסלון, המטבח והרחצה, וכל צילומי אפשרויות הגלגלים, כולל FB20 אחרי הגימור מחדש. ‏30 הצילומים של חדר השינה, הילד, הילדה והעבודה, שהגיעו בזמן הבדיקה (`741d03b5`), לא נבדקו כאן. גם בבנייה `site/dist-artifact/` (16:26).

## השורה התחתונה: **נכשל (בינוני). 14 נכסים מתוך 113.**
- **האפשרויות בחדר (21):** 15 עברו, 4 קלים ו-2 נכשלו. ‏RND2 נבדק מחדש בהרכבה עצמאית: 0 בכל האפשרויות.
- **צילומי הסטודיו (92):** 74 עברו, 6 קלים ו-12 נכשלו.
- **באתר:** כל 11 הגלגלים החדשים מוצגים עם האפשרויות ותמונות הסטודיו שלהם.

## כישלונות: למה, התיקון הקטן ביותר ומי אחראי
| # | נכס | למה | התיקון הקטן ביותר | אחראי |
| --- | --- | --- | --- | --- |
| 1 | M0-W ‏vase: `vase-cj-charcoal-carved` (Style B), השכבה בחדר | בחדר מצוירת צורה אחרת: בטן עגולה ושפה נטויה, כמו Style C ‏(30×25). המוצר שנמכר הוא Style B, חבית גבוהה 32×22, וזו גם תמונת הסטודיו. כך החדר ותמונת הגלגל סותרים זה את זה | עריכה אחת בחדר, עם צילום Style B בלבד כרפרנס (כ-400). או, בהחלטת המעצב: להחליף את האפשרות ל-Style C ‏(`CJJT276474103CX`) ולצלם לה תמונת סטודיו (כ-320) | render-agent, ו-master-designer על הבחירה |
| 2 | B2 ‏vanity-vase: `vanity-vase-cj-wood-fired-stoneware-bud-vase-12`, השכבה בחדר | שפה בהירה סביב הכד ועלי "רפאים" ליד הענף. ב-×2 זה נראה מודבק (במבחן המודבק: SHARP 1.36, ‏GRAIN 0.66) | ב-0 טוקנים: לקצץ את ה-alpha לקו המתאר של הכד, להשלים את השפה מהפלייט ולהסיר את עלי הרפאים. לתקן באותו מעבר את G3 ‏(QW1-L1) | render-agent |
| 3 | צילום `reed-diffuser-cj-travertine-look-bamboo-lid-milktea` (רחצה, במכירה ב-₪69) | הצורה והחומר לא של ה-SKU. בצילום צנצנת רחבה ונמוכה עם מכסה במבוק מעוגל ופסי אוניקס. ה-SKU הוא גליל צר וגבוה בטרוורטין נקבובי, עם מכסה במבוק שטוח וחור למקלות | צילום חוזר אחד מצילום ה-SKU (כ-320) | render-agent |
| 4 | צילום `candle-cj-ribbed-matte-ceramic-candle-cup-9` ושם המוצר באתר | המוצר נמכר ריק (בכרטיס: "without wax", והשעווה היא מילוי). בצילום מופיע נר עם שעווה ופתיל, ובאתר הוא נקרא "נר בכלי קרמיקה", בלי "לא כלול במוצר". הלקוח יקנה נר ויקבל כלי ריק | ב-0 טוקנים: שם כמו "כלי קרמיקה לנר", והערה "בתמונה: נר. לא כלול במוצר." כמו בפמוטים. צילום חוזר לא נדרש | sourcing-agent (השם בכרטיס), frontend-dev (ההערה), דרך המנהל |
| 5 | צילום `pendant-cj-silk-ribbed-pumpkin-40-50cm-warm-light` (ברירת המחדל בגלגל המטבח, FB20) | הילת אור על הרקע סביב האהיל והמוט, וכתם אור מתחת למנורה. נראה ב-×1 בגלגל, וזה נוגד את FB29. הוא היחיד מ-FB20 שלא נחתך מחדש. ב-backlog הוא רשום כנמוך (STUDIO-L2), אבל הלקוח רואה אותו | מט לאהיל הדולק (כ-50, לפי ה-manifest) וחיתוך מחדש, או צילום חוזר (כ-320) | render-agent |
| 6 | שלושה צילומי `framed-art-aliexpress-misty-landscape-386242-work-08/01/02` (גלגל העבודה, FB20) | (א) ההדפס הוא תמונת הליסטינג עצמה: 188–538 נקודות תואמות, ו-NCC ‏0.99. כלומר פיקסלים של ספק בקובץ בריפו, וגם בבנייה לשיתוף (`dist-share`, ‏FB34: "אין בה תמונות ספק"). (ב) מוצג במסגרת אגוז עם פספרטו, אבל ה-SKU הוא `30x40-no-frame`. זה מה שנפסל ב-631735. (ג) פינות המסגרת ב-r ‏0.515, ולכן עיגול הגלגל (r ‏0.5) חותך אותן | צילום חוזר של שלושתם בלי מסגרת, ב-var2 עם ה-SKU כרפרנס בלבד, כמו 631735 (כ-3×320). עד אז, להוציא אותם מהבנייה לשיתוף | render-agent; frontend-dev לבנייה לשיתוף |
| 7 | שישה צילומים: `planter-cj-cement-ribbed-belly`, ‏`toothbrush-cup-cj-silver-travertine-cup`, ‏`floor-vase-cj-wabi-sabi-floor-vase-white`, ‏`bin-cj-bent-walnut-round-swing-lid`, ‏`magazine-holder-cj-gunmetal-leather-strap`, ‏`floor-lamp-cj-pleated-walnut-stem-158` | המוצר בצילום הוא צילום ה-SKU על רקע חדש: אותו גרעין, אותן נקודות ואותם סיבים. בעציץ יש 501 נקודות תואמות ו-NCC בתדר גבוה 0.58, ובשאר 0.34–0.45. כלומר פיקסלים של ספק. הלקוח לא רואה את זה, אבל זה חוסם את `HD_PUBLIC=1` ואת הבנייה לשיתוף (IMG1, ‏FB34). בעציץ גם הזווית היא של ה-SKU, והפה לא נראה מ-30° (מפרט 3.1, שורה 9) | החלטת המנהל: האם עריכה של var2 ששומרת את פיקסלי הצילום נחשבת "שלנו". אם לא, לצלם שוב בזווית A של המפרט, עם ה-SKU כרפרנס בלבד (כ-6×320). עד אז, לא בבנייה לשיתוף | המנהל; render-agent |

## מה עבר (בדיקות עצמאיות)
- **RND2, הרכבה מחדש מהמניפסטים:**
  - כל אחת מ-21 האפשרויות: 0 פיקסלים שהשתנו מחוץ לאזור (השכבה והצל, שלה ושל ברירת המחדל).
  - הסתרת אפשרות: 0 שינויים מחוץ לאזור שלה.
  - בתצוגה עם הגריידינג של FB16 והזוהרים (כולל הורדת הזוהר של מנורת ברירת המחדל ב-MB0): 0.
  - האזורים של גלגלים באותו פריים לא חופפים. ב-M0-W, ‏MB0 ו-B2 הורכבו 5 צירופים אקראיים, וכולם נראים טבעיים ב-×1.
- **האתר (`site/dist-artifact/`):**
  - 18 גלגלים, ובהם 11 החדשים, כל אחד עם 3 אפשרויות (לילד 2).
  - לכל אפשרות תמונת סטודיו. כל ספרייט סטודיו זהה לצילום בריפו (MAD ≤ ‏1).
  - כל ספרייט של אפשרות בחדר זהה לשכבה שלה בריפו (MAD ≤ ‏5.2, הפרש של webp; מול ברירת המחדל 12–45).
- **הסט של צילומי הסטודיו:**
  - הרקע זהה בכל 92: ‏L\* ‏91.9, ‏a\* ‏1.0, ‏b\* ‏6.9, בלי שיפוע.
  - בלי טבעת אור (ΔL\* ≤ ‏0.86 בטבעת 4–40 פיקסלים), חוץ מהפנס של המטבח (#5).
  - כל המוצרים שלמים.
  - המילוי 0.68–0.77, חוץ מהחריגים ב-QW1-L6.
- **בלי פיקסלים של ספק בשכבות החדר:** בכל 21 האפשרויות, לכל היותר 19 נקודות תואמות, וזה רעש.
- **מידות:** הגבהים והרוחבים בחדר תואמים לכרטיס, ביחס לברירת המחדל: האגרטלים, המנורות, השטיחים, המגבות והשטיחון.

## לידיעה
- **ההדפסים בחדרים** (TL2356 ב-M0-W, ‏386242 ב-W0 וב-D1) מוכנסים בקוד מקבצי הליסטינג, והם גם בבנייה לשיתוף. זה קיים מקודם ולא בהיקף הבדיקה, אבל זו אותה סוגיה של FB34.
- **מבחן המודבק** סימן ב-D1 שורת SHADOW אחת, ובשטיחים של W0 שורות EDGE. בעין, ב-×2, אין פגם (LFIX-L3).
- **הבדיקות של הריפו** לא הורצו שוב (EFF2). frontend-dev הריץ על הבנייה הזו vitest ‏610 ו-e2e של mock10–13.

## נמוכים שנרשמו ב-`status/backlog-low.md`
QW1-L1 עד QW1-L6. לכל אחד יש שורה בטבלאות למטה.

## טבלה 1: האפשרויות בחדר (21)
| פריים | גלגל | אפשרות | RND2 בחוץ (שכבה / הסתרה / תצוגה) | ציון מודבק | תוצאה | למה |
| --- | --- | --- | --- | --- | --- | --- |
| M0-W | pendant | `pendant-cj-pleated-pumpkin-lantern-40` | 0 / 0 / 0 | 1.0 | **קל** | נאמן (קפלים, 40) ודולק, בגודל סביר מול התוף 50. ה-alpha כולל את צללית התוף הישן (טיח באטימות מלאה), ולכן מסכת הנגיעה גדולה מהאהיל: QW1-L2 |
| M0-W | pendant | `pendant-cj-scalloped-pleated-bell` | 0 / 0 / 0 | 1.26 | **קל** | נאמן, כולל כדור הקרמיקה. אותה צללית תוף ב-alpha: QW1-L2 |
| M0-W | vase | `vase-cj-charcoal-carved` | 0 / 0 / 0 | 4.0 | **נכשל** | בחדר צוירה צורה אחרת: בטן עגולה ושפה נטויה (כמו Style C, ‏30×25), ולא החבית הגבוהה של Style B ‏(32×22) שנמכרת ושמופיעה בתמונת הסטודיו |
| M0-W | vase | `vase-cj-white-plum-hand-thrown` | 0 / 0 / 0 | 2.0 | **קל** | מייפינג לבן ונאמן ב-×1. ב-×2 הרגל רחבה מהמותן הצרה של ה-SKU: QW1-L3 |
| M0-W | accent-sconces | `accent-sconces-cj-travertine-block-updown-8x16` | 0 / 0 / 0 | 4.0 | **עבר** | בלוק טרוורטין Type B, ‏16 ס"מ. השטיפה בקוד. "NOT lit" ו-GRAIN הם הגוף האטום ומרקם האבן |
| M0-W | accent-sconces | `accent-sconces-cj-ribbed-travertine-half-cylinder-wood-bracket` | 0 / 0 / 0 | 2.0 | **עבר** | חצי גליל מחורץ על זרוע עץ, כמו ה-SKU, בגובה ברירת המחדל |
| D1 | centerpiece-vase | `nightstand-vase-aliexpress-handmade-wabi-sabi-vase-665862` | 0 / 0 / 0 | 5.44 | **עבר** | בקבוק חול נאמן, ‏24.5 מול 26 של האמפורה. SHARP/GRAIN חריגים במבחן, אבל ב-×2 קרמיקה מט חלקה, לא גזיר |
| D1 | centerpiece-vase | `centerpiece-vase-cj-matte-frosted-tapered-28` | 0 / 0 / 0 | 6.14 | **עבר** | חרוט שחור מט נאמן. שורת SHADOW אחת במבחן, לא נראית בעין ב-×2 |
| B2 | bath-towels | `bath-towels-cj-waffle-cotton-milky-white-70x140-milky-white` | 0 / 0 / 0 | 4.0 | **עבר** | ופל לבן-חלבי נאמן, הקיפול כמו ברירת המחדל |
| B2 | bath-towels | `bath-towels-cj-honeycomb-waffle-cotton-70x140` | 0 / 0 / 0 | 3.0 | **עבר** | חלת דבש בקפה נאמנה. GRAIN 8.8 הוא המרקם |
| B2 | vanity-vase | `vanity-vase-aliexpress-sand-oat-bud-vase-g-series` | 0 / 0 / 0 | 6.0 | **קל** | G3 נאמן, בגודל הכרטיס. עלים "רפאים" בהירים ליד הענף ושפה בהירה קלה מימין, ב-×2 בקושי: QW1-L1 |
| B2 | vanity-vase | `vanity-vase-cj-wood-fired-stoneware-bud-vase-12` | 0 / 0 / 0 | 4.09 | **נכשל** | הצורה נאמנה, אבל סביב הכד יש שפה בהירה ועלי "רפאים" ליד הענף, שנראים ב-×2 כמודבק (SHARP 1.36, ‏GRAIN 0.66) |
| B1 | bath-mat | `bath-mat-cj-tufted-cotton-frame-beige-40x60-beige` | 0 / 0 / 0 | 3.77 | **עבר** | שמנת עם מסגרת מורמת, כמו ה-SKU |
| B1 | bath-mat | `bath-mat-cj-tufted-cotton-frame-beige-40x60-line-camel` | 0 / 0 / 0 | 0.01 | **עבר** | שוליים לבנים ופאנל קאמל מצולע, כמו ה-SKU |
| MB0 | bedside-sconces | `wall-sconce-cj-travertine-dome-15-alt` | 0 / 0 / 0 | 1.0 | **עבר** | כיפת טרוורטין 15 עם הילה, בגודל הכרטיס. האור של ברירת המחדל נשאר |
| MB0 | bedside-sconces | `wall-sconce-cj-travertine-disc-25` | 0 / 0 / 0 | 5.32 | **עבר** | דיסק 25 עם מרכז עץ (Style A), בגודל סביר |
| MB0 | sill-vase | `vase-cj-black-matte-stoneware-jar-30-style4` | 0 / 0 / 0 | 1.7 | **עבר** | כד שחור Style4 נאמן, ‏30 מול 24.7 של העמוד |
| MB0 | sill-vase | `vase-aliexpress-vintage-distressed-clay-vase-589009-l` | 0 / 0 / 0 | 2.89 | **עבר** | חרס בשמנת נאמן. שורת EDGE אחת במבחן, לא נראית בעין |
| W0 | rug | `rug-ikea-tidtabell-wool-beige-170x240` | 0 / 0 / 0 | 5.0 | **עבר** | אריג שטוח בבז' עם פסים. EDGE x4 הוא הסימון היתר הידוע בשטיחים (LFIX-L3), ב-×2 נקי סביב רגלי הכיסא |
| W0 | rug | `rug-foxhome-connie-cotton-natural-160x240` | 0 / 0 / 0 | 4.1 | **עבר** | דוגמה מורמת נאמנה. EDGE x7, כמו בשורה הקודמת |
| K-boy | pillowcase | `pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki` | 0 / 0 / 0 | 3.66 | **עבר** | צביעה בקוד של שכבת ברירת המחדל, הגוון לפי צילומי ה-SKU |

## טבלה 2: צילומי הסטודיו (92)
| חדר / עמדה | צילום | מילוי | תוצאה | למה |
| --- | --- | --- | --- | --- |
| living-room / cushions | `set-B` | 0.714 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / cushions | `set-A` | 0.714 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / cushions | `set-C` | 0.75 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / hand-towel | `hand-towel-aliexpress-pure-linen-towel-38x55-caramel` | 0.716 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / hand-towel | `hand-towel-aliexpress-pure-linen-towel-38x55-linen` | 0.716 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / hand-towel | `tea-towel-cj-waffle-cotton-beige-45x65-pair-khaki` | 0.714 | **עבר** | FB20, מגבת אחת. הוחלף באתר בצילום הזוג (khaki-pair) |
| dining / dining-pendant | `pendant-cj-silk-ribbed-pumpkin-40-50cm-warm-light` | 0.72 | **נכשל** | הילת אור על הרקע סביב האהיל והמוט, וכתם אור מתחתיו. נראה ב-×1 בגלגל של המטבח. ‏FB20 שלא נחתך מחדש (fb29_recut not_done) |
| dining / dining-pendant | `pendant-cj-scalloped-pleated-bell-45` | 0.68 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| boy / bedspread | `bedspread-cj-waffle-gauze-fringe-150x200-deep-chestnut-brown` | 0.715 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| boy / bedspread | `bedspread-cj-waffle-gauze-fringe-150x200-coffee` | 0.742 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| boy / bedspread | `bedspread-cj-waffle-gauze-fringe-150x200-green` | 0.713 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| girl / bedspread | `bedspread-cj-waffle-gauze-fringe-150x200-linen-brown` | 0.713 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| girl / bedspread | `bedspread-cj-waffle-gauze-fringe-150x200-deep-chestnut-brown` | 0.715 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| girl / bedspread | `bedspread-cj-waffle-gauze-fringe-150x200-pink` | 0.772 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| master / throw | `sofa-cover-cj-cotton-muslin-fringe-pecan-150x200` | 0.73 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| master / throw | `sofa-cover-cj-cotton-muslin-fringe-flax-brown-150x200` | 0.708 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| master / throw | `sofa-cover-cj-cotton-muslin-fringe-clay-150x200` | 0.714 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| work / framed-art | `framed-art-aliexpress-misty-landscape-386242-work-08-30x40` | 0.792 | **נכשל** | ההדפס הוא תמונת הליסטינג עצמה (188 נקודות, NCC ‏0.99), גם בבנייה לשיתוף. מוצג במסגרת אגוז ופספרטו, שלא נמכרים (30x40-no-frame). פינות המסגרת ב-r ‏0.515, כך שעיגול הגלגל חותך אותן |
| work / framed-art | `framed-art-aliexpress-misty-landscape-386242-work-01-30x40` | 0.792 | **נכשל** | כמו 08: פיקסלים של הליסטינג (319 נקודות, NCC ‏0.99), מסגרת שלא נמכרת, והפינות נחתכות בעיגול |
| work / framed-art | `framed-art-aliexpress-misty-landscape-386242-work-02-30x40` | 0.791 | **נכשל** | כמו 08: פיקסלים של הליסטינג (538 נקודות, NCC ‏0.996), מסגרת שלא נמכרת, והפינות נחתכות בעיגול |
| living-room / pendant | `pendant-cj-tiered-fabric-drum` | 0.614 | **עבר** | תוף מדורג נאמן, דולק, בלי הילה. המילוי 0.61, בגלל הכבל |
| living-room / pendant | `pendant-cj-pleated-pumpkin-lantern-40` | 0.701 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / pendant | `pendant-cj-scalloped-pleated-bell-45` | 0.68 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / vase | `vase-cj-textured-white-stoneware` | 0.735 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / vase | `vase-cj-charcoal-carved` | 0.732 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / vase | `vase-cj-white-plum-hand-thrown` | 0.734 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / accent-sconces | `accent-sconces-aliexpress-travertine-cylinder-walnut-choice` | 0.641 | **עבר** | נאמן, יחידה אחת (כמו המחיר), כבויה (STUDIO-L2). המילוי 0.63–0.66 מתחת ל-0.68 בגלל זווית C, בלי פגם נראה |
| living-room / accent-sconces | `accent-sconces-cj-travertine-block-updown-8x16` | 0.633 | **עבר** | נאמן, יחידה אחת (כמו המחיר), כבויה (STUDIO-L2). המילוי 0.63–0.66 מתחת ל-0.68 בגלל זווית C, בלי פגם נראה |
| living-room / accent-sconces | `accent-sconces-cj-ribbed-travertine-half-cylinder-wood-bracket` | 0.685 | **עבר** | נאמן. הצל על הקיר מגיע ל-r ‏0.503, ופס דק ממנו נחתך בעיגול: QW1-L6 |
| dining / centerpiece-vase | `nightstand-vase-cj-unglazed-white-amphora-26` | 0.733 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / centerpiece-vase | `nightstand-vase-aliexpress-handmade-wabi-sabi-vase-665862` | 0.722 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / centerpiece-vase | `centerpiece-vase-cj-matte-frosted-tapered-28` | 0.744 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / curtains | `curtains-aliexpress-linen-blend-s-fold-180502` | 0.731 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / framed-art | `framed-art-aliexpress-frameless-minimalist-wall-art-631735` | 0.743 | **עבר** | TL2356-1/2/3 נאמנים וללא מסגרת. אין פיקסלים של ספק (NCC בתדר גבוה 0.04) |
| living-room / floor-lamp | `floor-lamp-cj-pleated-walnut-stem-158` | 0.722 | **נכשל** | עותק כמעט מדויק של צילום ה-SKU על רקע חדש (אותו גרעין ואותן נקודות; 11 נקודות תואמות, NCC בתדר גבוה 0.37). כלומר פיקסלים של ספק (המוט והבסיס זהים לצילום) |
| living-room / planter | `planter-cj-cement-ribbed-belly` | 0.736 | **נכשל** | עותק כמעט מדויק של צילום ה-SKU על רקע חדש (אותו גרעין ואותן נקודות; 501 נקודות תואמות, NCC בתדר גבוה 0.58). כלומר פיקסלים של ספק. גם הזווית של ה-SKU: הפה לא נראה מ-30° (מפרט 3.1/9) |
| living-room / coffee-table | `coffee-table-idana-javorina-olia-natural` | 0.754 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / basket | `basket-cj-jute-rope-cylinder` | 0.734 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / magazine-holder | `magazine-holder-cj-gunmetal-leather-strap` | 0.75 | **נכשל** | עותק כמעט מדויק של צילום ה-SKU על רקע חדש (אותו גרעין ואותן נקודות; 44 נקודות תואמות, NCC בתדר גבוה 0.34). כלומר פיקסלים של ספק (אותן רצועות ומסמרות) |
| living-room / bowl | `bowl-cj-matte-black-bowl-20` | 0.721 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| living-room / candle-holders | `candle-holders-cj-travertine-pedestal` | 0.692 | **עבר** | זוג (set of 2), עם נרות ו"לא כלול" באתר. שוקף בקוד, וזה בסדר לפריט סימטרי |
| bath / bath-towels | `bath-towels-cj-waffle-cotton-milky-white-70x140-brown` | 0.722 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / bath-towels | `bath-towels-cj-waffle-cotton-milky-white-70x140-milky-white` | 0.688 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / bath-towels | `bath-towels-cj-honeycomb-waffle-cotton-70x140` | 0.734 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / vanity-vase | `vanity-vase-cj-matte-black-pottery-bud-vase-10` | 0.736 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / vanity-vase | `vanity-vase-aliexpress-sand-oat-bud-vase-g-series` | 0.728 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / vanity-vase | `vanity-vase-cj-wood-fired-stoneware-bud-vase-12` | 0.797 | **עבר** | נאמן. המילוי 0.80, ‏r ‏0.488, מעל המפרט ובלי פגם נראה: QW1-L6 |
| bath / bath-mat | `bath-mat-cj-tufted-cotton-frame-beige-40x60-khaki` | 0.763 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / bath-mat | `bath-mat-cj-tufted-cotton-frame-beige-40x60-beige` | 0.757 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / bath-mat | `bath-mat-cj-tufted-cotton-frame-beige-40x60-line-camel` | 0.56 | **עבר** | נאמן ל-Line Camel. ה"מילוי 0.56" במדידה הוא הלבן על הקרם, ובעין כ-0.73 |
| dining / mug-set | `mug-set-cj-sandy-stoneware-mug-glazed-rim-set3` | 0.722 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / serving-boards | `serving-boards-cj-black-walnut-paddle-pair-39-34` | 0.731 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / cutting-boards | `cutting-boards-aliexpress-2pcs-1pc-wooden-cutting-280363` | 0.71 | **קל** | שני קרשים, אבל ה-SKU הוא L, יחידה אחת (qty 2 בחדר). לפי 2.3 מוצג אחד. עוד לא במכירה: QW1-L5 |
| dining / condiment-set | `condiment-set-cj-rubberwood-mill-pair-6in` | 0.698 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / condiment-set | `condiment-set-cj-kiln-stoneware-oil-cruet-trio` | 0.726 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / counter-vessel | `counter-vessel-cj-white-textured-jar` | 0.716 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / paper-towel-holder | `paper-towel-holder-aliexpress-solid-wood-slotted-paper-towel-stand` | 0.731 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / key-tray | `key-tray-cj-black-walnut-tray-20x13` | 0.723 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / soap-dispenser | `soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle` | 0.73 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / bowl | `bowl-cj-glutinous-white-belly-bowl-21` | 0.719 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / floor-vase | `floor-vase-cj-wabi-sabi-floor-vase-white` | 0.724 | **נכשל** | עותק כמעט מדויק של צילום ה-SKU על רקע חדש (אותו גרעין ואותן נקודות; 32 נקודות תואמות, NCC בתדר גבוה 0.45). כלומר פיקסלים של ספק |
| dining / table-runner | `table-runner-aliexpress-french-linen-stonewash-40x140` | 0.743 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / bench-pad | `bench-pad-aliexpress-linen-look-box-cushion-130x35x5` | 0.731 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / candle-holders | `candle-holders-aliexpress-matte-black-iron-pillar-set2` | 0.755 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / canisters | `zendrop-2814530` | 0.688 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / tableware-set | `tableware-set-aliexpress-kiln-corrugated-stoneware-set-300525` | 0.724 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| dining / tea-towel | `tea-towel-aliexpress-pure-linen-towel-38x55` | 0.724 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / shower-dispensers | `shower-dispensers-cj-sand-ribbed-ceramic-pump-bottle` | 0.722 | **עבר** | שלושה בקבוקים, כמו שהכרטיס מוכר את סט הנישה. נאמן |
| bath / vanity-sconces | `vanity-sconces-aliexpress-wabi-sabi-yellow-marble-037853` | 0.714 | **עבר** | זוג, כמו המחיר (price for the pair). נאמן |
| bath / shower-curtain | `shower-curtain-aliexpress-linen-blend-slub-panel-200x270` | 0.718 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / storage-basket | `storage-basket-cj-two-tone-cotton-rope-basket-38x25x23` | 0.763 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / vanity-tray | `vanity-tray-cj-travertine-organic-tray-24` | 0.772 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / toothbrush-cup | `toothbrush-cup-cj-silver-travertine-cup` | 0.729 | **נכשל** | עותק כמעט מדויק של צילום ה-SKU על רקע חדש (אותו גרעין ואותן נקודות; 100 נקודות תואמות, NCC בתדר גבוה 0.41). כלומר פיקסלים של ספק |
| bath / towel-ring | `towel-ring-aliexpress-1-2pcs-bathroom-towel-842335` | 0.732 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / bin | `bin-cj-bent-walnut-round-swing-lid` | 0.725 | **נכשל** | עותק כמעט מדויק של צילום ה-SKU על רקע חדש (אותו גרעין ואותן נקודות; 30 נקודות תואמות, NCC בתדר גבוה 0.36). כלומר פיקסלים של ספק (אותם סיבי אגוז) |
| bath / toilet-paper-stand | `toilet-paper-stand-aliexpress-matte-black-freestanding-toilet-paper-stand-with` | 0.729 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / ledge-planter | `ledge-planter-aliexpress-retro-ceramic-flower-vase-228781` | 0.722 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / candle | `candle-cj-ribbed-matte-ceramic-candle-cup-9` | 0.708 | **נכשל** | נמכר ריק (בכרטיס: without wax, השעווה היא מילוי), אבל הצילום מראה נר עם שעווה ופתיל. באתר השם הוא "נר בכלי קרמיקה", בלי "לא כלול במוצר" |
| bath / reed-diffuser | `reed-diffuser-cj-travertine-look-bamboo-lid-milktea` | 0.741 | **נכשל** | צורה וחומר שונים מה-SKU: צנצנת רחבה ונמוכה עם מכסה במבוק מעוגל ופסי אוניקס. ה-SKU הוא גליל צר וגבוה בטרוורטין נקבובי, עם מכסה במבוק שטוח. המוצר במכירה (₪69) |
| bath / toilet-brush | `toilet-brush-cj-fluted-ceramic-holder-black-handle` | 0.753 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| bath / hand-towel | `tea-towel-cj-waffle-cotton-beige-45x65-pair-khaki-pair` | 0.763 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| master / bedside-sconces | `wall-sconce-cj-travertine-cone-walnut` | 0.645 | **עבר** | נאמן, יחידה אחת (כמו המחיר), כבויה (STUDIO-L2). המילוי 0.63–0.66 מתחת ל-0.68 בגלל זווית C, בלי פגם נראה |
| master / bedside-sconces | `wall-sconce-cj-travertine-dome-15-alt` | 0.663 | **עבר** | נאמן, יחידה אחת (כמו המחיר), כבויה (STUDIO-L2). המילוי 0.63–0.66 מתחת ל-0.68 בגלל זווית C, בלי פגם נראה |
| master / bedside-sconces | `wall-sconce-cj-travertine-disc-25` | 0.652 | **עבר** | נאמן, יחידה אחת (כמו המחיר), כבויה (STUDIO-L2). המילוי 0.63–0.66 מתחת ל-0.68 בגלל זווית C, בלי פגם נראה |
| master / sill-vase | `sill-vase-cj-cream-fluted-column-25` | 0.717 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| master / sill-vase | `vase-cj-black-matte-stoneware-jar-30-style4` | 0.728 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| master / sill-vase | `vase-aliexpress-vintage-distressed-clay-vase-589009-l` | 0.727 | **עבר** | נאמן לכרטיס ולצילום ה-SKU (צורה, צבע, חומר, הרכב). רקע 91.9/1.0/6.9, בלי הילה, המוצר שלם |
| work / rug | `rug-cj-braided-wool-natural-160x230` | 0.755 | **קל** | נאמן, אבל מקופל ולא חצי מגולגל (מפרט 2.3). בעיגול קטן נקרא כשמיכה: QW1-L4 |
| work / rug | `rug-ikea-tidtabell-wool-beige-170x240` | 0.746 | **קל** | נאמן, מקופל ולא חצי מגולגל: QW1-L4 |
| work / rug | `rug-foxhome-connie-cotton-natural-160x240` | 0.722 | **קל** | נאמן, מקופל ולא חצי מגולגל: QW1-L4 |
| boy / pillowcase | `pillowcases-cj-pure-linen-envelope-pair-48x74-rain-and-dew-hemp` | 0.734 | **קל** | נאמן. מוצג על כריות (התקבל אצל המנהל), אבל באתר אין "כריות לא כלולות": QW1-L5 |
| boy / pillowcase | `pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki` | 0.74 | **קל** | כמו Rain and Dew: QW1-L5 |
