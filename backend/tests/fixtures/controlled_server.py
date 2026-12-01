import http.server
import socketserver
import threading

ROBOTS_TXT = """User-agent: *
Disallow: /robots-restricted/
Allow: /
"""

STATIC_HTML = """<!DOCTYPE html>
<html>
<head><title>Static Test Webpage</title></head>
<body>
    <h1>Main Static Heading</h1>
    <h2>Subheading Example</h2>
    <p>This is a solid, clean paragraph with comprehensive information for static scraping verification.</p>
    <p>Second paragraph providing auxiliary details and research findings for text metrics.</p>
</body>
</html>"""

SPA_HTML = """<!DOCTYPE html>
<html>
<head><title>SPA Hydration Target</title></head>
<body>
    <div id="root"></div>
    <script>
        setTimeout(() => {
            document.getElementById('root').innerHTML = '<h1>Client Rendered Heading</h1><p>Dynamic text injected by client-side JavaScript execution.</p>';
        }, 100);
    </script>
</body>
</html>"""

MEDIA_LINKS_HTML = """<!DOCTYPE html>
<html>
<head><title>Media and Links Showcase</title></head>
<body>
    <h1>Media and Links</h1>
    <a href="/internal-doc" rel="nofollow">Internal Reference</a>
    <a href="https://external-service.org/docs" target="_blank">External Documentation</a>
    <img src="/img/sample.jpg" alt="Sample Photography" width="800" height="600" srcset="/img/sample-400.jpg 400w, /img/sample-800.jpg 800w">
</body>
</html>"""

TABLES_HTML = """<!DOCTYPE html>
<html>
<head><title>Multiple Tables Page</title></head>
<body>
    <h1>Multiple Tables Example</h1>
    <table id="table-alpha">
        <caption>Performance Metrics</caption>
        <thead><tr><th>Service</th><th>Latency</th><th>Throughput</th></tr></thead>
        <tbody>
            <tr><td>Auth Service</td><td>14ms</td><td>5000 rps</td></tr>
            <tr><td>Scraper Engine</td><td>85ms</td><td>120 rps</td></tr>
        </tbody>
    </table>
    <table id="table-beta">
        <caption>Financial Summary</caption>
        <thead><tr><th>Quarter</th><th>Revenue</th></tr></thead>
        <tbody>
            <tr><td>Q1</td><td>$1.2M</td></tr>
            <tr><td>Q2</td><td>$1.5M</td></tr>
        </tbody>
    </table>
</body>
</html>"""

JSON_LD_HTML = """<!DOCTYPE html>
<html>
<head>
    <title>Structured JSON-LD Page</title>
    <script type="application/ld+json">
    {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": "Structured Data Verification in WebSift",
        "author": {
            "@type": "Person",
            "name": "Lead Test Architect"
        }
    }
    </script>
</head>
<body>
    <h1>Article Title with JSON-LD</h1>
    <p>Article body content accompanied by Schema.org metadata.</p>
</body>
</html>"""

MALFORMED_HTML = """<html><head><title>Malformed Tags<body><h1>Broken Heading<p>Unclosed paragraph<table border=1><tr><td>Missing closing tags<td>cell 2</table>"""


class ControlledHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress noisy HTTP server logs
        pass

    def do_GET(self):
        path = self.path

        if path == "/robots.txt":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(ROBOTS_TXT.encode("utf-8"))

        elif path == "/static-page":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(STATIC_HTML.encode("utf-8"))

        elif path == "/spa-page":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(SPA_HTML.encode("utf-8"))

        elif path == "/media-links":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(MEDIA_LINKS_HTML.encode("utf-8"))

        elif path == "/multi-tables":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(TABLES_HTML.encode("utf-8"))

        elif path == "/json-ld-page":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(JSON_LD_HTML.encode("utf-8"))

        elif path == "/malformed-html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(MALFORMED_HTML.encode("utf-8"))

        elif path == "/robots-restricted/secret":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>Restricted Resource</h1></body></html>")

        elif path == "/error-403":
            self.send_response(403)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>403 Forbidden</h1><p>Access denied by server policy.</p></body></html>")

        elif path == "/error-500":
            self.send_response(500)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>Internal Server Error</h1></body></html>")

        else:
            self.send_response(404)
            self.end_headers()


class ControlledFixtureServer:
    def __init__(self, port: int = 0):
        self.server = socketserver.TCPServer(("127.0.0.1", port), ControlledHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
