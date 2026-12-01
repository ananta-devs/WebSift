import typing

import anyio
import anyio.abc
import httpcore
import httpx
from httpcore import SOCKET_OPTION
from httpcore._exceptions import ConnectError, ConnectTimeout, map_exceptions

from app.security.ssrf import resolve_and_validate_destination


class SafePinnedBackend(httpcore.AnyIOBackend):
    """
    Custom HTTPCore network backend that resolves hostnames through the SSRF-guarded
    resolver and connects directly to the validated IP address, preventing DNS rebinding.
    """

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: typing.Iterable[SOCKET_OPTION] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        pinned_ip, _ = resolve_and_validate_destination(host, port)
        if socket_options is None:
            socket_options = []
        exc_map = {
            TimeoutError: ConnectTimeout,
            OSError: ConnectError,
            anyio.BrokenResourceError: ConnectError,
        }
        with map_exceptions(exc_map):
            with anyio.fail_after(timeout):
                stream: anyio.abc.ByteStream = await anyio.connect_tcp(
                    remote_host=pinned_ip,
                    remote_port=port,
                    local_host=local_address,
                )
                for option in socket_options:
                    stream._raw_socket.setsockopt(*option)
        return httpcore._backends.anyio.AnyIOStream(stream)


class PinnedIPAsyncTransport(httpx.AsyncHTTPTransport):
    """
    HTTPX Async Transport utilizing the SafePinnedBackend to ensure all outbound
    HTTP/HTTPS connections bind exclusively to pre-verified public IP addresses.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pool._network_backend = SafePinnedBackend()
