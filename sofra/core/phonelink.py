"""The shopping list on a phone in the same Wi-Fi: a tiny page at a secret address, while its window is open."""
from __future__ import annotations

import html
import queue
import secrets
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

PAGE = """<!DOCTYPE html><html lang="{language}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="20">
<title>{title}</title><style>
body{{font:18px system-ui,sans-serif;margin:0;padding:20px;background:#fff;color:#231a2b}}
h1{{font-size:24px;margin:0 0 12px}}h2{{font-size:15px;margin:22px 0 4px;color:#6b2a75}}
button{{display:block;width:100%;text-align:left;font:inherit;color:inherit;background:none;border:0;\
border-bottom:1px solid #ddd6e2;padding:14px 0}}
.done{{color:#6d6477;text-decoration:line-through}}small{{color:#6d6477}}
@media(prefers-color-scheme:dark){{body{{background:#1b1720;color:#f1ecf4}}h2{{color:#d79be0}}button{{border-color:#3a3342}}\
.done,small{{color:#a79db1}}}}</style></head><body><h1>{title}</h1><form method="post">{rows}</form></body></html>"""


def own_address() -> str:
    """This computer's address in the local network. Nothing is sent: choosing a route is enough."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("10.255.255.255", 1))
            return probe.getsockname()[0]
        except OSError:
            return "127.0.0.1"


class ListServer:
    """The window calls `show` with what is on the list, and reads `ticks` for what was tapped."""

    def __init__(self, language: str = "tr", host: str = "0.0.0.0"):
        self.path = "/" + secrets.token_urlsafe(9)
        self.ticks: queue.Queue[str] = queue.Queue()
        self.page = b""
        self.language = language
        owner = self

        class Handler(BaseHTTPRequestHandler):
            timeout = 15

            def _answer(self, status: int, body: bytes = b"", **headers: str) -> None:
                self.send_response(status)
                for key, value in {"Content-Type": "text/html; charset=utf-8", "Content-Length": str(len(body)),
                                   "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
                                   "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
                                                              "form-action 'self'; frame-ancestors 'none'",
                                   **headers}.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)

            def _known(self) -> bool:
                if secrets.compare_digest(self.path.encode(), owner.path.encode()):
                    return True
                self._answer(404)
                return False

            def do_GET(self) -> None:
                if self._known():
                    self._answer(200, owner.page)

            def do_POST(self) -> None:
                if not self._known():
                    return
                size = self.headers.get("Content-Length", "")
                if not size.isdigit() or int(size) > 2000:
                    self._answer(400)
                    return
                for key in parse_qs(self.rfile.read(int(size)).decode("ascii", "replace")).get("item", [])[:1]:
                    owner.ticks.put(key)
                self._answer(303, Location=owner.path)

            def log_message(self, *_args) -> None:
                pass

        self.server = ThreadingHTTPServer((host, 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": .2}, daemon=True).start()

    @property
    def link(self) -> str:
        return f"http://{own_address()}:{self.server.server_port}{self.path}"

    def show(self, title: str, groups) -> None:
        rows = []
        for name, items in groups:
            rows.append(f"<h2>{html.escape(name)}</h2>")
            rows += [f'<button name="item" value="{html.escape(i.id)}"{" class=done" if i.done else ""}>'
                     f"{'☑' if i.done else '☐'} {html.escape(i.name)} <small>{html.escape(i.amount)}</small></button>"
                     for i in items]
        self.page = PAGE.format(language=self.language, title=html.escape(title), rows="".join(rows)).encode()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
