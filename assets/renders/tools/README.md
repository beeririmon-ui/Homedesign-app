# כלי הרינדור: איפה כל כלי ואיך מריצים אותו

render-agent, ‏2026-12-01 (FB36). זה האינדקס של הכלים שהסקילים `studio-stills` ו-`room-wheel` משתמשים בהם (`.claude/skills/`). הצינור מקצה לקצה נמצא ב-`wheel-pipeline`.
- **הכלים בריפו:** הכלים של סבב הגלגלים 1 ושל צילומי הסטודיו הועתקו מה-scratch אל `wheel/` ו-`stills/` (החלטת המנהל, 2026-12-01). שאר הכלים רשומים במקום שבו הם נמצאים, ושום קובץ לא הוזז.
- **הרצה:** `python3.12 -I -B <tool> ...` מכל תיקייה. ‏`--help` מדפיס את אופן השימוש. כלי שקורא צילומי ספק רץ רק ב-`-I`.
- **תיקיית העבודה** (חיתוכים, החזרות, מסכות, raws, מטים וצילומי SKU) נמצאת תמיד מחוץ לריפו. את הנתיבים נותן `hd_paths.py`:

| משתנה | ברירת מחדל | מה |
| --- | --- | --- |
| `HD_SCRATCH` | `<tempdir>/hd-scratch` | השורש של תיקיית העבודה. כלי שמקבל נתיב בתוך הריפו נעצר |
| `HD_WHEEL_DIR` | `wr1` | התיקייה של סבב הגלגלים בתוך `HD_SCRATCH`. בסבב 2: `wr2` |
| `HD_STILLS_DIR` | `stills` | התיקייה של צילומי הסטודיו בתוך `HD_SCRATCH` |
| `HD_REPO` | הריפו של הכלים | הריפו שהכלים קוראים וכותבים. הקוד נטען תמיד מהריפו של הכלים, ולכן בדיקה יכולה לכוון לעותק |
| `HD_CAP` | — | התקרה, כשפותחים יומן חדש ב-`wheel/ledger.py` |
| `HD_JOBS`, ‏`HD_JOBS_OUT` | היומנים של 2026-11-28 | היומן ש-`stills/ledger.py` כותב, והיעד של `wheel/jobsout.py` |

- **סבב 1 עדיין זמין:** העבודה שלו נמצאת ב-`/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad`. מגיעים אליה עם `HD_SCRATCH=<הנתיב>`. אם ה-scratch נמחק, הפרמטרים של כל אפשרות שמורים בריפו, ברשומת הפרומפט שלה (`cut.opts`, הרישום והפרומפט).

## 1. `wheel/`: אפשרות גלגל בחדר
| כלי | שימוש |
| --- | --- |
| `room.py` | `room.py <key>...`: טוען פריים מקובץ הסיור, מרכיב כמו השער של האתר, ומדפיס את ה-gate. המפתחות: ‏living, ‏dining, ‏dining-d2, ‏bath, ‏bath-b1, ‏master, ‏master-mb1, ‏boy, ‏girl, ‏work. **מ-FB82 (2026-12-13):** כל קובץ סיור חי בכל סגנון, בשם `<config>.<style>` (למשל `living-room.nordic`, ‏`dining-d2.japandi`), לפי סוג השער שלו (stack, ‏finish, ‏fb16) |
| `edit.py` | `prep <room> <name> <slot> x0 y0 x1 y1` · ‏`reg <name> [ret]` · ‏`cut <name> '<json>'` · ‏`verify <name> ['<json>']` |
| `polycut.py` | `<name> '{"polys": [...], "refit": [{"center": [x,y], "height": h}], "cut": {...}}'`: מסכה ממצולע שנצמד ב-GrabCut, הגזירה, והתאמת גודל |
| `gmask.py`, ‏`rmask.py`, ‏`hmask.py`, ‏`emask.py` | `<name> '<rects>' [...]`: מסכות של GrabCut, של יחס שלא מושפע מאור (מנורות), של שינוי טקסטורה, ושל קצוות |
| `vasemask.py`, ‏`tightmask.py`, ‏`branchmask.py`, ‏`leafalpha.py` | אגרטל וענף: גוף ממצולע, בלי עלי "רפאים" ובלי שפה בהירה, ואלפא רך לעלים |
| `homog.py` | `<name> <new> '<src quad>' '<dst quad>' <mask>`: חפץ שטוח על הרצפה, אל המתאר של ברירת המחדל |
| `sconce_halo.py` | `<name> '{"lamps": [{"src": [cx,cy,r], "dst": [cx,cy,r]}], "glow_off": [k], "rho": [r0,r1]}'`: מנורת הילה בגודל הכרטיס, וההילה כאלפא נוסף |
| `fixes.py` | `<name> '<json>'`: ‏`toe` (נקודת השחור) ו-`shadow_cap` |
| `recolour_layer.py` | `<room> <slot> <out> <sku_from.jpg> '<box>' <sku_to.jpg> '<box>' [linear|lab [scale]]`: צבע אחר של אותו מוצר בחדר, עם האלפא והצל של ברירת המחדל. **מ-FB82:** `--hex <room> <slot> <out> <from_hex> <to_hex> [linear|lab] [--product P] [--out D]`: הצבעים מערכי ה-hex של ה-SKU בכרטיס, בלי צילום. מקוד: `recolour_rgba` ו-`product_weight` (רק המוצר, לא שולי החדר שבגזירה) |
| `recolour.py` | `<src.png> <out.png> <sku_from.jpg> '<box>' <sku_to.jpg> '<box>' <note>`: אותו דבר לצילום סטודיו. **מ-FB82:** `--hex <src.png> <out.png> <from_hex> <to_hex> <note> [--mask m.png]`; בלי מסכה, המוצר נמצא מהרקע הקרם (`backdrop_mask`) |
| `colourfix.py`, ‏`colourfix2.py` | תיקון צבע מתועד, על המוצר בלבד |
| `grid.py`, ‏`ovl.py` | תצוגה של העריכה עם רשת, או עם קו המסכה |
| `qa.py` | `<room> <out.jpg> '{"slots": [{"slot", "box", "opts"}], "title"}'`: גיליון QA ב-×1 וב-×2 |
| `repocheck.py` | `<room> <manifest>`: הרכבה מהריפו בלבד, ו-RND2 מול ברירת המחדל |
| `publish.py` | `<config.json>`: שכבות, צללים, מניפסט הגלגלים, רשומות פרומפט ו-`assets/manifest.json`. ההגדרות של הסבב בקובץ התצורה (`room-wheel`, פרק 9): ‏`round`, ‏`base_manifest`, ‏`manifest_out`, ‏`date`, ‏`brief`, ‏`plan`, ‏`prompts_dir`. בלי ההגדרות האלה, ההתנהגות של סבב 1. **מ-FB82:** כל סגנון, ‏`files_dir` (קבצים חדשים בלבד), ‏`minimal` (מניפסט גלגלים של הסבב בלבד), ‏`studio_manifest_out`, אפשרות `code_record` (מ-`recolour_batch.py`) וצילום `code_src` |
| `recolour_batch.py` | `<spec.json> [--only cfg,...] [--out run.json]`: מנה של צביעות בקוד בכל פריים, עם השערים: נתונים, ‏ΔE מול צבע הכרטיס באור החדר, ‏RND2, צל, "מודבק" מול ברירת המחדל, ‏pixcheck ב-1× וב-×3. הכול ב-scratch (FB82) |
| `ledger.py`, ‏`jobsout.py` | היומן ב-`$HD_SCRATCH/$HD_WHEEL_DIR/jobs.json` (‏`add '<json>'` · ‏`sum`; יומן חדש עם `HD_CAP`), והעתקה שלו לריפו. סיכום לפי `budget` כשיש |
| `sup.py`, ‏`dl.sh`, ‏`conv.py`, ‏`csheet.py` | צילומי ה-SKU אל `$HD_SCRATCH/$HD_WHEEL_DIR/sup/<card>/`, וגיליון שלהם |

## 2. `stills/`: צילומי סטודיו
| כלי | שימוש |
| --- | --- |
| `sup.py`, ‏`dl.sh`, ‏`conv.py` | `sup.py <card>...`: צילומי ה-SKU מהמטמון של האתר (`site/.cache/supplier-images`) אל `$HD_SCRATCH/stills/sup/<card>/`, עם `index.json`. ‏`dl.sh` מוריד את מה שחסר |
| `card.py`, ‏`cardx.py` | `cardx.py <card>...`: מידות, צבעים, ה-SKU שבחדר, והיחידה לפי ההערות |
| `csheet.py`, ‏`minisheet.py` | גיליון של צילומי ספק לקריאה בעין, ב-scratch בלבד |
| `prompts.py` | הבלוקים `BACK`, ‏`CAM_A`, ‏`CAM_B`, ‏`TAIL`, ‏`ADD` ו-`LIT`, והתיאורים של הסלון. כותב `$HD_SCRATCH/stills/prompts/living.json`. רשומות הפרומפט של הצילום החוזר מטקסט נמצאות ב-`assets/prompts/wm-stills-2026-11-28/` |
| `studio.py` | `matte <raw> <matte> <out> [flat|pendant] [fill]` · ‏`raw <raw> <out> [kind] [fill]` · ‏`recut <in> <out>`: איזון, רקע שרק מכהה, קצה מופרד, ומסגור ל-1024 |
| `run.py` | `<room> [slot...]`: כל העיבוד לפי `spec/<room>.json`: ‏`studio.py`, ‏`fix.py`, ‏`defringe.py`, ‏`flatten.py` ו-`check2.py` |
| `fix.py`, ‏`defringe.py`, ‏`flatten.py`, ‏`flatten_wall.py` | `<stem>`: תיקון צבע לפי ה-spec, שוליים קרים, ושטיחות בצד שבלי צל (`flatten_wall.py` לזווית C) |
| `glow.py`, ‏`lampmask.py` | זוהר בפתחים של מנורה אטומה (נכתב לקובייה, ולכל מנורה מתאימים אותו), ומסכה של מנורה דולקת |
| `check2.py` | `<stem> <sku.jpg> <sel> [out_dir]`: בדיקות מפרט 2.1 ו-ΔE00. ‏`sel`: ‏`all`, ‏`dark`, ‏`leather`, ‏`brown`, ‏`tan`, ‏`stone`, ‏`box:x0,y0,x1,y1`, ‏`boxc:…`, ‏`hex:#RRGGBB[:sub]` |
| `pixcheck.py` | `<still.png> <card> [alpha.png]`: פיקסלים של ספק, מול כל צילומי `$HD_SCRATCH/stills/sup/<card>/`. ‏`COPY` בעשר נקודות ומעלה **וגם** NCC של 0.15 ומעלה. בלי צילומים: `no photos`, קוד יציאה 2, וזה לא מעבר |
| `pixall.py` | `<out.jsonl>`: ‏`pixcheck.py` על כל צילומי הסבב שבמניפסט |
| `rawsheet.py`, ‏`review.py`, ‏`sheet.py` | גיליונות: ההחזרות, הצילומים ב-×1 בתוך העיגול, וקצה ב-×2 |
| `publish2.py` | `<room>`: הפרסום לריפו, רק אחרי `no copy` של pixcheck: הקבצים, רשומת הפרומפט, הרשומה במניפסט הסטודיו ושתי השורות ב-`assets/manifest.json`. הגדרות הסבב ב-spec: ‏`date`, ‏`round`, ‏`brief`, ‏`plan`, ‏`prompts_dir`, ‏`jobs`. לפריט שצולם מטקסט: `"type": "t2i"` |
| `ledger.py` | `add <key> <room> <slot> <model> <tokens> <pid> [why]` · ‏`verdict <key> <text>` · ‏`total`: כותב ישר ליומן בריפו (‏`HD_JOBS`, וברירת המחדל היא היומן של `wm-stills-2026-11-28`) |

**לא הועתקו:**
- `stills/publish.py`: הפרסום החד-פעמי של הסלון. הנתונים שלו כתובים בקוד, כולל כתובות של צילומי ספק.
- `pubfix.py` ו-`pubrefix.py`: חד-פעמיים, וקוראים תמליל של סוכן. השער שלהם (רק `no copy`) נמצא עכשיו ב-`publish2.py`.
- `studio.py` ו-`sprompts.py` של `wr1`: הוחלפו בכלים של `stills/`.
- סקריפטי ה-`.sh` של סבב 1: רשומות של הרצות. האפשרויות שלהן שמורות ברשומות הפרומפט (`cut.opts`).

## 3. בריפו, מחוץ ל-`wheel/` ו-`stills/`
### משותף לכל החדרים
| כלי | נתיב | שימוש |
| --- | --- | --- |
| `hd_paths.py` | `assets/renders/tools/hd_paths.py` | הנתיבים של `wheel/` ו-`stills/` (הטבלה למעלה) |
| `finish.py` | `assets/renders/tools/finish/finish.py` | ספרייה: `ROOMS`, ‏`load_room`, ‏`compose` (נוסחת המניפסט), ‏`frame_view` והגימור המשותף. ‏`room.py` מייבא אותה |
| `pasted_test.py` | `assets/renders/tools/finish/pasted_test.py` | מבחן "מודבק": `python3.12 -I -B pasted_test.py <ROOM>`. מקוד: `run_test(st, base, layers, lights)`. הספים ב-`README.md` שלידו |
| `scan_edge_bleed.py` | `assets/renders/living-room/warm-modern/phase2-2026-11-10/layers/scan_edge_bleed.py` | ‏EDGE ו-SHADOW: `python3.12 -I -B scan_edge_bleed.py [manifest.json] [--sets B,A,C] [--no-variants] [--out scan.json]`. גם `pasted_test.py` מייבא אותו |
| `fb16.py` | `assets/renders/tools/fb16/fb16.py` | הגריידינג של הבית והיפוך שלו (`apply_grade`, ‏`inv_grade`), ‏`screen`, וזוהר של מנורה. ‏`room.py` מייבא אותו |
| `run16.py` | `assets/renders/tools/fb16/run16.py` | האור של הבית לפריים: `python3.12 -I -B run16.py <frame>...`. השיטה ב-`README.md` שלידו |
| `common.py` | `assets/renders/wheel-studio/warm-modern/tools/common.py` | עזרי צבע של צילומי הסטודיו: `main_colour`, ‏`de00`, ‏`lab` |
| `prompts.py` (FB20) | `assets/renders/wheel-studio/warm-modern/tools/prompts.py` | המקור של בלוק `STUDIO`. ‏`post.py`, ‏`final.py` ו-`check.py` שלידו הם העיבוד של FB20, שהוחלף ב-`stills/studio.py` |

### הדפסים וחדרי הילדים (0 טוקנים)
**הדפסים:** אין צילומי הדפסים ואין שכבות הדפסים עד שיש זכויות בכתב (המנהל, 2026-12-01; ‏PR1). הכלים כאן רק לתיעוד.

| כלי | נתיב | שימוש |
| --- | --- | --- |
| `prints.py` | `assets/renders/living-room/warm-modern/fb13-2026-11-25/tools/prints.py` | ‏M0-W: הדפסים לתוך קנבסים ריקים, בהומוגרפיה ובאור של הקנבס |
| `kd_print.py` | `assets/renders/dining/warm-modern/stage1-2026-11-20/tools/kd_print.py` | ‏386242 לתוך הקנבס הריק בפריימים של המטבח |
| `kids_art.py` | `assets/renders/boy/warm-modern/stage1-2026-11-24/tools/kids_art.py` | `extract <kid>` (קורא צילום ספק, ולכן ב-`-I`) ו-`place <kid>` |
| `girl_from_boy.py` | `assets/renders/boy/warm-modern/stage1-2026-11-24/tools/girl_from_boy.py` | השכבות של חדר הילדה משכבות הילד, לפי `girl_offset_y`. כולל את צביעת כלי העפרונות |

### ההיסטוריה של שיטת הגלגל (לקריאה בלבד)
| כלי | נתיב | שימוש |
| --- | --- | --- |
| `w7reg.py`, ‏`w7build.py`, ‏`w7compose.py`, ‏`w7diag.py`, ‏`w7sheet.py`, ‏`w7finalize.py`, ‏`segplace.py` | `assets/renders/living-room/warm-modern/fb13-2026-11-25/tools/wheel/` | גלגל הכריות של M0-W (FB13, שלב 7), המקור של `edit.py`. הם מצביעים על תיקיית scratch שכבר לא קיימת: לקרוא, לא להריץ |
| `prep.py` | `assets/renders/living-room/warm-modern/fb13-2026-11-25/tools/prep.py` | המקור של `sift_affine` ו-`tone_fit` |
| `stack.py` | `assets/renders/living-room/warm-modern/fb13-2026-11-25/tools/fix1/stack.py` | טעינה והרכבה של מניפסט M0-W |

### באתר (של frontend-dev; לקריאה בלבד)
| קובץ | נתיב | למה |
| --- | --- | --- |
| `make-tour-room.ts` | `site/tools/make-tour-room.ts` | הכללים של הגלגל באתר: שורה אחת לעמדה, ‏2–12 אפשרויות, ברירת מחדל = השורה בפריים, ובחירת צילום לפי `variant` (`studioFor`) |
| `studio-exclude.json` | `site/tools/studio-exclude.json` | שורות `still` (`<room>/<slot>/<variant>`) ו-`option` (`<group>/<slot>/<product>`) |
| קובצי הסיור | `site/tools/tour/<room>.warm-modern.json` | השורה `wheel_manifest` של כל פריים |

## 4. הבדיקה של ההעתקה (2026-12-01)
- **`--help`:** כל 53 הכלים ב-`wheel/` וב-`stills/` רצים מהנתיב החדש, מתוך `/tmp`, ויוצאים ב-0.
- **`room.py`:** ‏master-mb1, ‏dining-d2 ו-girl נטענים, והשער שלהם בתוך הגבולות של האתר:
  - ‏MB1: ממוצע 1.28, ‏p99 ‏10;
  - ‏D2: ממוצע 1.15, ‏p99 ‏8;
  - הילדה: ממוצע 0.76, ‏p99 ‏3.
- **`repocheck.py boy`:** ‏RND2 ‏0 מחוץ לאזור.
- **`pixcheck.py`:**
  - מפיץ הריח: `no copy`, אותם מספרים כמו ברשומה במניפסט;
  - מחזיק העיתונים: `COPY`;
  - בלי צילומים: `no photos`.
- **`run.py`:** על עותק של פריט אחד, הפלט זהה לפיקסל לתוצאה הקודמת.
- **`publish.py`, בעותק של הריפו:**
  - עם התצורה של סבב 1 בחדר הילד: המניפסט, השכבה ורשומת הפרומפט זהים לריפו.
  - עם `round: r2`: הגלגלים של סבב 1 נשמרו, ונוסף הבלוק `wheels_r2`.
- **`publish2.py`, בעותק של הריפו, בחדר הילדה:**
  - הרשומות זהות לריפו, ונוסף רק `supplier_pixel_check`. ‏`assets/manifest.json` יצא זהה לרישום שנעשה.
  - צילום מועתק נחסם בשער.
