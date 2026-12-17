# יישום שער העין ו-FB106 בנתונים (2026-12-17)

> **המקור:** `docs/proposals/eye-gate-2026-12-17.md` והחלטות הבעלים FB106 (`docs/studio-rules-digest.md`). **לא נגעתי** ב-`data/products/**` וב-`data/economics/products.json`, ולא הרצתי את `registry.py` (המנהל מריץ אותו אחרי סוכני הליקוט). שום דבר לא נכנס ל-commit.
> **הקבצים שהשתנו:** ‏41 קובצי `data/selections/*.json` (39 בכפילויות, ועוד הישירים), ‏16 קבצים ב-`data/slots/proposed/`, ‏32 בריפים `briefs/scene-*-2026-12-1{6,7}.md` (בכל אחד סעיף "FB106", ובשורות התלויה והמגילה גם תיקון בטבלה), ‏`status/var2-queue.json` (‏Q80–Q88) ו-`docs/proposals/fb91-picks-2026-12-16.md` (הערה בראש הקובץ).

## א. ההחלטות שיושמו

| נושא | איפה | מה השתנה |
| --- | --- | --- |
| **FB106(1)** התלויה במטבח הים-תיכוני | `selections/dining-room.mediterranean.json` (‏`pending_default`, ‏`hero_words`, הקן כאפשרות 2), ‏`proposed/dining-room.mediterranean.json`, הבריף | ברירת מחדל: הכיפה הקלועה `2609110955101603300` ב-Ø50 (50×25, בתוך המעטפת), ו-D-40 בדף המוצר. הקן `2411131016551618000` (הכרטיס `dining-pendant-cj-wild-grass-shade-40`) בגלגל. מחליף את FB103(3) |
| התלויה בסלון הים-תיכוני (R10) | `proposed/living-room.mediterranean.json` | ברירת מחדל `2609110955101603300` D-40. הקן והכיפה המרונדרת בגלגל. `2611190132581606700` נפסל. הקן אסור בבוהו |
| **FB106(2)** התלויה הנורדית | `proposed/living-room.nordic.json`, ‏Q86, ‏Q87 | נשארת (לא העתק). Q86 ו-Q87 מוכנות |
| **FB106(3)** משולש הצלחות | `proposed/living-room.mediterranean.json` (‏`wall-plates`), ‏Q83 | סט A: למעלה Green ‏`1502881349227786240` (vid `1502881349374586880`), ולמטה שתי `2506280442591617300` 7.6" (vid `2506280442591617500`). סט B בגלגל: Brown, ושתי `1505490782109839360`. נרשמו החריגות (M2, וכתום מעל S 58). ‏A0FA5C69 ושאר הצלחות נפסלו |
| **FB106(4)** המגילה היפנית | `proposed/living-room.japandi.json`, ‏`selections` ו-`proposed` של `master.japandi` ו-`work.japandi`, ‏`hall/corridor.japandi`, ‏4 בריפים, ‏Q84 | מגילת פשתן ריקה על מוטות אגוז, ועליה הדפס דיו של הסטודיו. **עבודת print-art:** עמדת `framed-art` עם PR1, ולכן `registry.is_print()` מחזיר true, וכל אפשרות היא עבודת `executor: code` (‏`print-art.json` + ‏`print_quads.py`, ‏0 קרדיט). זה מסומן בשדה `print_art` (‏`job: "print-art"`). `1478623064148283392` נפסל. `1711671651236061184` רק אחרי שער עין משלו |
| **FB106(5)** חריג האופל הכפרי | `proposed/living-room.modern-country.json`, ‏Q88 | `2507210801351606000` White-50 עם נורת G95 אופל כאביזר. Khaki נפסל, ואיתו הצביעה בקוד |
| קיר הספה במודרני החם | `proposed/living-room.warm-modern.json`, ‏Q85 | תבליט הקשתות `1626456667011428352`, ‏70×100 לגובה, מרכז ב-1.47. הזוג B+A בגלגל. `1385531682882457600` נפסל |
| עוגן Ø55 בבוהו | `proposed/living-room.boho.json`, ‏Q81 | `1523870844781604864` (55+40+37+35) בגלגל, וזה סוגר את פער ה-Ø50–60. `1570684523589939200` על תנאי. Combination בגלגל. `2611220348231602100` נפסל |
| החלפת קיר C בכפרי | `proposed/living-room.modern-country.json`, ‏Q82 | קיר C: `1656906695987175424` White-7inch, במקום `1380356325057368064` |
| הפסולים | ה-`proposed` של כל סלון (שדה `rejected`) | כפרי: קיר C הישן, קיר D, נצרים W1–W4, Khaki, הקנקן Green. בוהו: `2611220348231602100`, וסל הקפה (מוחרג ב-`hall.boho`). מודרני חם: `1385531682882457600`. ג'אפנדי: `1478623064148283392`. נורדי: 3 סלי השבבים (N1 נשאר פער, ו-R8 לא נשלח). ים-תיכוני: `2611190132581606700`, ‏A0FA5C69, ‏#3, ‏#5, ‏#6, ‏#8, ‏#9 ו-#10 |
| §2, הכרטיסים של FB101 | `selections/hall.nordic` (הסל הלבן והמנורה החיצונית כברירת מחדל), ‏`hall.boho` (סל הפס כאפשרות בגלגל, סל הקפה מוחרג), ‏`boy/girl.japandi` (‏J5 ברירת מחדל כפער, כריות הקש בגלגל), ‏`master.japandi` (‏floor-cushion) | |
| §4.1, המיקומים | `proposed/bath.mediterranean` (מגש זית, ‏(6.09, 12.63)), ‏`bath.japandi` (הדלי ב-x ‏5.60–5.84), ‏`work.mediterranean` (הפמוט ב-x ‏−1.165…−1.065), ‏`hall.boho` (העציץ התלוי ב-(1.50, 6.75), ‏z מ-1.75) | |
| §4.2, העציץ בבוהו | `selections/master.boho.json` | אפשרות 2: `planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope` (חריג FB55) |
| **בקשת ה-CJ:** פוף בבוהו | `selections/master.boho.json`, ‏`proposed/master.boho.json`, הבריף | העמדה `basket` שונתה ל-`pouf`, והשם הישן נשמר ב-`sheet_name`. ברירת המחדל: `pouf-cj-moroccan-oiled-leather-cognac-45`, בתנאי עור אמיתי. סל הנצרים הישן מוחרג (‏`excluded_was`). **חסר:** ל-`data/slots/master.json` אין עמדת `pouf` עם plan_m (המעצב) |

## ב. הכפילויות (FB106(6), §4.3 בשער)
לכל מופע נוסף בבחירה שדה `fb106_dup` עם הכלל, הסגנון ששומר את הכרטיס והמקור. **בהחלפה** הכרטיס המשותף יוצא מהעמדה ונכנס ל-`exclude`, והרשימה `buyable` מסודרת מחדש. איפה שהבריף של 12-16/17 כבר בחר חלופה אחרת, **הבריף גובר.** זה קרה ב-8 מקומות: וילון ההורים היפני (`curtains-cj-japanese-linen-half-shade`, במקום 212463 שאין לו מחיר), וילון המטבח הים-תיכוני (613202), סל הצעצועים של הילדה הים-תיכונית, השמיכה בהורים הים-תיכוני (פשטמל), מנורת השולחן היפנית בילד ובילדה, כד המדף בעבודה הכפרית וכד המרכז בבוהו.
**לא הוחלפו, אלא נשארו חריג זמני:** וילונות הילדים בבוהו ובג'אפנדי. החלופות (גלילת במבוק, ‏488628) מחכות לאישור שאין בהן לולאת חבל (FB50), ולציון יפני ל-488628. כוס המברשות הים-תיכונית `reactive-glaze-tumbler-7` נשארת גם היא, כי הציון שלה 6.0.
**אחרי היישום:** `dup_defaults.py` מראה 41 כרטיסים ביותר משני סגנונות. כולם מתועדים (R, תשתית או זמני). ‏90 כרטיסים בשני סגנונות בדיוק (היו 77), כי חלק מההחלפות הוסיפו כפילות של שני סגנונות. זה המעבר הבא של המעצב (§4.3).
**שימו לב, המטבח הכפרי:** הוא איבד את נשאי המרווה (הצלוחית הירוקה והמגבת במרווה). עכשיו המרווה נשענת על הראנר. המעצב יבדוק.

### ב.1 החלפות (34): ברירת מחדל חדשה
| סגנון | חדר/עמדה | יצא | נכנס | ציון | שורת מחיר |
| --- | --- | --- | --- | --- | --- |
| boho | master/bench-throw | `bedspread-cj-muslin-blanket-beige-150x200` | `bench-throw-cj-openwork-knit-fringe-throw` | 7.0 | יש |
| mediterranean | boy/bookshelf | `bookshelf-cj-natural-wood-ledge-pair-42-x2` | `bookshelf-aliexpress-natural-wood-floating-bookshelf-230106` | 7.0 | **אין** |
| mediterranean | girl/bookshelf | `bookshelf-cj-natural-wood-ledge-pair-42-x2` | `bookshelf-aliexpress-natural-wood-floating-bookshelf-230106` | 7.0 | **אין** |
| modern-country | dining-room/condiment-set | `condiment-set-cj-kiln-stoneware-oil-cruet-trio` | `condiment-set-zendrop-wood-mills-black-white-21` | 7.0 | יש |
| japandi | master/curtains | `curtains-aliexpress-linen-blend-s-fold-180502` | `curtains-cj-japanese-linen-half-shade` | 7.5 | יש |
| mediterranean | dining-room/curtains | `curtains-aliexpress-linen-blend-s-fold-180502` | `curtains-aliexpress-natural-linen-s-fold-613202` | 7.5 | יש |
| mediterranean | work/curtains | `curtains-aliexpress-linen-blend-s-fold-180502` | `curtains-aliexpress-cotton-linen-curtain-look-902882-work` | 7.5 | יש |
| modern-country | dining-room/curtains | `curtains-aliexpress-linen-blend-s-fold-180502` | `curtains-aliexpress-natural-linen-curtains-84-784378` | 7.5 | יש |
| modern-country | master/curtains | `curtains-aliexpress-linen-blend-s-fold-180502` | `curtains-aliexpress-natural-linen-curtains-84-784378` | 7.5 | יש |
| japandi | bath/shower-curtain | `shower-curtain-aliexpress-linen-blend-slub-panel-200x270` | `shower-curtain-aliexpress-beige-flax-sheer-panel-200x270` | 7.0 | יש |
| mediterranean | master/throw | `sofa-cover-cj-cotton-muslin-fringe` | `bath-towels-cj-striped-peshtemal-cotton-90x180` | 9.0 | יש |
| japandi | master/nightstand-vase | `vase-cj-textured-white-stoneware` | `nightstand-vase-cj-wabi-stoneware-flared-23` | 7.0 | יש |
| mediterranean | hall/console-vessel | `vase-cj-textured-white-stoneware` | `vase-cj-whitewashed-terracotta-amphora-28` | 9.0 | יש |
| mediterranean | master/shelf-vase-right | `vase-cj-textured-white-stoneware` | `nightstand-vase-cj-unglazed-white-amphora-26` | 8.5 | יש |
| modern-country | bath/bath-mat | `bath-mat-cj-tufted-cotton-frame-beige-40x60` | `bath-mat-aliexpress-waffle-bath-mat-rug-487304` | **חסר** | יש |
| nordic | bath/bath-mat | `bath-mat-cj-tufted-cotton-frame-beige-40x60` | `bath-mat-aliexpress-waffle-bath-mat-248198` | 7.0 | יש |
| japandi | master/bedding | `bedding-cj-washed-linen-natural-set` | `bedding-cj-cotton-linen-gauze-cover-natural-220x240` | 7.5 | יש |
| modern-country | dining-room/condiment-set | `condiment-set-cj-rubberwood-mill-pair-6in` | `condiment-set-zendrop-wood-mills-black-white-21` | 7.0 | יש |
| mediterranean | boy/framed-prints | `framed-prints-aliexpress-watercolour-sun-and-rainbow-nursery-prints` | `framed-prints-aliexpress-watercolour-bunny-nursery-prints` | 7.0 | יש |
| boho | dining-room/tea-towel | `tea-towel-aliexpress-pure-linen-towel-38x55` | `tea-towel-cj-herringbone-fringe-cotton-38x60` | 7.0 | יש |
| modern-country | dining-room/tea-towel | `tea-towel-aliexpress-pure-linen-towel-38x55` | `tea-towel-zendrop-cotton-linen-washed-60x45` | 7.0 | יש |
| mediterranean | girl/toy-basket | `toy-basket-cj-jute-rope-cylinder` | `toy-basket-cj-cotton-rope-white` | 7.0 | יש |
| mediterranean | work/shelf-vase | `vase-cj-coarse-sand-white-tall` | `vase-cj-whitewashed-terracotta-amphora-28` | 9.0 | יש |
| nordic | bath/candle | `candle-cj-ribbed-matte-ceramic-candle-cup-9` | `candle-cj-matte-footed-ceramic-cup-12` | 7.0 | יש |
| japandi | boy/desk-lamp | `desk-lamp-aliexpress-solid-wood-table-lamp-045552` | `wall-sconce-cj-black-swing-arm-wood-shade` | 7.5 | יש |
| japandi | girl/desk-lamp | `desk-lamp-aliexpress-solid-wood-table-lamp-045552` | `wall-sconce-cj-black-swing-arm-wood-shade` | 7.5 | יש |
| boho | bath/vanity-tray | `key-tray-cj-oval-solid-wood-tray-20x12` | `key-tray-aliexpress-acacia-oval-tray-590290` | 7.5 | יש |
| boho | master/nightstand-vase | `nightstand-vase-cj-unglazed-white-amphora-26` | `nightstand-vase-cj-wabi-stoneware-flared-23` | 7.0 | יש |
| modern-country | work/shelf-vase | `nightstand-vase-cj-unglazed-white-amphora-26` | `vase-cj-french-matte-white-35` | 7.0 | יש |
| mediterranean | boy/soft-toy | `soft-toy-aliexpress-stuffed-bunny-cloth-dress-063285` | `soft-toy-aliexpress-30cm-lovely-curly-teddy-548628` | 7.0 | יש |
| mediterranean | girl/soft-toy | `soft-toy-aliexpress-stuffed-bunny-cloth-dress-063285` | `soft-toy-aliexpress-30cm-lovely-curly-teddy-548628` | 7.0 | יש |
| boho | work/desk-vase | `vanity-vase-aliexpress-sand-oat-bud-vase-g-series` | `vanity-vase-cj-wood-fired-stoneware-bud-vase-12` | 7.5 | יש |
| modern-country | bath/vanity-vase | `vanity-vase-aliexpress-sand-oat-bud-vase-g-series` | `vanity-vase-cj-textured-white-glaze-bud-vase-10` | 7.0 | יש |
| boho | dining-room/centerpiece-vase | `vase-cj-whitewashed-terracotta-amphora-28` | `vase-cj-white-textured-jar` | 7.5 | יש |

### ב.2 חריגים זמניים (כלל 3) ושורות ליקוט
| סגנון | מה לחפש | עמדות | הכרטיס שנשאר בינתיים |
| --- | --- | --- | --- |
| boho | B hammam diamond-weave hand towel (hand size) | bath/hand-towel | `hand-towel-aliexpress-pure-linen-towel-38x55` |
| boho | B12 herb pots | dining-room/herb-pots | `herb-pots-cj-fern-print-terracotta-pot-11-pair` |
| boho | B12 rust-glaze dispensers | bath/shower-dispensers | `shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3` |
| boho | B12 rust-glaze pump bottle | bath/soap-dispenser, dining-room/sink-set | `soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle` |
| boho | B12 terracotta / rust-glaze cruet | dining-room/condiment-set | `condiment-set-cj-kiln-stoneware-oil-cruet-trio` |
| boho | B12 terracotta / rust-glaze mugs | dining-room/mug-set | `mug-set-cj-sandy-stoneware-mug-glazed-rim-set3` |
| boho | B12 terracotta vase | master/sill-vase, work/shelf-vase | `vase-cj-coarse-sand-white-tall` |
| boho | B9 mango-wood drum stool | corridor/gallery-stool | `gallery-stool-cj-cane-seat-round-stool-32x45` |
| boho | boho sill vase (the brief 12-17 draws none) | bath/window-sill-vase | `nightstand-vase-cj-unglazed-white-amphora-26` |
| boho | boho single bedding, FB104 colours | kids#girl/bedding, kids#boy/bedding | `bedding-cj-muslin-cotton-duvet-dune` |
| boho | boho wall ledge (mango / rattan front) | kids#boy/bookshelf, kids#girl/bookshelf | `bookshelf-cj-natural-wood-ledge-pair-42-x2` |
| boho | curtains-aliexpress-bamboo-roller-blind-beige-tape once sourcing confirms it has no cord loop (FB50); then it swaps in | kids#boy/roman-blind, kids#girl/roman-blind | `roman-blind-aliexpress-cordless-linen-roman-shades-632151` |
| boho | goes with the new boho kids bedding (FB104) | kids#boy/pillowcase, kids#girl/pillowcase | `pillowcase-cj-pure-linen-envelope-pair-48x74` |
| boho | kilim or bogolan throw | work/chair-throw | `sofa-cover-cj-cotton-muslin-fringe` |
| japandi | J honeycomb waffle hand towel in coffee | bath/hand-towel | `hand-towel-aliexpress-pure-linen-towel-38x55` |
| japandi | J5 zabuton / linen throw | hall/bench-throw | `bedspread-cj-muslin-blanket-beige-150x200` |
| japandi | J9 black clay cup (the brief 12-17 draws none) | bath/toothbrush-cup | `toothbrush-cup-cj-silver-travertine-cup` |
| japandi | J9 black clay pump | bath/soap-dispenser | `soap-dispenser-cj-matte-ceramic-cream-black-pump` |
| japandi | J9 vessel (console-vessel-...-906575 after AE) | master/sill-vase | `vase-cj-coarse-sand-white-tall` |
| japandi | japandi ledge in smoked oak or walnut | boy/bookshelf, girl/bookshelf | `bookshelf-cj-natural-wood-ledge-pair-42-x2` |
| japandi | japandi nursery prints (FB12 wheel, PR1) | boy/framed-prints | `framed-prints-aliexpress-watercolour-sun-and-rainbow-nursery-prints` |
| japandi | japandi toy (toy wheel) | girl/doll | `doll-aliexpress-linen-bunny-doll-063285` |
| japandi | roman-blind-aliexpress-modern-cotton-linen-farbic-488628 once sourcing confirms cordless (FB50) and the designer scores it for japandi; then it swaps in | boy/roman-blind, girl/roman-blind | `roman-blind-aliexpress-cordless-linen-roman-shades-632151` |
| mediterranean | M4 olive-wood mill pair | dining-room/condiment-set | `condiment-set-cj-rubberwood-mill-pair-6in` |
| mediterranean | M4 olive-wood tray | hall/key-tray | `key-tray-cj-oval-solid-wood-tray-20x12` |
| mediterranean | M5 esparto bath mat | bath/bath-mat | `bath-mat-cj-tufted-cotton-frame-beige-40x60` |
| mediterranean | M6 fouta / peshtemal runner (the brief 12-17 already keeps the caramel as a temporary exception) | dining-room/table-runner | `table-runner-aliexpress-french-linen-stonewash-40x140` |
| mediterranean | M6 peshtemal / fouta throw | work/chair-throw | `bedspread-cj-muslin-blanket-beige-150x200` |
| mediterranean | M6 peshtemal hand towel | bath/hand-towel | `hand-towel-aliexpress-pure-linen-towel-38x55` |
| mediterranean | M6 striped bench cushion | boy/bench-cushion, girl/bench-cushion, hall/bench-cushion | `bench-cushion-aliexpress-linen-look-flat-cushion-110x35x3` |
| mediterranean | M6 striped bench pad | dining-room/bench-pad | `bench-pad-aliexpress-linen-look-box-cushion-130x35x5` |
| mediterranean | M6 striped cordless blind | boy/roman-blind | `roman-blind-aliexpress-cordless-linen-roman-shades-632151` |
| mediterranean | M6 striped cotton bedspread (FB104 colours) | boy/bedspread | `bedspread-cj-muslin-blanket-beige-150x200` |
| mediterranean | M6 striped lumbar cover | master/cushions | `cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master` |
| mediterranean | M6 striped peshtemal shower curtain | bath/shower-curtain | `shower-curtain-aliexpress-linen-blend-slub-panel-200x270` |
| mediterranean | M6 striped tea towel | dining-room/tea-towel | `tea-towel-aliexpress-pure-linen-towel-38x55` |
| mediterranean | M8 cork stool | corridor/gallery-stool | `gallery-stool-cj-cane-seat-round-stool-32x45` |
| mediterranean | cream / reactive-glaze cup; toothbrush-cup-cj-reactive-glaze-tumbler-7 is mediterranean 6.0 (under 7), so it does not swap in (the brief 12-17 draws none) | bath/toothbrush-cup | `toothbrush-cup-cj-silver-travertine-cup` |
| mediterranean | mediterranean bedspread, FB104 colours | girl/bedspread | `bedspread-cj-six-layer-gauze-quilt` |
| mediterranean | mediterranean double bedding, FB104 colours | master/bedding | `bedding-cj-washed-linen-natural-set` |
| mediterranean | mediterranean single bedding (M6 stripe), FB104 colours | boy/bedding | `bedding-cj-stripe-cotton-single-set-light-brown` |
| mediterranean | mediterranean single bedding, FB104 colours | girl/bedding | `bedding-cj-muslin-cotton-duvet-dune` |
| mediterranean | mediterranean toy (toy wheel) | girl/doll | `doll-aliexpress-linen-bunny-doll-063285` |
| mediterranean | one bottle of shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3, if CJ sells it singly (sourcing checks); else a terracotta pump | bath/soap-dispenser, dining-room/sink-set | `soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle` |
| mediterranean | terracotta candle cup | bath/candle | `candle-cj-ribbed-matte-ceramic-candle-cup-9` |
| mediterranean | terracotta mugs | dining-room/mug-set | `mug-set-cj-sandy-stoneware-mug-glazed-rim-set3` |
| modern-country | C11 or C2 jug | dining-room/open-shelf-ceramics, master/shelf-vase-right | `open-shelf-ceramics-cj-patina-clay-pitcher-and-jar` |
| modern-country | C12 ticking hand towel | bath/hand-towel | `hand-towel-aliexpress-pure-linen-towel-38x55` |
| modern-country | C2 milk jug 2602190754471608600 (or the relief jug 2602251352141629400), no card yet | work/desk-vase | `vase-cj-whitewashed-terracotta-amphora-28` |
| modern-country | C2 relief jug 2602251352141629400 (no card yet) | dining-room/counter-vessel | `vase-cj-textured-white-stoneware` |
| modern-country | C2 small milk jug (2602190754471608600 or 2602251352141629400, no card yet) | master/nightstand-vase | `nightstand-vase-cj-unglazed-white-amphora-26` |
| modern-country | C6 pleated shade on a brass base | work/desk-lamp | `desk-lamp-aliexpress-solid-wood-table-lamp-045552` |
| modern-country | C7 willow basket | kids#boy/toy-basket, kids#girl/toy-basket, work/basket | `toy-basket-cj-jute-rope-cylinder` |
| modern-country | C7 willow log basket (AE 3256812572854378, 3256811986686966) | master/bench-basket | `basket-cj-jute-rope-cylinder` |
| modern-country | C8 cafe curtain with a ruffle, no cord | kids#boy/roman-blind, kids#girl/roman-blind | `roman-blind-aliexpress-cordless-linen-roman-shades-632151` |
| modern-country | C9 quilt | work/chair-throw | `bedspread-cj-six-layer-gauze-quilt` |
| modern-country | C9 quilt (lead AE 3256811495646149) | kids#girl/bedspread | `bedspread-cj-muslin-blanket-beige-150x200` |
| modern-country | country double bedding (ticking / small floral), FB104 colours | master/bedding | `bedding-cj-washed-linen-natural-set` |
| modern-country | country ledge with a painted plate rail | kids#boy/bookshelf, kids#girl/bookshelf | `bookshelf-cj-natural-wood-ledge-pair-42-x2` |
| modern-country | country nursery prints (FB12 wheel, PR1) | kids#boy/framed-prints, kids#girl/framed-prints | `framed-prints-aliexpress-watercolour-sun-and-rainbow-nursery-prints` |
| modern-country | country soft toy (the country doll is already a bunny) | kids#girl/soft-toy | `soft-toy-aliexpress-stuffed-bunny-cloth-dress-063285` |
| modern-country | country ticking or seersucker shower curtain | bath/shower-curtain | `shower-curtain-aliexpress-linen-blend-slub-panel-200x270` |
| modern-country | cream ceramic dispensers | bath/shower-dispensers | `shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3` |
| modern-country | cream stoneware herb pots | dining-room/herb-pots | `herb-pots-cj-fern-print-terracotta-pot-11-pair` |
| modern-country | goes with the new country kids bedding (FB104) | kids#boy/pillowcase | `pillowcase-cj-pure-linen-envelope-pair-48x74` |
| modern-country | small C2 milk jug (2602190754471608600, no card yet) | bath/window-sill-vase | `vase-cj-whitewashed-terracotta-amphora-28` |
| modern-country | ticking bench cushion | hall/bench-cushion | `bench-cushion-aliexpress-linen-look-flat-cushion-110x35x3` |
| nordic | N1 wood-chip basket | work/basket | `basket-cj-jute-cotton-rope-cylinder-30-work` |
| nordic | N1 wood-chip basket (the chip-basket leads failed the eye gate) | boy/toy-basket | `toy-basket-cj-jute-rope-cylinder` |
| nordic | goes with the new nordic kids bedding (FB104) | boy/pillowcase | `pillowcase-cj-pure-linen-envelope-pair-48x74` |
| nordic | nordic lumbar cover (wool or linen, not the japandi card) | master/cushions | `cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master` |
| nordic | nordic shower curtain (white waffle or plain linen-look) | bath/shower-curtain | `shower-curtain-aliexpress-linen-blend-slub-panel-200x270` |
| nordic | nordic single bedding, FB104 colours | girl/bedding, boy/bedding | `bedding-cj-muslin-cotton-duvet-dune` |
| nordic | white matte ceramic pump | bath/soap-dispenser | `soap-dispenser-cj-matte-ceramic-cream-black-pump` |
| nordic | white waffle hand towel (the towel in the towel-ring set) | bath/towel-ring | `hand-towel-aliexpress-pure-linen-towel-38x55` |

### ב.3 פריים שרונדר (כלל 1, R): 35 מופעים
- `condiment-set-cj-kiln-stoneware-oil-cruet-trio`: japandi: dining-room/condiment-set; nordic: dining-room/condiment-set
- `curtains-aliexpress-linen-blend-s-fold-180502`: japandi: dining-room/curtains; japandi: living-room/curtains; mediterranean: living-room/curtains; modern-country: living-room/curtains
- `soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle`: japandi: dining-room/sink-set; nordic: dining-room/sink-set
- `sofa-cover-cj-cotton-muslin-fringe`: boho: living-room/cushions; mediterranean: living-room/cushions; modern-country: living-room/cushions; warm-modern: living-room/cushions
- `vase-cj-textured-white-stoneware`: warm-modern: living-room/vase
- `basket-cj-jute-rope-cylinder`: nordic: living-room/basket; warm-modern: living-room/basket
- `condiment-set-cj-rubberwood-mill-pair-6in`: japandi: dining-room/condiment-set
- `cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master`: boho: living-room/cushions; mediterranean: living-room/cushions
- `mug-set-cj-sandy-stoneware-mug-glazed-rim-set3`: japandi: dining-room/mug-set
- `table-runner-aliexpress-french-linen-stonewash-40x140`: japandi: dining-room/table-runner; japandi: living-room/table-runner; mediterranean: living-room/table-runner; nordic: dining-room/table-runner
- `basket-zendrop-seagrass-belly-38x34`: japandi: living-room/basket; mediterranean: living-room/basket
- `bench-pad-aliexpress-linen-look-box-cushion-130x35x5`: nordic: dining-room/bench-pad
- `candle-holders-aliexpress-matte-black-iron-pillar-set2`: japandi: living-room/candle-holders; nordic: dining-room/candle-holders
- `pendant-cj-pleated-pumpkin-lantern-40`: modern-country: living-room/pendant; nordic: living-room/pendant
- `rug-cj-braided-wool-natural`: nordic: living-room/rug; warm-modern: living-room/rug
- `throw-cj-cotton-gauze-fringe-200x230-linen`: boho: living-room/sofa-cover; mediterranean: living-room/sofa-cover
- `vase-cj-whitewashed-terracotta-amphora-28`: modern-country: living-room/vase

### ב.4 תשתית רחצה (כלל 2): japandi bath/toilet-paper-stand; mediterranean bath/toilet-paper-stand; modern-country bath/toilet-paper-stand; nordic bath/toilet-paper-stand; warm-modern bath/toilet-paper-stand; japandi bath/bin; modern-country bath/bin; warm-modern bath/bin
### ב.5 חריג קיים: nordic bath/toothbrush-cup (FB102)

## ג. התור (Q80–Q88), בכל שורה שדה `eye_gate`

| Q | R | פסק הדין | סטטוס |
| --- | --- | --- | --- |
| Q80 | הכנה | יוצא | ready |
| Q81 | R4 + 2 קירות | יוצא (עוגן Ø55 ו-set 4) | blocked: כרטיסים |
| Q82 | R1 + קירות B, C | יוצא, **קיר C ב-SKU חדש** | blocked: כרטיסים |
| Q83 | משולש הצלחות | יוצא (FB106(3)) | blocked: כרטיס סט |
| Q84 | R6 | **מחכה** לכרטיס של המגילה הריקה | blocked |
| Q85 | R5 | יוצא, **SKU חדש** `1626456667011428352` | blocked: כרטיס ושורת freight ל-70×100 |
| Q86 | R9 | יוצא | ready |
| Q87 | R9, מטבח | יוצא | ready. **סתירה לבדיקה:** `proposed/dining-room.nordic.json` אומר שהתוף 43 קטן ממעטפת האוכל ושהפנס נשאר |
| Q88 | R2 | יוצא, **SKU חדש** `2507210801351606000` עם אופל. הכרטיס שהיה רשום בשורה (`pendant-cj-scalloped-pleated-bell`) הוא ליסטינג אחר, והוא נפסל | blocked: כרטיס וסטיל |

**R3,‏ R7 ו-R10 אינן שורות ב-Q80–Q88** (‏720 כל אחת): הן צריכות שורות בחישוב התור הבא (המנהל). **R8 בוטל** (חיסכון של 720 מול ההערכה של fb91-picks §7). סכום השורות (13,440) לא השתנה.

## ד. מה צריך כרטיס או תיקון כרטיס (ל-sourcing)

**כרטיסים חדשים:**
1. הכיפה הקלועה `2609110955101603300`: ‏50×25 ברירת מחדל ו-D-40, עם freight ל-50. CE, ולוודא E27 ולא LED מובנה. משמש למטבח ולסלון הים-תיכוני.
2. סט הצלחות הים-תיכוני (כרטיס סט אחד): `1502881349227786240` Green/Brown + `2506280442591617300` 7.6", ‏(סט B: `1505490782109839360` 8inch).
3. קיר הצלחות הכפרי `2511020920411632600` Yellow ×7. קודם `/product/query`: האם ה-10" וה-8.6" קיימים ב-Yellow.
4. קיר B `1569933429851041792`, וקיר C `1656906695987175424` White-7inch.
5. התלויה הכפרית `2507210801351606000` White-50, ונורת G95 אופל מט כאביזר נמכר.
6. הקנקנים הכפריים `2602190754471608600` (R3, וגם אדן הרחצה, השידה בהורים ושולחן העבודה) ו-`2602251352141629400`.
7. אשכולות הבוהו `1482958901287718912`, ‏`1523870844781604864`, ‏`1570684523589939200` ו-`2512300410591604900`.
8. תבליט המודרני החם `1626456667011428352`, ‏70×100 (קודם שורת freight). הזוג `2603230131431637000` B+A ("מסגרת עץ טבעי").
9. **מגילת פשתן ריקה על מוטות אגוז** ב-40×120 (‏M0-J), ‏40×60 (הורים), ‏30–45×90–110 (עבודה) ו-30×90 (כניסה ומסדרון, אם צריך). חיפוש: `blank linen scroll walnut rod`.
10. נורדי N1: `spånkorg`, ‏`chip basket 35cm handle`, ‏`pine woodchip basket wall`.

**תיקוני כרטיס (ציון או טקסט):**
- `pendant-cj-light-wood-slat-drum-43`: ציון נורדי 5.0 ← 8.5 (FB106(2)).
- `storage-boxes-…-46x36-white`: נורדי 6.5 ← 7.0. ‏`…-coffee`: בוהו 7.0 ← 6.5. ‏`basket-cj-seagrass-linen-band-basket-large-32`: בוהו 7.5 ← 7.0.
- `floor-cushion-cj-rush-straw-futon-40-half-braid`: ג'אפנדי 7.0 ← 7.5.
- `dining-pendant-cj-wild-grass-shade-40` (נכתב עכשיו): השם אומר "Ø40 default". אחרי FB106(1) זו אפשרות בגלגל, ו-Ø40 הוא רק ברירת המחדל של ציר המידה שלה. הציון הים-תיכוני הוא 7.5.
- שאר הציונים של שער העין §5.
- `bath-mat-aliexpress-waffle-bath-mat-rug-487304`: אין ציון כפרי (נכנס כברירת מחדל בחדר הרחצה הכפרי).
- `roman-blind-…-488628`: אין ציון יפני, וצריך לבדוק שאין חבל.
- `bookshelf-aliexpress-natural-wood-floating-bookshelf-230106`: אין שורת מחיר (ברירת המחדל בילד ובילדה הים-תיכוניים).
- `curtains-…-japanese-folk-wabi-212463`: אין שורת מחיר.
- האם CJ מוכר בקבוק אחד מתוך `shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3` (הסבון ברחצה ובמטבח הים-תיכוניים).
