import asyncio
from unittest.mock import patch

import pytest

from app.engine.browser import BrowserEngine
from app.security.proxy import EgressProxyServer, is_port_allowed


@pytest.mark.asyncio
async def test_port_validation_rules():
    # Dangerous ports should be blocked
    allowed, _ = is_port_allowed(22)
    assert not allowed
    allowed, _ = is_port_allowed(3306)
    assert not allowed
    allowed, _ = is_port_allowed(6379)
    assert not allowed

    # Privileged system ports should be blocked except 80 and 443
    allowed, _ = is_port_allowed(25)
    assert not allowed
    allowed, _ = is_port_allowed(80)
    assert allowed
    allowed, _ = is_port_allowed(443)
    assert allowed

    # Alternative high ports should be blocked by default unless explicitly configured
    allowed, _ = is_port_allowed(8080)
    assert not allowed
    allowed, _ = is_port_allowed(3000)
    assert not allowed

    # Explicit override allows alternative high ports
    from app.config import settings
    orig = settings.ALLOWED_OUTBOUND_PORTS
    try:
        settings.ALLOWED_OUTBOUND_PORTS = [80, 443, 8080, 3000]
        allowed, _ = is_port_allowed(8080)
        assert allowed
        allowed, _ = is_port_allowed(3000)
        assert allowed
    finally:
        settings.ALLOWED_OUTBOUND_PORTS = orig


@pytest.mark.asyncio
async def test_proxy_server_lifecycle():
    proxy = EgressProxyServer(host="127.0.0.1", port=0)
    port = await proxy.start()
    assert port > 0
    assert proxy.proxy_url == f"http://127.0.0.1:{port}"
    await proxy.stop()


@pytest.mark.asyncio
async def test_proxy_blocks_private_ip_connect():
    proxy = EgressProxyServer(host="127.0.0.1", port=0)
    port = await proxy.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        # Attempt CONNECT to private loopback on standard port
        writer.write(b"CONNECT 127.0.0.1:80 HTTP/1.1\r\nHost: 127.0.0.1:80\r\n\r\n")
        await writer.drain()

        response = await reader.read(1024)
        assert b"403 Forbidden" in response
        assert b"SSRF Security Egress Block" in response
        writer.close()
        await writer.wait_closed()
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_proxy_blocks_cloud_metadata_connect():
    proxy = EgressProxyServer(host="127.0.0.1", port=0)
    port = await proxy.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        # Attempt CONNECT to cloud metadata endpoint
        writer.write(b"CONNECT 169.254.169.254:80 HTTP/1.1\r\nHost: 169.254.169.254:80\r\n\r\n")
        await writer.drain()

        response = await reader.read(1024)
        assert b"403 Forbidden" in response
        writer.close()
        await writer.wait_closed()
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_proxy_blocks_restricted_port():
    proxy = EgressProxyServer(host="127.0.0.1", port=0)
    port = await proxy.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        # Attempt CONNECT to SSH port 22
        writer.write(b"CONNECT example.com:22 HTTP/1.1\r\nHost: example.com:22\r\n\r\n")
        await writer.drain()

        response = await reader.read(1024)
        assert b"403 Forbidden" in response
        assert b"prohibited" in response.lower()
        writer.close()
        await writer.wait_closed()
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_proxy_blocks_http_forward_ssrf():
    proxy = EgressProxyServer(host="127.0.0.1", port=0)
    port = await proxy.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        # Attempt HTTP forward to private IP
        writer.write(b"GET http://10.0.0.1/admin HTTP/1.1\r\nHost: 10.0.0.1\r\n\r\n")
        await writer.drain()

        response = await reader.read(1024)
        assert b"403 Forbidden" in response
        writer.close()
        await writer.wait_closed()
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_proxy_blocks_ipv6_bracketed_target():
    proxy = EgressProxyServer(host="127.0.0.1", port=0)
    port = await proxy.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        # Attempt CONNECT with bracketed IPv6 loopback
        writer.write(b"CONNECT [::1]:443 HTTP/1.1\r\nHost: [::1]:443\r\n\r\n")
        await writer.drain()

        response = await reader.read(1024)
        assert b"403 Forbidden" in response
        assert b"SSRF Security Egress Block" in response
        writer.close()
        await writer.wait_closed()
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_browser_disabled_when_proxy_fails():
    with patch("app.security.proxy.EgressProxyServer.start", side_effect=OSError("Port bound")):
        # Ensure proxy reset
        BrowserEngine._proxy_server = None
        with pytest.raises(RuntimeError, match="Browser network isolation failed"):
            await BrowserEngine.get_proxy_server()
