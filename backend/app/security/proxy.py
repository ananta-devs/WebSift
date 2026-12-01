import asyncio
import logging
from urllib.parse import urlparse

from app.config import settings
from app.security.ssrf import SSRFSecurityError, resolve_and_validate_destination

logger = logging.getLogger(__name__)

DANGEROUS_PORTS = {
    21, 22, 23, 25, 53, 69, 110, 111, 135, 137, 138, 139, 143, 445,
    1433, 1521, 2049, 2375, 2376, 3306, 5432, 5900, 6379, 9200, 11211, 27017, 28017,
}


def is_port_allowed(port: int) -> tuple[bool, str]:
    """
    Validates whether an outbound destination port is permissible.
    Enforces ALLOWED_OUTBOUND_PORTS (default: [80, 443]).
    Only explicitly configured ports are permitted; alternative ports
    such as 8080, 8443, 8000, 3000 are rejected unless explicitly allowed.
    """
    allowed_ports = settings.ALLOWED_OUTBOUND_PORTS or [80, 443]
    if port not in allowed_ports:
        return False, f"Port {port} is not in ALLOWED_OUTBOUND_PORTS (allowed: {allowed_ports})"

    if port in DANGEROUS_PORTS:
        return False, f"Port {port} is a restricted protocol/database port"
    return True, ""


class EgressProxyServer:
    """
    DNS-aware outbound forward proxy enforcing network-level egress boundaries for Chromium.
    Validates DNS A/AAAA records at connection time, pins outbound destination IP addresses
    to prevent DNS rebinding (TOCTOU), and drops forbidden loopback/private/cloud-metadata targets.
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 0):
        self.host = host
        self.port = port
        self.server: asyncio.Server | None = None
        self._running = False
        self._active_tasks: set[asyncio.Task] = set()

    async def start(self) -> int:
        """Starts the egress proxy server and returns the listening port."""
        if self._running and self.server:
            return self.port

        self.server = await asyncio.start_server(self._handle_client, self.host, self.port)
        sockets = self.server.sockets
        if sockets:
            self.port = sockets[0].getsockname()[1]
        self._running = True
        logger.info(f"Egress forward proxy running on http://{self.host}:{self.port}")
        return self.port

    @property
    def proxy_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    async def stop(self):
        """Stops the proxy server and terminates all active client tunnels."""
        self._running = False
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            self.server = None

        # Cancel any active forwarding tasks
        for task in list(self._active_tasks):
            task.cancel()
        if self._active_tasks:
            await asyncio.gather(*self._active_tasks, return_exceptions=True)
            self._active_tasks.clear()
        logger.info("Egress forward proxy stopped.")

    async def _handle_client(self, client_reader: asyncio.StreamReader, client_writer: asyncio.StreamWriter):
        task = asyncio.current_task()
        if task:
            self._active_tasks.add(task)
            task.add_done_callback(self._active_tasks.discard)

        remote_writer: asyncio.StreamWriter | None = None
        try:
            line = await client_reader.readline()
            if not line:
                client_writer.close()
                await client_writer.wait_closed()
                return

            line_str = line.decode("latin1", errors="replace").strip()
            parts = line_str.split()
            if len(parts) < 2:
                client_writer.close()
                await client_writer.wait_closed()
                return

            method = parts[0].upper()
            target = parts[1]
            version = parts[2] if len(parts) > 2 else "HTTP/1.1"

            headers: list[str] = []
            host_header: str | None = None
            while True:
                header_line = await client_reader.readline()
                if not header_line or header_line == b"\r\n" or header_line == b"\n":
                    break
                h_decoded = header_line.decode("latin1", errors="replace").strip()
                headers.append(h_decoded)
                if h_decoded.lower().startswith("host:"):
                    host_header = h_decoded.split(":", 1)[1].strip()

            if method == "CONNECT":
                await self._handle_connect(target, client_reader, client_writer)
            else:
                await self._handle_http_forward(
                    method, target, version, headers, host_header, client_reader, client_writer
                )

        except (asyncio.CancelledError, ConnectionResetError, BrokenPipeError):
            pass
        except Exception as e:
            logger.debug(f"Proxy request error: {e}")
        finally:
            try:
                if not client_writer.is_closing():
                    client_writer.close()
                    await client_writer.wait_closed()
            except Exception:
                pass
            if remote_writer and not remote_writer.is_closing():
                try:
                    remote_writer.close()
                    await remote_writer.wait_closed()
                except Exception:
                    pass

    async def _handle_connect(
        self,
        target: str,
        client_reader: asyncio.StreamReader,
        client_writer: asyncio.StreamWriter,
    ):
        """Handles HTTPS CONNECT tunneling with DNS validation and IP pinning."""
        target_clean = target.strip()
        if target_clean.startswith("["):
            # Target formatted as [ipv6]:port or [ipv6]
            if "]" in target_clean:
                host = target_clean[1 : target_clean.index("]")]
                rest = target_clean[target_clean.index("]") + 1 :]
                port = int(rest.lstrip(":")) if rest.startswith(":") and rest.lstrip(":").isdigit() else 443
            else:
                host = target_clean.strip("[]")
                port = 443
        elif ":" in target_clean:
            host, port_str = target_clean.rsplit(":", 1)
            try:
                port = int(port_str)
            except ValueError:
                port = 443
        else:
            host = target_clean
            port = 443

        # Port validation
        allowed, reason = is_port_allowed(port)
        if not allowed:
            logger.warning(f"[Proxy Port Block] Blocked port {port} for CONNECT target '{host}': {reason}")
            client_writer.write(b"HTTP/1.1 403 Forbidden\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\nDestination port prohibited by egress policy.\r\n")
            await client_writer.drain()
            return

        # DNS resolution and egress policy validation
        try:
            pinned_ip, _ = resolve_and_validate_destination(host, port)
        except SSRFSecurityError as err:
            logger.warning(f"[Proxy SSRF Block] CONNECT destination '{host}:{port}' disallowed: {err}")
            client_writer.write(b"HTTP/1.1 403 Forbidden\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\nSSRF Security Egress Block: " + str(err).encode("utf-8") + b"\r\n")
            await client_writer.drain()
            return

        # Connect directly to the validated pinned IP to mitigate DNS rebinding
        try:
            remote_reader, remote_writer = await asyncio.wait_for(
                asyncio.open_connection(pinned_ip, port),
                timeout=settings.REQUEST_TIMEOUT_SECONDS,
            )
        except Exception as e:
            logger.debug(f"Failed to connect to upstream {pinned_ip}:{port}: {e}")
            client_writer.write(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\nUpstream connection failed.\r\n")
            await client_writer.drain()
            return

        # Notify client of established tunnel
        client_writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        await client_writer.drain()

        # Bidirectional streaming tunnel
        await self._tunnel(client_reader, client_writer, remote_reader, remote_writer)

    async def _handle_http_forward(
        self,
        method: str,
        target: str,
        version: str,
        headers: list[str],
        host_header: str | None,
        client_reader: asyncio.StreamReader,
        client_writer: asyncio.StreamWriter,
    ):
        """Handles cleartext HTTP proxy requests with IP validation and header rewriting."""
        parsed = urlparse(target)
        if parsed.scheme in ("http", "https"):
            host = parsed.hostname or ""
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            path = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
        elif host_header:
            if ":" in host_header:
                host, p_str = host_header.split(":", 1)
                port = int(p_str) if p_str.isdigit() else 80
            else:
                host = host_header
                port = 80
            path = target
        else:
            client_writer.write(b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\nMissing destination host.\r\n")
            await client_writer.drain()
            return

        allowed, reason = is_port_allowed(port)
        if not allowed:
            logger.warning(f"[Proxy Port Block] Blocked port {port} for target '{host}': {reason}")
            client_writer.write(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\nDestination port prohibited.\r\n")
            await client_writer.drain()
            return

        try:
            pinned_ip, _ = resolve_and_validate_destination(host, port)
        except SSRFSecurityError as err:
            logger.warning(f"[Proxy SSRF Block] HTTP target '{host}:{port}' disallowed: {err}")
            client_writer.write(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\nSSRF Security Egress Block: " + str(err).encode("utf-8") + b"\r\n")
            await client_writer.drain()
            return

        try:
            remote_reader, remote_writer = await asyncio.wait_for(
                asyncio.open_connection(pinned_ip, port),
                timeout=settings.REQUEST_TIMEOUT_SECONDS,
            )
        except Exception as e:
            logger.debug(f"Failed to connect to upstream {pinned_ip}:{port}: {e}")
            client_writer.write(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\nUpstream connection failed.\r\n")
            await client_writer.drain()
            return

        # Forward request with relative path and force Connection: close
        req_lines = [f"{method} {path} {version}"]
        for h in headers:
            h_lower = h.lower()
            if h_lower.startswith("proxy-connection:"):
                continue
            if h_lower.startswith("connection:"):
                continue
            req_lines.append(h)
        req_lines.append("Connection: close")
        req_payload = "\r\n".join(req_lines) + "\r\n\r\n"
        remote_writer.write(req_payload.encode("latin1"))
        await remote_writer.drain()

        # Handle body if content-length exists
        content_length = 0
        for h in headers:
            if h.lower().startswith("content-length:"):
                try:
                    content_length = int(h.split(":", 1)[1].strip())
                except ValueError:
                    content_length = 0

        if content_length > 0:
            body = await client_reader.readexactly(content_length)
            remote_writer.write(body)
            await remote_writer.drain()

        # Bidirectional streaming response
        await self._tunnel(client_reader, client_writer, remote_reader, remote_writer)

    async def _tunnel(
        self,
        c_reader: asyncio.StreamReader,
        c_writer: asyncio.StreamWriter,
        r_reader: asyncio.StreamReader,
        r_writer: asyncio.StreamWriter,
    ):
        """Pipes raw traffic bidirectionally between client and upstream connection."""
        async def forward(src: asyncio.StreamReader, dst: asyncio.StreamWriter):
            try:
                while True:
                    data = await src.read(32768)
                    if not data:
                        break
                    dst.write(data)
                    await dst.drain()
            except (asyncio.CancelledError, ConnectionResetError, BrokenPipeError):
                pass
            finally:
                try:
                    if not dst.is_closing():
                        dst.close()
                except Exception:
                    pass

        pipe1 = asyncio.create_task(forward(c_reader, r_writer))
        pipe2 = asyncio.create_task(forward(r_reader, c_writer))
        try:
            await asyncio.gather(pipe1, pipe2)
        except asyncio.CancelledError:
            pipe1.cancel()
            pipe2.cancel()
            await asyncio.gather(pipe1, pipe2, return_exceptions=True)
