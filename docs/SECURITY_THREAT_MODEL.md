# WebSift Security Threat Model

## 1. Overview & Threat Vectors
As a public network-fetching service, WebSift's attack surface spans outbound network transport, headless browser execution, untrusted HTML parsing, and file generation. This document identifies threats and specifies technical defenses.

```
+-----------------------------------------------------------------------------------------+
|                                    THREAT MATRIX                                        |
+--------------------------+----------------------------------+---------------------------+
| Threat Category          | Attack Vector                    | Severity & Primary Defense|
+--------------------------+----------------------------------+---------------------------+
| SSRF                     | Cloud metadata, private subnets  | CRITICAL: DNS/IP Pinning  |
| DNS Rebinding (TOCTOU)   | Low-TTL DNS switching to LAN     | CRITICAL: Socket pinning  |
| Open Redirect SSRF       | Public target -> private redirect| CRITICAL: Per-hop inspect |
| Browser Egress Bypass    | Raw socket/WebRTC/intranet fetch | CRITICAL: Egress proxy    |
| CSV / Formula Injection  | Excel payload (=cmd|' /C calc')  | HIGH: Formula escaping    |
| Stored / Reflected XSS   | Unescaped DOM rendering in UI    | HIGH: React + Sanitizer   |
| IP Spoofing              | Fake X-Forwarded-For headers     | HIGH: Trusted proxy filter|
| Resource Exhaustion (DoS)| Gzip bombs, infinite streams     | MEDIUM: 10MB chunk caps   |
| Queue Flooding           | Unbounded job submissions        | MEDIUM: Bounded queue     |
| Path Traversal           | Malicious export filename        | MEDIUM: UUID filenames    |
+--------------------------+----------------------------------+---------------------------+
```

---

## 2. Server-Side Request Forgery (SSRF) Defenses

### 2.1 Restricted Address Ranges
All destination hostnames are resolved through DNS and verified against the following comprehensive CIDR denylist before any connection is permitted:

| Address Block | Description | RFC / Standard |
|---|---|---|
| `0.0.0.0/8` | Current network ("this" host) | RFC 1122 |
| `10.0.0.0/8` | Private-Use Class A | RFC 1918 |
| `100.64.0.0/10` | Carrier-Grade NAT | RFC 6598 |
| `127.0.0.0/8` | IPv4 Loopback | RFC 1122 |
| `169.254.0.0/16` | IPv4 Link-Local / AWS/GCP Metadata | RFC 3927 |
| `172.16.0.0/12` | Private-Use Class B | RFC 1918 |
| `192.0.0.0/24` | IETF Protocol Assignments | RFC 6890 |
| `192.0.2.0/24` | TEST-NET-1 (documentation) | RFC 5737 |
| `192.168.0.0/16` | Private-Use Class C | RFC 1918 |
| `198.18.0.0/15` | Network Interconnect Device Benchmark | RFC 2544 |
| `198.51.100.0/24`| TEST-NET-2 | RFC 5737 |
| `203.0.113.0/24` | TEST-NET-3 | RFC 5737 |
| `224.0.0.0/4` | Multicast | RFC 5771 |
| `240.0.0.0/4` | Reserved | RFC 1112 |
| `255.255.255.255`| Broadcast | RFC 919 |
| `::1/128` | IPv6 Loopback | RFC 4291 |
| `fc00::/7` | IPv6 Unique Local (ULA) | RFC 4193 |
| `fe80::/10` | IPv6 Link-Local Unicast | RFC 4291 |
| `ff00::/8` | IPv6 Multicast | RFC 4291 |
| `::ffff:0:0/96` | IPv4-mapped IPv6 | RFC 4291 |

### 2.2 DNS Rebinding (TOCTOU) Mitigation
Standard HTTP clients re-resolve hostnames during socket creation, creating a race window where a domain returns a public IP during pre-check but resolves to `127.0.0.1` upon connection.
- **Engine A (Static):** Handled via `SafePinnedBackend` in `PinnedIPAsyncTransport`. The pre-verified IP is pinned and directly connected via TCP socket while passing the destination hostname in the HTTP `Host` header and TLS SNI extension.
- **Engine B (Browser):** Handled via `EgressProxyServer`. For every CONNECT tunnel or HTTP proxy request, the proxy resolves DNS A/AAAA records, confirms all returned IPs are public, and opens the upstream TCP socket directly to the validated pinned IP address.

---

## 3. Headless Browser Network Isolation

CDP-level route interception alone is insufficient for complete network isolation. WebSift implements an enforced dual-tier egress boundary:
1. **Network Egress Proxy Boundary (`EgressProxyServer`):**
   - Chromium routes all outbound traffic through an in-process DNS-aware forward proxy.
   - Outbound ports are restricted to standard HTTP/HTTPS web ports; non-web ports (SSH, databases, mail, management) are rejected with `HTTP 403 Forbidden`.
   - CONNECT requests targeting loopback, private subnets, link-local, or cloud metadata endpoints (`169.254.169.254`) are immediately dropped before any socket connection.
2. **Browser Feature Lockdown:**
   - `--disable-features=WebRtcHideLocalIpsWithMdns` and `--force-webrtc-ip-handling-policy=disable_non_proxied_udp` prevent UDP WebRTC leaks bypassing the proxy.
   - `--disable-direct-sockets` prevents arbitrary TCP/UDP socket creation from client JavaScript.
   - `--proxy-bypass-list=<-loopback>` prevents Chromium from bypassing proxy rules for local addresses.
3. **Defense-in-Depth CDP Route Interception:**
   - Retains Playwright `page.route("**/*")` to abort media, fonts, and subresources, while enforcing destination port checks and SSRF IP validation on all subresource requests before allowing navigation.
4. **Fail-Safe Policy:**
   - If the egress proxy fails to bind or start, JavaScript browser rendering is aborted and an error is raised.

### 3.5 Outbound Destination Port Security
- **Strict Default Ports:** Outbound egress is strictly restricted to ports `80` (HTTP) and `443` (HTTPS) by default in both static scraping and the browser egress proxy.
- **Controlled Alternative Ports:** Non-standard web ports such as `8080`, `8443`, `8000`, and `3000` are rejected by default unless explicitly configured in `WEBSIFT_ALLOWED_OUTBOUND_PORTS`.
- **Blocked System & Database Ports:** System services and dangerous database ports (21, 22, 23, 25, 53, 445, 1433, 1521, 2049, 2375, 3306, 5432, 6379, 9200, 11211, 27017) are permanently blocked regardless of configuration.
- **IPv4-Mapped IPv6 Security:** IPv6 addresses mapped to IPv4 (`::ffff:0:0/96`) are unwrapped to their underlying IPv4 representations and evaluated against the full IPv4 blocked CIDRs, preventing loopback or link-local SSRF bypasses.

---

## 4. IP-Based Rate Limiting & Anti-Spoofing

1. **Sliding-Window Quotas:**
   - General API: 60 requests/minute.
   - Job creation: 20 requests/minute.
   - File exports: 30 requests/minute.
   - Concurrent jobs: 5 per client IP.
2. **Strict Forwarded Header Validation:**
   - `X-Forwarded-For` and `X-Real-IP` are evaluated ONLY if the immediate socket connection is from an IP in `settings.TRUSTED_PROXIES` (e.g. reverse proxy container).
   - If the request originates from an untrusted client, all forwarding headers are ignored and the immediate client socket IP is used, neutralizing IP spoofing attacks.
3. **Standard 429 Responses:**
   - Rejections return `HTTP 429 Too Many Requests` accompanied by an explicit `Retry-After: <seconds>` header.

---

## 5. Input & Output Sanitization

### 5.1 Spreadsheet Formula Injection (CSV / XLSX)
When user-supplied text or webpage content is exported to CSV or Excel, cells beginning with sensitive characters (`=`, `+`, `-`, `@`, `\t`, `\r`) can trigger arbitrary command execution or DDE attacks.
- Every string value written into CSV rows or XLSX cells passes through `sanitize_for_spreadsheet()`.
- If a string begins with any of `=,+,-,@,\t,\r`, it is prepended with a single apostrophe `'`.
- In CSV exports, fields containing commas, quotes, or newlines are RFC 4180 quoted.

### 5.2 Cross-Site Scripting (XSS) in Dashboard
- Next.js / React automatically escapes interpolated strings in JSX.
- Raw HTML preview in the "HTML" tab is sanitized using DOM sanitization rules before rendering.

---

## 6. Robots.txt Compliance (RFC 9309)
WebSift respects the official RFC 9309 specification:
- Crawler User Agent: `WebSiftBot/1.0 (+https://github.com/websift)`
- Checks `robots.txt` before fetching the target URL.
- Records the robots.txt decision in the job metadata for auditability.
