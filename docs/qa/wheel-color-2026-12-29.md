# QA: אפשרויות צבע חדשות בגלגל (2026-12-29)

41 שכבות: 2 pass, 21 pass-with-note, 18 fail. מותרות לאתר: 14, כולן מ-AliExpress.

- **AliExpress (17):** 3 fail, 12 pass-with-note, 2 pass.
- **CJ (24):** 9 pass-with-note, 15 fail. כולן נשארות `on_site_allowed: false` עם `hold: "stock-unknown"`, גם אלה שעברו.
- **הצבע מול המק"ט:** כל 41 הושוו לתמונת המק"ט עצמה, מהכתובת שבכרטיס. החשיפה בתמונות הספק לא ידועה, ולכן הבהירות היא אינדיקציה בלבד.
- **RND2:** אפס פיקסלים השתנו מחוץ למוצר ביחס לשכבת המקור.
- **הסיבה החוזרת לכשלי הצבע:** ברוב הכשלים ה-hex שבכרטיס רווי יותר מתמונת המק"ט, ואור החדר מוסיף חום. לתיקון: למדוד את היעד מתמונת המק"ט.
- **האחריות לתיקון:** render-agent, ב-`code` (חיתוך, שאריות) וב-`recolour` (יעד צבע חדש).

| חדר | עמדה | צבע | פסק דין | הערה | תיקון |
| --- | --- | --- | --- | --- | --- |
| mediterranean-bath B2 | hand-towel | linen | fail | הצבע לא תואם למק"ט: בתמונת הספק פשתן אפרפר, ברינדור בז׳ חם וצהבהב, אף שהקיר בחדר ניטרלי | recolour |
| mediterranean-bath B2 | hand-towel | terracotta | pass-with-note | טרקוטה מעט כתומה יותר מהמק"ט; הקצה והמרקם נקיים. רק 4 במלאי בזמן כתיבת הכרטיס | none |
| japandi-boy K-boy | cushions | pea green | pass-with-note | הירוק תואם למק"ט; שוליים בהירים דקים בקצה הכרית, קיימים גם במקור; נבלעת מעט בשמיכת המרווה | none |
| mediterranean-boy K-boy | cushions | linen | pass-with-note | הצבע תואם; קו כהה ובהיר דק בקצוות, בקושי נראה ב-×2 | none |
| mediterranean-boy K-boy | cushions | pea green | pass-with-note | הירוק תואם למק"ט; קו שמנת דק בקצה הימני ב-×2 | none |
| japandi-girl K-girl | cushions | linen | pass-with-note | נראית שמנת-חמאה, והמק"ט בז׳ ורדרד יותר; הפער קטן אחרי אור החדר | none |
| japandi-girl K-girl | cushions | pea green | pass | תקין; הירוק תואם למק"ט | none |
| modern-country-girl K-girl | cushions | linen | pass | תקין; הפשתן תואם למק"ט אחרי אור החדר | none |
| modern-country-girl K-girl | cushions | ivory | pass-with-note | שמנת יותר מתמונת הספק, שבה הבד כמעט לבן | none |
| modern-country-master MB1 | cushions | ivory | pass-with-note | שמנת יותר מתמונת הספק, שבה הבד כמעט לבן | none |
| modern-country-master MB1 | bench-throw | matcha green | fail | הצבע לא תואם למק"ט: בתמונת הספק ירוק אפרפר ורך, ברינדור צהוב-ליים באזורים המוארים | recolour |
| nordic-master MB1 | cushions | linen | pass-with-note | תיקון המקור הצליח והקצה נקי; המרקם מוחלק, והאזור המואר אפרסקי מעט | none |
| nordic-master MB1 | cushions | ivory | pass-with-note | תיקון המקור הצליח והקצה נקי; המרקם מוחלק, ושמנת יותר מתמונת הספק | none |
| nordic-master MB1 | bench-throw | beige | fail | הצבע לא תואם למק"ט: בתמונת הספק בז׳ בהיר וורדרד, ברינדור משמש-כתום | recolour |
| modern-country-master MB0 | cushions | ivory | pass-with-note | שמנת יותר מתמונת הספק, שבה הבד כמעט לבן | none |
| nordic-master MB0 | cushions | linen | pass-with-note | תיקון המקור הצליח; אין צל מגע בבסיס, כמו במקור, והאזור המואר אפרסקי מעט | none |
| nordic-master MB0 | cushions | ivory | pass-with-note | תיקון המקור הצליח; אין צל מגע בבסיס, כמו במקור, וניגוד נמוך מול המצעים ב-×1 | none |
| mediterranean-bath B1 | bath-mat | frame beige (CJ) | pass-with-note | חם יותר מתמונת הספק, סביר באור הזהוב של החדר | none |
| mediterranean-bath B2 | bath-mat | frame beige (CJ) | fail | השוליים העליונים של השטיחון משוננים ונגוסים מול הקיר, נראה ב-×2; הצבע הכהה של המקור הסתיר את זה | code |
| nordic-bath B2 | storage-basket | light grey (CJ) | pass-with-note | בהיר מהמק"ט, והבד אחיד במקום מלאנז׳ | none |
| nordic-bath B2 | storage-basket | dark grey (CJ) | pass-with-note | הגוון קרוב; מרקם החבל כמעט נעלם, והבד אחיד במקום מלאנז׳ | none |
| boho-boy K-boy | bedspread | linen brown (CJ) | pass-with-note | הגוון תואם; שארית חומה דקה ליד הגדיל הימני ומתחת לכרית, ב-×2 | code |
| boho-boy K-boy | bedspread | coffee (CJ) | pass-with-note | זהוב מעט יותר מהמק"ט | none |
| boho-boy K-boy | pillowcase | hay green (CJ) | pass-with-note | הירוק קרוב למק"ט; שוליים בהירים דקים בקצה העליון, ב-×2 | none |
| mediterranean-boy K-boy | bedspread | linen brown (CJ) | pass-with-note | הגוון קרוב, חם מעט יותר מהמק"ט | none |
| modern-country-boy K-boy | bedspread | white (CJ) | fail | כתם ירוק מהשמיכה המקורית נראה דרך ידית הסל, בולט על הלבן; הוא אפוי בשכבת הסל | code |
| modern-country-boy K-boy | bedspread | light yellow (CJ) | fail | כתם ירוק דרך ידית הסל, צהוב על עמודי המיטה, והצהוב רווי בהרבה מהמק"ט | code |
| modern-country-hall H0 | bench-throw | khaki (CJ) | fail | קו מתאר כהה סביב השמיכה, נראית מודבקת; וצהובה יותר מהמק"ט | code |
| boho-hall HDx | bench-throw | linen brown (CJ) | fail | גדילים חומים מהמקור נשארו על הכרית, וקו בהיר בקצה העליון, ב-×2 | code |
| boho-hall HDx | bench-throw | green (CJ) | fail | הירוק זיתי ורווי, והמק"ט ירוק יער; גדילים חומים מהמקור נשארו על הכרית | recolour |
| boho-hall HDx | bench-throw | turmeric (CJ) | fail | גדילים בצבע המקור (בז׳) נשארו לא צבועים, וכתמי צהוב על הקיר מעל הקפל | code |
| boho-hall HT | bench-throw | linen brown (CJ) | fail | גדילים חומים מהמקור, מסגרת כהה סביב התווית וקו בהיר בין הגדילים | code |
| boho-hall HT | bench-throw | green (CJ) | fail | הירוק ליים-זיתי, והמק"ט ירוק יער כהה; גדילים חומים מהמקור נשארו | recolour |
| boho-hall HT | bench-throw | turmeric (CJ) | fail | הצהוב נצבע גם על הרצפה והקיר שבין הגדילים, נראה ב-×2; חלק מקצה השמיכה נשאר לא צבוע | code |
| boho-girl K-girl | bedspread | coffee (CJ) | pass-with-note | זהוב מעט יותר מהמק"ט | none |
| boho-girl K-girl | bedspread | green (CJ) | fail | הצבע לא תואם למק"ט: ירוק זיתי בהיר ורווי, והמק"ט ירוק יער כהה | recolour |
| boho-girl K-girl | pillowcase | hay green (CJ) | pass-with-note | הירוק קרוב למק"ט; שוליים בהירים דקים בקצה העליון, ב-×2 | none |
| modern-country-girl K-girl | bedspread | light yellow (CJ) | fail | צהוב על עמודי המיטה וכתמים לא צבועים בשמיכה; הצהוב רווי ונוטה לזית מול מק"ט בהיר | code |
| boho-work W0 | chair-throw | green (CJ) | fail | הצבע לא תואם למק"ט: ירוק ליים, והמק"ט ירוק יער כהה | recolour |
| modern-country-work W0 | chair-throw | light yellow (CJ) | fail | הצבע לא תואם למק"ט: צהוב רווי שנוטה לזית, והמק"ט צהוב חמאה בהיר | recolour |
| modern-country-work W0 | chair-throw | dark green (CJ) | fail | הצבע לא תואם למק"ט: ירוק מנטה בהיר, והמק"ט ירוק כהה אפרפר; שארית בז׳ ליד המושב | recolour |

## דגלים מול פלטת הסגנון (להחלטת המעצב)

- japandi-boy K-boy, pea green: מול japandi.md: טחב מותר בצמח ועוד פריט אחד לכל היותר; עם שמיכת המרווה אלה שני פריטים.
- modern-country-boy K-boy, light yellow: מול modern-country.md: צהוב אינו בפלטה; להחלטת המעצב.
- boho-hall HDx, green: מול boho.md: ירוק יער (הצבע האמיתי של המק"ט) אינו הזית שבפלטה; להחלטת המעצב.
- boho-hall HT, green: מול boho.md: ירוק יער (הצבע האמיתי של המק"ט) אינו הזית שבפלטה; להחלטת המעצב.
- boho-girl K-girl, green: מול boho.md: ירוק יער (הצבע האמיתי של המק"ט) אינו הזית שבפלטה; להחלטת המעצב.
- modern-country-girl K-girl, light yellow: מול modern-country.md: צהוב אינו בפלטה; להחלטת המעצב.
- boho-work W0, green: מול boho.md: ירוק יער (הצבע האמיתי של המק"ט) אינו הזית שבפלטה; להחלטת המעצב.
- modern-country-work W0, light yellow: מול modern-country.md: צהוב אינו בפלטה; להחלטת המעצב.
- modern-country-work W0, dark green: מול modern-country.md: ירוק בקבוק אסור, והמק"ט ירוק כהה; להחלטת המעצב.

## לידיעה

- בחדר הילד הכפרי-מודרני, גם באפשרות beige-khaki שכבר נמצאת במניפסט הסיור, נראה אותו כתם ירוק דרך ידית הסל.
- השורות של אור המנורות באתר לא הורכבו בבדיקה.
