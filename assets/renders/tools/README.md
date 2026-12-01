# כלי הרינדור: איפה כל כלי ואיך מריצים אותו

render-agent, ‏2026-12-01 (FB36). זה האינדקס של הכלים שהסקילים `studio-stills` ו-`room-wheel` משתמשים בהם (`.claude/skills/`). הצינור מקצה לקצה נמצא ב-`wheel-pipeline`.
- **לא הוזז שום קובץ.** כל כלי רשום בנתיב שבו הוא נמצא היום.
- **הרצה:** ‏`python3.12 -I -B`, מתיקיית הכלי, אלא אם כתוב אחרת. כלי שקורא צילומי ספק רץ רק ב-`-I`, והצילומים נשארים ב-scratch.
- **`$S`** = ‏`/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad`, ה-scratchpad של הסשן.

> **סיכון:** הכלים של סבב הגלגלים 1 ושל צילומי הסטודיו (פרק 2) קיימים **רק ב-scratch**, וה-scratch יכול להימחק.
> - הנתיבים בתוכם קבועים לתיקיות `$S/wr1` ו-`$S/stills`.
> - ההחלטה להעתיק אותם לריפו היא של המנהל. הצעה: `assets/renders/tools/wheel/` ו-`assets/renders/tools/stills/`, ובהעתקה לתקן את הנתיבים.
> - אם ה-scratch נמחק, שני הסקילים מתארים את השיטה, והמניפסטים ורשומות הפרומפט בריפו שומרים את הפרמטרים.

## 1. בריפו
### משותף לכל החדרים
| כלי | נתיב | שימוש |
| --- | --- | --- |
| `finish.py` | `assets/renders/tools/finish/finish.py` | ספרייה: `ROOMS`, ‏`load_room`, ‏`compose` (נוסחת המניפסט), ‏`frame_view` והגימור המשותף. ‏`room.py` מייבא אותה |
| `pasted_test.py` | `assets/renders/tools/finish/pasted_test.py` | מבחן "מודבק": `python3.12 -I -B pasted_test.py <ROOM>`. מקוד: `run_test(st, base, layers, lights)`. הספים ב-`README.md` שלידו |
| `scan_edge_bleed.py` | `assets/renders/living-room/warm-modern/phase2-2026-11-10/layers/scan_edge_bleed.py` | ‏EDGE ו-SHADOW: `python3.12 -I -B scan_edge_bleed.py [manifest.json] [--sets B,A,C] [--no-variants] [--out scan.json]`. גם `pasted_test.py` מייבא אותו |
| `fb16.py` | `assets/renders/tools/fb16/fb16.py` | הגריידינג של הבית והיפוך שלו (`apply_grade`, ‏`inv_grade`), ‏`screen`, וזוהר של מנורה. ‏`room.py` מייבא אותו |
| `run16.py` | `assets/renders/tools/fb16/run16.py` | האור של הבית לפריים: `python3.12 -I -B run16.py <frame>...`. השיטה ב-`README.md` שלידו |
| `common.py` | `assets/renders/wheel-studio/warm-modern/tools/common.py` | עזרי צבע של צילומי הסטודיו: `main_colour`, ‏`de00`, ‏`lab` |
| `prompts.py` (FB20) | `assets/renders/wheel-studio/warm-modern/tools/prompts.py` | המקור של בלוק `STUDIO`. ‏`post.py`, ‏`final.py` ו-`check.py` שלידו הם העיבוד של FB20, שהוחלף ב-`studio.py` (פרק 2.2) |

### הדפסים וחדרי הילדים (0 טוקנים)
| כלי | נתיב | שימוש |
| --- | --- | --- |
| `prints.py` | `assets/renders/living-room/warm-modern/fb13-2026-11-25/tools/prints.py` | ‏M0-W: הדפסים לתוך קנבסים ריקים, בהומוגרפיה ובאור של הקנבס |
| `kd_print.py` | `assets/renders/dining/warm-modern/stage1-2026-11-20/tools/kd_print.py` | ‏386242 לתוך הקנבס הריק בפריימים של המטבח |
| `kids_art.py` | `assets/renders/boy/warm-modern/stage1-2026-11-24/tools/kids_art.py` | `extract <kid>` (קורא צילום ספק, ולכן ב-`-I`) ו-`place <kid>` |
| `girl_from_boy.py` | `assets/renders/boy/warm-modern/stage1-2026-11-24/tools/girl_from_boy.py` | השכבות של חדר הילדה משכבות הילד, לפי `girl_offset_y`. כולל את צביעת כלי העפרונות |

### ההיסטוריה של שיטת הגלגל (לקריאה בלבד)
| כלי | נתיב | שימוש |
| --- | --- | --- |
| `w7reg.py`, ‏`w7build.py`, ‏`w7compose.py`, ‏`w7diag.py`, ‏`w7sheet.py`, ‏`w7finalize.py`, ‏`segplace.py` | `assets/renders/living-room/warm-modern/fb13-2026-11-25/tools/wheel/` | גלגל הכריות של M0-W (FB13, שלב 7), המקור של `edit.py`. הם מצביעים על `$S/wheel7/`, שכבר לא קיים: לקרוא, לא להריץ |
| `prep.py` | `assets/renders/living-room/warm-modern/fb13-2026-11-25/tools/prep.py` | המקור של `sift_affine` ו-`tone_fit` |
| `stack.py` | `assets/renders/living-room/warm-modern/fb13-2026-11-25/tools/fix1/stack.py` | טעינה והרכבה של מניפסט M0-W |

### באתר (של frontend-dev; לקריאה בלבד)
| קובץ | נתיב | למה |
| --- | --- | --- |
| `make-tour-room.ts` | `site/tools/make-tour-room.ts` | הכללים של הגלגל באתר: שורה אחת לעמדה, ‏2–12 אפשרויות, ברירת מחדל = השורה בפריים, ובחירת צילום לפי `variant` (`studioFor`) |
| `studio-exclude.json` | `site/tools/studio-exclude.json` | שורות `still` (`<room>/<slot>/<variant>`) ו-`option` (`<group>/<slot>/<product>`) |
| קובצי הסיור | `site/tools/tour/<room>.warm-modern.json` | השורה `wheel_manifest` של כל פריים |

## 2. ב-scratch בלבד
### 2.1 אפשרות גלגל בחדר: `$S/wr1/tools/`
| כלי | שימוש |
| --- | --- |
| `room.py` | `python3.12 -I room.py <key>...`: טוען פריים מקובץ הסיור, מרכיב כמו השער של האתר, ומדפיס את ה-gate. המפתחות ב-`CFG`: ‏living, ‏dining, ‏bath, ‏bath-b1, ‏master, ‏boy, ‏work. חסרים: ‏master-mb1, ‏dining-d2, ‏girl |
| `edit.py` | `prep <room> <name> <slot> x0 y0 x1 y1` · ‏`reg <name> [ret]` · ‏`cut <name> '<json>'` · ‏`verify <name> ['<json>']` |
| `polycut.py` | `<name> '{"polys": [...], "refit": [{"center": [x,y], "height": h}], "cut": {...}}'`: מסכה ממצולע שנצמד ב-GrabCut, הגזירה, והתאמת גודל |
| `gmask.py`, ‏`rmask.py`, ‏`hmask.py`, ‏`emask.py` | `<name> '<rects>' [...]`: מסכות של GrabCut, של יחס שלא מושפע מאור (מנורות), של שינוי טקסטורה, ושל קצוות |
| `vasemask.py`, ‏`tightmask.py`, ‏`branchmask.py`, ‏`leafalpha.py` | אגרטל וענף: גוף ממצולע, בלי עלי "רפאים" ובלי שפה בהירה, ואלפא רך לעלים |
| `homog.py` | `<name> <new> '<src quad>' '<dst quad>' <mask>`: חפץ שטוח על הרצפה, אל המתאר של ברירת המחדל |
| `sconce_halo.py` | `<name> '{"lamps": [{"src": [cx,cy,r], "dst": [cx,cy,r]}], "glow_off": [k], "rho": [r0,r1]}'`: מנורת הילה בגודל הכרטיס, וההילה כאלפא נוסף |
| `fixes.py` | `<name> '<json>'`: ‏`toe` (נקודת השחור) ו-`shadow_cap` |
| `recolour_layer.py` | `<room> <slot> <out> <sku_from.jpg> '<box>' <sku_to.jpg> '<box>' [linear|lab [scale]]`: צבע אחר של אותו מוצר בחדר. האלפא והצל של ברירת המחדל |
| `recolour.py` | `<src.png> <out.png> <sku_from.jpg> '<box>' <sku_to.jpg> '<box>' <note>`: אותו דבר לצילום סטודיו |
| `colourfix.py`, ‏`colourfix2.py` | תיקון צבע מתועד, על המוצר בלבד |
| `grid.py`, ‏`ovl.py` | תצוגה של העריכה עם רשת, או עם קו המסכה |
| `qa.py` | `<room> <out.jpg> '{"slots": [{"slot", "box", "opts"}], "title"}'`: גיליון QA ב-×1 וב-×2 |
| `repocheck.py` | `<room> <manifest>`: הרכבה מהריפו בלבד מול קנבס ה-scratch, ו-RND2 מול ברירת המחדל |
| `publish.py` | `<config.json>`: שכבות, צללים, `manifest-wheels-r1.json`, רשומות פרומפט ו-`assets/manifest.json`. **בסבב 2:** הבסיס הוא מניפסט הגלגלים הקיים, ו-`DATE`, ‏`BRIEF`, ‏`PLAN` ו-`PDIR` חדשים (`room-wheel`, פרק 9) |
| `ledger.py`, ‏`jobsout.py` | היומן ב-scratch (`add '<json>'` · ‏`sum`), והעתקה שלו ל-`assets/prompts/<round>/jobs.json` |
| `sup.py`, ‏`dl.sh`, ‏`conv.py`, ‏`csheet.py` | צילומי ה-SKU אל `$S/wr1/sup/<card>/`, וגיליון שלהם |
| `studio.py`, ‏`sprompts.py` | הצילומים של סבב 1. הוחלפו בכלים של 2.2 |

**התיקיות:** `send/` (מה שנשלח, ומטא לכל עריכה), ‏`ret/` (החזרות והרישום), ‏`rooms/<room>/opt/` (שכבות, צללים וליבות), ‏`rooms/<room>/frames/`, ‏`prompts/edits.json`.

### 2.2 צילומי סטודיו: `$S/stills/tools/`
| כלי | שימוש |
| --- | --- |
| `sup.py`, ‏`dl.sh`, ‏`conv.py` | `sup.py <card>...`: צילומי ה-SKU מהמטמון של האתר (`site/.cache/supplier-images`) אל `$S/stills/sup/<card>/`, עם `index.json`. ‏`dl.sh` מוריד את מה שחסר |
| `card.py`, ‏`cardx.py` | `cardx.py <card>...`: מידות, צבעים, ה-SKU שבחדר, והיחידה לפי ההערות |
| `csheet.py`, ‏`minisheet.py` | גיליון של צילומי ספק, לקריאה בעין (scratch בלבד) |
| `prompts.py` | הבלוקים `BACK`, ‏`CAM_A`, ‏`CAM_B`, ‏`TAIL`, ‏`ADD` ו-`LIT`, והתיאורים. כותב ל-`prompts/living.json`, נתיב קבוע ב-`OUT`, ולחדר אחר משנים אותו. הפרומפטים מטקסט של הצילום החוזר נמצאים ב-`$S/stills/prompts/refix-t2i.json` |
| `studio.py` | `matte <raw> <matte> <out> [flat|pendant] [fill]` · ‏`raw <raw> <out> [kind] [fill]` · ‏`recut <in> <out>`: איזון, רקע שרק מכהה, קצה מופרד, ומסגור ל-1024 |
| `run.py` | `<room> [slot...]`: כל העיבוד לפי `spec/<room>.json`: ‏`studio.py`, ‏`fix.py`, ‏`defringe.py`, ‏`flatten.py` ו-`check2.py` |
| `fix.py`, ‏`defringe.py`, ‏`flatten.py`, ‏`flatten_wall.py` | `<stem>`: תיקון צבע לפי ה-spec, שוליים קרים, ושטיחות בצד שבלי צל (`flatten_wall.py` לזווית C) |
| `glow.py` | `<stem>`: זוהר בפתחים של מנורה אטומה. נכתב לקובייה, ולכל מנורה מתאימים אותו |
| `check2.py` | `<stem> <sku.jpg> <sel> [out_dir]`: בדיקות מפרט 2.1 ו-ΔE00. ‏`sel`: ‏`all`, ‏`dark`, ‏`leather`, ‏`brown`, ‏`tan`, ‏`stone`, ‏`box:x0,y0,x1,y1`, ‏`boxc:…`, ‏`hex:#RRGGBB[:sub]` |
| `pixcheck.py` | `<still.png> <card> [alpha.png]`: בדיקת פיקסלים של ספק, מול כל צילומי `$S/stills/sup/<card>/`. ‏COPY בעשר נקודות ומעלה **וגם** NCC של 0.15 ומעלה. מדפיס שורת JSON אחת |
| `pixall.py` | `<out.jsonl>`: ‏`pixcheck.py` על כל צילומי הסבב שבמניפסט |
| `rawsheet.py`, ‏`review.py`, ‏`sheet.py` | גיליונות: ההחזרות, הצילומים ב-×1 בעיגול, ו-×2 בקצה |
| `publish2.py`, ‏`pubfix.py`, ‏`pubrefix.py` | פרסום לריפו: הקבצים, רשומת הפרומפט והרשומה במניפסט. ‏`pubrefix.py` הוא הגרסה של הצילום החוזר מטקסט, וכותב רק `no copy` |
| `ledger.py` | `add <key> <room> <slot> <model> <tokens> <pid> [why]` · ‏`verdict <key> <text>` · ‏`total`. כותב ישר ליומן של `wm-stills-2026-11-28`. בסבב חדש משנים את `F` |

**התיקיות:** `spec/<room>.json` (לכל פריט: הכרטיס, הזווית, הטקסט וה-raw), ‏`raw/<room>/` (החזרות ומטים), ‏`out/` (התוצאות והבדיקות), ‏`sup/<card>/` (צילומי ה-SKU, ש-`pixcheck.py` קורא).
