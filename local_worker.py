"""HAS User-side local task runner. Only fixed, reviewed tasks are callable."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import csv
import io

HOST = "127.0.0.1"
PORT = 8765

def run_csv_summary(content):
    rows = [line.strip() for line in content.splitlines() if line.strip()]
    seen = set()
    duplicates = 0
    for row in rows:
        key = row.casefold()
        if key in seen:
            duplicates += 1
        seen.add(key)
    return {"task": "csv_summary", "lines": len(rows), "unique": len(seen), "duplicates": duplicates}

def make_handler(allowed_origin):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, data):
            body = json.dumps(data).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Vary", "Origin")
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self):
            if self.headers.get("Origin") != allowed_origin:
                self._send(403, {"ok": False, "error": "Origin not allowed"})
                return
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Vary", "Origin")
            self.end_headers()

        def do_POST(self):
            if self.path != "/run" or self.headers.get("Origin") != allowed_origin:
                self._send(403, {"ok": False, "error": "Request not allowed"})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if size < 1 or size > 2 * 1024 * 1024:
                    raise ValueError("File must be between 1 byte and 2 MB.")
                payload = json.loads(self.rfile.read(size).decode("utf-8"))
                if payload.get("task") != "csv_summary" or not isinstance(payload.get("content"), str):
                    raise ValueError("Unknown task or missing file content.")
                result = run_csv_summary(payload["content"])
                self._send(200, {"ok": True, "result": result})
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                self._send(400, {"ok": False, "error": str(exc)})

        def log_message(self, *_args):
            pass
    return Handler

def serve_local_worker(server_url):
    parsed = urlparse(server_url)
    allowed_origin = f"{parsed.scheme}://{parsed.netloc}"
    server = ThreadingHTTPServer((HOST, PORT), make_handler(allowed_origin))
    server.serve_forever()
