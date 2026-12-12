import ipaddress
from unittest.mock import patch

from django.test import SimpleTestCase

from .security import _public_ip, normalize_url


class UrlValidationTests(SimpleTestCase):
    def test_adds_https_scheme(self):
        with patch(
            "audits.security.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("93.184.216.34", 0))],
        ):
            self.assertEqual(normalize_url("example.com"), "https://example.com/")

    def test_blocks_loopback_literal(self):
        with self.assertRaises(ValueError):
            normalize_url("http://127.0.0.1")

    def test_blocks_private_and_metadata_addresses(self):
        for address in (
            "10.0.0.1",
            "172.16.0.1",
            "192.168.1.1",
            "169.254.169.254",
            "::1",
            "fc00::1",
        ):
            with self.subTest(address=address), self.assertRaises(ValueError):
                normalize_url(
                    f"http://[{address}]" if ":" in address else f"http://{address}"
                )

    def test_blocks_local_names(self):
        for host in ("localhost", "printer.local", "db.internal", "host.lan"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                normalize_url(host)

    def test_blocks_credentials_and_nonstandard_ports(self):
        with patch(
            "audits.security.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("93.184.216.34", 0))],
        ):
            for url in ("https://example.com:8443", "https://user:pass@example.com"):
                with self.subTest(url=url), self.assertRaises(ValueError):
                    normalize_url(url)

    def test_rejects_mixed_public_and_private_dns(self):
        with patch(
            "audits.security.socket.getaddrinfo",
            return_value=[
                (2, 1, 6, "", ("93.184.216.34", 0)),
                (2, 1, 6, "", ("192.168.0.10", 0)),
            ],
        ), self.assertRaises(ValueError):
            normalize_url("example.com")

    def test_public_ip_helper(self):
        self.assertTrue(_public_ip(ipaddress.ip_address("8.8.8.8")))
        self.assertFalse(_public_ip(ipaddress.ip_address("127.0.0.1")))


from .scanner import fetch, run_scan


class RedirectSafetyTests(SimpleTestCase):
    @patch(
        "audits.security.socket.getaddrinfo",
        return_value=[(2, 1, 6, "", ("93.184.216.34", 0))],
    )
    @patch(
        "audits.scanner._request_once",
        return_value=(302, {"location": "http://127.0.0.1/admin"}, b"", 12),
    )
    def test_public_redirect_to_loopback_is_rejected(self, mocked_request, mocked_dns):
        with self.assertRaises(ValueError):
            fetch("https://public.example/")
        mocked_request.assert_called_once()

    @patch(
        "audits.security.socket.getaddrinfo",
        return_value=[(2, 1, 6, "", ("93.184.216.34", 0))],
    )
    @patch(
        "audits.scanner._request_once",
        return_value=(302, {"location": "/next"}, b"", 10),
    )
    def test_redirect_count_is_limited(self, mocked_request, mocked_dns):
        with self.assertRaisesRegex(ValueError, "too many times"):
            fetch("https://public.example/")
        self.assertEqual(mocked_request.call_count, 4)

    def test_query_string_is_not_retained(self):
        with patch(
            "audits.security.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("93.184.216.34", 0))],
        ):
            self.assertEqual(
                normalize_url("https://example.com/page?token=private#section"),
                "https://example.com/page",
            )


from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient


class ScanApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.result = {
            "url": "https://example.com/",
            "host": "example.com",
            "status_code": 200,
            "score": 100,
            "duration_ms": 100,
            "ttfb_ms": 50,
            "page_size_kb": 12.0,
            "checks": [],
            "summary": "All checks passed.",
        }

    @patch("audits.views.run_scan")
    def test_report_is_saved_and_shareable(self, mocked_scan):
        mocked_scan.return_value = self.result
        response = self.client.post("/api/scan/", {"url": "example.com"}, format="json")
        self.assertEqual(response.status_code, 201)
        report_id = response.json()["id"]
        saved = self.client.get(f"/api/reports/{report_id}/")
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(saved.json()["report"]["host"], "example.com")

    @patch("audits.views.run_scan")
    def test_scan_endpoint_is_rate_limited(self, mocked_scan):
        mocked_scan.return_value = self.result
        for _ in range(5):
            self.assertEqual(
                self.client.post(
                    "/api/scan/", {"url": "example.com"}, format="json"
                ).status_code,
                201,
            )
        self.assertEqual(
            self.client.post(
                "/api/scan/", {"url": "example.com"}, format="json"
            ).status_code,
            429,
        )


class ScannerQualityTests(SimpleTestCase):
    def _scan(self, status=200):
        html = b"""<!doctype html><html lang="en"><head>
        <title>Example business website and services</title>
        <meta name="description" content="A useful description of this example business and the services it provides to customers.">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link rel="canonical" href="https://example.com/">
        <meta property="og:title" content="Example business">
        <meta property="og:description" content="A public description">
        <meta property="og:image" content="https://example.com/share.jpg">
        </head><body><img src="/image.jpg" alt="Example"><a href="#contact">Contact</a></body></html>"""
        headers = {
            "content-type": "text/html; charset=utf-8",
            "content-encoding": "gzip",
            "cache-control": "public, max-age=60",
            "referrer-policy": "strict-origin-when-cross-origin",
            "permissions-policy": "camera=(), microphone=()",
            "strict-transport-security": "max-age=31536000",
            "content-security-policy": "default-src 'self'; frame-ancestors 'none'",
            "x-content-type-options": "nosniff",
            "x-frame-options": "DENY",
        }
        with patch("audits.scanner.fetch", return_value=("https://example.com/", status, headers, html, 45)), patch(
            "audits.scanner._small_text_file", return_value=True
        ):
            return run_scan("https://example.com/")

    def test_expanded_report_contains_customer_and_technical_checks(self):
        report = self._scan()
        keys = {item["key"] for item in report["checks"]}
        self.assertEqual(len(report["checks"]), 23)
        self.assertTrue({"http_status", "language", "metadata", "description", "canonical", "social_preview", "cache", "compression", "permissions", "referrer"}.issubset(keys))
        self.assertTrue(all(item["passed"] for item in report["checks"] if item["key"] not in {"images", "contact"}))

    def test_unsuccessful_page_response_is_a_high_priority_failure(self):
        report = self._scan(status=404)
        item = next(check for check in report["checks"] if check["key"] == "http_status")
        self.assertFalse(item["passed"])
        self.assertEqual(item["priority"], "high")
