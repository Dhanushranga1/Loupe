"""A tiny local web server: the dashboard page plus a Server-Sent Events stream of the run."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .events import EventLog
from .page import live_page

KEEPALIVE_SECONDS = 10.0


class _Handler(BaseHTTPRequestHandler):
    log: EventLog  # set by `_handler_for`

    def do_GET(self) -> None:
        if self.path == "/events":
            self._stream()
        elif self.path in ("/", "/index.html"):
            self._send(200, "text/html; charset=utf-8", live_page().encode())
        elif self.path == "/events.json":
            self._send(200, "application/json", json.dumps(self.log.all()).encode())
        else:
            self._send(404, "text/plain", b"not found")

    def _send(self, status: int, kind: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _stream(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        index = 0
        try:
            while True:
                batch = self.log.since(index, KEEPALIVE_SECONDS)
                for event in batch:
                    self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
                self.wfile.write(b"" if batch else b": keepalive\n\n")
                self.wfile.flush()
                index += len(batch)
        except (BrokenPipeError, ConnectionResetError):
            return  # the browser tab was closed

    def log_message(self, format: str, *args: object) -> None:
        return  # keep the terminal for the run itself


def _handler_for(log: EventLog) -> type[BaseHTTPRequestHandler]:
    return type("Handler", (_Handler,), {"log": log})


def start_server(log: EventLog, port: int) -> tuple[ThreadingHTTPServer, str]:
    """Serves on 127.0.0.1 only. Returns the server and the address to open."""
    server = ThreadingHTTPServer(("127.0.0.1", port), _handler_for(log))
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/"
