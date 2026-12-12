# תוכנית אחסון והשקה: גרסה כמעט מוכנה (2026-12-12)

> מחקר ותכנון בלבד. לא נפתח חשבון, לא מולא טופס ולא נוצר קשר עם איש. כל מה שמשפטי או מיסויי כאן הוא **מחקר, לא ייעוץ משפטי או מקצועי**. מחירים נבדקו ב-2026-12-12 בדפים הציבוריים שבסוף; שער ההמרה הוא הנחה (1$ = ₪3.3, 1€ = ₪3.9) ומחירי ₪ אצל Grow ו-morning הם לפני מע"מ.

## מה הבעלים עושה השבוע
1. **חשבון Cloudflare** והוספת תוכנית Workers Paid ($5 לחודש). בלי חשבון אי אפשר ליצור D1, ‏R2 ו-Queues.
2. **שם מותג ודומיין** (5.1–5.2 ברשימת ההשקה). עד ההחלטה: סביבת `preview` על כתובת workers.dev, מאחורי Access, בלי אינדוקס.
3. **שיחה עם Grow ועם PayPlus (ועם Cardcom, אם רוצים הצעה שלישית):** מחיר כתוב, סליקה לביט ול-Apple Pay, חשבונית מס/קבלה בעברית, ותיעוד API של דף תשלום מתארח, החזר וחשבונית זיכוי. בלי התיעוד לא ניתן להשלים את המתאם (`deploy-runbook.md` פרק 2).
4. **רואה חשבון:** עוסק פטור או מורשה (VAT1), ומע"מ יבוא מעל $75 (`docs/tax/README.md`). עורך דין: תקנון, החזרות, פרטיות.
5. **החלטות של שורה אחת:** ‏`CONTACT_EMAIL` ו-`CONTACT_PHONE` (CONTACT1), ‏`EMAIL_PROVIDER` (המלצה: Resend, סעיף 2), ערוץ התראת הזמנה (אימייל או טלגרם), ואישור תוכנית ה-R2 (סעיף 2.3).
6. **אישור 3 של הכלי וזכויות תמונות הספק (39 מ-39 `unclear`):** בלעדיהם `HD_PUBLIC=1` נשאר כבוי.

## 1. מה קיים היום (נקרא מהקוד)
- **הערה על הניסוח:** ‏`site/web` הוא **Vite 7 + Preact** (לא React), ו-`site/api` הוא **Worker אחד** (Hono) שמגיש גם את הקבצים הסטטיים (Workers Static Assets), לא Pages (`docs/architecture.md` §1).
- **`site/api/wrangler.jsonc`:** ‏D1 (`DB`, ‏3 סביבות, מיגרציות 0001–0007, ערכי מקום ל-`database_id`), ‏Queues (`SUPPLIER_QUEUE` עם DLQ), ‏2 ‏ratelimits, ‏cron כל 30 דקות, ‏`observability`. **אין R2 ואין KV.** ‏`site/.wrangler-state` ו-`site/api/.wrangler` הם מצב מקומי בלבד.
- **משתני סביבה (שמות בלבד):** ‏`ENVIRONMENT`, ‏`PAYMENT_PROVIDER`, ‏`INVOICE_PROVIDER`, ‏`SUPPLIER_PROVIDER`, ‏`NOTIFY_PROVIDER`, ‏`EMAIL_PROVIDER`, ‏`CONTACT_EMAIL`, ‏`CONTACT_PHONE`, ‏`ACCESS_TEAM_DOMAIN`, ‏`ACCESS_AUD`. סודות: ‏`PAYMENT_WEBHOOK_SECRET`, ‏`GROW_USER_ID`, ‏`GROW_PAGE_CODE`, ‏`GROW_API_KEY`, ‏`GROW_DOCS_CONFIRMED` (דגל), ‏`INVOICE_API_KEY`, ‏`CJ_API_KEY`, ‏`ADMIN_DEV_TOKEN` ו-`ADMIN_DEV_BYPASS` (פיתוח בלבד). בנייה: ‏`HD_PUBLIC`, ‏`CF_ANALYTICS_TOKEN`.
- **`UNDECIDED` בקוד (נכשל סגור, בכוונה):** ‏`PAYMENT_PROVIDER`, ‏`INVOICE_PROVIDER`, ‏`NOTIFY_PROVIDER`, ‏`EMAIL_PROVIDER`, ‏`CONTACT_*` בכל סביבה. ‏`build-copy` לא מבטיח מייל ללקוח, והבנייה הציבורית נעצרת בלי `CONTACT_EMAIL`. הרשימה הסגורה ב-`lib/config.ts`: תשלום `grow` בלבד, חשבוניות `grow` או `morning`.
- **סל וקופה:** ‏`web/src/pages/Cart.tsx`, ‏`Checkout.tsx`, ‏`Order.tsx`; השרת מתמחר כל שורה (כמות 1–20), דף תשלום מתארח (SAQ A), ביטול, החזר, חשבונית זיכוי, ‏`/admin` מאחורי Cloudflare Access (בנוי מול mock). ‏`lib/payments/grow.ts` הוא שלד שמסרב לרוץ עד שיכנס תיעוד.
- **`studio/`:** דף ניהול סטטי פנימי של הסטודיו (Python, ‏`studio/dist`). הוא לא האדמין של החנות ולא עולה לציבור.
- **החלטות קיימות:** ‏Cloudflare Workers+D1 (W4), ‏Grow (W1), חשבוניות Grow או morning (W2), דומיין ‎.co.il (W3), אנליטיקס Cloudflare Web Analytics (AN1). **לא הוחלט:** מייל, ערוץ התראה, קשר, שם מותג. מקור: `docs/ops/deploy-runbook.md` §1, ‏`qa/reports/2026-11-10-site-track/launch-checklist.md`.
- **מה צריך לשנות כדי לשרת מדומיין משלנו (היום: Artifact):** גרסת ה-Artifact בנויה עם `-mode artifact`: ‏API מדומה בדפדפן, ‏`MEDIA_BASE='media/'`, בלי `public/` ובלי כותרות/CSP. לדומיין צריך: בנייה רגילה `HD_PUBLIC=1 npm run build`; ‏`ORIGIN` ב-`web/src/head.ts` (היום `example.co.il`); ‏`routes`/custom domain ב-wrangler; ‏`database_id` ו-`namespace_id` אמיתיים; סודות; מיגרציות וה-seed; ‏CSP לדומיין המדיה; ‏sitemap ו-robots.

## 2. מחסנית מומלצת (הכי פחות שינוי)
**Worker אחד ב-Cloudflare (כמו שהקוד בנוי) + D1 + R2 למדיה + Queues.** לא עוברים ל-Pages: זה היה כותב מחדש את ה-`run_worker_first` וה-`_headers`.
### 2.1 עלות חודשית בקנה המידה שלנו
| רכיב | תוכנית | עלות | מקור |
| --- | --- | --- | --- |
| Workers | Paid, ‏$5 (המלצה: ב-Free יש 10ms CPU לבקשה ו-100K בקשות ליום; נכסים סטטיים חינם בשתיהן) | $5 ≈ ₪17 | [1] |
| D1 | חינם עד 5GB, ‏5M קריאות ביום. גיבוי Time Travel: 7 ימים ב-Free, 30 ב-Paid | $0 | [2][3] |
| Queues | 10K פעולות ליום ב-Free; ‏1M בחודש ב-Paid | $0 | [4] |
| R2 | 10GB חינם, בלי עלות יציאה. מעבר ל-10GB: $0.0185 לג'יגה (עולה מ-1.1.2027 מ-$0.015) | $0 לסיור (117MB). ארכיון 9GB: כ-$0 עד כ-$0.17 | [5] |
| דומיין ‎.co.il | €42.48 ל-12 חודשים (אצל רשם אחד, כולל מע"מ; רשם אחר יתמחר אחרת) | ≈ ₪14 | [6] |
| מייל יוצא (אישור, חשבונית) | Resend: חינם עד 3,000 בחודש ו-100 ביום; ‏Pro ‏$20 | $0 (Pro ≈ ₪66) | [7] |
| מייל נכנס (קשר) | Cloudflare Email Routing, חינם, נכנס בלבד | $0 | [8] |
| Sentry | Developer חינם, ‏5,000 שגיאות בחודש | $0 | [9] |
| אנליטיקס | Cloudflare Web Analytics (כבר נבנה) | $0 | runbook |
**סה"כ תשתית: כ-₪31 בחודש.** עם סולק (סעיף 3, ‏Grow ‏₪69 לחודש) כ-₪100–115 בחודש לפני מע"מ, ועוד עמלה לעסקה. אם חשבונית דרך morning ולא דרך Grow: עוד ₪45 בחודש (Best, שנתי, כולל API).
### 2.2 מייל
**המלצה:** ‏Resend לשליחה (מתאם קטן ב-`@hd/shared/email`; כרגע אין), ‏Email Routing לפניות. צריך SPF ו-DKIM בדומיין. ‏`EMAIL_PROVIDER` ו-`NOTIFY_PROVIDER` נשארים `UNDECIDED` עד שהמתאם נבנה, ורק אז הדפים מבטיחים מייל.
### 2.3 העברת התמונות מה-git ל-R2 (כ-9GB)
**מצב:** ‏`.git` הוא 12GB (pack ‏9.9GB). ‏`assets/renders` ‏8.7GB (5,969 קבצים במעקב), ‏`assets/video` ‏1.1GB, ‏`assets/blockout` ‏1.4GB. ‏`site/web/public/media` (117MB) נוצר מהם בכלי `site/tools/make-*.ts` ואינו ב-git. הרינדורים הסופיים **שמורים רק בריפו** (האחסון ב-var2 מלא, `status/board.md` 2026-11-28), ולכן **קודם גיבוי ואימות, ורק אחר כך מחיקה.**
1. **גיבוי:** `git clone --mirror` למקום נפרד, ועותק של `assets/` ל-bucket פרטי ב-R2 (`hd-archive`) בכלי S3 (rclone). אימות: ספירה ו-sha256 מול `assets/manifest.json`.
2. **מדיה לאתר:** ‏bucket ציבורי `hd-media` על `media.<domain>`; העלאת הפלט של `make-*.ts` (שמות הקבצים סופיים; ארכיטקטורה §1: המעבר הוא שינוי `MEDIA_BASE`).
3. **קוד (נדרש):** היום `__MEDIA_BASE__` קבוע `'/media/'` ב-`vite.config.ts`. להפוך למשתנה בנייה (`MEDIA_BASE_URL`); להוסיף את הדומיין ל-`img-src` ול-`media-src` ב-`web/public/_headers` וב-`api/src/lib/http.ts` (ה-CSP היום `'self'` בלבד); כללי cache; בדיקת e2e שאין בקשה לא נחסמת.
4. **הוצאה מה-git:** ‏`git rm -r --cached assets/renders assets/video assets/blockout`, שורות ב-`.gitignore`, ושמירת `assets/manifest.json` עם hash ונתיב ב-R2. **ניקוי ההיסטוריה** (`git filter-repo`, כותב מחדש כל commit) רק באישור מפורש של הבעלים, אחרי הגיבוי, ובתיאום עם הפיכת הריפו לפרטי שעדיין פתוחה. בלי זה ה-`.git` נשאר 10GB.
5. **סקריפט** `scripts/media-sync` (הורדה מ-R2 לפי manifest) כדי שסוכן או מחשב חדש יוכל לשחזר.

## 3. סליקה בישראל (עוסק קטן)
| | **Grow (Meshulam)** | **PayPlus** | **Cardcom** |
| --- | --- | --- | --- |
| תעריף ציבורי | תוכנית Grow: ‏0.75% + ‏₪69 לחודש (₪59 שנתי), כולל 100 עסקאות ו-100 מסמכים. ‏Light: ‏1% (מינימום ₪0.5) + ‏₪29 לחודש שנתי, ‏20 עסקאות. החזר ₪6.90, ‏3DS ‏₪2.5, בקשת chargeback ‏₪55 [10] | לא מפורסם, דורש פנייה [11] | לא מפורסם, דורש הצעה [12] |
| ביט / Apple Pay | כן, ללא עמלה נוספת מעבר לתעריף [10]. נדרש אישור מול חברת האשראי | כן (Bit, ‏Apple Pay, ‏Google Pay), הפעלת Apple Pay אחרי פתיחת חשבון סוחר [11] | כן, דף מוצר ייעודי [12] |
| חשבונית | מסמכים בתוך התוכנית; מסמך דרך האתר חינם. **"חשבונית ירוקה" לא מוזכרת בדף: לאמת** [10] | Invoice+ וחיבור למערכות הנה"ח [11] | חשבוניות דיגיטליות בתשלום [12] |
| API לאתר מותאם | לאמת תיעוד (חסר בריפו) | docs.payplus.co.il, ‏PCI DSS Level 1, יצירת קישור תשלום [11] | API ודפי תשלום מתארחים [12] |
| **מאמץ אצלנו** | **נמוך:** שלד `grow.ts`, ‏`INVOICE_PROVIDER=grow` וה-allowlist כבר קיימים. חסר: תיעוד נקודות הקצה, ה-webhook, החזר וזיכוי, ובדיקת חוזה ב-`integrations.test.ts` | **בינוני:** מתאם חדש לצד `grow.ts`, הוספה ל-`PAYMENT_PROVIDER` ב-`config.ts` ול-`check-config`, ‏webhook חתום, החזר אידמפוטנטי | **בינוני:** כמו PayPlus |
**המלצה:** להתחיל ב-Grow (הכי פחות שינוי, והתעריף גלוי), ולבקש הצעה כתובה מ-PayPlus כגיבוי. ל"חשבונית ירוקה" ספציפית: morning (לשעבר חשבונית ירוקה) ‏Best ‏₪45 לחודש כולל API [13]; הקוד כבר תומך ב-`INVOICE_PROVIDER=morning`. הכול לפני מע"מ, ולא אומת מול חוזה.

## 4. רשימת השקה
תגיות: **✓ הושלם**, **קוד**, **בעלים**, **מקצוע** (עו"ד או רו"ח). משפטי = מחקר, לא ייעוץ.
| נושא | מצב ומה חסר | תג |
| --- | --- | --- |
| תקנון, פרטיות, ביטולים | טיוטות ב-`/terms/`, `/returns/`, `/privacy/`. חוק הגנת הצרכן: ביטול עד 14 יום, דמי ביטול עד 5% או ₪100 (הנמוך), החזר תוך 14 יום [14]. חובה בתקנון: פרטי העוסק, מדיניות משלוח (משלוח מחו"ל, מע"מ בדלת), ותיקון 13 לפרטיות | מקצוע, בעלים |
| נגישות (תקנות התאמות נגישות לשירות, ת"י 5568 ≈ WCAG 2.0 AA) | axe 0 הפרות, שערי G5/G7 ב-e2e (4.3). חסרים: רכז נגישות ודרך פנייה בהצהרה `/accessibility/`, בדיקה ידנית ב-NVDA ו-VoiceOver, וסקר נגישות. תנועת הסיור: נתיב reduced-motion קיים [15] | ✓ בקוד, בעלים, קוד קטן |
| מע"מ וחשבוניות | פטור/מורשה (VAT1) לא הוכרע, וכפל מע"מ יבוא מעל $75 פתוח. ג'וב חשבונית וזיכוי בנויים מול mock. חשבונית אחת להזמנה מובטחת בקוד. חסר תיעוד הספק | מקצוע, בעלים, קוד |
| אנליטיקס והסכמה | CF Web Analytics בלי עוגיות ובלי PII; לא בסל/קופה/הזמנה. באנר הסכמה לא נדרש לפי ההנחה, ולאימות מול עו"ד. נדרש `CF_ANALYTICS_TOKEN` בבנייה | ✓ בקוד, בעלים |
| SEO | prerender, ‏canonical, ‏JSON-LD, ‏sitemap בנויים. חסרים: `ORIGIN` אמיתי, ‏robots, ‏Search Console | קוד, בעלים |
| ניטור שגיאות | `/healthz`, ‏Workers Logs בלי PII. חסר: שעון זמינות חיצוני (בחירת הבעלים), ו-Sentry (`@sentry/cloudflare`) הוא קוד חדש וחייב scrub של PII וכתובות הזמנה | קוד, בעלים |
| גיבויים | D1 Time Travel (30 יום ב-Paid) [3]. לא קיים: `wrangler d1 export` מתוזמן ל-R2, וגיבוי הרינדורים (סעיף 2.3) | קוד, בעלים |
| CE ותקן מנורות (FB77, FB70/72) | ב-FB77 (2026-12-12) הבעלים הודה שיכנסו מנורות בלי CE מוצהר ויורדו בהמשך; ברשימת ההשקה זה חוסם (3.4), וה-digest קובע "אין תקינה מוצהרת" כתווית. **המלצה: מנורה בלי תעודה מוצגת בלי מחיר וכפתור קנייה.** מכירת מוצר חשמל בלי תקן עלולה להיות אסורה: לאימות | בעלים, מקצוע |
| עמדות ומוצרים (FB77) | "גלו" של המוצרים בכל החדרים ומחיר על כל מוצר: בדיקת QA לפני דגל `HD_PUBLIC` | קוד, QA |
| AE: התחברות מחדש | הבעלים צריך להתחבר ל-AE (OAuth) לליקוט וילונות; בלי זה אין טוקן (digest שורה 392). לא חוסם את הסלון אם הקטלוג קיים | בעלים |
| פניות לספקים (טיוטות) | רק טיוטות Gmail באישור הבעלים (digest שורות 88, 525): הסוכנים לא שולחים | בעלים |
| ספק (CJ) | מתאם הזמנה חסר תיעוד: עד אז הזמנות לספק ביד, ובתנאי שהדגל יציב | בעלים, קוד |
| זכויות תמונות ואישור "וואו" | 39/39 `unclear`; ‏1.1, ‏1.4, ‏6.5: בלי זה אין `HD_PUBLIC=1` | בעלים |
| שם מותג ודומיין | `example.co.il` ו-"הבית" זמני | בעלים |

## 5. סדר מומלץ ל"כמעט מוכן"
1. **השבוע:** חשבון, preview על workers.dev מאחורי Access, ‏D1 preview עם מיגרציות ו-seed, ללא תשלום אמיתי (mock, מותר ב-preview).
2. **בקרוב:** המרה ל-R2 (גיבוי תחילה), הדומיין, מתאם Grow אחרי שהתיעוד מגיע, מתאם מייל.
3. **לפני דיוור ציבורי:** כל ה"בעלים" ו"מקצוע" בטבלה, ‏`HD_PUBLIC=1` ואישור "וואו" בטלפון של הבעלים.

## מקורות (נבדקו 2026-12-12)
[1] developers.cloudflare.com/workers/platform/pricing · [2] developers.cloudflare.com/d1/platform/pricing · [3] developers.cloudflare.com/d1/reference/time-travel · [4] developers.cloudflare.com/queues/platform/pricing · [5] developers.cloudflare.com/r2/pricing · [6] anycast.io/domains/co.il (מחיר אחד של רשם; ISOC-IL לא פרסם מחיר בתוצאות) · [7] resend.com/pricing · [8] developers.cloudflare.com/email-routing · [9] sentry.io/pricing · [10] grow.business/pricing · [11] payplus.co.il/en · [12] cardcom.solutions · [13] greeninvoice.co.il/pricing · [14] kolzchut.org.il (ביטול עסקת מכר מרחוק), bizportal.co.il/additives/753/remote-cancel-2026.html: משניים, לאמת מול הנוסח הרשמי · [15] kolzchut.org.il (נגישות אתרים), gov.il (ת"י 5568): משניים, לאמת מול הנוסח הרשמי.
