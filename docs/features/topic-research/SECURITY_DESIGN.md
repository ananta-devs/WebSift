# Topic Research — Security & Threat Model

## 1. Untrusted Search Discovery Inputs

Discovered URLs originate from third-party search engines and external websites. They must be treated as hostile and untrusted input.

### 1.1 Server-Side Request Forgery (SSRF)
- Discovered URLs are validated via `validate_and_normalize_url()` before any network call.
- Any destination resolving to internal IPs (RFC 1918, RFC 3927 link-local, loopback, IPv4-mapped IPv6, metadata endpoints `169.254.169.254`) is immediately rejected with `SSRFSecurityError`.
- `PinnedIPAsyncTransport` ensures that DNS resolution and HTTP socket connection are cryptographically and temporally bound, eliminating DNS rebinding TOCTOU attacks.

### 1.2 Browser Isolation
- Playwright Chromium runs with `--proxy-server` pointing exclusively to `EgressProxyServer`.
- Outbound ports restricted to 80 and 443.
- WebRTC and raw direct sockets disabled.

### 1.3 Content Sanitization & Injection Defense
- Scraped HTML is cleaned through `sanitize_html()`, stripping all `<script>`, `<iframe>`, and JavaScript event attributes.
- Discovered titles and snippets are HTML-escaped before rendering in the Next.js frontend to prevent stored XSS.
- Excel and CSV exports sanitize cell values starting with `=`, `+`, `-`, or `@` to neutralize spreadsheet formula injection attacks.

### 1.4 API Key Secrecy
- Search provider credentials (`BRAVE_SEARCH_API_KEY`, SearXNG secret key) are strictly server-side environment variables.
- Neither configuration variables nor raw keys are returned in client API payloads or Next.js build manifests.
