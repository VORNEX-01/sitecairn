import http.client
import ipaddress
import re
import socket
import ssl
import time
import zlib
from contextlib import suppress
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from .security import _public_ip, normalize_url

USER_AGENT = "SitecairnCheck/1.0 (passive public-page checks; no authentication)"
MAX_BYTES = 1_500_000
TIMEOUT = 5
MAX_REDIRECTS = 3


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.in_title = False
        self.description = ""
        self.viewport = False
        self.lang = ""
        self.canonical = ""
        self.og_title = ""
        self.og_description = ""
        self.og_image = ""
        self.images = []
        self.links = []
        self.forms = 0
        self.buttons = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = (a.get("lang") or "").strip()
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical = (a.get("href") or "").strip()
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            name = (a.get("name") or "").lower()
            if name == "description":
                self.description = a.get("content", "")
            if name == "viewport":
                self.viewport = True
            prop = (a.get("property") or "").lower()
            if prop == "og:title":
                self.og_title = (a.get("content") or "").strip()
            elif prop == "og:description":
                self.og_description = (a.get("content") or "").strip()
            elif prop == "og:image":
                self.og_image = (a.get("content") or "").strip()
        if tag == "img":
            try:
                pixels = int(a.get("width", 0)) * int(a.get("height", 0))
            except (TypeError, ValueError):
                pixels = 0
            self.images.append(
                {"alt": bool((a.get("alt") or "").strip()), "large": pixels > 2_000_000}
            )
        if tag == "a" and a.get("href") and len(self.links) < 30:
            self.links.append(a["href"])
        if tag == "form":
            self.forms += 1
        if tag == "button":
            self.buttons += 1
        if tag == "input" and (a.get("type") or "").lower() in ("submit", "button"):
            self.buttons += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data.strip()


def _resolve(host, port):
    try:
        ipaddress.ip_address(host.strip("[]"))
        addresses = [host.strip("[]")]
    except ValueError:
        rows = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        addresses = list(dict.fromkeys(row[4][0] for row in rows))
    if not addresses:
        raise ValueError("The website host could not be resolved.")
    parsed = [ipaddress.ip_address(x.split("%")[0]) for x in addresses]
    if not all(_public_ip(x) for x in parsed):
        raise ValueError("The website resolved to a non-public network address.")
    return addresses[0]


def _request_once(url):
    parts = urlsplit(url)
    host = parts.hostname
    port = 443 if parts.scheme == "https" else 80
    ip = _resolve(host, port)
    raw = socket.create_connection((ip, port), timeout=TIMEOUT)
    conn = raw
    try:
        if parts.scheme == "https":
            conn = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
        path = parts.path or "/"
        if parts.query:
            path += "?" + parts.query
        host_header = f"[{host}]" if ":" in host else host
        request = (
            f"GET {path} HTTP/1.1\r\nHost: {host_header}\r\nUser-Agent: {USER_AGENT}\r\nAccept: text/html,application/xhtml+xml,*/*;q=0.8\r\nAccept-Encoding: gzip\r\nConnection: close\r\n\r\n"
        ).encode("ascii", "ignore")
        conn.sendall(request)
        started = time.perf_counter()
        response = http.client.HTTPResponse(conn)
        response.begin()
        ttfb = round((time.perf_counter() - started) * 1000)
        headers = {k.lower(): v for k, v in response.getheaders()}
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            body = body[:MAX_BYTES]
        if headers.get("content-encoding", "").lower() == "gzip":
            try:
                body = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(
                    body, MAX_BYTES + 1
                )[:MAX_BYTES]
            except zlib.error:
                body = b""
        return response.status, headers, body, ttfb
    finally:
        with suppress(OSError):
            conn.close()
        if conn is not raw:
            with suppress(OSError):
                raw.close()


def fetch(url):
    current = normalize_url(url)
    redirects = 0
    while True:
        status, headers, body, ttfb = _request_once(current)
        if status in (301, 302, 303, 307, 308) and headers.get("location"):
            if redirects >= MAX_REDIRECTS:
                raise ValueError("The website redirected too many times.")
            current = normalize_url(urljoin(current, headers["location"]))
            redirects += 1
            continue
        return current, status, headers, body, ttfb


def _finding(key, title, priority, passed, description, recommendation):
    return {
        "key": key,
        "title": title,
        "priority": priority,
        "passed": bool(passed),
        "description": description,
        "recommendation": recommendation,
    }


def _small_text_file(url):
    try:
        _, status, _, body, _ = fetch(url)
        return status == 200 and bool(body.strip())
    except (OSError, ValueError, http.client.HTTPException, ssl.SSLError):
        return False


def run_scan(raw_url):
    started = time.perf_counter()
    final_url, status, headers, body, ttfb = fetch(raw_url)
    scheme = urlsplit(final_url).scheme
    host = urlsplit(final_url).hostname
    report_url = f"{scheme}://{urlsplit(final_url).netloc}/"
    charset = "utf-8"
    match = re.search(
        r"charset=([\w-]+)", headers.get("content-type", ""), re.IGNORECASE
    )
    if match:
        charset = match.group(1)
    try:
        html = body.decode(charset, "replace")
    except LookupError:
        html = body.decode("utf-8", "replace")
    parser = PageParser()
    parser.feed(html)
    checks = []
    checks.append(
        _finding(
            "http_status",
            "Page response",
            "high",
            200 <= status < 300,
            f"The public page returned HTTP {status}." if 200 <= status < 300 else f"The public page returned HTTP {status}, not a successful response.",
            "Resolve the server or routing issue so visitors and crawlers receive a successful page response.",
        )
    )
    checks.append(
        _finding(
            "language",
            "Page language",
            "low",
            bool(parser.lang),
            f"The document declares its primary language as {parser.lang}." if parser.lang else "The HTML document does not declare a language.",
            "Add an accurate lang attribute to the opening html element, for example lang=\"en\".",
        )
    )
    checks.append(
        _finding(
            "https",
            "HTTPS and certificate",
            "high",
            scheme == "https",
            (
                "The HTTPS connection and certificate validated successfully."
                if scheme == "https"
                else "The page is served without HTTPS, so browser traffic may not be protected."
            ),
            "Enable HTTPS and redirect HTTP traffic to the secure version.",
        )
    )
    checks.append(
        _finding(
            "hsts",
            "Strict transport policy",
            "medium",
            "strict-transport-security" in headers,
            (
                "The browser is instructed to use HTTPS."
                if "strict-transport-security" in headers
                else "The server does not send an HSTS policy."
            ),
            "Add a Strict-Transport-Security header after confirming HTTPS works across the whole site.",
        )
    )
    checks.append(
        _finding(
            "csp",
            "Content security policy",
            "medium",
            "content-security-policy" in headers,
            (
                "A Content-Security-Policy header is present."
                if "content-security-policy" in headers
                else "The site does not publish a Content Security Policy header."
            ),
            "Define a policy that allows only the scripts, styles and resources your site needs.",
        )
    )
    framed = "x-frame-options" in headers or "frame-ancestors" in headers.get(
        "content-security-policy", ""
    )
    checks.append(
        _finding(
            "frame",
            "Page embedding protection",
            "medium",
            framed,
            (
                "The response restricts framing."
                if framed
                else "Other websites may be able to embed this page in a frame."
            ),
            "Set X-Frame-Options or a frame-ancestors rule in Content-Security-Policy.",
        )
    )
    checks.append(
        _finding(
            "nosniff",
            "Content type protection",
            "low",
            "x-content-type-options" in headers,
            (
                "The browser is told not to guess file types."
                if "x-content-type-options" in headers
                else "The X-Content-Type-Options header is missing."
            ),
            "Add X-Content-Type-Options: nosniff.",
        )
    )
    checks.append(
        _finding(
            "referrer",
            "Referrer privacy",
            "low",
            "referrer-policy" in headers,
            f"The server sets Referrer-Policy: {headers.get('referrer-policy', '')}." if "referrer-policy" in headers else "The response does not set a Referrer-Policy header.",
            "Set a deliberate Referrer-Policy, such as strict-origin-when-cross-origin, based on your analytics and privacy needs.",
        )
    )
    checks.append(
        _finding(
            "permissions",
            "Browser feature permissions",
            "low",
            "permissions-policy" in headers,
            "A Permissions-Policy header is present." if "permissions-policy" in headers else "No Permissions-Policy header was detected.",
            "Consider restricting browser features your site does not use, such as camera, microphone and geolocation.",
        )
    )
    checks.append(
        _finding(
            "cache",
            "Caching instructions",
            "low",
            "cache-control" in headers,
            f"The response includes Cache-Control: {headers.get('cache-control', '')}." if "cache-control" in headers else "The response does not include Cache-Control instructions.",
            "Set an appropriate Cache-Control policy for HTML and static assets; avoid caching personalized or sensitive responses publicly.",
        )
    )
    compressed = headers.get("content-encoding", "").lower() in ("gzip", "br", "deflate")
    checks.append(
        _finding(
            "compression",
            "Response compression",
            "low",
            compressed,
            f"The server compressed this response using {headers.get('content-encoding', '').lower()}." if compressed else "The HTML response was not marked as compressed.",
            "Enable Brotli or gzip compression for text-based responses where supported by your hosting platform.",
        )
    )
    checks.append(
        _finding(
            "ttfb",
            "Server response",
            "medium",
            ttfb < 800,
            (
                f"The first response arrived in about {ttfb} ms."
                if ttfb < 800
                else f"The first response took about {ttfb} ms."
            ),
            "Review hosting, caching and database work if response times remain high.",
        )
    )
    size_kb = round(len(body) / 1024, 1)
    body_truncated = len(body) >= MAX_BYTES
    size_passed = size_kb < 500 and not body_truncated
    size_description = (
        f"At least {size_kb} KB of HTML was received; analysis is capped at 1.5 MB."
        if body_truncated
        else f"The decoded HTML body is about {size_kb} KB."
    )
    checks.append(
        _finding(
            "size",
            "HTML page size",
            "low",
            size_passed,
            size_description,
            "Reduce unnecessary markup and embedded data. Keep large images and other assets as separate, optimised files.",
        )
    )
    checks.append(
        _finding(
            "viewport",
            "Mobile viewport setup",
            "medium",
            parser.viewport,
            (
                "The page declares a viewport that allows responsive layout rules to work."
                if parser.viewport
                else "The page does not declare a mobile viewport, which can cause poor scaling on phones."
            ),
            "Add a viewport meta tag so the layout can adapt to phone sitecairnns.",
        )
    )
    title_length = len(parser.title.strip())
    checks.append(
        _finding(
            "metadata",
            "Search title",
            "medium",
            15 <= title_length <= 60,
            f"The page title contains {title_length} characters." if parser.title.strip() else "The page title is missing.",
            "Write a specific page title, ideally around 15â€“60 characters, that describes this page.",
        )
    )
    description_length = len(parser.description.strip())
    checks.append(
        _finding(
            "description",
            "Search description",
            "low",
            50 <= description_length <= 160,
            f"The meta description contains {description_length} characters." if parser.description.strip() else "The meta description is missing.",
            "Add a useful, page-specific meta description of roughly 50â€“160 characters.",
        )
    )
    checks.append(
        _finding(
            "canonical",
            "Canonical page reference",
            "low",
            bool(parser.canonical),
            "A canonical URL is declared." if parser.canonical else "No canonical link was detected in the page head.",
            "Add a canonical link when this page has a preferred URL, and ensure it points to the correct public page.",
        )
    )
    social_preview = bool(parser.og_title and parser.og_description and parser.og_image)
    checks.append(
        _finding(
            "social_preview",
            "Social sharing preview",
            "low",
            social_preview,
            "Open Graph title, description and image are present." if social_preview else "One or more Open Graph fields (title, description or image) are missing.",
            "Add Open Graph title, description and image metadata so shared links have a clear preview.",
        )
    )
    robots = _small_text_file(urljoin(final_url, "/robots.txt"))
    checks.append(
        _finding(
            "robots",
            "Search crawler instructions",
            "low",
            robots,
            (
                "A robots.txt file is available."
                if robots
                else "A robots.txt file was not found at the site root."
            ),
            "Publish a robots.txt file with the crawl rules you intend search engines to follow.",
        )
    )
    sitemap = _small_text_file(urljoin(final_url, "/sitemap.xml"))
    checks.append(
        _finding(
            "sitemap",
            "Page index for search engines",
            "low",
            sitemap,
            (
                "A sitemap.xml file is available."
                if sitemap
                else "A sitemap.xml file was not found at the site root."
            ),
            "Publish an XML sitemap and reference it in robots.txt.",
        )
    )
    missing_alt = sum(1 for item in parser.images if not item["alt"])
    large_images = sum(1 for item in parser.images if item["large"])
    image_ok = missing_alt == 0 and large_images == 0
    checks.append(
        _finding(
            "images",
            "Image descriptions and dimensions",
            "low",
            image_ok,
            f"{missing_alt} of {len(parser.images)} images have no alt text; {large_images} declare dimensions above two megapixels.",
            "Add concise alt text to informative images and resize oversized source images before upload.",
        )
    )
    contact = bool(
        re.search(
            r"""href\s*=\s*["'][^"']*(?:contact|mailto:|tel:)[^"']*["']|action\s*=\s*["'][^"']*contact[^"']*["']|get in touch|contact us|book a call|email us|call us""",
            html,
            re.IGNORECASE,
        )
    )
    checks.append(
        _finding(
            "contact",
            "Contact path",
            "medium",
            contact,
            (
                "A form, button or contact link appears on the page."
                if contact
                else "No obvious contact form, button or contact link was detected on this page."
            ),
            "Add a visible contact method so visitors can reach your business.",
        )
    )
    broken = []
    checked = 0
    for link in parser.links:
        if checked >= 5:
            break
        if link.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        target = urljoin(final_url, link)
        try:
            _, link_status, _, _, _ = fetch(target)
            checked += 1
            if link_status >= 400:
                broken.append(link)
        except (OSError, ValueError, http.client.HTTPException, ssl.SSLError):
            checked += 1
            broken.append(link)
    links_ok = not broken
    checks.append(
        _finding(
            "links",
            "Sampled links",
            "low",
            links_ok,
            (
                f"No broken links were found in the {checked} sampled links."
                if links_ok
                else f"{len(broken)} of {checked} sampled links did not load successfully."
            ),
            "Review the affected links and update or remove destinations that no longer work.",
        )
    )
    passed = sum(1 for c in checks if c["passed"])
    score = round(
        sum((3 if c["priority"] == "high" else 2 if c["priority"] == "medium" else 1) * (1 if c["passed"] else 0) for c in checks)
        / sum(3 if c["priority"] == "high" else 2 if c["priority"] == "medium" else 1 for c in checks)
        * 100
    )
    score = min(100, max(0, score))
    return {
        "url": report_url,
        "host": host,
        "status_code": status,
        "score": score,
        "duration_ms": round((time.perf_counter() - started) * 1000),
        "ttfb_ms": ttfb,
        "page_size_kb": size_kb,
        "checks": checks,
        "summary": f"{passed} of {len(checks)} checks passed.",
    }
