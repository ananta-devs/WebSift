import ipaddress

import pytest

from app.security.sanitizer import sanitize_for_spreadsheet, sanitize_html
from app.security.ssrf import (
    SSRFSecurityError,
    is_ip_blocked,
    resolve_and_validate_destination,
    validate_and_normalize_url,
)


class TestSSRFSecurity:
    @pytest.mark.parametrize("invalid_url", [
        "",
        "file:///etc/passwd",
        "ftp://example.com/file",
        "gopher://example.com:70/",
        "data:text/html,<b>hello</b>",
        "javascript:alert(1)",
        "http://user:password@example.com",
        "http://",
        "http://localhost",
        "http://127.0.0.1",
        "http://127.0.0.1:8080/test",
        "http://[::1]/",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/",
    ])
    def test_prohibited_urls_rejected(self, invalid_url):
        with pytest.raises(SSRFSecurityError):
            validate_and_normalize_url(invalid_url)

    @pytest.mark.parametrize("valid_url, expected_normalized", [
        ("https://example.com", "https://example.com/"),
        ("HTTP://EXAMPLE.COM/path?a=1", "http://example.com/path?a=1"),
        ("https://sub.domain.org:8443/test#fragment", "https://sub.domain.org:8443/test"),
    ])
    def test_valid_urls_normalized(self, valid_url, expected_normalized):
        from app.config import settings
        orig = settings.ALLOWED_OUTBOUND_PORTS
        try:
            settings.ALLOWED_OUTBOUND_PORTS = [80, 443, 8443]
            normalized = validate_and_normalize_url(valid_url)
            assert normalized == expected_normalized
        finally:
            settings.ALLOWED_OUTBOUND_PORTS = orig

    @pytest.mark.parametrize("ip_str, should_block", [
        ("127.0.0.1", True),
        ("127.0.1.5", True),
        ("10.0.0.1", True),
        ("10.254.1.1", True),
        ("172.16.0.1", True),
        ("172.31.255.255", True),
        ("192.168.1.1", True),
        ("192.168.0.254", True),
        ("169.254.169.254", True),
        ("169.254.1.1", True),
        ("0.0.0.0", True),
        ("224.0.0.1", True),
        ("255.255.255.255", True),
        ("::1", True),
        ("fc00::1", True),
        ("fe80::1", True),
        ("::ffff:127.0.0.1", True),
        ("::ffff:169.254.169.254", True),
        ("93.184.216.34", False),  # example.com public IP
        ("8.8.8.8", False),        # Google public DNS
        ("1.1.1.1", False),        # Cloudflare public DNS
        ("2606:4700:4700::1111", False),  # Cloudflare IPv6
    ])
    def test_ip_network_denylist(self, ip_str, should_block):
        ip_obj = ipaddress.ip_address(ip_str)
        blocked, _ = is_ip_blocked(ip_obj)
        assert blocked == should_block

    def test_resolve_and_validate_destination_private(self):
        with pytest.raises(SSRFSecurityError):
            resolve_and_validate_destination("127.0.0.1", 80)

        with pytest.raises(SSRFSecurityError):
            resolve_and_validate_destination("192.168.1.1", 80)

        with pytest.raises(SSRFSecurityError):
            resolve_and_validate_destination("169.254.169.254", 80)

    def test_formula_injection_sanitization(self):
        assert sanitize_for_spreadsheet("=SUM(1,2)") == "'=SUM(1,2)"
        assert sanitize_for_spreadsheet("+cmd|'/C calc'!A0") == "'+cmd|'/C calc'!A0"
        assert sanitize_for_spreadsheet("-1+1") == "'-1+1"
        assert sanitize_for_spreadsheet("@A1") == "'@A1"
        assert sanitize_for_spreadsheet("\tTABBED") == "'\tTABBED"
        assert sanitize_for_spreadsheet("\rRETURN") == "'\rRETURN"
        assert sanitize_for_spreadsheet("Normal Text") == "Normal Text"
        assert sanitize_for_spreadsheet(12345) == 12345

    def test_html_sanitizer(self):
        malicious = """
        <html>
            <body>
                <h1>Safe Title</h1>
                <script>alert('pwned')</script>
                <img src="valid.png" onload="alert(1)" alt="photo">
                <iframe src="http://evil.com"></iframe>
                <base href="https://evil.com">
                <a href="javascript:void(0)" onclick="evil()">Click Me</a>
                <a href="vbscript:msgbox(1)">VBScript</a>
                <a href="data:text/html,<script>alert(1)</script>">Data Link</a>
                <p>Readable text paragraph.</p>
            </body>
        </html>
        """
        cleaned = sanitize_html(malicious)
        assert "<script>" not in cleaned
        assert "<iframe" not in cleaned
        assert "<base" not in cleaned
        assert "onload" not in cleaned
        assert "onclick" not in cleaned
        assert "javascript:" not in cleaned
        assert "vbscript:" not in cleaned
        assert "data:text/html" not in cleaned
        assert "<h1>Safe Title</h1>" in cleaned
        assert "Readable text paragraph." in cleaned
