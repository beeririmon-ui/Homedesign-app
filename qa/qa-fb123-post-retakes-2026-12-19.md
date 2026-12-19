# QA ‏FB123: צילומים חוזרים אחרי כשלי ה-post של MOCK40, 2026-12-19

**השורה התחתונה: עבר חלקית.** מתוך 10 צילומים, 5 עוברים, 3 על הגבול ו-2 נכשלים.
- **המקור:** `assets/renders/fb123-post-retake-2026-12-19`. ‏nano-banana-2 מטקסט בלבד, טייק אחד לכל צילום. קראתי מעותק שחולץ ל-scratch.
- **ההיקף:** רק 10 המזהים שעין סשן התמונות סימנה ok או check. ‏14 הצילומים שנדחו פעם שנייה לא נבדקו.
- **מה בדקתי:**
  - כל צילום מול ה-SKU שנמכר בחדר: הצורה, החומר, הצבע, היחידה וההעמדה.
  - האם סיבת ה-post תוקנה.
  - **ה-post עצמו:** הרצתי מחדש את `studio.from_raw`, באותו kind ובאותו recipe שב-index, ב-scratch. בדקתי אותו ב-×1 וב-×2.
  - השוויתי גם לטייק הקודם.
- **מול העין של סשן התמונות (7 ok, ‏3 check):**
  - **מה-ok:** 4 עוברים, 2 על הגבול (nordic umbrella-stand-1 ו-dining-pendant-2), ונכשל אחד (bedside-sconces-1).
  - **מה-check:** עובר אחד (bench-pad-2), אחד על הגבול (centerpiece-vase-2), ונכשל אחד (mediterranean bench-pad-1).

| | עוברים | על הגבול | נכשלים | סה"כ |
| --- | --- | --- | --- | --- |
| צילומים חוזרים | 5 | 3 | 2 | 10 |

ה-JSON באותו שם: `qa/qa-fb123-post-retakes-2026-12-19.json`, במבנה `{still_id: {card_id, verdict, reasons, src_path}}`.

## כל הנכסים

| נכס | כרטיס | פסק דין | סיבת ה-post תוקנה? |
| --- | --- | --- | --- |
| japandi-hall / umbrella-stand-1 | `umbrella-stand-cj-solid-wood-umbrella-bucket-hex-19x49` | עובר | כן (צד הצל) |
| modern-country-master / bedside-sconces-1 | `accent-sconces-aliexpress-fluted-white-ceramic-tulip-wall-sconce-on` | **נכשל** | לא. נוצר כתם צל חדש |
| nordic-hall / umbrella-stand-1 | `umbrella-stand-cj-solid-wood-umbrella-bucket-hex-19x49` | על הגבול | כן (צד הצל) |
| warm-modern-bath / vanity-sconces-3 | `vanity-sconces-aliexpress-walnut-color-yellow-travertine-332886` | עובר | כן (צד הצל) |
| boho-hall / console-vessel-1 | `nightstand-vase-cj-wabi-stoneware-flared-23` | עובר | כן (המט) |
| modern-country-dining / dining-pendant-1 | `dining-pendant-aliexpress-pleated-cone-shade-41` | עובר | כן (מרכז) |
| nordic-dining / dining-pendant-2 | `dining-pendant-cj-black-ring-cloth-lantern-50` | על הגבול | כן (מסגור, ב-kind flat) |
| modern-country-dining / bench-pad-2 | `bench-pad-aliexpress-double-piping-cushion-130x35x5` | עובר | כן (המט) |
| nordic-dining / centerpiece-vase-2 | `floor-vase-aliexpress-capiron-zen-ceramic` | על הגבול | חלקית. שני חריצים נשארו ב-×2 |
| mediterranean-kitchen / bench-pad-1 | `bench-pad-aliexpress-linen-look-box-cushion-130x35x5` | **נכשל** | חלקית. ההעמדה השתנתה |

## הנכשלים (2)

| # | נכס | למה | מי מתקן |
| --- | --- | --- | --- |
| 1 | modern-country-master / bedside-sconces-1 | **ה-post:** הצל של המנורה השמאלית על הקיר נבנה מחדש ככתם חום בצורת קופסה, עם צדדים אנכיים חדים. הכתם צף בין שני האהילים ומתחתם. הוא נראה ב-×1, גם ב-`sheet-post.jpg` של הסשן וגם בהרצה החוזרת שלי.<br>**הצורה (ממצא חדש; ה-QA הקודם העביר את אותה צורה):** ה-SKU (‏gold, ‏IN_ROOM) הוא חצוצרה צרה. למעלה יש לו כובע פליז קוני, החריצים הישרים מתרחבים אל שפה מסולסלת דקה, ואין לו כתף. בצילום יש פעמונית עם כתף עגולה, כובע קטן בצורת כיפה, ושוליים בצורת עלי כותרת עמוקים. נראה ב-×1 | render-agent: צילום חוזר עם שורת צורה חדשה, בגבולות §7. master-designer מאשר את הקריאה של הצורה |
| 2 | mediterranean-kitchen / bench-pad-1 | **ההעמדה (השאלה שבבריף): לא נאמנה.** בכל צילומי הספק של הרישום הכרית שוכבת: בערימה (238), על ספסל או כיסא (239/240), ובתרשים העובי (240). הכרית הזקופה היחידה, ב-241, היא כרית גב על קיר, שימוש אחר. כשהיא עומדת על הצלע הארוכה, הכרית נקראת ב-×1 כגב או כפאנל קיר, ולא ככרית ישיבה לספסל המטבח. הטייק הקודם (fb101-ap2) שכב ועבר QA.<br>**ובנוסף:** חריצים בהירים בשפה העליונה משמאל, ב-×2 | render-agent: טייק ששוכב, או (0 טוקנים) תיקון בקוד של החריץ והצל בטייק השוכב הקודם. master-designer בוחר |

## על הגבול (3)

| נכס | מה | תיקון |
| --- | --- | --- |
| nordic-hall / umbrella-stand-1 | **הצילום עצמו נאמן:** בקבוק משושה מעץ כהה, כמו hex-dark ‏`CJYD231228703CX`, ה-SKU שבחדר וברירת המחדל של הכרטיס (‏ΔE00 של 2.82).<br>**הבעיה במיפוי:** ב-`data/selections/hall.nordic.json` האפשרות היא `{wood: paulownia}`, וב-index היא paulownia-dark. בכרטיס שני ה-SKU של פאולוניה הם "מרובע ישר", ואין פאולוניה משושה. אם הצילום יפורסם תחת paulownia-dark, הלקוח יראה משושה ויקבל מרובע | ‏master-designer: להעביר את הבחירה ל-hex-dark. ה-"why" בבחירה עצמה אומר "hexagonal" ו-"verify the paulownia SKU". אחר כך לפרסם תחת האפשרות הזו. אם בוחרים בפאולוניה, הצילום נכשל |
| nordic-dining / dining-pendant-2 | **הצלעות:** בפנס יש כפליים צלעות מב-SKU: ‏9 קווים שחורים בחזית, מול 5 בצילום ה-SKU של 50 ס"מ. בטייק הקודם היו 5–6, כמו ב-SKU.<br>**ההעמדה:** בפריים יש כיפת תקרה וכבל שזור. ב-SKU חוט שחור פשוט, ולפי מפרט D הכבל יוצא מהפריים.<br>**מה נכון:** היחס (‏0.765 מול 0.72) והטבעות | ‏master-designer מכריע. **חלופה בלי טוקנים:** הטייק הקודם ב-`fb123-stills-new-2026-12-19`, שהצלעות בו נכונות ונכשל רק במסגור. מעבירים אותו post ב-kind flat ב-fill ‏0.72, ומריצים check2 |
| nordic-dining / centerpiece-vase-2 | ב-recipe ‏lit+rim נשארים שני חריצים בהירים קטנים בקו המתאר השמאלי התחתון. הם נראים ב-×2, ולפי EFF1.3 זה נחשב. הצורה והמרקם נכונים (‏2.73 מול 2.8 בצילום ה-SKU) | render-agent, בלי טוקנים: לסגור את שני החריצים בקוד (close במסכה או defringe), ואז check2 |

## השיטה
- **צילומי הספק:**
  - רק מהמטמון ב-scratch (‏`qa123/sup`), ורק ב-`python3.12 -I`. שום דבר לא נכנס לריפו.
  - לכרית הים-תיכונית השתמשתי בעותק של אותו רישום תחת כרטיס `bench-cushion-...-110x35x5`, עם אותם מזהי SKU ואותן כתובות.
  - שלושה צילומים של הרישום חסרים במטמון: 204, ‏242 ו-243.
- **pixcheck:** כל 10 `no copy`, לכל היותר 4 נקודות. בכרית הים-תיכונית הבדיקה רצה על 10 מתוך 13 צילומים, ולפני פרסום צריך להשלים אותה.
- **צבע:** ‏ΔE00 מותאם לחשיפה, מול אזור במוצר בצילום ה-SKU או מול ה-hex. העין הכריעה.
- **יחס:** פרופיל ממסכה, או מדידה על הצילום מול צילום ה-SKU באותה זווית בערך.
- **ה-post:** הרצה חוזרת של `studio.from_raw` (כולל `recipes.kw` ו-`rim_clamp`) מה-raw, ב-scratch. מה שהסשן מדד ב-check2 עבר בכל ה-10. שם הבעיה היא בעין, לא במספרים.

## מה צריך לעשות, ומי
1. **render-agent:**
   - **5 העוברים:** פרסום לקבצים חדשים (‏`-v2`, ‏FB39), אחרי check2.
   - **vanity-sconces-3:** לפני הפרסום, colourfix לכיוון ‎#D8C3A5, עד ‏3.5.
   - **centerpiece-vase-2:** לסגור את החריצים בקוד.
   - **bedside-sconces-1 ו-bench-pad-1:** לפי §7.
2. **master-designer:**
   - **nordic umbrella-stand-1:** להחליט על hex-dark או פאולוניה.
   - **dining-pendant-2:** להכריע בין הטייק החדש לטייק הקודם.
   - **bench-pad-1:** להחליט בין טייק שוכב חדש לבין תיקון של הקודם.
   - **bedside-sconces-1:** לאשר את קריאת הצורה.
3. **frontend-dev:** לפרסם רק צילומים שעברו, לפי `card_id` שב-JSON. ‏nordic umbrella-stand-1 עולה רק אחרי שהאפשרות תוקנה.

## ממצאים נמוכים
נכנסו ל-`status/backlog-low.md`:
- **FB123P-L1:** ב-bench-pad-2 נראית ב-×2 לשונית רוכסן מתחת לקצה הימני. הכיסוי נמכר נשלף, ולכן היא נאמנה למוצר.
- **FB123P-L2:** ב-boho console-vessel-1 חסרים שפת המזיגה הצבוטה וטבעת הבסיס הקצרה של ה-SKU.
- **FB123P-L3:** במטמון ה-QA (‏`qa123/sup`) חסרים 3 מתוך 13 צילומי הרישום של כרית הספסל הים-תיכונית: 204, ‏242 ו-243. ב-index של הסשן השער מסומן `pixcheck: pending`, כי ב-`stills/sup` שלו אין צילומים לכרטיס של 130. לפני פרסום של כל טייק של הכרית הזו צריך להשלים את הצילומים ולהריץ pixcheck על כל ה-13.
