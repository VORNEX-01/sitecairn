# Sitecairn

[نسخه انگلیسی](README.md)

Sitecairn به صاحبان کسب‌وکار کمک می‌کند وضعیت عمومی وب‌سایتشان را بهتر درک کنند. آدرس عمومی سایت را وارد می‌کنند و گزارشی اولویت‌بندی‌شده درباره امنیت اتصال، نشانه‌های عملکرد، آمادگی موتورهای جست‌وجو و موارد مهم تجربه بازدیدکننده دریافت می‌کنند. توسعه‌دهندگان نیز می‌توانند از همین گزارش برای شروع اصلاحات فنی استفاده کنند.

## موارد بررسی‌شده

- اعتبار HTTPS و گواهی امنیتی.
- هدرهای HSTS، CSP، محافظت در برابر iframe، محافظت MIME، Referrer-Policy و Permissions-Policy.
- وضعیت پاسخ HTTP، زمان دریافت اولین بایت، حجم HTML، فشرده‌سازی و دستورالعمل‌های کش.
- زبان HTML، عنوان، توضیحات متا، آدرس canonical و اطلاعات پیش‌نمایش شبکه‌های اجتماعی.
- وجود فایل‌های ریشه `robots.txt` و `sitemap.xml`.
- viewport موبایل، متن جایگزین تصاویر و ابعاد اعلام‌شده آن‌ها.
- مسیر تماس قابل مشاهده و نمونه محدودی از لینک‌های عمومی.

هر یافته شامل نتیجه مشاهده‌شده، سطح اولویت و پیشنهاد قدم بعدی است. امتیاز وزنی فقط برای اولویت‌بندی اولیه است و گواهی امنیت یا تضمین عملکرد تجاری محسوب نمی‌شود.

## روند کار

۱. کاربر آدرس عمومی سایت را وارد می‌کند.
۲. API مقصد را اعتبارسنجی کرده و درخواست‌های HTTP محدود و غیرفعال انجام می‌دهد.
۳. نتیجه ذخیره می‌شود و لینک گزارش قابل اشتراک‌گذاری برمی‌گردد.
۴. گزارش برای صاحب کسب‌وکار قابل فهم است و برای توسعه‌دهنده پیشنهاد اصلاح دارد.

## تصاویر

![صفحه اصلی دسکتاپ](docs/screenshots/landing-desktop.png)

![گزارش بررسی](docs/screenshots/report-desktop.png)

![نمای موبایل](docs/screenshots/landing-mobile.png)

## معماری

- فرانت‌اند: React، TypeScript، Vite و CSS واکنش‌گرا.
- API: Django و Django REST Framework.
- ذخیره‌سازی: SQLite در توسعه و PostgreSQL از طریق `DATABASE_URL` در محیط عملیاتی.
- میزبانی: Cloudflare Pages، EthioDeploy و Neon PostgreSQL.

## اجرای محلی

پیش‌نیازها: Python 3.12 یا بالاتر و Node.js 20 یا بالاتر.

بک‌اند:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

فرانت‌اند:

```bash
cd frontend
npm install
# در صورت استفاده از API با آدرس متفاوت، VITE_API_URL را در frontend/.env تنظیم کنید.
npm run dev
```

فرانت‌اند روی `http://localhost:5173` و API به‌صورت پیش‌فرض روی `http://127.0.0.1:8000` اجرا می‌شود.

## تنظیمات عملیاتی

متغیرهای API: `DEBUG=False`، مقدار تصادفی و اختصاصی `SECRET_KEY`، دامنه `ALLOWED_HOSTS`، مبدأ دقیق `CORS_ALLOWED_ORIGINS`، مقدار `CSRF_TRUSTED_ORIGINS`، رشته اتصال Neon در `DATABASE_URL` و `NUM_PROXIES=1` فقط در صورت استفاده از یک reverse proxy مورد اعتماد.

وابستگی‌ها را نصب کنید، migrationها و collectstatic را اجرا کنید و سرویس را با دستور زیر اجرا کنید:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --timeout 60
```

در Cloudflare Pages مقدار `VITE_API_URL` را برابر origin بک‌اند منتشرشده قرار دهید. پس از تغییر آن، فرانت‌اند باید دوباره build و deploy شود.

## مدل امنیتی

- فقط HTTP و HTTPS روی پورت‌های استاندارد پذیرفته می‌شوند.
- localhost، شبکه‌های خصوصی و رزروشده و مقصدهای metadata مسدود می‌شوند؛ DNS و مقصد redirectها نیز برای کاهش ریسک SSRF اعتبارسنجی می‌شوند.
- درخواست‌ها محدودیت زمانی، تعداد redirect و حجم پاسخ دارند.
- شناسه ابزار `SitecairnCheck/1.0` است و endpoint اسکن rate limit دارد.
- ابزار وارد حساب کاربری نمی‌شود، فرم ارسال نمی‌کند، پورت اسکن نمی‌کند، payload اجرا نمی‌کند و exploit انجام نمی‌دهد.
- گزارش‌ها hostname و یافته‌ها را نگه می‌دارند، نه مسیر و query آدرس واردشده را.

## محدودیت‌ها

Sitecairn بررسی اولیه صفحه عمومی است؛ crawler کل سایت، تست نفوذ، ارزیابی آسیب‌پذیری یا ممیزی انطباق نیست. جاوااسکریپت صفحه را اجرا نمی‌کند. لینک‌ها نمونه‌ای بررسی می‌شوند و بررسی robots و sitemap به فایل‌های ریشه محدود است. حجم واقعی تصاویر با دانلود آن‌ها اندازه‌گیری نمی‌شود. بعضی سایت‌ها درخواست خودکار را مسدود می‌کنند. نتیجه موفق نیز امنیت کامل وب‌سایت را اثبات نمی‌کند.

## تست‌های توسعه

```bash
python manage.py check
python manage.py test audits
python manage.py makemigrations --check --dry-run
cd frontend && npm run build
```
