import ipaddress
import socket
from urllib.parse import urlparse, urlunparse


class SSRFSecurityError(Exception):
    """Raised when a URL or resolved IP violates the SSRF security policy."""

    pass


# Prohibited IP networks
BLOCKED_IPV4_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),  # Current network
    ipaddress.ip_network("10.0.0.0/8"),  # Private-use Class A
    ipaddress.ip_network("100.64.0.0/10"),  # Carrier-Grade NAT
    ipaddress.ip_network("127.0.0.0/8"),  # Loopback
    ipaddress.ip_network("169.254.0.0/16"),  # Link-Local / Cloud Metadata
    ipaddress.ip_network("172.16.0.0/12"),  # Private-use Class B
    ipaddress.ip_network("192.0.0.0/24"),  # IETF Protocol Assignments
    ipaddress.ip_network("192.0.2.0/24"),  # TEST-NET-1
    ipaddress.ip_network("192.168.0.0/16"),  # Private-use Class C
    ipaddress.ip_network("198.18.0.0/15"),  # Benchmark testing
    ipaddress.ip_network("198.51.100.0/24"),  # TEST-NET-2
    ipaddress.ip_network("203.0.113.0/24"),  # TEST-NET-3
    ipaddress.ip_network("224.0.0.0/4"),  # Multicast
    ipaddress.ip_network("240.0.0.0/4"),  # Reserved
    ipaddress.ip_network("255.255.255.255/32"),  # Broadcast
]

BLOCKED_IPV6_NETWORKS = [
    ipaddress.ip_network("::/128"),  # Unspecified
    ipaddress.ip_network("::1/128"),  # Loopback
    ipaddress.ip_network("::ffff:0:0/96"),  # IPv4-mapped IPv6
    ipaddress.ip_network("64:ff9b::/96"),  # IPv4/IPv6 translation
    ipaddress.ip_network("100::/64"),  # Discard prefix
    ipaddress.ip_network("2001:db8::/32"),  # Documentation
    ipaddress.ip_network("fc00::/7"),  # Unique Local Address (ULA)
    ipaddress.ip_network("fe80::/10"),  # Link-Local Unicast
    ipaddress.ip_network("ff00::/8"),  # Multicast
]

# Explicit prohibited hostnames
BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "instance-data",
}


def is_ip_blocked(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> tuple[bool, str]:
    """
    Evaluates whether an IPv4 or IPv6 address belongs to any prohibited network.
    Returns (is_blocked, reason).
    """
    if isinstance(ip, ipaddress.IPv6Address):
        # Handle IPv4-mapped IPv6 (e.g. ::ffff:127.0.0.1 or ::ffff:169.254.169.254)
        if ip.ipv4_mapped:
            return is_ip_blocked(ip.ipv4_mapped)
        for net in BLOCKED_IPV6_NETWORKS:
            if ip in net:
                return True, f"IPv6 address {ip} is within blocked network {net}"
    elif isinstance(ip, ipaddress.IPv4Address):
        for net in BLOCKED_IPV4_NETWORKS:
            if ip in net:
                return True, f"IPv4 address {ip} is within blocked network {net}"
    return False, ""


def validate_and_normalize_url(url: str) -> str:
    """
    Validates scheme and syntax, normalizes hostname and port, and strips user credentials.
    """
    if not url or not isinstance(url, str):
        raise SSRFSecurityError("URL cannot be empty.")

    cleaned_url = url.strip()
    parsed = urlparse(cleaned_url)

    # 1. Scheme check
    if parsed.scheme.lower() not in ("http", "https"):
        raise SSRFSecurityError(f"Prohibited scheme '{parsed.scheme}'. Only HTTP and HTTPS are permitted.")

    # 2. Hostname check
    hostname = parsed.hostname
    if not hostname:
        raise SSRFSecurityError("URL is missing a valid hostname.")

    hostname_lower = hostname.lower()
    if hostname_lower in BLOCKED_HOSTNAMES:
        raise SSRFSecurityError(f"Prohibited destination host '{hostname}'.")

    # Check if host is a direct IP literal and block if disallowed
    clean_host = hostname_lower.strip("[]")
    try:
        ip_obj = ipaddress.ip_address(clean_host)
        blocked, reason = is_ip_blocked(ip_obj)
        if blocked:
            raise SSRFSecurityError(f"Destination IP {clean_host} is disallowed: {reason}")
    except ValueError:
        pass

    # 3. Disallow credentials in authority (user:pass@host)
    if parsed.username or parsed.password:
        raise SSRFSecurityError("URLs containing user credentials are not allowed.")

    # 4. Port check (enforce strictly 80 and 443 by default; alternative ports require explicit configuration)
    port = parsed.port
    if port:
        from app.config import settings

        allowed_ports = settings.ALLOWED_OUTBOUND_PORTS or [80, 443]
        if port not in allowed_ports:
            raise SSRFSecurityError(
                f"Destination port {port} is prohibited by outbound port policy (allowed: {allowed_ports})."
            )

    # Reconstruct normalized URL
    netloc = hostname_lower
    if port and (parsed.scheme.lower() == "http" and port != 80 or parsed.scheme.lower() == "https" and port != 443):
        netloc = f"{netloc}:{port}"

    normalized = urlunparse(
        (
            parsed.scheme.lower(),
            netloc,
            parsed.path or "/",
            parsed.params,
            parsed.query,
            "",  # Strip fragment for fetching
        )
    )
    return normalized


def resolve_and_validate_destination(hostname: str, port: int = 80) -> tuple[str, list[str]]:
    """
    Resolves all A and AAAA DNS records for hostname and asserts that ALL returned
    addresses are public and safe.
    Returns (pinned_ip, all_resolved_ips).
    """
    hostname_clean = hostname.lower().strip("[]")

    # Direct IP literal check
    try:
        direct_ip = ipaddress.ip_address(hostname_clean)
        blocked, reason = is_ip_blocked(direct_ip)
        if blocked:
            raise SSRFSecurityError(f"Destination IP {direct_ip} is disallowed: {reason}")
        return str(direct_ip), [str(direct_ip)]
    except ValueError:
        pass  # It's a hostname, proceed with DNS lookup

    # Hostname resolution
    resolved_ips: list[str] = []
    try:
        addr_info = socket.getaddrinfo(hostname_clean, port, socket.AF_UNSPEC, socket.SOCK_STREAM)
        for family, _, _, _, sockaddr in addr_info:
            ip_str = sockaddr[0]
            if ip_str not in resolved_ips:
                resolved_ips.append(ip_str)
    except socket.gaierror as e:
        raise SSRFSecurityError(f"DNS resolution failed for '{hostname_clean}': {e}")

    if not resolved_ips:
        raise SSRFSecurityError(f"No IP addresses resolved for '{hostname_clean}'.")

    # Evaluate EVERY resolved IP address
    for ip_str in resolved_ips:
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            blocked, reason = is_ip_blocked(ip_obj)
            if blocked:
                raise SSRFSecurityError(f"DNS resolved '{hostname_clean}' to prohibited IP {ip_str}: {reason}")
        except ValueError:
            raise SSRFSecurityError(f"Invalid resolved IP format '{ip_str}' for '{hostname_clean}'.")

    # Select the first validated IP for connection pinning
    return resolved_ips[0], resolved_ips
