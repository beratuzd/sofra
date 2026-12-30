"""The app's side of the community server."""
from __future__ import annotations

import base64
import ipaddress
import json
from urllib.parse import quote, urlencode, urlsplit

from . import net, share
from .model import Recipe

SHARED = ("name", "description", "ingredients", "directions", "servings", "prep", "cook", "difficulty", "source", "link",
          "facts")


class CommunityError(Exception):
    """`key` names a text in the table."""

    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


def address_of(text: str) -> str:
    """The server's address in one form. Passwords only travel over https, or inside the home network."""
    text = text.strip().rstrip("/")
    if "://" not in text:
        host = urlsplit(f"//{text}").hostname or ""
        text = f"{'http' if _is_home(host) else 'https'}://{text}"
    try:
        parts = urlsplit(text)
        host, _ = parts.hostname or "", parts.port
    except ValueError:
        raise CommunityError("com.address") from None
    if parts.scheme not in ("http", "https") or not host or parts.username or parts.query or parts.fragment:
        raise CommunityError("com.address")
    if parts.scheme == "http" and not _is_home(host):
        raise CommunityError("com.unsafe")
    return text


def _is_home(host: str) -> bool:
    if host == "localhost" or host.endswith(".local"):
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return address.is_loopback or address.is_private and not address.is_unspecified


def outgoing(recipe: Recipe, photo: bytes = b"") -> dict:
    """What others get to see: no notes, rating or categories."""
    values = {k: v for k, v in recipe.dump().items() if k in SHARED}
    return {**values, **({"photo": base64.b64encode(photo).decode("ascii")} if photo else {})}


def incoming(row: dict) -> Recipe:
    try:
        recipe = share.checked(row)
    except share.BadFile:
        raise CommunityError("net.answer") from None
    recipe.source = recipe.source or str(row.get("by") or "")
    return recipe


class Client:
    def __init__(self, address: str, token: str = ""):
        self.address, self.token = address_of(address), token

    def _ask(self, method: str, path: str, body: dict | None = None) -> dict:
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            data = net.fetch(f"{self.address}/api/{path}", body if method != "GET" else None, headers, method=method).json()
        except net.NetError as problem:
            if problem.kind != "status":
                raise CommunityError("com.offline" if problem.kind == "offline" else f"net.{problem.kind}") from None
            try:
                key = json.loads(problem.text)["error"]
            except (ValueError, KeyError, TypeError):
                key = ""
            raise CommunityError(f"com.no.{key}" if key in _REASONS else "com.offline") from None
        if not isinstance(data, dict):
            raise CommunityError("net.answer")
        return data

    def check(self) -> None:
        if self._ask("GET", "info").get("sofra") != 1:
            raise CommunityError("com.offline")

    def sign_in(self, name: str, password: str, fresh: bool = False) -> str:
        """Returns the name; the token is kept in `token`."""
        data = self._ask("POST", "join" if fresh else "enter", {"name": name, "password": password})
        self.token = str(data.get("token") or "")
        return str(data.get("name") or name)

    def sign_out(self) -> None:
        self._ask("POST", "leave", {})

    def recipes(self, words: str = "", page: int = 1) -> tuple[list[dict], bool]:
        data = self._ask("GET", "recipes?" + urlencode({"q": words, "page": page}))
        rows = data.get("recipes")
        rows = [{k: str(r.get(k) or "") for k in ("id", "name", "by", "photo", "at")} for r in rows if isinstance(r, dict)] \
            if isinstance(rows, list) else []
        return rows, bool(data.get("more"))

    def recipe(self, key: str) -> dict:
        data = self._ask("GET", f"recipes/{quote(key, safe='')}")
        rows = data.get("comments")
        data["comments"] = [{k: str(c.get(k) or "") for k in ("id", "by", "text", "photo", "at")} for c in rows
                            if isinstance(c, dict)] if isinstance(rows, list) else []
        for key_ in ("id", "by", "photo", "at"):
            data[key_] = str(data.get(key_) or "")
        return data

    def publish(self, recipe: Recipe, photo: bytes = b"") -> str:
        return str(self._ask("POST", "recipes", outgoing(recipe, photo)).get("id"))

    def comment(self, key: str, text: str, photo: bytes = b"") -> None:
        self._ask("POST", f"recipes/{quote(key, safe='')}/comments",
                  {"text": text, **({"photo": base64.b64encode(photo).decode("ascii")} if photo else {})})

    def delete(self, table: str, key: str) -> None:
        self._ask("DELETE", f"{table}/{quote(key, safe='')}", {})

    def report(self, table: str, key: str, reason: str) -> None:
        self._ask("POST", "reports", {"kind": table, "id": key, "reason": reason})

    def reports(self) -> list[dict]:
        rows = self._ask("GET", "reports").get("reports")
        return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []

    def photo(self, name: str) -> bytes:
        try:
            return net.fetch(f"{self.address}/photos/{quote(name, safe='')}").data if name else b""
        except net.NetError:
            return b""


_REASONS = {"name", "password", "taken", "wrong", "slow", "signin", "missing", "size", "photo", "long", "empty", "forbidden"}
