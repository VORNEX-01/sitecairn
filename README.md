# Sitecairn

[فارسی](README.fa.md)

Sitecairn helps business owners understand the public-facing health of their websites. Enter a public URL to receive a prioritised report about connection security, performance signals, search readiness and visitor essentials. Developers can use the same report as a practical starting point for improvements.

## Checks performed

- HTTPS and certificate validation.
- HSTS, Content-Security-Policy, frame protection, MIME-sniffing protection, Referrer-Policy and Permissions-Policy headers.
- HTTP response status, time to first byte, HTML transfer size, compression and cache instructions.
- HTML language, title, meta description, canonical URL and Open Graph sharing metadata.
- Root-level `robots.txt` and `sitemap.xml` availability.
- Mobile viewport, image alt text and declared dimensions.
- Visible contact path and a bounded sample of public links.

Each finding includes an observed result, priority and suggested next step. The weighted score is a triage aid, not a security certification or guarantee of business performance.

## Product flow

1. A visitor submits a public website URL.
2. The API validates the destination and performs bounded, passive HTTP requests.
3. The result is stored and returned with a shareable report URL.
4. The report explains findings for business owners and provides remediation direction for developers.

## Screenshots

![Sitecairn landing page](docs/screenshots/landing-desktop.png)

![Sitecairn report](docs/screenshots/report-desktop.png)

![Sitecairn on mobile](docs/screenshots/landing-mobile.png)

## Architecture

- Frontend: React, TypeScript, Vite and responsive CSS.
- API: Django and Django REST Framework.
- Persistence: SQLite locally; PostgreSQL through `DATABASE_URL` in production.
- Hosting: Cloudflare Pages, EthioDeploy and Neon PostgreSQL.

## Run locally

Requires Python 3.12+ and Node.js 20+.

Backend:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Frontend:

```bash
cd frontend
npm install
# Set VITE_API_URL in frontend/.env when using a non-default API URL.
npm run dev
```

The frontend runs on `http://localhost:5173`; the API defaults to `http://127.0.0.1:8000`.

## Production configuration

API environment: `DEBUG=False`, a unique random `SECRET_KEY`, `ALLOWED_HOSTS`, exact `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, Neon `DATABASE_URL`, and `NUM_PROXIES=1` only when one trusted reverse proxy is used.

Install dependencies, run migrations and collect static files. Start with:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --timeout 60
```

Set `VITE_API_URL` in Cloudflare Pages to the deployed API origin, then rebuild and redeploy the frontend after changes.

## Security model

- Only HTTP/HTTPS on standard ports is accepted.
- Localhost, private, reserved and metadata destinations are rejected; DNS answers and redirects are validated to mitigate SSRF.
- Requests have timeout, redirect-count and response-size limits.
- The scanner identifies itself as `SitecairnCheck/1.0` and the scan endpoint is rate-limited.
- It does not log in, submit forms, scan ports, execute payloads or attempt exploitation.
- Reports retain the hostname and findings, not the submitted URL path or query string.

## Limitations

Sitecairn is an initial public-page health check, not a full-site crawler, penetration test, vulnerability assessment or compliance audit. It does not execute page JavaScript. Link checks are sampled; robots and sitemap checks are limited to root-level files. Image transfer sizes are not measured by downloading image files. Some sites block automated requests. A passing result does not prove a website is secure.

## Development checks

```bash
python manage.py check
python manage.py test audits
python manage.py makemigrations --check --dry-run
cd frontend && npm run build
```
