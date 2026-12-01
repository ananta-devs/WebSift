# ADR-0003: Secure Network Fetching and Anti-SSRF Architecture

## Status
Accepted

## Context
A web scraper is an outbound proxy by nature. Malicious users or target sites can abuse a scraper to:
1. Probe private LAN assets (e.g. `192.168.1.1`, `10.0.0.1`).
2. Access cloud instance metadata services (e.g. AWS/GCP/Azure `169.254.169.254`).
3. Exploit internal services bound to `127.0.0.1`.
4. Bypass IP filters using DNS Rebinding (TOCTOU: public DNS at validation, private IP at socket connection).
5. Weaponize HTTP 30x redirects to pivot from public to private IP addresses.

## Decision
We enforce a **Multi-Layered Anti-SSRF Defense**:
1. **Scheme Validation:** Only `http://` and `https://` schemes are accepted. All other schemes (`file://`, `ftp://`, `gopher://`, `data:`, `blob:`, `javascript:`) are rejected.
2. **Comprehensive IP Denylist:** Every resolved address from both `A` and `AAAA` records is evaluated against an exhaustive list of private, loopback, link-local, multicast, CGNAT, and cloud metadata ranges. If any address in the DNS answer resolves to a prohibited range, the connection is aborted.
3. **DNS Rebinding Mitigation via Pinned IP Transport:** Naive HTTP clients re-resolve DNS during `connect()`. WebSift implements a custom transport connector (`PinnedIPTransport`) that forces the underlying TCP socket to connect directly to the pre-validated IP address while maintaining the original hostname in the HTTP `Host` header and TLS SNI extension.
4. **Per-Hop Redirect Inspection:** Redirects are not followed automatically. Every HTTP 30x `Location` header is captured, normalized, and run through the complete DNS resolution and IP denylist checks before the subsequent hop is initiated. Maximum redirect count is capped at 5.
5. **RFC 9309 Robots Protocol Compliance:** Outbound fetching respects RFC 9309 rules, checking `/robots.txt` before parsing pages.

## Consequences
- **Positive:** Immune to standard SSRF, DNS rebinding, redirect pivoting, and cloud metadata theft.
- **Negative:** Slightly increased latency on the initial connection due to explicit DNS pre-resolution and IP validation.
