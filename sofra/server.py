"""The community server: people share recipes, comments and photos here. One person runs it for the others:

    python -m sofra.server --data ./topluluk

It listens on this computer only. --host 0.0.0.0 opens it to the home network. For the internet, put it behind a
reverse proxy that provides HTTPS and add --behind-proxy. Everything is kept in the data folder.

Set SOFRA_ADMIN to a long random text to get an admin key: signed in with it, any recipe or comment can be
deleted and the reports can be read.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

BODY = 6_000_000  # bytes in a request
PHOTO = 4_000_000  # bytes of a photo
PIXELS = 40_000_000
PAGE = 24
DAYS = 90  # how long a sign-in lasts
TEXTS = {"name": 120, "description": 500, "ingredients": 8000, "directions": 20000, "prep": 40, "cook": 40,
         "difficulty": 10, "source": 200, "link": 300}
COMMENT, REASON = 2000, 500
HOUR = 3600
_NAME = re.compile(r"[\w.-]{3,24}")
_PHOTO_NAME = re.compile(r"[0-9a-f]{24}\.jpg")


class Refused(Exception):
    """`key` is a short word that the app turns into a sentence in the user's language."""

    def __init__(self, status: int, key: str):
        super().__init__(key)
        self.status, self.key = status, key


class Limiter:
    """So many times within so many seconds."""

    def __init__(self, clock):
        self.clock, self.seen = clock, {}

    def check(self, key: tuple, most: int, seconds: float, count: bool = True) -> None:
        now, times = self.clock(), self.seen.setdefault(key, deque())
        while times and times[0] <= now - seconds:
            times.popleft()
        if len(times) >= most:
            raise Refused(429, "slow")
        if count:
            times.append(now)
        if len(self.seen) > 20000:
            self.seen = {k: v for k, v in self.seen.items() if v and v[-1] > now - HOUR}


def _scrypt(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32).hex()


def _text(value, most: int, needed: bool = False) -> str:
    text = value if isinstance(value, str) else ""
    text = "".join(c for c in text.replace("\r\n", "\n") if c in "\n\t" or c.isprintable()).strip()
    if len(text) > most:
        raise Refused(400, "long")
    if needed and not text:
        raise Refused(400, "empty")
    return text


class Site:
    """The data and the rules, without any HTTP."""

    def __init__(self, folder: str | Path, admin: str = "", clock=time.time):
        self.folder, self.admin, self.clock = Path(folder), admin, clock
        self.photos = self.folder / "photos"
        self.photos.mkdir(parents=True, exist_ok=True)
        self.file = self.folder / "community.json"
        self.lock = threading.RLock()
        self.limits = Limiter(clock)
        self.data = {"next": 1, "people": {}, "tokens": {}, "recipes": {}, "comments": {}, "reports": []}
        if self.file.exists():
            self.data |= json.loads(self.file.read_text("utf-8"))

    def _save(self) -> None:
        fresh = self.file.with_suffix(".new")
        fresh.write_text(json.dumps(self.data, ensure_ascii=False), "utf-8")
        os.replace(fresh, self.file)

    def _number(self) -> str:
        self.data["next"] += 1
        return str(self.data["next"] - 1)

    # people
    def join(self, name, password, address: str) -> dict:
        name, password = self._names(name, password)
        if not 8 <= len(password) <= 200:
            raise Refused(400, "password")
        with self.lock:
            self.limits.check(("join", address), 5, HOUR)
            if name.casefold() in self.data["people"]:
                raise Refused(409, "taken")
        salt = secrets.token_bytes(16)
        secret = _scrypt(password, salt)  # slow on purpose, so not while others wait
        with self.lock:
            if name.casefold() in self.data["people"]:
                raise Refused(409, "taken")
            self.data["people"][name.casefold()] = {"name": name, "salt": salt.hex(), "secret": secret}
            return self._welcome(name)

    @staticmethod
    def _names(name, password) -> tuple[str, str]:
        if not isinstance(name, str) or not isinstance(password, str) or not _NAME.fullmatch(name):
            raise Refused(400, "name")
        return name, password

    def enter(self, name, password, address: str) -> dict:
        name, password = self._names(name, password)
        with self.lock:
            self.limits.check(("wrong", address), 5, 300, count=False)
            self.limits.check(("wrong", name.casefold()), 50, HOUR, count=False)
            person = self.data["people"].get(name.casefold())
        # an unknown name takes just as long as a wrong password
        right = _scrypt(password[:200], bytes.fromhex(person["salt"]) if person else b"nobody")
        if not person or not hmac.compare_digest(right, person["secret"]):
            with self.lock:
                self.limits.check(("wrong", address), 5, 300)
                self.limits.check(("wrong", name.casefold()), 50, HOUR)
            raise Refused(403, "wrong")
        with self.lock:
            return self._welcome(person["name"])

    def _welcome(self, name: str) -> dict:
        token, now = secrets.token_urlsafe(32), self.clock()
        tokens = {k: v for k, v in self.data["tokens"].items() if v["until"] > now}
        tokens[self._hash(token)] = {"name": name, "until": now + DAYS * 86400}
        self.data["tokens"] = tokens
        self._save()
        return {"name": name, "token": token}

    @staticmethod
    def _hash(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def leave(self, token: str) -> None:
        with self.lock:
            if self.data["tokens"].pop(self._hash(token), None):
                self._save()

    def who(self, token: str) -> str:
        """The name behind a sign-in."""
        with self.lock:
            row = self.data["tokens"].get(self._hash(token)) if token else None
            if not row or row["until"] <= self.clock():
                raise Refused(401, "signin")
            return row["name"]

    def is_admin(self, token: str) -> bool:
        return bool(self.admin) and hmac.compare_digest(token.encode(), self.admin.encode())

    # recipes
    def recipes(self, words: str = "", page: int = 1) -> dict:
        from .core.text import fold
        wanted = fold(words[:200]).split()
        with self.lock:
            rows = [r for r in self.data["recipes"].values()
                    if all(w in fold(f"{r['name']} {r['by']} {r['ingredients']}") for w in wanted)]
            rows.sort(key=lambda r: -int(r["id"]))
            start = (max(1, page) - 1) * PAGE
            return {"recipes": [{k: r[k] for k in ("id", "name", "by", "at", "photo")} for r in rows[start:start + PAGE]],
                    "more": len(rows) > start + PAGE}

    def recipe(self, key: str) -> dict:
        with self.lock:
            row = self._row("recipes", key)
            return {**row, "comments": sorted((c for c in self.data["comments"].values() if c["recipe"] == key),
                                              key=lambda c: int(c["id"]))}

    def _row(self, table: str, key: str) -> dict:
        try:
            return self.data[table][key]
        except KeyError:
            raise Refused(404, "missing") from None

    def _may_post(self, name: str) -> None:
        with self.lock:
            self.limits.check(("post", name), 30, HOUR)

    def publish(self, name: str, values: dict) -> dict:
        self._may_post(name)
        row = {key: _text(values.get(key), most, key == "name") for key, most in TEXTS.items()}
        if not row["ingredients"] and not row["directions"]:
            raise Refused(400, "empty")
        if row["link"] and not row["link"].startswith(("https://", "http://")):
            row["link"] = ""
        people = values.get("servings")
        row["servings"] = max(1, min(200, people)) if type(people) is int else 4
        facts = values.get("facts")
        fine = isinstance(facts, list) and len(facts) == 4 and all(type(v) in (int, float) and 0 <= v < 1e5 for v in facts)
        row["facts"] = facts if fine else []
        photo = self._keep_photo(values.get("photo"))
        with self.lock:
            key = self._number()
            self.data["recipes"][key] = {**row, "id": key, "by": name, "at": int(self.clock()), "photo": photo}
            self._save()
            return {"id": key}

    def comment(self, name: str, recipe: str, values: dict) -> dict:
        self._may_post(name)
        text = _text(values.get("text"), COMMENT, True)
        with self.lock:
            self._row("recipes", recipe)
        photo = self._keep_photo(values.get("photo"))
        with self.lock:
            self._row("recipes", recipe)
            key = self._number()
            self.data["comments"][key] = {"id": key, "recipe": recipe, "by": name, "at": int(self.clock()), "text": text,
                                          "photo": photo}
            self._save()
            return {"id": key}

    def delete(self, table: str, key: str, name: str = "", admin: bool = False) -> None:
        with self.lock:
            row = self._row(table, key)
            if not admin and row["by"] != name:
                raise Refused(403, "forbidden")
            gone = [self.data[table].pop(key)]
            if table == "recipes":
                for comment in [c for c in self.data["comments"].values() if c["recipe"] == key]:
                    gone.append(self.data["comments"].pop(comment["id"]))
            self._save()
        for row in gone:
            if row["photo"]:
                (self.photos / row["photo"]).unlink(missing_ok=True)

    def report(self, name: str, values: dict) -> None:
        with self.lock:
            self.limits.check(("report", name), 20, HOUR)
            table = "comments" if values.get("kind") == "comments" else "recipes"
            row = self._row(table, str(values.get("id")))
            self.data["reports"] = [*self.data["reports"], {
                "kind": table, "id": row["id"], "by": name, "about": row["by"], "at": int(self.clock()),
                "text": (row.get("text") or row.get("name"))[:200], "reason": _text(values.get("reason"), REASON)}][-1000:]
            self._save()

    # photos
    def _keep_photo(self, value) -> str:
        """Drawn again from its pixels: hidden details such as the place are gone, and so is anything that is no picture."""
        if not value:
            return ""
        from PIL import Image, ImageOps
        try:
            data = base64.b64decode(value, validate=True)
            if len(data) > PHOTO:
                raise Refused(413, "size")
            with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as image:
                if image.width * image.height > PIXELS:
                    raise Refused(413, "size")
                image = ImageOps.exif_transpose(image).convert("RGB")
                image.thumbnail((1400, 1400))
                name = secrets.token_hex(12) + ".jpg"
                image.save(self.photos / name, "JPEG", quality=85)
                return name
        except Refused:
            raise
        except (TypeError, binascii.Error, OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            raise Refused(400, "photo") from None

    def photo(self, name: str) -> bytes:
        try:
            return (self.photos / name).read_bytes() if _PHOTO_NAME.fullmatch(name) else b""
        except OSError:
            return b""


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version, timeout = "Sofra", "", 30
    site: Site
    behind_proxy = False

    def _send(self, status: int, body: bytes, kind: str = "application/json", keep: str = "no-store") -> None:
        self.send_response(status)
        for key, value in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", keep),
                           ("X-Content-Type-Options", "nosniff"), ("Content-Security-Policy", "default-src 'none'")):
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    @property
    def address(self) -> str:
        """Who is asking. The last entry is the one our own proxy wrote; earlier ones can be made up."""
        if self.behind_proxy:
            return (self.headers.get("X-Forwarded-For") or "?").split(",")[-1].strip()
        return self.client_address[0]

    def _values(self) -> dict:
        size = self.headers.get("Content-Length") or "0"
        if not size.isdecimal() or int(size) > BODY:
            self.close_connection = True
            raise Refused(413, "size")
        try:
            values = json.loads(self.rfile.read(int(size)) or b"{}")
        except (ValueError, RecursionError):
            values = None
        if not isinstance(values, dict):
            raise Refused(400, "empty")
        return values

    def _go(self) -> None:
        try:
            answer = self._answer()
            if isinstance(answer, bytes):
                if not answer:
                    raise Refused(404, "missing")
                self._send(200, answer, "image/jpeg", "public, max-age=86400")
            else:
                self._send(200, json.dumps(answer if answer is not None else {}, ensure_ascii=False).encode())
        except Refused as problem:
            self._send(problem.status, json.dumps({"error": problem.key}).encode())
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            self.close_connection = True

    do_GET = do_HEAD = do_POST = do_DELETE = _go

    def _answer(self):
        site, method = self.site, "GET" if self.command == "HEAD" else self.command
        values = self._values() if method != "GET" else {}  # always read, or the connection gets out of step
        address = urlsplit(self.path)
        parts = [p for p in address.path.split("/") if p]
        kind, _, token = (self.headers.get("Authorization") or "").partition(" ")
        token = token.strip() if kind == "Bearer" else ""
        match (method, *parts):
            case ("GET", "photos", name):
                return site.photo(name)
            case ("GET", "api", "info"):
                return {"sofra": 1}
            case ("POST", "api", "join"):
                return site.join(values.get("name"), values.get("password"), self.address)
            case ("POST", "api", "enter"):
                return site.enter(values.get("name"), values.get("password"), self.address)
            case ("POST", "api", "leave"):
                return site.leave(token)
            case ("GET", "api", "recipes"):
                query = parse_qs(address.query)
                page = query.get("page", ["1"])[0]
                return site.recipes(query.get("q", [""])[0], int(page) if page.isdecimal() and len(page) < 7 else 1)
            case ("GET", "api", "recipes", key):
                return site.recipe(key)
            case ("POST", "api", "recipes"):
                return site.publish(site.who(token), values)
            case ("POST", "api", "recipes", key, "comments"):
                return site.comment(site.who(token), key, values)
            case ("DELETE", "api", ("recipes" | "comments") as table, key):
                admin = site.is_admin(token)
                return site.delete(table, key, "" if admin else site.who(token), admin)
            case ("POST", "api", "reports"):
                return site.report(site.who(token), values)
            case ("GET", "api", "reports"):
                if not site.is_admin(token):
                    raise Refused(403, "forbidden")
                with site.lock:
                    return {"reports": site.data["reports"]}
        raise Refused(404, "missing")

    def log_message(self, *_args) -> None:
        pass  # nothing about visitors is written down


def make(folder: str | Path, host: str = "127.0.0.1", port: int = 8765, admin: str = "", behind_proxy: bool = False,
         clock=time.time) -> ThreadingHTTPServer:
    kind = type("SiteHandler", (Handler,), {"site": Site(folder, admin, clock), "behind_proxy": behind_proxy})
    server = ThreadingHTTPServer((host, port), kind)
    server.daemon_threads = True
    return server


def main() -> None:
    options = argparse.ArgumentParser(prog="python -m sofra.server", description=__doc__,
                                      formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--data", default="./topluluk", help="folder for recipes, accounts and photos")
    options.add_argument("--host", default="127.0.0.1")
    options.add_argument("--port", type=int, default=8765)
    options.add_argument("--behind-proxy", action="store_true", help="an HTTPS proxy of yours stands in front")
    chosen = options.parse_args()
    server = make(chosen.data, chosen.host, chosen.port, os.environ.get("SOFRA_ADMIN", ""), chosen.behind_proxy)
    where = chosen.host
    if where == "0.0.0.0":
        from .core.phonelink import own_address
        where = own_address()
    print(f"Sofra: http://{where}:{server.server_port}  (Ctrl+C)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
