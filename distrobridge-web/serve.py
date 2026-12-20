"""Loopback only. No directory browsing, file paths, or execution endpoint."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

page = Path(__file__).resolve().parent.parent / "DistroBridge.html"

class Page(BaseHTTPRequestHandler):
    def do_HEAD(self):
        if urlsplit(self.path).path not in ("/", "/index.html", "/DistroBridge.html"):
            self.send_error(404)
            return
        body = page.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        return body

    def do_GET(self):
        body = self.do_HEAD()
        if body:
            self.wfile.write(body)

if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 5180), Page) as server:
        print("DistroBridge http://127.0.0.1:5180/", flush=True)
        server.serve_forever()
