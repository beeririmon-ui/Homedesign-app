# מדריך הרצה: כל משימות התמונה מול Google Gemini (FB101, ‏2026-12-16)

> **מה זה:** ההוראות להרצת `status/render-jobs.json` מול Gemini ‏(Nano Banana 2) ברגע שיש מפתח. עד אז הכול רץ רק ב-dry-run, בלי רשת. **לא נשלחה שום קריאת תמונה בהכנה הזו.**
> המקורות: FB101 ‏(`docs/studio-rules-digest.md`), ‏`room-pipeline`, ‏`room-wheel`, ‏`studio-stills`. סרטוני המעברים מחוץ להיקף.

## 1. הקבצים

| קובץ | מה |
| --- | --- |
| `scripts/render/registry.py` | בונה את `status/render-jobs.json` ואת `status/render-jobs.md`: משימה לכל שלב, עמדה ואפשרות, במספור `R-<style>-<room>-<frame>-<stage>-<slot>-<option>` |
| `scripts/render/prompts/*.txt` + `fill.py` | תבניות הפרומפט לכל שלב (plate, ‏hero, ‏group_edit, ‏wheel_option, ‏still, ‏clay), מתוך הפרומפטים שעברו. השורה הראשונה בכל קובץ מציינת את המקור |
| `scripts/render/masks.py` | חיתוך 16:9 ומסכה מהפריים ההורה ומגאומטריית העמדה (מפת ה-ids של ה-clay, ואם אין אז ה-box), רישום, אלפא לפי 3.9, פיצול שלב 3 ו-edgefit |
| `scripts/render/gemini_run.py` | ההרצה: תלויות, קצב, ניסיונות חוזרים, מונה הוצאה עם תקרה, יומן עמיד לקריסה ונקודות עצירה באישורים |
| `scripts/render/config.json` | ה-endpoint, המודל, המחירים, הקצב והתקרה. **בלי מפתח** |
| `status/render-approvals.json` | המנות של הבעלים (AP2-BATCH, ‏AP3-BATCH). רק המנהל כותב בו, ורק עם תשובה מפורשת של הבעלים |
| `status/render-ledger.json` | נוצר בהרצה החיה הראשונה. כל קריאה: `sending`, ואחריה `generated`, ‏`gate-fail` או `failed` |
| `scripts/render/tests/test_dry_run.py` | `python3 -m unittest discover -s scripts/render/tests`: בלי רשת |

**Gemini:** ‏`POST https://generativelanguage.googleapis.com/v1beta/interactions`, המודל `gemini-3.1-flash-image` ‏(Nano Banana 2), עם הכותרות `x-goog-api-key` ו-`Api-Revision: 2026-05-20`. ‏`response_format` = ‏`{aspect_ratio, image_size}`: לפריימים 16:9 ‏2K, ולסטילס 1:1 ‏1K. התמונה חוזרת ב-`steps[type=model_output].content[type=image].data`. ‏(לפי מסמכי Google AI Studio, ‏2026-12-16). אם ה-endpoint הזה נדחה למפתח, יש ב-config חלופה: `legacy_generate_content.use = true`.

## 2. הכנה (פעם אחת)
1. **המפתח:**
   - **בסשן ענן:** דרך `request_credential` ל-`generativelanguage.googleapis.com`, בכותרת `x-goog-api-key`. הפרוקסי מזריק את המפתח, ובקובץ ההגדרות כותבים `"auth": "proxy"`.
   - **מקומית:** `export GEMINI_API_KEY=...`.
   - בשני המקרים המפתח לא נכנס לריפו ולא מודפס. ההרצה מחליפה אותו ב-`***` בכל הודעת שגיאה.
2. **הרשת:** ‏`generativelanguage.googleapis.com` צריך להיות מותר בסביבה.
3. **ספריות:** ‏`numpy` ו-`opencv-python` (קיימות כאן: 2.4 ו-4.13/5.1).
4. **scratch:** ‏`export HD_SCRATCH=<נתיב מחוץ לריפו>`. כל הפלטים נכתבים שם, ועוברים לריפו רק אחרי השער (room-pipeline 3.7).
5. **צילומי ה-SKU ל-pixcheck:** ‏`assets/renders/tools/stills/sup.py <card>...` מכניס אותם ל-`$HD_SCRATCH/stills/sup/`. בלי הצילומים, pixcheck מחזיר `pending`, וזה לא מעבר.
6. **בונים את הרישום מחדש** אחרי ש-master-designer מסיים את הבריפים ואת `data/slots/proposed/`, ואחרי כל שינוי בבחירות או בכרטיסים: `python3 scripts/render/registry.py`. המספור יציב: אותם נתונים נותנים אותם מזהים.

## 3. בדיקות לפני הוצאה (0 קרדיט)

```
python3 -m unittest discover -s scripts/render/tests          # 10 בדיקות, בלי רשת
python3 scripts/render/gemini_run.py                            # dry-run: מה רץ עכשיו, ולמה השאר מחכה
python3 scripts/render/gemini_run.py --simulate-all --batch AP2 # כל מנה 2, לפי הסדר, עם העלות
python3 scripts/render/gemini_run.py preview <id>               # גוף הבקשה של משימה אחת (התמונות כנתיבים)
python3 scripts/render/masks.py selftest
```

## 4. בדיקת עשן: משימה אחת (כ-‎$0.07)
צילום סטודיו אחד, טקסט בלבד, בלי תמונת קלט. הפלט נשאר ב-scratch ולא מתפרסם. זו הקריאה היחידה שעוקפת את מנת האישור, כי היא בודקת רק את המפתח, את ה-endpoint ואת הפענוח.

```
python3 scripts/render/gemini_run.py --smoke --ids R-boho-master-studio-still-curtains-1            # dry
python3 scripts/render/gemini_run.py --smoke --live --cap-usd 0.5 --ids R-boho-master-studio-still-curtains-1
python3 scripts/render/gemini_run.py status
```

**עובר אם:**
- ביומן כתוב `generated`.
- יש PNG ביחס 1:1.
- `dE00_vs_card` ו-`ratio_vs_card` מודפסים.

אם חוזר HTTP 401 או 403, ההרצה נעצרת (קוד 5). בודקים את המפתח ואת הרשת, ולא מנסים שוב בלולאה.

## 5. המנות, לפי הסדר
נקודות האישור של הבעלים נשמרות, אבל נאספות במנות (FB101). ההרצה לא מריצה משימה שהמנה שלה לא אושרה ב-`status/render-approvals.json`, ונעצרת בקוד 3.

### מנה A: אחרי **אישור 2 במנה אחת** (AP2-BATCH)
**מה הבעלים מאשר:**
- כל הבריפים של החדרים (`briefs/scene-<style>-<room>-*.md`);
- העמדות (`data/slots` ו-`data/slots/proposed`);
- המוצרים של כל עמדה ושל כל אפשרות גלגל: הבחירות, ושורות "card pool" ב-`status/render-jobs.json`, שהן מועמדים לפי כלל FB82 שהמעצב עוד לא דירג;
- עמדת הדוגמה של כל חדר.

לשני חדרים עמדת הדוגמה היא ברירת מחדל זמנית: עבודה וחדר רחצה בכפרי. הרשימה ב-`render-jobs.md` פרק 6.

**הסדר בתוך המנה** (ההרצה מסדרת לבד לפי התלויות):
1. `still`: צילומי הסטודיו של ברירות המחדל ושל עמדת הדוגמה (t2i).
2. `clay`: **קוד**. render-agent כותב סקריפט clay לכל חדר, בשיטה של `clay_mbmc.py` ו-`clay_kids.py`. הפלטים: guide-plate, ‏guide-hero, ‏`ids-<frame>.png` ו-`.json`, ו-depth. בסוף מסמנים כל משימה:
   `gemini_run.py mark <id> done --output <clay dir>`.
3. `plate`, ואחריו `hero`: בכל אחד שער camera-fit אוטומטי (edgefit מול ה-clay או הפלייט, חציון של עד 4 פיקסלים). אחרי ההוצאה המנהל מסתכל על גיליון מגע אחד לפריים.
4. `edit`: עריכות הקבוצה מותנות. רצות רק לקבוצה שנכשלה בשער הגיבור: `gemini_run.py need <id>`. לפי גיליונות שלב 1 צפויות כ-2 לפריים.
5. `sample`: אפשרויות 2–3 של עמדת הדוגמה.
6. `split`: **קוד**, שלב 3 (Sonnet):
   - `masks.py split <hero> <plate> <ids.png> <ids.json> <out>`, עם pct_gt2 של עד 1%;
   - אחריו הצל, האור (`run16.py`), ‏RND2 וגיליון הבעלים;
   - בסוף `mark ... done`.
7. QA על מה שהשתנה (EFF1), ותיקון אחד לכל היותר (room-pipeline שלב 5).

```
python3 scripts/render/gemini_run.py --batch AP2 --live --cap-usd <התקרה שאושרה>
```

### מנה B: אחרי **אישור 3 במנה אחת** (AP3-BATCH)
**מה הבעלים מאשר:** את כל מעטפות החדרים ואת עמדת הדוגמה בבת אחת. אלה גיליונות הבעלים של כל פריים: הפלייט, הגיבור עם ברירות המחדל, ועמדת הדוגמה עם 3 אפשרויות, אחרי QA.

**מה רץ אחר כך:**
- `still` ו-`wheel`: אפשרויות 2–8 (בחדרי הילדים 2–12) בכל פריים שבו העמדה נראית. הסדר: MB0 ואחריו MB1, ‏B2 ואחריו B1, ‏D1 ואחריו D2, כמו ב-room-wheel 7.
- **הדפסים (PR1):** אפשרויות בקוד, דרך `print-art.json` ו-`print_quads.py`, בלי קריאה.
- **אחרי כל עריכה:** ההרצה מריצה רישום ואלפא (`masks.py paste`). אחר כך render-agent מריץ את השערים של room-wheel 6 ומפרסם עם `wheel/publish.py`.
- **בסוף:** QA במנה, ושחרור לכל סגנון לפי `site-release`.

```
python3 scripts/render/gemini_run.py --batch AP3 --live --cap-usd <התקרה שאושרה>
```

## 6. שליטה בהוצאה ובקריסות
- **תקרה:** ‏`--cap-usd` חובה בהרצה חיה. ההרצה נעצרת לפני קריאה שהייתה עוברת את התקרה (קוד 4).
  - ההוצאה נספרת מהיומן, כולל רשומות `sending`.
  - ההערכה ב-`render-jobs.json` כוללת ×1.25 לטייקים חוזרים, לפי הכלל של ההערכה.
- **קצב:** 8 בדקה (`runner.rpm`).
- **ניסיונות חוזרים:** עד 3, על 408, ‏429 ו-5xx, אחרי 10, 30 ו-90 שניות.
- **קריסה:** רשומת `sending` בלי פלט לא נשלחת שוב אוטומטית, כי ייתכן שכבר חויבה. בודקים אותה, ואז:
  - `mark <id> failed`, או
  - הרצה חוזרת עם `--retry-sending`.
- **טייק חוזר:** משימה ב-`gate-fail` לא רצה שוב לבד. מריצים אותה שוב רק בהחלטה:
  `--ids <id> --retake --live`.
  הגבול: studio-stills 7, וסבב תיקון אחד לחדר.
- **שורות Q של var2:** המשימות שכבר בתור (Q04, ‏Q16–Q18, ‏Q20–Q29 ועוד) מסומנות `queued-var2` ולא רצות כאן. אם רוצים להעביר אותן ל-Google: `--include-q`, ולסמן את שורת ה-Q ב-`status/var2-queue.json` כמבוטלת, כדי שלא תשולם פעמיים.

## 7. העלות המשוערת (מ-`status/render-jobs.md`)
לכל המשימות שמוכנות (planned):
- **Google:** כ-‎$164 (‏$204 עם ×1.25).
- **var2:** כ-678,000 קרדיט (847,000 עם ×1.25).

החלוקה למנות:
- **מנה A:** כ-‎$48 (‏$59), מול 218,000 קרדיט. אם רק כ-2 עריכות קבוצה לפריים רצות בפועל, יורדים מזה עוד כ-‎$5.
- **מנה B:** כ-‎$116 (‏$145), מול 460,000 קרדיט.

המחירים:
- **Nano Banana 2:** ‏2K ‏$0.101 ו-1K ‏$0.067 לתמונה, ועוד קלט של $0.50 למיליון טוקן (1,120 טוקן לתמונה).
- **var2:** ‏seedream ‏650, ‏nano ‏400, ו-flux-2 עם מט 320.

**מה לא בתוך המספרים:** משימות חסומות במוצר. כל מוצר שיימצא מוסיף כ-‎$0.13 לאפשרות לפריים, או כ-500 קרדיט ב-var2.

## 8. מה חסר לפני הרצה
1. **המפתח של Google והרשת** (פרק 2).
2. **אישור 2 במנה אחת** מהבעלים.
3. **בריפי סצנה:** 20 מתוך 32 החדרים עדיין בלי `briefs/scene-*`. ‏master-designer כותב אותם עכשיו. אחרי שהוא מסיים מריצים את `registry.py` מחדש.
4. **`data/slots/proposed/`:** חסרה גאומטריה לחלק מהעמדות הייחודיות לסגנון. ‏`render-jobs.md` מסמן אותן בלי box, ומפת ה-ids של ה-clay משלימה.
5. **clay:** 48 פריימים, בקוד (0 קרדיט), אצל render-agent.
6. **מוצרים:**
   - 115 עמדות בלי ברירת מחדל;
   - 885 אפשרויות 2–3 חסומות;
   - 4,388 אפשרויות 4–8 או 4–12 חסומות.
   ‏sourcing-agent ואחריו master-designer, לפי הרשימה ב-`render-jobs.md` פרק 5.
7. **צילומי ה-SKU ב-scratch** לשער pixcheck.
