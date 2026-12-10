# النشر على سيرفر واحد

الصورة فيها الاتنين: الباك اند (FastAPI) بيسمع على `127.0.0.1:8000` جوه الكونتينر،
والفرونت (Next.js) بيسمع على البورت اللي المنصة بتديه (`PORT`). المتصفح بيكلم
الفرونت بس، فمفيش CORS ولا كوكيز بين دومينين.

## ريندر

`render.yaml` في الجذر بيوصف السيرفس كله (Docker، health check على `/auth`، وكل
المتغيرات). القيم السرية مكتوبة `sync: false` فمش موجودة في الريبو — ريندر بيسأل
عليها وقت الإنشاء، ولازم تتكتب مرة واحدة هناك:

`DATABASE_URL`, `SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`,
`NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SECRET_KEY`, `GEMINI_API_KEY`, `JWT_SECRET`,
`NOTIFICATIONS_RUN_TOKEN`.

`SUPABASE_URL` و`NEXT_PUBLIC_SUPABASE_URL` لازم يكونوا نفس القيمة، و
`SUPABASE_PUBLISHABLE_KEY` و`NEXT_PUBLIC_SUPABASE_ANON_KEY` نفس المفتاح (ده مفتاح
عام أصلًا، بس مش بنكتبه في الريبو).

قيمتين منهم (`NEXT_PUBLIC_*`) لازم يوصلوا وقت الـbuild، لأن Next بيحطهم جوّه
الجافاسكربت وقت البناء. ريندر بيبعت متغيرات السيرفس كـbuild args، والـ`Dockerfile`
بيعرّفهم بـ`ARG` في مرحلة بناء الفرونت، والبناء بيفشل لو ناقصين.

## بناء الصورة

قيمتين لازم يكونوا موجودين وقت البناء، لأن Next بيحطهم جوه ملفات الجافاسكربت
وقت الـbuild مش وقت التشغيل:

```bash
docker build \
  --build-arg NEXT_PUBLIC_SUPABASE_URL="https://<project>.supabase.co" \
  --build-arg NEXT_PUBLIC_SUPABASE_ANON_KEY="<publishable key>" \
  -t apexfit .
```

البناء بيفشل بقصد لو القيمتين مش موجودين، بدل ما يطلع صورة شاشة الدخول فيها مقفولة.

## تشغيل الصورة

```bash
docker run -p 3000:3000 \
  -e DATABASE_URL="postgresql://...@...:5432/postgres?sslmode=require" \
  -e APP_ENV=production \
  -e APP_TIMEZONE=Africa/Cairo \
  -e SUPABASE_URL="https://<project>.supabase.co" \
  -e SUPABASE_PUBLISHABLE_KEY="<publishable key>" \
  -e SUPABASE_SECRET_KEY="<secret key>" \
  -e JWT_SECRET="<64 hex chars>" \
  -e ADMIN_EMAILS="owner@example.com" \
  -e LLM_PROVIDER=gemini -e GEMINI_API_KEY="<key>" \
  -e NOTIFICATIONS_RUN_TOKEN="<token>" \
  -e PORT=3000 \
  apexfit
```

`DATABASE_URL` إجباري: السكريبت بيقف لو مش موجود. و`APP_ENV=production` بيخلي
الباك اند يرفض يرجع لـSQLite لو الرابط غلط.

## الترتيب جوه الكونتينر

1. `alembic upgrade head` على القاعدة (قبل أي حاجة تسمع).
2. `uvicorn` على `127.0.0.1:8000`.
3. انتظار لحد ما `/docs` يرد، وبعدها `next start` على `$PORT`.

لو الـmigrations فشلت، الكونتينر بيموت ومحدش بياخد ترافيك على سكيما قديمة.

## المتغيرات اللي لازم تتظبط في المنصة

| المتغير | إجباري | ملاحظة |
| --- | --- | --- |
| `DATABASE_URL` | أيوه | استخدم **Session pooler** بتاع Supabase (بورت **5432**) مع `?sslmode=require`. الـtransaction pooler (6543) مش مناسب هنا: مابيحافظش على حالة الجلسة، والسيرفر ده عملية طويلة عايشة. الـdirect connection (db.<ref>.supabase.co) بقى IPv6-only في المشاريع الجديدة. |
| `APP_ENV` | أيوه | `production` |
| `APP_TIMEZONE` | أيوه | `Africa/Cairo` |
| `SUPABASE_URL` | أيوه | نفس مشروع الفرونت |
| `SUPABASE_PUBLISHABLE_KEY` | أيوه | |
| `SUPABASE_SECRET_KEY` | أيوه | سيرفر بس، عمره ما يوصل للفرونت |
| `JWT_SECRET` | أيوه | `python -c "import secrets;print(secrets.token_hex(32))"` |
| `ADMIN_EMAILS` | مستحسن | إيميل المالك، بيتحوّل أدمن أول دخول |
| `LLM_PROVIDER` + `GEMINI_API_KEY` | أيوه للكوتش | |
| `NOTIFICATIONS_RUN_TOKEN` | للكرون | نفس القيمة في الكرون |
| `INSTAPAY_NUMBER` / `VODAFONE_CASH_NUMBER` | لأ | تتظبط من شاشة الإعدادات وتتخزن في `app_settings` |
| `PORT` | لأ | الافتراضي 3000 |

## الكرون

تذكير الرخص (7 أيام قبل الانتهاء) وتنبيهات الكوتش بيتبعتوا لما حد ينادي
`POST /notifications/run` بهيدر `X-Notifications-Token`. على المنصة: Cron Job
كل 15 دقيقة بينفذ `backend/scripts/run_notifications.sh` بـ`API_BASE_URL` و
`NOTIFICATIONS_RUN_TOKEN`.

## Supabase بعد النشر

Authentication → URL Configuration:

- `Site URL`: دومين الموقع الجديد.
- `Redirect URLs`: `https://<domain>/**` (و`http://localhost:3000/**` للتطوير).

من غير دي أي لينك تأكيد أو استرجاع كلمة مرور هيرجع على localhost.
