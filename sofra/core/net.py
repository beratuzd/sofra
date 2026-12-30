"""Getting things from the internet with nothing but the standard library."""
from __future__ import annotations

import http.client
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlsplit

AGENT = "Mozilla/5.0 (compatible; Sofra recipe app)"


class NetError(Exception):
    """`kind` is offline, status, size, address or answer; `status` and `text` say more."""

    def __init__(self, kind: str, status: int = 0, text: str = ""):
        super().__init__(text or f"{kind} {status or ''}".strip())
        self.kind, self.status, self.text = kind, status, text


@dataclass
class Answer:
    data: bytes
    address: str
    encoding: str = "utf-8"

    @property
    def text(self) -> str:
        try:
            return self.data.decode(self.encoding, "replace")
        except LookupError:
            return self.data.decode("utf-8", "replace")

    def json(self):
        try:
            return json.loads(self.data)
        except ValueError:
            raise NetError("answer") from None


class _Redirects(urllib.request.HTTPRedirectHandler):
    """A key or sign-in is meant for one server: it does not follow a redirect to another."""

    def redirect_request(self, request, *rest):
        fresh = super().redirect_request(request, *rest)
        if fresh and urlsplit(fresh.full_url)[:2] != urlsplit(request.full_url)[:2]:
            fresh.remove_header("Authorization")
        return fresh


_OPENER = urllib.request.build_opener(_Redirects)


def fetch(address: str, body=None, headers: dict | None = None, limit: int = 12_000_000, timeout: float = 25,
          method: str = "") -> Answer:
    """GET, or POST when there is a body. Only http and https are allowed."""
    if os.environ.get("SOFRA_OFFLINE"):
        raise NetError("offline")
    if not address.lower().startswith(("https://", "http://")) or not address.split("://", 1)[1].strip("/"):
        raise NetError("address")
    data = json.dumps(body).encode() if body is not None else None
    known = {"User-Agent": AGENT, "Accept": "*/*", **({"Content-Type": "application/json"} if data else {})}
    try:
        request = urllib.request.Request(address, data, {**known, **(headers or {})}, method=method or None)
        with _OPENER.open(request, timeout=timeout) as reply:
            content = reply.read(limit + 1)
            if len(content) > limit:
                raise NetError("size")
            return Answer(content, reply.geturl(), reply.headers.get_content_charset() or "utf-8")
    except urllib.error.HTTPError as problem:
        raise NetError("status", problem.code, problem.read(4000).decode("utf-8", "replace")) from None
    except (ValueError, http.client.InvalidURL):
        raise NetError("address") from None
    except (OSError, http.client.HTTPException):
        raise NetError("offline") from None
