# Sitecairn

[فارسی](README.fa.md)

Sitecairn gives website owners a readable first look at a site's public health and basic security. Enter a public website address to receive a score, plain-English findings and a shareable report. No account is required.

## What it checks

- HTTPS and certificate validation
- HSTS, CSP, framing and content-type response headers
- Time to first response and downloaded HTML size
- Mobile viewport and search metadata
- Root-level `robots.txt` and `sitemap.xml`
- Image alt text and declared pixel dimensions
- Up to three page links
- A visible contact path

The score is a simple prioritisation aid, not a security certification.

## Screenshots

![Sitecairn landing page](docs/screenshots/landing-desktop.png)

![Sitecairn report](docs/screenshots/report-desktop.png)

![Sitecairn on mobile](docs/screenshots/landing-mobile.png)

## Run locally

Requires Python 3.12+ and Node.js 20+.

**Backend**

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

**Frontend**

```bash
cd frontend
npm install
# Copy .env.example to .env and adjust VITE_API_URL if needed
npm run dev
```

The frontend runs on `http://localhost:5173`; the API defaults to `http://127.0.0.1:8000`.

## Architecture

- **Frontend:** React, TypeScript and Vite. The report route loads a saved result by its UUID.
- **Backend:** Django and Django REST Framework. The scanner makes bounded, public GET requests and stores the report in SQLite locally or PostgreSQL when `DATABASE_URL` is set.
- **Hosting:** Static frontend on Cloudflare Pages; Django API on EthioDeploy; PostgreSQL on Neon.

## Security decisions

- Only HTTP and HTTPS on standard ports are accepted. User information, credentials, local hostnames and non-public IP ranges are rejected.
- DNS answers are checked and the selected public IP is used for the socket connection. Redirect destinations are validated again; at most three redirects are followed.
- Each request has a five-second socket timeout and the response body is capped at 1.5 MB.
- The scanner identifies itself as `SitecairnCheck/1.0`. It does not authenticate, scan ports or attempt active tests.
- The scan endpoint is rate-limited to five requests per hour per client IP.
- Stored reports contain the hostname and public check results. URL paths and query strings are not retained.

## Production configuration

Set the following environment variables on the API service:

- `DEBUG=False`
- `SECRET_KEY`: a long, random value
- `ALLOWED_HOSTS`: the API hostname
- `CORS_ALLOWED_ORIGINS`: the exact Cloudflare Pages origin
- `CSRF_TRUSTED_ORIGINS`: the API HTTPS origin
- `DATABASE_URL`: Neon PostgreSQL connection string with SSL
- `NUM_PROXIES=1`: use the client IP forwarded by one trusted reverse proxy

Install with `pip install -r requirements.txt`, run `python manage.py migrate`, then start with `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --timeout 60`. The single worker keeps the built-in in-memory throttle consistent across requests. Run `python manage.py collectstatic --noinput` during the build.

## Limits

Sitecairn checks the supplied page, not an entire site. It samples no more than three links, reads only the root robots and sitemap files, and does not render JavaScript. Image size is estimated from declared dimensions; image files are not downloaded for byte-size measurement. Some sites block automated requests or use certificate configurations that prevent a report. A clean result does not prove a site is secure.
