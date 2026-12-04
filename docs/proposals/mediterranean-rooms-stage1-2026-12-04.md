# ים תיכוני: שאר החדרים, שלב 1, גיליון אישור 2 ותוכנית מתומחרת (master-designer, 2026-12-04)

> **הבריף:** `briefs/four-styles-rooms-stage1-2026-12-04.md`. ההחלטה: FB47.
> **המסמכים:** `docs/design-bible/mediterranean.md` 1.0 (פרקים 2–10), גיליון הסלון `docs/proposals/mediterranean-living-stage1-2026-12-01.md`, ‏`data/slots/*.json`, ותוכנית הבית 1.3.9 (מצלמות 0ב.1).
> **מעמד:** הצעה, 0 טוקנים. השתנו רק `style_scores.mediterranean` בכרטיסים. לא נכתב דבר ב-`data/selections/`, ואף סטטוס לא שונה. זה קורה אחרי אישור 2.
> **הסלון** כבר אושר (FB40), ולא נפתח כאן.

## 0. בקצרה
- **7 תחנות:** מטבח ואוכל, רחצה, שינה, ילד, ילדה, עבודה, וכניסה עם המסדרון (ENT20).
- **מוצרים שאפשר לקנות היום** (בלי ממלאי המקום, בלי PR1 ובלי EN 71):
  - מטבח 18 ושינה 15;
  - רחצה 14, עבודה 11, ילד 10 וילדה 10;
  - כניסה 9.
  - **עם התנאים שפתוחים:** בין 12 ל-19 לכל חדר.
  - **מתחת ליעד של FB10 (20 מוצרים) בכל חדר.** הפערים בפרק 9.
- **מה נושא את המראה:**
  - פשטמל בפסים (מגבת, ושמיכה על ספסל הכניסה);
  - בקבוקי טרקוטה בנישה;
  - קרש עץ זית;
  - צלוחית שמן;
  - מצעי פשתן;
  - כד הסיד-טרקוטה באדן חדר השינה;
  - תומכי ספרים בקשת וברזל.
- **ממלאי מקום (FB43):** כל השטיחים והראנרים. הם "בקרוב", בעמדת גלגל.
- **חוסם גיבור:**
  - בחדרי הילדים: אין צעצוע עם EN 71, ואין וילון עם EN 13120. בלי צעצוע אין "גימיק" (ב.4).
  - בכניסה: אין מנורת שולחן שאפשר לקנות.
- **התוכנית לבית (בלי הסלון ובלי קליפים):** צפי 40,730, תקרה 50,915.
  - הצילומים המשותפים עם המודרני החם חוסכים כ-14,000.

## 1. איך עבדתי
- **הדירוג:** כ-160 כרטיסים דורגו בים-תיכוני, או שהציון שלהם רוענן, בפורמט `"master-designer 2026-12-04 (חדר): ..."`.
  - **מה דורג:** כל המועמדים לבחירה, וגם הדחיות שמסבירות פער.
  - **ארבעה ציוני סינון ישנים הוחלפו:** הקופסאות, המטחנות ומגבת הזנדרופ (נכתב "מחליף"), והאמפורה 51 (נכתב "מרענן").
  - **בכרטיסים שיש בהם שני בלוקים של `style_scores`** (13 כרטיסי רחצה וכרטיס אחד במסדרון, מלפני היום) הציון נכתב בבלוק האחרון, כי רק הוא נקרא.
- **"קנייה" (FB43):**
  - **כן:** יש שורה ב-`data/economics/products.json`, והמוצר לא מפסיד. האחוז הוא המרווח. מתחת ל-40% מסומן לפי ה.11.
  - **לתמחור:** בכרטיס יש ליסטינג, מחיר ומשלוח לישראל, אבל עוד אין שורת כלכלה.
  - **בתנאי:** תנאי פתוח אחד, שמופיע בשמו: PR1, ‏CE, ‏EN 71, ‏EN 13120, מידות, או הסכם עם ספק ישראלי (ד.8).
  - **לא:** עם סיבה.
  - **בקרוב:** ממלא מקום.
  - **IKEA:** לא לקנייה. אין מרווח במכירה חוזרת, והבעלים כבר דחה את IKEA בשטיח (FB42).
- **חוקי הבית בכל חדר:**
  - **סיבים:** לכל היותר 2 חפצים קלועים בכל פריים, חוץ מהשטיח (Bible 4). זוג מנורות קלועות נספר כשניים.
  - **הדגשות:** לכל היותר שתיים בפריים, וכל אחת מופיעה פעמיים בכל שילוב (9.1). מילוי קבוע נספר (ענף זית, עלי תבלינים).
  - **אסור:** זכוכית, נורה גלויה, טקסט וקלישאה ימית.
  - **מזון:** רק תאנים, עד 5.
- **עמדות "מודרני חם בלבד":** חלק מהעמדות מסומנות היום `styles: ["warm-modern"]`, וחלק נדרשות במהלך החדר של ה-Bible (2.2): מדף הטיח בחדר השינה, ספסל החלון אצל הילדים וגומחת העבודה.
  - כאן הן מוצעות בים-תיכוני, ומסומנות **"לרישום"**.
  - הן נרשמות ב-`data/slots/` רק אחרי אישור 3, כמו שקבע ה-Bible (פרק 12).
- **"שותף"** = אותו SKU שכבר רונדר וצולם בבית המודרני החם. צילום הסטודיו שלו נכנס ב-0.

---

## 2. מטבח ופינת אוכל (D1, ‏D2)
**הדירוג:** 36 כרטיסים בתיקיית `dining`, ועוד כלים ותאורה מהסלון.
- **שלושה ממצאים:**
  - קרש עץ זית אמיתי (9.0);
  - צלוחית שמן מאבנית, שבמק"ט הירוק שלה נושאת עלה זית;
  - אמפורת הטרקוטה 51. עלתה ל-7.5, כי כאן יש לה עמדה.

| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | קנייה | הציר, ומה עוד |
| --- | --- | --- | --- | --- | --- |
| dining-pendant | `pendant-aliexpress-dense-woven-rattan-dome-pendant` **8.0** | `dining-pendant-aliexpress-hand-woven-bamboo-wave-pendant` **7.0** | `pendant-aliexpress-rustic-woven-pendant-light-200914` **7.0** | לתמחור (CE מוצהר) / לתמחור, CE / לתמחור (₪149, נחיתה ₪83) | צורה. אותה כיפה כמו בסלון: משפחת תאורה אחת (ג.7). **תנאי לכולן:** בטנת פשתן. הכיפה 40: לבדוק ב-clay מול 45–55 |
| table-runner (**עמדת הדוגמה**) | `table-runner-aliexpress-french-linen-stonewash-40x140` **Caramel** **8.0**, שותף | אותו כרטיס, **Olive green** | `table-runner-cj-linen-look-sage-fringe` בז' **7.0** | לתמחור ×2 / כן (33.3%) | גוון. הקרמל נושא טרקוטה, הזית עלה זית |
| centerpiece-vase | `nightstand-vase-cj-unglazed-white-amphora-26` **8.5**, שותף (type-c) | `vase-aliexpress-vintage-distressed-clay-vase-589009` **8.5** | `vase-cj-whitewashed-terracotta-amphora-28` **9.0**, מק"ט אחר מכד האדן בסלון | כן (42.8%) / כן (35%) / כן (29%) | צורה. שני ענפי זית (מילוי) |
| candle-holders | `candle-holders-aliexpress-matte-black-iron-pillar-set2` **7.5**, שותף | `candle-holders-cj-black-iron-ball-foot-plate-11` **7.0** | `candle-holders-cj-turned-wood-pedestal-15` **7.0** | כן (5.1%) / לתמחור / לתמחור | **כולן עם ברזל**, כמו בסלון. נרות כבויים |
| curtains | `curtains-aliexpress-linen-blend-s-fold-180502` **8.0**, שותף | `curtains-aliexpress-natural-linen-s-fold-613202` **7.5** | `curtains-aliexpress-cotton-linen-curtain-look-902882` **7.5** | לתמחור / לתמחור / כן (27.1%) | גוון וטקסטורה. מוט ברזל דק (מעטפת) |
| floor-vase | `pool-cj-terracotta-amphora-floor-51` **7.5** | — | — | כן, ₪959 (0.2%, ה.11) | **פער (2):** אמפורה מישראל. 51 נמוכה לרצפה: לבדוק ב-clay |
| bench-pad | `bench-pad-aliexpress-linen-look-box-cushion-130x35x5` Khaki **7.0**, שותף | `bench-pad-aliexpress-linen-look-flat-cushion-130x35x3` חול **7.0** | — | לתמחור ×2 | **פער (1):** פשתן בפס |
| dining-rug | ממלא מקום: יוטה שטוחה עם שוליים חלקים, 170×240 | | | בקרוב | גלגל לשותפים |
| framed-art | `framed-art-aliexpress-mediterranean-wabi-sabi-poster-802890` **8.0**, עיצוב עם זית | — | — | בתנאי PR1 | נשען על מדף הזית. **פער (2)** |
| open-shelf-ceramics | `open-shelf-ceramics-cj-patina-clay-pitcher-and-jar` **8.0**, שותף (הקנקן) | — | — | כן (8.3%) | **פער (2):** כד עם ידיות, טרקוטה (Morandi 5.0) |
| kitchen-sconce | `wall-sconce-cj-travertine-dome-15-alt` **7.0**, שותף | `kitchen-sconce-aliexpress-bamboo-wall-lamp-plug-313733` **7.0** | `kitchen-sconce-aliexpress-natural-woven-bohemian-rattan-778712` **7.0** | כן (26.2%) / לתמחור, CE / לתמחור, CE | חומר: אבן או קליעה. עם התלויה, שני קלועים לכל היותר |
| sink-set | `soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle` **7.5**, שותף, ועליו `trinket-dish-cj-travertine-rough-edge-10x10` (20×10) **7.5** | בקבוק אחד מ-`shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3` **8.5**, ואותו מגש | `soap-dispenser-cj-matte-ceramic-cream-black-pump` **7.0**, ואותו מגש | כן (19.7%, 32.8%) / לתמחור / כן (6.4%) | גוון. המשאבות שחורות: קו ברזל |
| utensil-crock | — | | | | **ריקה.** כד חרס או טרקוטה, 12–15×16–20 |
| cutting-boards | `cutting-boards-cj-olive-wood-irregular-paddle` **9.0** | `cutting-boards-cj-acacia-paddle-pair-43-35` **7.5** | `cutting-boards-aliexpress-2pcs-1pc-wooden-cutting-280363` **7.0**, שותף | לתמחור (לפי קרש, ₪149–199; הזוג מפסיד) / כן (19.1%) / לתמחור | חומר וצורה |
| condiment-set | `condiment-set-cj-kiln-stoneware-oil-cruet-trio` Kiln Baked White, עם `condiment-set-cj-rubberwood-mill-pair-6in`, **8.0**, שותף | אותה צלוחית ב-**Kiln Baked Green** | — | כן (34.5%, 6%) | גוון. **פער (1):** זוג מטחנות מעץ זית (המטחנות היום 6.5) |
| bowl | `bowl-cj-glutinous-white-belly-bowl-21` **7.5**, שותף | `bowl-aliexpress-kiln-corrugated-raw-rim-bowl-23` **7.5** | `bowl-cj-speckled-ivory-wide-bowl-21` **8.5** | כן (8.6%) / לתמחור / כן (11.8%) | **תאנים, עד 5** במקום האגסים של העמדה (Bible 9.3) |
| paper-towel-holder | `paper-towel-holder-aliexpress-solid-wood-slotted-paper-towel-stand` Acacia **7.0**, שותף | `paper-towel-holder-aliexpress-slotted-wood-round-base-31` **7.0** | — | לתמחור ×2 | **פער (1)** |
| tableware-set | `tableware-set-aliexpress-kiln-corrugated-stoneware-set-300525` **7.5**, שותף | `tableware-set-cj-swirl-coarse-pottery-set-23` **7.0** | `tableware-set-cj-speckled-oat-stoneware-bowl-13` **7.0** | לתמחור / לתמחור / כן (0.3%) | גוון וזיגוג |
| mug-set | `mug-set-cj-sandy-stoneware-mug-glazed-rim-set3` **7.5**, שותף | `mug-set-cj-speckled-stoneware-mug-raw-rim-set3` ירוק צבאי **7.5** | `mug-set-aliexpress-oat-matte-cup-acacia-saucer-573382` **7.0** | כן (22.9%) / לתמחור / לתמחור | בלי גלגל: 0.16% מהפריים, כמו במודרני החם |
| herb-pots | `herb-pots-cj-fern-print-terracotta-pot-11-pair` Khaki With Black **7.0** | — | — | לתמחור | **פער (2):** טרקוטה חלקה. עלי התבלינים הם מילוי |
| canisters | — | | | | **ריקה.** ‏`zendrop-2814530` ‏6.5: לבן וקר. צריך שמנת או חרס עם מכסה עץ |
| tea-towel | `tea-towel-aliexpress-pure-linen-towel-38x55` Caramel **8.0**, שותף | אותו כרטיס, זית | `zendrop-2659597` **7.0** | לתמחור ×3 | גוון |
| kitchen-runner | ממלא מקום: יוטה 80×250 | | | בקרוב | |
| step-stool | — | | | | **ריקה.** ‏IKEA ‏6.0. שרפרף מעץ זית או שיטה |

**קבועים (תוכנית ב'):** שולחן עץ עבה 160×85, כיסאות עץ עם מושב קש, וספסל (Bible 2.3). מושבי הקש הם רהיט, ולא נספרים במכסת הקלועים.

**נשאי ההדגשה:**
- **טרקוטה (משני):** הקוטו, הראנר בקרמל ועציצי התבלינים.
- **עלה זית:** ענפי הזית בכד המרכזי ועלי התבלינים (מילוי קבוע), ועוד הראנר או הצלוחית בזית.
- **ברזל:** כל וריאציה של הפמוטים, ועוד מוט הווילון בברזל דק.
- **סיבים:** התלויה, ועוד מנורת הקיר כשהיא קלועה. לכל היותר שניים.

**בריף הסצנה:**
- **המצלמה:** מנקודה PD ‏(2.80, 3.80, 1.10), ‏24 מ"מ.
  - ‏D1 ב-yaw ‎−56, ו-D2 ב-‎−86 (כמו ברישום של המודרני החם; ה-D2 המשותף נשאר ‎−91).
  - הספסל חתוך בקדמה.
- **האדריכלות (Bible 2.1):**
  - קולט טיח מסויד ומדפי עץ זית פתוחים;
  - חיפוי אריחי שמנת 10×10 בעבודת יד, ומשטח אבן גיר;
  - חזיתות סיד-שמנת בלי ידיות;
  - קורות וקנים בתקרה, וקוטו בכל הרצפה;
  - קשת חצי-עיגול אל הסלון.
- **האור (17:00):** המטבח בצל קריר של אור שמיים מהחלון (כ-7,500K), ואיזון לבן 5,000K. בלי כתם שמש.
  - התלויה דולקת ב-2,700K, כאי החם היחיד מעל השולחן.
  - דרך הקשת: הסלון המואר בלהב השמש. הוא הנקודה הבהירה בפריים.
- **רגע הגיבור:**
  - **D1:** הכיפה הקלועה זוהרת מעל שולחן העץ העבה. הראנר בקרמל, האמפורה עם ענפי זית, ופמוטי הברזל.
  - **D2:** הקולט והמדפים: הקנקן והצנצנת, קרש עץ הזית נשען על החיפוי, ולידו הצלוחית.
- **צפיפות:** 19 מוצרים, ועוד 2 ממלאי מקום. עם הפערים, 22.

**פערים:** משמר כלי עץ; קופסאות; שרפרף; ועוד אמפורה, כד וקרמיקה למדף. פירוט ב-JSON.

---

## 3. רחצה (B2 פריים המנוחה, ‏B1)
**הדירוג:** 48 כרטיסים.
- **הממצא העיקרי:** פשטמל טורקי בפסים (9.0). זו המגבת וה"פס" של ה-Bible, ובארבעה גוונים: אדום, ירוק, כחול וכתום.
- **בקבוקי טרקוטה מחורצים לנישה (8.5).**

| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | קנייה | הציר, ומה עוד |
| --- | --- | --- | --- | --- | --- |
| bath-towels (**עמדת הדוגמה**) | `bath-towels-cj-striped-peshtemal-cotton-90x180` **אדום** **9.0** | אותו כרטיס, **ירוק** | `bath-towels-cj-waffle-cotton-milky-white-70x140` **7.0**, שותף | לתמחור / לתמחור / כן (31.6% לזוג) | גוון ודוגמה. האדום נושא טרקוטה. הכחול שמור לווריאציית אגאי עתידית, בעמדה אחת בלבד |
| hand-towel | `hand-towel-aliexpress-pure-linen-towel-38x55` Caramel **8.0**, שותף | אותו כרטיס, זית | אותו כרטיס, פשתן | לתמחור | גוון |
| shower-curtain | `shower-curtain-aliexpress-linen-blend-slub-panel-200x270` **7.5**, שותף | `shower-curtain-aliexpress-beige-flax-sheer-panel-200x270` **7.5** | `shower-curtain-aliexpress-cotton-linen-look-panel-200x250` **7.0** | לתמחור ×3 | טקסטורה. **פער:** "וילון פשתן בפס" של ה-Bible |
| shower-dispensers | `shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3` **8.5** | `shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3` **8.0** | `shower-dispensers-cj-sand-ribbed-ceramic-pump-bottle` **7.5**, שותף | לתמחור / לתמחור (מוצע ₪269) / כן (27.9%) | גוון |
| bath-mat | `bath-mat-cj-tufted-cotton-frame-beige-40x60` Khaki **7.0**, שותף | `bath-mat-cj-solid-wood-slatted-61x45` **7.5** | — | כן (9%) / כן, **יקר מהשוק** (₪419, 1.4%) | חומר. הוופל 248198 יוצא: מיקרופייבר (6.0). **פער (1)** |
| wall-sconce (B1) | `wall-sconce-aliexpress-wabi-sabi-yellow-marble-037853` **7.0**, שותף | `wall-sconce-aliexpress-wabi-sabi-natural-stone-430468` **7.0** | — | בתנאי: מידות. ‏IP65 ו-CE מוצהרים | **פער (1):** מנורה מטיח או קרמיקה עם IP44 |
| vanity-sconces (B2, זוג) | `vanity-sconces-aliexpress-wabi-sabi-yellow-marble-037853` **7.0**, שותף | — | — | בתנאי: מידות | **פער (2)**. ‏332886: ‏6.5, אין IP בכתב |
| storage-basket | `storage-basket-cj-two-tone-cotton-rope-basket-38x25x23` **7.0**, שותף | `storage-basket-cj-cotton-rope-basket-43x33x19` חלודה **7.0** | `storage-basket-foxhome-maui-straw-29x19x9` **7.0** | לתמחור / לתמחור / בתנאי ספק ישראלי | גוון וחומר. אחד משני הקלועים |
| bin | `bin-aliexpress-natural-water-hyacinth-waste-basket` **7.5** | — | — | לתמחור | הקלוע השני. **פער (2)** |
| toilet-paper-stand | `toilet-paper-stand-aliexpress-matte-black-freestanding-toilet-paper-stand-with` שחור **7.5**, שותף | — | — | לתמחור | נשא הברזל. **פער (2)** |
| toilet-brush | `toilet-brush-cj-fluted-ceramic-holder-black-handle` **8.0**, שותף | `toilet-brush-aliexpress-striped-ceramic-holder-165620` (A) **7.0** | — | כן (6.7%) / לתמחור | **פער (1)** |
| candle | `candle-cj-ribbed-matte-ceramic-candle-cup-9` **7.0**, שותף | `candle-cj-matte-footed-ceramic-cup-12` **7.0** | — | כן (40.4%) / לתמחור | נרות כבויים (Bible 7) |
| soap-dispenser | `soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle` **7.5**, שותף | `soap-dispenser-cj-matte-ceramic-cream-black-pump` **7.0** | `soap-dispenser-aliexpress-beige-travertine-bathroom-accessorie-528496` **7.0** | כן (19.7%) / כן (6.4%) / לתמחור | חומר |
| toothbrush-cup | `toothbrush-cup-cj-silver-travertine-cup` **7.5**, שותף | — | — | כן (6%) | **פער (2)** |
| vanity-vase | `vanity-vase-cj-wood-fired-stoneware-bud-vase-12` **7.5** | `vanity-vase-aliexpress-sand-oat-bud-vase-g-series` **7.5** | `vanity-vase-cj-textured-white-glaze-bud-vase-10` **7.0** | לתמחור ×3 | גוון |
| towel-ring | `towel-ring-aliexpress-minimalist-oval-towel-ring-663845` **7.0** | `towel-ring-cj-matte-black-aluminium-ring-16` **7.0** | — | לתמחור ×2 | צורה. ברזל. פליז מלא יוצא (5.0) |
| floor-planter | `planter-mashtelaadhabait-wide-lip-42` **7.0** | — | — | בתנאי ספק ישראלי | עם צמח (מילוי) |
| shower-stool, towel-ladder, ledge-planter, reed-diffuser, ceiling-light | — | | | | **ריקות.** ‏IKEA ‏SKOGSTA ‏7.0 לא לקנייה; זכוכית אופל 3.0; מפיץ "מראה טרוורטין" 5.5 |

**קבוע:** ארון הכיור, בסיד-שמנת ובלי ידיות.

**נשאי ההדגשה:**
- **טרקוטה (משני):** הקוטו, בקבוקי הנישה, פסי הפשטמל ומברשת האסלה.
- **ברזל:** מעמד הנייר וטבעת המגבת, בכל וריאציה.
- **עלה זית:** הצמח שבעציץ, ועוד מגבת הידיים כשהיא בזית.
- **סיבים:** הפח והסל, שניים בדיוק.

**בריף הסצנה:**
- **המצלמה:** מנקודה CB ‏(3.80, 13.20, 1.15), ‏24 מ"מ. ‏B2 ב-yaw ‎−57 (פריים המנוחה), ו-B1 ב-‎−22.
- **האדריכלות:** טדלקט בחול #E2D3BC בקיר המקלחון, וסיד בשאר. הרצפה קוטו, והתקרה סיד חלק. וילון פשתן במקום זכוכית (ב.5). קנטים מעוגלים.
- **האור:** צל קריר ואור שמיים מהחלון. שתי מנורות הטרוורטין דולקות ב-2,700K כנקודות חמות.
- **רגע הגיבור:**
  - **B2:** הכיור בין שתי מנורות הטרוורטין שזוהרות בצל. מגבת הידיים בקרמל, ופשטמל אדום מקופל על הסולם.
  - **B1:** נישת הטדלקט עם שלושת בקבוקי הטרקוטה. וילון הפשתן אסוף בפינה.
- **צפיפות:** 14 לקנייה היום. עם שתי המנורות (מידות) והעציץ, 17. עם הפערים, 22.

---

## 4. חדר שינה (MB0, ‏MB1)
**הדירוג:** 13 כרטיסים חדשים, ועוד הכלים והתאורה מהסלון.
- **ממצאים:**
  - פשתן רחוץ טבעי (8.5), ₪799 ומרווח 44%;
  - ציפיות פשתן צרפתי בחלודה ובזית;
  - הקנקן מחרס במקום קנקן הזכוכית (זכוכית אסורה: 3.0).

| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | קנייה | הציר, ומה עוד |
| --- | --- | --- | --- | --- | --- |
| bedding | `bedding-cj-washed-linen-natural-set` **8.5**, שותף | `bedding-cj-cotton-linen-gauze-cover-natural-220x240` **8.0** | `bedding-cj-plain-linen-flat-sheet-raw-jute-260x280` **7.5** | כן (44.3%) / לתמחור / כן (31.9%) | טקסטורה |
| pillowcases | `pillowcases-cj-pure-linen-envelope-pair-48x74` Caramel **8.0**, שותף | `pillowcases-aliexpress-french-flax-linen-envelope-50x70` אדום חלודה **8.5** | `pillowcases-cj-linen-pair-coconut-button` **7.5** | כן (21.1%) / לתמחור / כן (21%) | גוון |
| cushions | `cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master` **ירוק זית** **8.5** | אותו כרטיס, אדום חלודה | `armchair-cushion-aliexpress-solid-sofa-cushion-cover-911182` **7.5** | לתמחור ×3 | גוון. הזית משותף לסט A בסלון |
| throw (**עמדת הדוגמה**) | `sofa-cover-cj-cotton-muslin-fringe` **Clay** **8.0** | **Flax brown** | **Pecan** | כן (3.7%) | גוון. **שלושת הצילומים קיימים** מגלגל המודרני החם, כלומר 0 |
| curtains | `curtains-aliexpress-beige-linen-sheer-curtains-554205` **7.0** (הוואל של Bible 10) | `curtains-aliexpress-linen-blend-s-fold-180502` **8.0**, שותף | `curtains-aliexpress-natural-linen-s-fold-613202` **7.5** | לתמחור ×3 | שקיפות. הלהב עובר דרך הוואל |
| framed-art | `framed-art-aliexpress-mediterranean-wabi-sabi-poster-802890` **8.0**, ‏50×70 | — | — | בתנאי PR1 | **פער (2)** |
| bedside-sconces (זוג) | `wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640` **7.0** | `accent-sconces-cj-travertine-block-updown-8x16` **7.5** | `wall-sconce-cj-travertine-dome-15-alt` **7.0** | לתמחור (CE מהמוכר) / כן (41%) / כן (26.2%) | חומר. הקלועות הן "מנורות הקיר הקלועות" של Bible 10, ותופסות את מכסת הסיבים של MB0 |
| sill-vase | `vase-cj-whitewashed-terracotta-amphora-28` **9.0** | `vase-aliexpress-vintage-distressed-clay-vase-589009` **8.5** | `vase-cj-coarse-sand-white-tall` **7.5** | כן (29%) / כן (35%) / כן (8.9%) | גוון. ענף זית (מילוי) בלהב השמש |
| nightstand-vase | `nightstand-vase-cj-unglazed-white-amphora-26` **8.5**, שותף | `vanity-vase-cj-wood-fired-stoneware-bud-vase-12` **7.5** | `vase-cj-white-plum-hand-thrown` **7.5** | כן (42.8%) / לתמחור / כן (1.7%) | צורה. ענף זית שני |
| nightstand-tray | `desk-tray-cj-acacia-organic-tray-30x20` **7.5** | `nightstand-tray-aliexpress-acacia-rect-tray-30x20` **7.0** | `pool-cj-travertine-organic-tray-24` **7.5**, שותף | לתמחור / לתמחור / כן (4.4%) | חומר |
| trinket-dish | `trinket-dish-cj-travertine-rough-edge-10x10` **7.5**, שותף | `trinket-dish-aliexpress-retro-raw-rim-dish-8-5` (A קרמל) **7.5** | `trinket-dish-aliexpress-speckled-clay-rim-dish-9` (b כתום) **7.0** | כן (32.8%) / לתמחור / לתמחור | חומר וגוון |
| bedside-carafe | `open-shelf-ceramics-cj-patina-clay-pitcher-and-jar` (הקנקן C03D140) **8.0**, שותף | — | — | כן (8.3%) | **פער (2):** קנקן טרקוטה |
| candle-holders | `candle-holders-aliexpress-matte-black-iron-pillar-set2` **7.5**, שותף | `candle-holders-cj-black-iron-ball-foot-plate-11` **7.0** | `candle-holders-cj-ceramic-chamberstick-beige-pair` **7.0** | כן (5.1%) / לתמחור / לתמחור | חומר. "פמוטי ברזל" של Bible 10 |
| planter | `planter-villa-toscana-raw-pot-3581` **8.0** | `planter-mashtelaadhabait-kono-043` **7.5** | — | בתנאי ספק ישראלי | עם עץ זית (מילוי). אותו כד שמחכה בסלון (FB42) |
| floor-lamp | — | | | | **ריקה,** כמו בסלון |
| rug | ממלא מקום: יוטה עם שוליים, 200×300 | | | בקרוב | |
| **לרישום,** על מדף הטיח (Bible 2.2) | shelf-vase-left `vase-cj-black-matte-stoneware-jar-30` **7.0**, שותף; shelf-vase-right `vase-cj-textured-white-stoneware` **8.0**; framed-art-2 (PR1) | | | כן (29.6%) / כן (25.2%) / בתנאי PR1 | שלישייה אי-זוגית עם התמונה. הכד הכהה עד 3% |
| **לרישום**, ב-MB1 | magazine-holder `magazine-holder-cj-arch-iron-cane` **8.0** | — | — | כן (2.3%) | ברזל וקשת. **רק ב-MB1,** כי הקנה קלוע |

**קבועים:** המיטה, בעץ בשמן עם ראש נמוך, והשידות. הסל והתלויה לא בפריים, כמו בתוכנית.

**נשאי ההדגשה:**
- **עלה זית:** שני ענפי זית (האדן והשידה, מילוי קבוע), ועוד הכרית בזית.
- **ברזל:** כל וריאציה של הפמוטים, מוט הווילון, ומחזיק העיתונים ב-MB1.
- **טרקוטה (משני):** הקוטו, הכד באדן והציפיות.

**בריף הסצנה:**
- **המצלמה:**
  - **MB0:** ‏(‎−0.70, 21.05, 1.05), ‏yaw 0, ‏24 מ"מ. חזיתי, וקצה המיטה חתוך בקדמה.
  - **MB1:** ‏(1.60, 21.20, 1.05), ‏yaw 33.7. פינת הקריאה.
- **האדריכלות:**
  - **מדף טיח בנוי מאחורי המיטה,** בגובה 1.10 ובעומק 0.20 (לרישום);
  - קורות וקנים בתקרה, וקוטו;
  - חלון עמוק עם תריסי עץ זית פתוחים ב-90°;
  - דלת לוחות בעץ זית.
- **האור:** צד השמש, 17:00. להב אחד דרך התריס חוצה את כד האדן, יורד על הפשתן ונח על השמיכה ב-Clay שבמרגלות המיטה. בצל: אור שמיים קריר, והמנורות הקלועות זוהרות חלש. בלי נרות דולקים.
- **רגע הגיבור:** הלהב על השמיכה ב-Clay ועל קמטי הפשתן. הכד באדן בשמש, ומעליו המדף בצל.
- **צפיפות:** 15 מוצרים, העציץ בתנאי, ו-4 לרישום. סך הכול 20, עם הפערים.

---

## 5. חדר הילד (K-boy)
**הדירוג:** כ-30 כרטיסים בתיקיית `kids`.
- **הממצא:** סט המצעים בפסים, שכבר רונדר במודרני החם, קיים גם ב"כחול בהיר". זה "פסים כחול-לבן אצל הילד" של ה-Bible.
- **שני השערים חוסמים:**
  - **EN 71:** כל הצעצועים ובובות הבד;
  - **EN 13120:** כל הווילונות הרומאיים.

| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | קנייה | הציר, ומה עוד |
| --- | --- | --- | --- | --- | --- |
| bedding | `bedding-cj-stripe-cotton-single-set-light-brown` **חום בהיר** **7.5**, שותף | `bedding-cj-muslin-cotton-duvet-dune` **8.0** | אותו סט בפסים, **כחול בהיר** | כן (7.1%) / כן (20.3%) / כן | הכחול הוא וריאציית האגאי היחידה בחדר, ולא ברירת המחדל |
| bedspread (**עמדת הדוגמה**) | `bedspread-cj-muslin-blanket-beige-150x200` **7.5** | `bedspread-cj-waffle-gauze-fringe-150x200` **קפה** **7.0**, שותף | אותו כרטיס, **ירוק**, שותף | כן (41.4%) / כן (40.3%) ×2 | טקסטורה וגוון. שני הצילומים כבר קיימים |
| cushions (2+1) | A: `cushions-cj-washed-cotton-frayed` Earthy Orange ו-Moss Green **8.0** | B: `cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master` חלודה וזית **8.5** | C: `armchair-cushion-aliexpress-solid-sofa-cushion-cover-911182` חלודה, עם Moss Green **7.5** | כן (27.8%) / לתמחור / לתמחור | **בכל סט כרית בעלה זית** |
| pillowcase (**לרישום**) | `pillowcases-aliexpress-french-flax-linen-envelope-50x70` **ירוק זית** ‏48×74 **8.5** | אותו כרטיס, ירוק טחב | — | לתמחור | עלה הזית השני |
| roman-blind | `roman-blind-aliexpress-cordless-linen-roman-shades-632151` **7.5** | `roman-blind-aliexpress-modern-beige-color-flat-868827` **7.0**, שותף | `roman-blind-aliexpress-relaxed-flat-roman-shades-916713` **7.0** | בתנאי EN 13120 ×3 | עד אז התריסים לבד (מעטפת). עם רצועות קשירה: 6.0, לא |
| framed-prints (גלגל, FB12) | `framed-prints-aliexpress-watercolour-sun-and-rainbow-nursery-prints` **7.5** | — | — | בתנאי PR1 | **פער:** גלגל של 8–12. בלי ימיות (Bible 9.3) |
| bookshelf | `bookshelf-cj-natural-wood-ledge-pair-42-x2` **7.0**, שותף | `bookshelf-aliexpress-natural-wood-floating-bookshelf-230106` **7.0** | — | לתמחור ×2 | ספרים כמילוי, בלי טקסט |
| desk-organizer | `desk-organizer-cj-cave-stone-pen-cup-8x11` **7.0**, שותף | — | — | לתמחור | הכוס הקלועה (7.0) תשבור את מכסת הסיבים |
| bookends (**לרישום**) | `bookends-aliexpress-solid-beech-arch-bookends-with-black-steel` **8.0** | — | — | לתמחור | קשת וברזל, במק"ט הטבעי |
| toy-basket | `basket-cj-seagrass-belly` **7.5** | `toy-basket-cj-jute-rope-cylinder` **8.0** | `toy-basket-cj-cotton-rope-white` **7.0** | כן (6.6%) / לתמחור / לתמחור | חומר. "סל קש ים" של Bible 10. עם פונפונים: 3.5 |
| pendant | `pendant-aliexpress-rustic-woven-pendant-light-200914-kids` **7.0** | `pendant-aliexpress-joyinled-dia-25-modern-115646` **7.0** | — | לתמחור, CE ובטנה ×2 | צורה. הקלוע השני |
| כרית לספסל החלון (**לרישום**, Bible 2.2) | `bench-cushion-aliexpress-linen-look-flat-cushion-110x35x3` **7.0** | `bench-cushion-aliexpress-linen-look-box-cushion-110x35x5` **7.0** | — | לתמחור ×2 | על ספסל הטיח הבנוי |
| toy-cars | `toy-cars-aliexpress-4pc-wooden-baby-car-754833` **7.0**, שותף | `toy-cars-cj-beech-peg-bus` **7.0** | `toy-cars-aliexpress-wooden-toys-beech-wood-138166` **7.0** | בתנאי EN 71 ×3. אחרי EN 71, האוטובוס כן (30%) | |
| soft-toy | `soft-toy-aliexpress-stuffed-bunny-cloth-dress-063285` (דוב) **7.0**, שותף | `soft-toy-aliexpress-30cm-lovely-curly-teddy-548628` **7.0** | — | בתנאי EN 71 | |
| wall-sconce, skateboard | — | | | | **ריקות.** זרוע ברזל עם אהיל פשתן, CE (היום 6.0–6.5). המייפל 5.5, בלי EN 13613 |
| rug | ממלא מקום: כותנה או יוטה שטוחה, 120×180 | | | בקרוב | |

**קבועים:** מיטה, שולחן וכיסא מעץ בשמן (תוכנית ב').

**נשאי ההדגשה:**
- **עלה זית:** כרית בכל סט, והציפית.
- **כחול (רשות):** רק במצעים בכחול בהיר. עמדה אחת, עד 3%.
- **ברזל:** בסיס תומכי הספרים.
- **סיבים:** הסל והתלויה.

**בריף הסצנה:**
- **המצלמה:** ‏K-boy ב-(1.10, 13.00, 1.00), ‏yaw 33, ‏24 מ"מ, בגובה עין של ילד. פינת הגיבור ב-u ‏0.303.
- **האדריכלות:** ספסל חלון בנוי בטיח, עם הכרית (לרישום). תריסי עץ זית, סיד, קוטו וקנטים מעוגלים.
- **האור:** להב השמש של 17:00 דרך התריס יורד על הכרית שבספסל ועל ממלא המקום של השטיח, במקום שבו משחקים. בצל: התלויה הקלועה דולקת חלש.
- **צפיפות:** 10 לקנייה היום. עם השערים, 14. עם הפערים, 16–17.

---

## 6. חדר הילדה (K-girl)
אותו חדר, ‏3.63+ ב-Y. **ההבדל:** פרחים בהדפס בלוק, וורוד מותר רק כאן (Bible 3).

| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | קנייה | הציר, ומה עוד |
| --- | --- | --- | --- | --- | --- |
| bedding | `bedding-cj-muslin-cotton-duvet-dune` **8.0** | `bedding-cj-stripe-cotton-single-set-light-brown` **אדום** **7.5** | — | כן (20.3%) / כן (7.1%) | טקסטורה. הפרחוני עם הסלסול: 6.5 |
| bedspread (**עמדת הדוגמה**) | `bedspread-cj-six-layer-gauze-quilt` **7.5** | `bedspread-cj-waffle-gauze-fringe-150x200` **חום פשתן** **7.0**, שותף | אותו כרטיס, **ורוד**, שותף | כן (47.3%) / כן (40.3%) ×2 | גוון. שני צילומים כבר קיימים |
| cushions (2+1) | A: `cushions-aliexpress-farmhouse-floral-pillow-covers-166217` **7.5**, עם `cushions-cj-washed-cotton-frayed` Moss Green | B: `cushions-cj-washed-cotton-frayed` Earthy Orange ו-Moss Green **8.0** | C: פשתן צרפתי (`cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master`) חלודה וזית **8.5** | כן (49.7%, 27.8%) / כן / לתמחור | **הדפס הפרחים בברירת המחדל.** בכל סט, זית |
| pillowcase (**לרישום**) | פשתן צרפתי, ירוק זית | ירוק טחב | — | לתמחור | |
| roman-blind | `roman-blind-aliexpress-relaxed-flat-roman-shades-916713` **7.0** | `roman-blind-aliexpress-cordless-linen-roman-shades-632151` **7.5** | `roman-blind-aliexpress-modern-beige-color-flat-868827` **7.0** | בתנאי EN 13120 ×3 | הקפל הרפוי רך יותר לילדה |
| framed-prints (גלגל, FB12) | `framed-prints-cj-flower-cutout-set-30x40` **7.0** | `framed-prints-aliexpress-watercolour-bunny-nursery-prints` **7.0** | `framed-prints-aliexpress-watercolour-sun-and-rainbow-nursery-prints` **7.5** | בתנאי PR1. אחרי PR1, הראשון כן (53.5%) | נמכרים בלי מסגרת. **פער:** גלגל של 8–12 |
| doll | `doll-aliexpress-linen-bunny-doll-063285` **7.5** | `doll-aliexpress-cotton-filled-waldorf-doll-512465` **7.0** | — | בתנאי EN 71 | |
| soft-toy | `soft-toy-aliexpress-stuffed-bunny-cloth-dress-063285` (ארנבת) **7.0**, שותף | — | — | בתנאי EN 71 | |
| toy-basket | `toy-basket-cj-jute-rope-cylinder` **8.0**, שותף | `basket-cj-seagrass-belly` **7.5** | `toy-basket-cj-cotton-rope-white` **7.0** | לתמחור / כן (6.6%) / לתמחור | |
| bookshelf, desk-organizer, bookends, pendant, כרית ספסל החלון | כמו אצל הילד | | | | |
| doll-pram, wall-sconce | — | | | | **ריקות.** ‏Hape ‏6.0: תמונה אחת ובלי EN 71. ‏Pit Toys ‏4.0: פסטל ולבבות |
| rug | ממלא מקום | | | בקרוב | |

**נשאי ההדגשה:** עלה זית בכריות ובציפית; העלים בהדפס נמדדים ב-clay. טרקוטה (משני) בפרחים הגזורים ובחלודה.

**בריף הסצנה:** כמו אצל הילד.
- **בחדר הילדה:** אריג בלוק פרחוני בכרית, וורוד רק בשמיכה כשהיא בגלגל.
- **רגע הגיבור:** הלהב על השמיכה המקופלת ועל ספסל החלון.
- **צפיפות:** 10 לקנייה היום. עם השערים, 14. עם הפערים, 16.

---

## 7. חדר העבודה (W0)
**הדירוג:** 18 כרטיסים בתיקיית `work`, ועוד תאורה מהסלון.
- **הממצאים:**
  - תומכי הספרים בקשת וברזל (8.0);
  - שלושת הטרוורטין, שאפשר לקנות.
- **אין מנורת שולחן שאפשר לקנות.** הקרמיקה והפשתן מ-CJ: התמונות שלה נראות הדמיות AI, ולכן 6.5.

| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | קנייה | הציר, ומה עוד |
| --- | --- | --- | --- | --- | --- |
| curtains | `curtains-aliexpress-linen-blend-s-fold-180502` **8.0**, שותף | `curtains-aliexpress-cotton-linen-curtain-look-902882-work` **7.5** | `curtains-aliexpress-natural-linen-curtains-84-784378` **7.0** | לתמחור / כן (27.1%) / לתמחור | |
| framed-art | `framed-art-aliexpress-mediterranean-wabi-sabi-poster-802890-work`, עיצוב עם קשת **7.5** | — | — | בתנאי PR1 | "הדפס קשת" של Bible 10 |
| wall-sconce (**עמדת הדוגמה**) | `wall-sconce-cj-travertine-cube-updown-12` **7.0**, שותף | `wall-sconce-cj-travertine-dome-15-alt` **7.0**, שותף | `accent-sconces-cj-travertine-block-updown-8x16` (אחת) **7.5** | כן (34.2%) / כן (26.2%) / כן (41%) | צורה. התעודה מתבקשת לפני מכירה ראשונה (S2B). **פער:** זרוע ברזל עם פשתן |
| magazine-holder | `magazine-holder-cj-arch-iron-cane` **8.0** | — | — | כן (2.3%) | ברזל וקשת. אחד משני הקלועים |
| pendant | `pendant-aliexpress-rustic-woven-pendant-light-200914` **7.0** | — | — | לתמחור (₪149), CE ובטנה | הקלוע השני. קוטר עד 28 (D5): לבדוק. הקרמיקה הפתוחה (6.0) יוצאת, כי הנורה נראית |
| waste-basket | `waste-basket-aliexpress-washable-kraft-paper-bin-25x40` **חום**, שותף, **7.0** | אותו כרטיס, **זית** | — | לתמחור | נייר ולא קלוע. הזית נושא עלה זית |
| bookends | `bookends-aliexpress-solid-beech-arch-bookends-with-black-steel` **8.0** | — | — | לתמחור | |
| desk-tray | `desk-tray-cj-travertine-organic-tray-24` **7.5**, שותף | `desk-tray-cj-acacia-organic-tray-30x20` **7.5** | `key-tray-aliexpress-acacia-oval-tray-590290` **7.5** | כן (4.4%) / לתמחור / לתמחור | "מגש עץ" של Bible 10, באבן או בעץ |
| desk-organizer | `desk-organizer-cj-cave-stone-pen-cup-8x11` **7.0**, שותף | — | — | לתמחור | הכוס הקלועה נשארת בחוץ, בגלל מכסת הסיבים |
| desk-lamp | `table-lamp-foxhome-dora-cream-ceramic` **7.0** | `table-lamp-foxhome-lenni-grooved-stone-ceramic` **7.0** | `table-lamp-foxhome-lian-stone-ceramic-fabric-shade` **7.0** | בתנאי ספק ישראלי ×3 | **פער:** קרמיקה ופשתן עם CE ותמונות אמיתיות. ‏HALGATT של IKEA ‏8.0, לא לקנייה |
| planter | `planter-mashtelaadhabait-kono-043` **7.5** | — | — | בתנאי ספק ישראלי | "כלי טרקוטה" של Bible 10 |
| shelf-boxes, basket | — | | | | **לא בפריים:** מכסת הסיבים. קופסאות הקש (7.5) ממתינות. **פער:** קופסאות פשתן או עץ |
| rug | ממלא מקום | | | בקרוב | |
| **לרישום** | shelf-vase `vase-cj-coarse-sand-white-tall` **7.5**, שותף; desk-vase `vanity-vase-cj-wood-fired-stoneware-bud-vase-12` **7.5**; chair-throw `bedspread-cj-muslin-blanket-beige-150x200` **7.5**; ‏framed-art-2 (PR1) | | | כן (8.9%) / לתמחור / כן (41.4%) / בתנאי PR1 | |

**קבועים:** השולחן, המדף והכיסא, מעץ בשמן.

**נשאי ההדגשה:**
- **ברזל:** מחזיק העיתונים ותומכי הספרים.
- **עלה זית:** הצמח בעציץ, ועוד הפח כשהוא בזית.
- **סיבים:** התלויה ומחזיק העיתונים. שתי קליעות שונות.

**בריף הסצנה:**
- **המצלמה:** ‏W0 ב-(‎−0.825, 9.85, 1.10), ‏yaw 0, ‏24 מ"מ, חזיתי.
- **האדריכלות:** **הגומחה בקשת שבתוכה השולחן** (Bible 2.2; אותה גומחה עם R ‏0.80 שאושרה במודרני החם). סיד, קוטו, ותריסים.
- **האור:** להב אחד דרך התריס חוצה את השולחן ואת מגש הטרוורטין. בצל, מנורת הקיר מאבן דולקת.
- **צפיפות:** 11 לקנייה היום (8 בעמדות הקיימות ו-3 לרישום). עם המנורה, העציץ ושני ההדפסים, 15. עם הקופסאות, 16.

---

## 8. הכניסה והמסדרון (ENT20, יעד 14–16)
**הדירוג:** 29 כרטיסים בתיקיות `entrance` ו-`corridor`.
- **הממצאים:**
  - שרפרף עץ עם מושב קנה אמיתי (7.5);
  - יתדות עץ גולמי;
  - הפשטמל של הרחצה, כשמיכה על ספסל הטיח.

| עמדה | ב"מ | וריאציה 2 | וריאציה 3 | קנייה | הציר, ומה עוד |
| --- | --- | --- | --- | --- | --- |
| bench-throw (**עמדת הדוגמה**) | `bath-towels-cj-striped-peshtemal-cotton-90x180` **אדום** **9.0** | `bedspread-cj-muslin-blanket-beige-150x200` **7.5** | `bedspread-cj-six-layer-gauze-quilt` **7.5** | לתמחור / כן (41.4%) / כן (47.3%) | דוגמה וטקסטורה. כשיש פס, הכרית והשטיח חלקים (Bible 6). **0 צילומים חדשים:** כולם משותפים לחדרים אחרים |
| bench-cushion (על ספסל הטיח) | `bench-cushion-aliexpress-linen-look-flat-cushion-110x35x3` **7.0** | `bench-cushion-aliexpress-linen-look-box-cushion-110x35x5` **7.0** | — | לתמחור ×2 | 110 מתאים לספסל הבנוי. במודרני החם הספסל 80, ולכן שם לא |
| wall-sconce | `wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640` **7.0** | `kitchen-sconce-aliexpress-bamboo-wall-lamp-plug-313733` **7.0** | `wall-sconce-cj-travertine-dome-15-alt` **7.0** | לתמחור (₪149, נחיתה ₪84; CE מהמוכר) / לתמחור, CE / כן (26.2%) | חומר. קלוע ראשון |
| wall-hooks | `wall-hooks-cj-raw-wood-cylinder-peg-set-of-4` **7.5** | `wall-hooks-aliexpress-pine-oval-pegs-4pcs` **7.0** | — | כן (12.9%) / לתמחור | ריקים תמיד. עץ סחף 4.0 (ימי), פליז 5.0 |
| basket | `basket-cj-seagrass-belly` **7.5** | `basket-cj-jute-rope-cylinder` **8.0** | `basket-cj-two-tone-rope-jute-white-30` **7.0** | כן (6.6%) / כן (1.6%) / כן (35.1%) | **לצד** הספסל, כי ספסל הטיח מלא. קלוע שני |
| table-lamp | `table-lamp-foxhome-lian-stone-ceramic-fabric-shade` **7.0** | — | — | בתנאי ספק ישראלי | **חוסם את ויניטת הקונסולה.** ‏CJ ‏6.5 (הדמיות AI) |
| key-tray | `key-tray-cj-oval-solid-wood-tray-20x12`, מק"ט השיטה, **7.5** | `key-tray-aliexpress-acacia-oval-tray-590290` **7.5** | `key-tray-aliexpress-travertine-bathroom-dresser-kitchen-122621` **7.0** | לתמחור (58% ב-₪119, לפי הכרטיס) / לתמחור / לתמחור | חומר. ריק תמיד |
| console-vessel | `vase-cj-textured-white-stoneware` **8.0** | `vase-cj-coarse-sand-white-tall` **7.5** | `vase-cj-white-plum-hand-thrown` **7.5** | כן (25.2%) / כן (8.9%) / כן (1.7%) | ענפי זית במקום הגבעולים (מילוי). הרוחב מול 10–16: ב-clay |
| framed-art (בתוך נישת הקשת) | `framed-art-aliexpress-mediterranean-wabi-sabi-poster-802890`, עיצוב עם קשת **8.0** | — | — | בתנאי PR1 | |
| gallery-art (מסדרון) | 802890, שלושה עיצובים של סיד וזית **8.0** | — | — | בתנאי PR1 | נשענים על מדף טיח ב-0.30 (Bible 2.2, לרישום) |
| gallery-stool (מסדרון) | `gallery-stool-cj-cane-seat-round-stool-32x45` **7.5** | — | — | לתמחור (₪399, 20.7%) | **פער (2)** |
| ceiling-lights (מסדרון, זוג) | `ceiling-lights-aliexpress-retro-led-bamboo-woven-086617` **7.0** | — | — | לתמחור, CE ובטנה | **פער (2).** פנס הנייר: 5.0 |
| planter, umbrella-stand | — | | | | **ריקות.** טרקוטה 22–26×34–40; כד חרס למטריות (דלי המשושה: 6.5) |
| storage-boxes | — | | | | לא בפריים, כמו במודרני החם |
| runner-rug ×2, ceiling-light | ממלא מקום, ותאורה שנראית רק במעבר | | | בקרוב / קטלוג | |

**קבועים:**
- **ספסל הטיח הבנוי:** מעטפת, לרישום.
- **הקונסולה:** עץ זית עבה 80×35, תוכנית ב'.

**נשאי ההדגשה:**
- **עלה זית:** ענפי הזית בכלי הקונסולה, והזית הצעיר בעציץ שליד הדלת (D0, צמחייה).
- **טרקוטה (משני):** הקוטו, מדרגת הקוטו והכד שבחוץ.
- **סיבים:**
  - **HT ו-HDx:** המנורה והסל;
  - **HC:** השרפרף ומנורות התקרה.

**בריף הסצנה:**
- **המצלמות:**
  - **D0-MED:** ‏(7.40, 8.15, 1.20), ‏yaw 90;
  - **HT:** ‏(3.60, 8.15, 1.20), ‏yaw 90;
  - **HDx:** נקודה HX ‏(2.462, 8.15, 1.20), ‏yaw 25;
  - **HC:** ‏HX, ‏yaw 180;
  - כולן 24 מ"מ.
- **האדריכלות (Bible 2.1):**
  - **בחוץ:** דלת עץ בלוחות אנכיים בגוון העץ, לא כחולה, תחת קשת שטוחה מסוידת. מדרגת קוטו, עציץ טרקוטה עם זית צעיר, ובוגנוויליה על הקיר. בית שגרים בו (FB6).
  - **בפנים:** ספסל טיח בנוי, ומעל הקונסולה נישה בקשת. דרך קשת חצי-העיגול רואים את הסלון.
  - **במסדרון:** סיד חלק, ומדף טיח נמוך לאורך קיר הגלריה.
- **האור:** צל. הנקודה הבהירה בפריים היא הסלון המואר בקצה (Bible 7). המנורה הקלועה דולקת חלש. בחוץ שמש של 17:00 על הדלת.
- **צפיפות:** 9 לקנייה היום (7 בכניסה ו-2 במסדרון). עם PR1 והמנורה הישראלית, 12. עם הפערים, 14, בתוך היעד של ENT20.

---

## 9. הפערים, לפי סדר החסימה
הרשימה המלאה, לליקוט: `data/leads/mediterranean-rooms-gaps-2026-12-04.json`.

1. **EN 71 לצעצועים** אצל הילד והילדה. **חוסם את הגיבור** של שני החדרים, כי בלי צעצוע אין "גימיק" (ב.4).
   - **הנתיב:** בקשת תעודה מהמוכרים (המכוניות, הבוס, הדוב והארנבת), או צעצוע עם EN 71 מוצהר מחנות ישראלית.
2. **מנורת שולחן לכניסה.** קרמיקה עם אהיל פשתן, ‏CE ותמונות אמיתיות. **חוסם את ויניטת הקונסולה.**
   - **הנתיב:** AE, או הסכם עם Fox Home.
3. **EN 13120 לווילונות הרומאיים.** לא חוסם: עד אז התריסים לבד.
4. **תאורה:**
   - מנורת קיר בזרוע ברזל עם פשתן (עבודה, ילד, ילדה);
   - מנורת רגל (שינה, כמו בסלון);
   - מנורת תקרה עם IP44 (רחצה).
5. **טרקוטה וחרס:**
   - עציצים מישראל (שינה, רחצה, עבודה וכניסה);
   - כד לכלי עץ, קופסאות ועציצי תבלינים חלקים (מטבח);
   - כד מטריות.
6. **עץ זית:** סולם מגבות, שרפרף מקלחת, שרפרף מדרגה, וזוג מטחנות.
7. **טקסטיל בפס:** וילון מקלחת מפשתן בפס, וכרית לספסל האוכל.
8. **הדפסים:** זכויות בכתב (PR1) לסדרה 802890. גלגל של 8–12 הדפסי ילדים (FB12).
9. **רשימה שנייה לגלגלים:**
   - זוג פמוטי ברזל יצוק;
   - מעמד נייר טואלט;
   - כוס מברשות;
   - קופסאות פשתן לעבודה.

---

## 10. התוכנית המתומחרת לבית (SPEND2)
**המחירון** (`docs/proposals/four-styles-plan-2026-12-01.md` §3): פלייט 650, גיבור 650, עריכה 400, תמונת סטודיו כ-320.
**השיטה:** כמו בסלון, בשיטה של M0-W.
- פלייט באור של השעה, וגיבור עם רפרנסים מצילומי הסטודיו שלנו. בלי צילומי ספק, לפי תיקון 2026-12-02.
- עריכות קבוצה, ועמדת דוגמה עם 2 וריאציות כעריכות בתוך ההקשר.
- הדפסים בהומוגרפיה בקוד.
- ממלאי המקום מטקסט בלבד.

**תמונות סטודיו (FB29):**
- צילום לכל ברירת מחדל שאפשר לקנות, ועוד 2 לעמדת הדוגמה.
- **0 ל-SKU שכבר צולם** בבית המודרני החם.
- SKU שחוזר בכמה חדרים נספר פעם אחת, בחדר הראשון במסלול.
- **בלי צילום עד שהשער נפתח:** הדפסים (PR1), צעצועים (EN 71), וילונות רומאיים (EN 13120) ומוצרי ספקים ישראליים.

**הסדר:** לפי FB21 (מטבח ← רחצה ← שינה ← ילד ← ילדה ← עבודה). הכניסה אחרונה, כמו בתוכנית הנורדית: היא תחנת ההגעה, ונפתחת בתמונת קונספט לדלת (FB5, ‏FB6).

| # | חדר | פריימים | רינדור (צפי) | צילומים חדשים | צילומים משותפים (0) | סה"כ צפי | תקרה (+25%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | מטבח ואוכל | D1, ‏D2: 2 פלייטים, 2 גיבורים, 4 עריכות ועמדת דוגמה | 5,000 | 7 (2,240) | 13 | **7,240** | 9,050 |
| 2 | רחצה | B2, ‏B1: 2 פלייטים, 2 גיבורים, 3 עריכות ועמדת דוגמה | 4,600 | 6 (1,920) | 11 | **6,520** | 8,150 |
| 3 | שינה | MB0, ‏MB1: 2 פלייטים, 2 גיבורים, 4 עריכות ועמדת דוגמה | 5,000 | 6 (1,920). השמיכה 0 | 7 | **6,920** | 8,650 |
| 4 | ילד | K-boy: פלייט, גיבור, 2 עריכות ועמדת דוגמה | 2,900 | 6 (1,920) | 6 | **4,820** | 6,025 |
| 5 | ילדה | K-girl: גיבור על הפלייט של הילד (אותה מעטפת), 2 עריכות ועמדת דוגמה | 2,250 | 3 (960) | 3 | **3,210** | 4,015 |
| 6 | עבודה | W0: פלייט, גיבור, 2 עריכות ועמדת דוגמה | 2,900 | 2 (640) | 4 | **3,540** | 4,425 |
| 7 | כניסה ומסדרון | קונספט לדלת (400); ‏D0, ‏HDx, ‏HT ו-HC, פלייט וגיבור לכל אחד; 2 עריכות; עמדת דוגמה | 7,200 | 4 (1,280). השמיכה 0 | 0 | **8,480** | 10,600 |
| | **סה"כ** | **14 פריימים** | **29,850** | **34 (10,880)** | **44** | **40,730** | **50,915** |

- **החיסכון מהמודרני החם:** 44 צילומים קיימים, כ-14,000. ‏17 SKU חוזרים בתוך הבית הים-תיכוני, וכל אחד מצולם פעם אחת.
- **מה לא בסכום:**
  - הסלון (FB41, בתוך 23,970);
  - צילומי ההדפסים, הצעצועים והמוצרים הישראליים, אחרי השערים: כ-25 צילומים, כ-8,000;
  - סבב גלגלים שני (FB28);
  - **הקליפים.** הם תוכנית נפרדת של motion-agent, לפי `room-transitions`. לשם השוואה: בבית הנורדי כ-26,100 בצפי, ו-41,600 בתקרה.
- **מה יכול לחתוך:**
  - **הגיבור של הילדה** בעריכה על הגיבור של הילד, אם ה-clay מאשר שהחדרים זהים: עוד 650 פחות.
  - **HC (המסדרון)** כעריכה של HDx: עוד 650 פחות.
- **כלל ההוצאה:** כמו ב-FB37. כל חדר הוא מנה, ותקרת המנה היא הצפי ועוד 25%. חריגה חוזרת לבעלים, ולא עוברת למנה אחרת.

---

## 11. לבעלים (3 שאלות)
1. **אישור 2 לשבעת החדרים,** עם ברירות המחדל שבטבלאות, השטיחים כממלאי מקום, והעמדות "לרישום".
   - **ההמלצה:** כן.
   - הגיבורים שתלויים בפערים (הילדים, ויניטת הכניסה) מחכים לתשובה 3.
2. **SPEND2, התקציב לבית:** צפי 40,730, תקרה 50,915, בלי קליפים. במנות לפי FB21, מטבח ראשון. ההוצאה מתחילה רק אחרי שגיבור הסלון הים-תיכוני מאושר (אישור 3).
   - **ההמלצה:** כן, במנות.
3. **פניות לספקים** (טיוטות ב-Gmail שלך, ואתה שולח, לפי ד.8). אחת או יותר מאלה:
   - **(א)** בקשת EN 71 ו-EN 13120 למוכרי הצעצועים והווילונות הרומאיים ב-AE וב-CJ. **ההמלצה.**
   - **(ב)** Fox Home: מנורות הקרמיקה והסלים.
   - **(ג)** Villa Toscana ומשתלה עד הבית: כדי הטרקוטה, אותה פנייה שהסלון כבר צריך.
   - **בלי (א):** חדרי הילדים מרונדרים בלי צעצועים ובלי וילון רומאי, ונשארים מתחת ל-15 מוצרים.
