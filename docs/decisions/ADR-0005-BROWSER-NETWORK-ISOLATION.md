# ADR-0005: Headless Browser Network Isolation and DNS-Aware Egress Boundary

## Status
Accepted

## Context
While the static HTTP scraping engine leverages `PinnedIPAsyncTransport` to prevent Server-Side Request Forgery (SSRF) and DNS rebinding (TOCTOU), headless Chromium engines pose an architectural egress boundary challenge. CDP (Chrome DevTools Protocol) route interception (`page.route("**/*")`) operates within the browser rendering runtime and intercepts standard HTTP requests, but does not provide complete OS- or network-level isolation against raw socket connections, WebSockets, WebRTC UDP leaks, or browser process bypasses.

## Decision
We enforce a dual-layer network egress security boundary for headless Chromium:
1. **DNS-Aware Outbound Forward Proxy (`EgressProxyServer`):**
   - Headless Chromium is started with `--proxy-server=http://127.0.0.1:<port>` and `--proxy-bypass-list=<-loopback>`.
   - Browser contexts are provisioned with `proxy={"server": ...}`.
   - For all outbound traffic (`CONNECT` tunneling for TLS/HTTPS and raw forward proxying for cleartext HTTP), the proxy validates destination ports against permitted ports and resolves all DNS `A` and `AAAA` records.
   - Prohibited destinations (loopback `127.0.0.0/8`, private subnets `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, link-local/cloud-metadata `169.254.0.0/16`, multicast `224.0.0.0/4`, IPv6 equivalents) are rejected with `HTTP 403 Forbidden` before upstream TCP connection.
   - Upstream TCP sockets are established directly to pre-verified pinned IP addresses, eliminating connection-time DNS rebinding.
2. **Chromium Egress Hardening Flags:**
   - `--disable-features=WebRtcHideLocalIpsWithMdns` and `--force-webrtc-ip-handling-policy=disable_non_proxied_udp` to prevent non-proxied UDP leaks.
   - `--disable-direct-sockets` to block direct TCP/UDP socket creation from client JavaScript.
3. **Defense-in-Depth Route Interception:**
   - Retain Playwright CDP `page.route("**/*")` interceptor to abort heavy binary assets (images, fonts, media) and act as a secondary filter.
4. **Fail-Safe Policy:**
   - If the egress proxy cannot be established, headless Chromium rendering is disabled to preserve network security boundaries.

## Consequences
- **Positive:** True network-level egress boundary preventing browser-initiated intranet attacks, cloud metadata exfiltration, and DNS rebinding.
- **Negative:** Ephemeral proxy processes must be managed concurrently with the browser lifecycle.
