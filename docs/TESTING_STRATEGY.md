# WebSift Testing Strategy

## 1. Testing Philosophy
WebSift is a secure network-fetching and data transformation engine. Consequently, testing cannot rely merely on shallow UI rendering or single happy-path tests. Testing is structured across five systematic layers:
1. **Unit Tests:** Fast, isolated tests for pure functions (SSRF range evaluation, URL normalization, content sanitization, formula injection escaping, individual dataset extractors).
2. **Security & Egress Isolation Tests:** Controlled proxy tests verifying that both Static (`PinnedIPAsyncTransport`) and Browser (`EgressProxyServer`) egress boundaries reject loopback, private networks, cloud metadata, restricted ports, and DNS rebinding.
3. **Integration & Lifecycle Tests:** Tests covering rate limiting, trusted proxy validation, bounded worker queues, startup crash recovery, SQLite WAL concurrency, and temporary file purging.
4. **Export Integrity Tests:** Programmatic verification of all 8 generated file formats (JSON with `json.loads`, CSV with `csv.reader`, XLSX with `openpyxl`, PDF byte headers, ZIP archive inspection).
5. **End-to-End (E2E) Workflow Tests:** Automated user workflows driving the complete 21-step lifecycle from submission to dashboard inspection and download verification, plus 11 negative/edge-case tests.

---

## 2. Test Suites & Verification Matrix

### 2.1 Backend Automated Test Matrix (119 tests)
| Test Suite File | Tests | Focus Area |
|---|---|---|
| `test_ssrf_security.py` | 42 | Scheme validation, IPv4/IPv6 CIDR denylists, DNS rebinding, redirect loops, HTML sanitization. |
| `test_browser_isolation.py` | 7 | Egress forward proxy lifecycle, CONNECT tunnel filtering, port policies, private IP blocks, fail-safe. |
| `test_hardening_phases.py` | 12 | Sliding-window IP rate limiting, spoofed header rejection, concurrent job limits, SQLite WAL concurrency, crash recovery, temporary file cleanup, outbound port policy enforcement, single-worker configuration. |
| `test_full_workflow_e2e.py` | 10 | Complete 21-step user workflow, invalid URLs, HTTP 403/404/429 handling, rendering timeouts, interrupted jobs, SSE streams. |
| `test_performance_and_limits.py`| 5 | 10 MB body size cap, large dataset stress (1,000 links, 200 images, 20 tables), memory profiling, SQLite WAL throughput (>250 txn/s). |
| `test_controlled_e2e.py` | 8 | Real fixture server verification across 8 distinct web page architectures (SPA, tables, media, JSON-LD, etc.). |
| `test_extractors.py` | 8 | BS4/lxml parsing of metadata, text, headings, links, images, tables, structured data. |
| `test_exporters.py` | 6 | All 8 export formats, formula injection escaping (`=`, `+`, `-`, `@`), BOM encoding. |
| `test_live_engines.py` | 8 | Static vs browser engine routing, robots.txt compliance, SPA heuristics. |
| `test_api.py` | 4 | REST endpoint schemas, health checks, job lifecycles. |

### 2.2 Frontend Vitest Test Matrix (16 tests)
| Test File | Tests | Coverage |
|---|---|---|
| `src/test/hero_validation.test.tsx` | 5 | URL validation, mode selection, submit actions, clear button. |
| `src/test/progress_sse.test.tsx` | 4 | EventSource SSE handling, progress stages, terminal events, reconnection. |
| `src/test/dashboard_tabs.test.tsx` | 5 | Metrics cards, tab switching, search filtering, copy URL actions. |
| `src/test/theme_header.test.tsx` | 2 | Dark/light theme toggling, branding, layout persistence. |

---

## 3. Running Automated Test Suites

### Running Backend Tests
```bash
cd backend
.venv\Scripts\pytest -v
```

### Running Frontend Tests & Type Checking
```bash
cd frontend
npm run test
npm run type-check
```

### Running Performance Benchmarks
```bash
cd backend
.venv\Scripts\pytest -s tests\test_performance_and_limits.py
```
Outputs real-time latency, peak Python heap consumption (MB), and SQLite WAL transaction throughput.
