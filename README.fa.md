# Sitecairn

[English](README.md)

Sitecairn یک بررسی اولیه و قابل‌فهم از سلامت عمومی و امنیت پایه‌ی وب‌سایت ارائه می‌دهد. صاحب سایت آدرس عمومی وب‌سایت را وارد می‌کند و گزارشی شامل امتیاز، یافته‌های ساده و لینک قابل‌اشتراک دریافت می‌کند. ساخت حساب لازم نیست.

## موارد بررسی

- HTTPS و اعتبار گواهی
- هدرهای HSTS، CSP، محافظت در برابر iframe و تشخیص نوع محتوا
- زمان دریافت اولین پاسخ و حجم HTML دانلودشده
- viewport موبایل و اطلاعات عنوان و توضیحات جست‌وجو
- وجود فایل‌های ریشه‌ی robots.txt و sitemap.xml
- متن جایگزین تصاویر و ابعاد اعلام‌شده‌ی آن‌ها
- حداکثر سه لینک از صفحه
- وجود راه ارتباطی قابل‌مشاهده

امتیاز فقط برای اولویت‌بندی مشکلات است و گواهی امنیتی محسوب نمی‌شود.

## تصاویر

![صفحه اصلی Sitecairn](docs/screenshots/landing-desktop.png)

![گزارش Sitecairn](docs/screenshots/report-desktop.png)

![نسخه موبایل Sitecairn](docs/screenshots/landing-mobile.png)

## اجرای محلی

پیش‌نیاز: Python 3.12 یا جدیدتر و Node.js 20 یا جدیدتر.

**بک‌اند**

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

**فرانت‌اند**

```bash
cd frontend
npm install
# فایل .env.example را به .env کپی و در صورت نیاز VITE_API_URL را تنظیم کنید
npm run dev
```

فرانت‌اند روی `http://localhost:5173` و API به‌صورت پیش‌فرض روی `http://127.0.0.1:8000` اجرا می‌شود.

## معماری

- **فرانت‌اند:** React، TypeScript و Vite. صفحه‌ی گزارش نتیجه‌ی ذخیره‌شده را با UUID دریافت می‌کند.
- **بک‌اند:** Django و Django REST Framework. اسکنر فقط درخواست‌های GET عمومی و محدود ارسال می‌کند. در توسعه از SQLite و با تنظیم `DATABASE_URL` از PostgreSQL استفاده می‌شود.
- **میزبانی:** فرانت‌اند روی Cloudflare Pages، API روی EthioDeploy و دیتابیس PostgreSQL روی Neon.

## تصمیم‌های امنیتی

- فقط HTTP و HTTPS روی پورت‌های استاندارد پذیرفته می‌شوند. اطلاعات کاربری، رمز عبور، نام میزبان داخلی و IP غیرعمومی رد می‌شوند.
- پاسخ‌های DNS بررسی می‌شوند و اتصال سوکت مستقیماً به IP عمومی انتخاب‌شده انجام می‌شود. مقصد هر Redirect دوباره اعتبارسنجی می‌شود و حداکثر سه Redirect دنبال می‌شود.
- زمان انتظار هر درخواست پنج ثانیه و سقف بدنه‌ی پاسخ ۱٫۵ مگابایت است.
- اسکنر با شناسه‌ی `SitecairnCheck/1.0` خودش را معرفی می‌کند. ورود به حساب، اسکن پورت و تست تهاجمی انجام نمی‌دهد.
- محدودیت درخواست برای هر IP کلاینت پنج اسکن در ساعت است.
- گزارش فقط نام میزبان و نتیجه‌ی بررسی‌های عمومی را ذخیره می‌کند؛ مسیر و Query URL ذخیره نمی‌شوند.

## تنظیمات پروداکشن

متغیرهای زیر را روی سرویس API تنظیم کنید:

- `DEBUG=False`
- `SECRET_KEY`: مقدار تصادفی طولانی
- `ALLOWED_HOSTS`: دامنه‌ی API
- `CORS_ALLOWED_ORIGINS`: آدرس دقیق Cloudflare Pages
- `CSRF_TRUSTED_ORIGINS`: آدرس HTTPS بک‌اند
- `DATABASE_URL`: رشته اتصال Neon با SSL

وابستگی‌ها را با `pip install -r requirements.txt` نصب کنید، سپس `python manage.py migrate` را اجرا کنید و سرویس را با دستور Gunicorn موجود در README انگلیسی بالا بیاورید. در زمان Build نیز `python manage.py collectstatic --noinput` اجرا شود.

## محدودیت‌ها

Sitecairn فقط صفحه‌ی واردشده را بررسی می‌کند، نه تمام صفحات سایت را. حداکثر سه لینک نمونه بررسی می‌شوند؛ robots.txt و sitemap.xml فقط از مسیر ریشه خوانده می‌شوند و JavaScript صفحه اجرا نمی‌شود. اندازه‌ی تصاویر از ابعاد اعلام‌شده تخمین زده می‌شود و فایل تصویر برای اندازه‌گیری حجم واقعی دانلود نمی‌شود. بعضی سایت‌ها درخواست خودکار را مسدود می‌کنند یا تنظیم گواهی آن‌ها اجازه‌ی ساخت گزارش نمی‌دهد. نتیجه‌ی خوب، امنیت کامل سایت را تضمین نمی‌کند.
