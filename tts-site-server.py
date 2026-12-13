#!/usr/bin/env python3
# 読み上げ生成サイト静的配信: / と /admin と /index.html で同じ HTML を返す。
# bind アドレスは引数で指定（既定 127.0.0.1。cloudflared がコンテナ稼働の
# 環境では LAN IP を渡し、Tunnel 宛先も LAN IP にする）。
# 全応答（404 含む）に CSP と X-Content-Type-Options を付ける。
# CSP は単一 HTML（インライン script/style）のため 'unsafe-inline' が必要。
# 外部読込は Turnstile（challenges.cloudflare.com）と Google Fonts のみ許可。
import http.server, pathlib, sys

ROOT = pathlib.Path(sys.argv[1])
PORT = int(sys.argv[2])
BIND = sys.argv[3] if len(sys.argv) > 3 else "127.0.0.1"
INDEX = (ROOT / "index.html").read_bytes()

CSP = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://challenges.cloudflare.com; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data:; "
    "media-src 'self' blob:; "
    "connect-src 'self' https://challenges.cloudflare.com; "
    "frame-src https://challenges.cloudflare.com; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'self'"
)

class Handler(http.server.BaseHTTPRequestHandler):
    def _security_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")

    def _handle(self, write_body):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/admin", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(INDEX)))
            self._security_headers()
            self.end_headers()
            if write_body:
                self.wfile.write(INDEX)
        else:
            self.send_response(404)
            self._security_headers()
            self.end_headers()

    def do_GET(self):
        self._handle(True)

    def do_HEAD(self):
        self._handle(False)
    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

http.server.ThreadingHTTPServer((BIND, PORT), Handler).serve_forever()
