"""Independent local-only fictional equipment API. Standard library only.

Scope is a DEMONSTRATION label, not authentication. No production data.
"""
import argparse
from contextlib import closing
import datetime as dt
import json
import math
from pathlib import Path
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs

ASSETS = {"north": {"N-101"}, "south": {"S-201"}}
FIELDS = {"asset", "observed_at", "value", "unit"}
UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z")
MAX_BODY = 4096
STATIC = {"/": ("ui.html", "text/html"), "/ui.js": ("ui.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}

class Invalid(ValueError):
    pass

def init(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS readings (
            scope TEXT NOT NULL CHECK(scope IN ('north','south')),
            asset TEXT NOT NULL,
            observed_at TEXT NOT NULL,
            value REAL NOT NULL CHECK(value >= -50 AND value <= 200),
            unit TEXT NOT NULL CHECK(unit = 'degC'),
            UNIQUE(scope, asset, observed_at)
        )""")

def allowed(scope, asset):
    return scope in ASSETS and isinstance(asset, str) and asset in ASSETS[scope]

def validate(entry):
    if not isinstance(entry, dict) or set(entry) != FIELDS:
        raise Invalid("expected asset, observed_at, value and unit")
    if not isinstance(entry["asset"], str):
        raise Invalid("asset must be text")
    stamp = entry["observed_at"]
    if not isinstance(stamp, str) or not UTC.fullmatch(stamp):
        raise Invalid("observed_at must be a UTC timestamp ending in Z")
    try:
        dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as exc:
        raise Invalid("invalid UTC timestamp") from exc
    value = entry["value"]
    if type(value) not in (int, float):
        raise Invalid("value must be a finite example temperature")
    # Range first prevents overflow from extremely large JSON integers.
    if not -50 <= value <= 200 or not math.isfinite(value):
        raise Invalid("value outside fictional example range")
    if entry["unit"] != "degC":
        raise Invalid("expected degC")
    return (entry["asset"], stamp, float(value), entry["unit"])

def strict_json(raw):
    def pairs(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise Invalid("duplicate JSON field")
            obj[key] = value
        return obj
    def nonfinite(_):
        raise Invalid("nonfinite JSON number")
    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError, ValueError) as exc:
        raise Invalid("invalid JSON") from exc

def insert(path, scope, record):
    asset, stamp, value, unit = validate(record)
    if not allowed(scope, asset):
        raise PermissionError("example scope mismatch")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("INSERT INTO readings VALUES(?,?,?,?,?)", (scope, asset, stamp, value, unit))

def list_rows(path, scope, asset):
    if not allowed(scope, asset):
        raise PermissionError("example scope mismatch")
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(
            "SELECT asset, observed_at, value, unit FROM readings WHERE scope=? AND asset=? ORDER BY observed_at",
            (scope, asset))]

def summary(rows):
    if not rows:
        return {"count": 0, "mean": None, "min": None, "max": None, "unit": "degC"}
    values = [r["value"] for r in rows]
    return {"count": len(values), "mean": round(math.fsum(values)/len(values), 3),
            "min": min(values), "max": max(values), "unit": "degC"}

def seed(path):
    for scope, asset, values in (("north", "N-101", [25.1, 27.2, 26.4]),
                                 ("south", "S-201", [19.8, 20.6, 21.0])):
        for hour, value in enumerate(values, 8):
            insert(path, scope, {"asset": asset, "observed_at": f"2026-01-01T{hour:02d}:00:00Z",
                                 "value": value, "unit": "degC"})

def dispatch(path, method, target, scope="", raw=b"", content_type=""):
    """Return (status, JSON payload). Scope simulation only, not authentication."""
    try:
        url = urlsplit(target)
        if url.scheme or url.netloc or url.fragment:
            return 400, {"error": "invalid target"}
        if method == "GET" and url.path == "/health" and not url.query:
            return 200, {"status": "example service", "fictional": True}
        if url.path not in {"/api/readings", "/api/summary"}:
            return 404, {"error": "unknown example route"}
        if scope not in ASSETS:
            return 403, {"error": "example scope required"}
        if method == "GET":
            params = parse_qs(url.query, keep_blank_values=True)
            if set(params) != {"asset"} or len(params["asset"]) != 1:
                return 400, {"error": "one asset query is required"}
            rows = list_rows(path, scope, params["asset"][0])
            return 200, {"fictional": True, "readings": rows} if url.path == "/api/readings" else {"fictional": True, **summary(rows)}
        if method == "POST" and url.path == "/api/readings":
            if url.query:
                return 400, {"error": "unexpected query"}
            if len(raw) > MAX_BODY:
                return 413, {"error": "request too large"}
            if content_type.split(";")[0].strip().lower() != "application/json":
                return 415, {"error": "expected JSON"}
            obj = strict_json(raw)
            insert(path, scope, obj)
            return 201, {"status": "created", "fictional": True}
        return 405, {"error": "method not supported"}
    except (Invalid, ValueError):
        return 400, {"error": "invalid example input"}
    except PermissionError:
        return 403, {"error": "example scope mismatch"}
    except sqlite3.IntegrityError:
        return 409, {"error": "duplicate or constrained reading"}
    except sqlite3.Error:
        return 503, {"error": "example storage unavailable"}

def handler_for(db):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            # Avoid logging payloads or query values.
            return
        def send_bytes(self, status, body, mime):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)
        def handle_api(self):
            raw = b""
            if self.command == "POST":
                try:
                    length = int(self.headers.get("Content-Length", ""))
                    if length < 0:
                        raise ValueError
                except ValueError:
                    return self.send_bytes(400, b'{"error":"invalid length"}', "application/json")
                if length > MAX_BODY:
                    return self.send_bytes(413, b'{"error":"request too large"}', "application/json")
                raw = self.rfile.read(length)
            status, out = dispatch(db, self.command, self.path,
                                   self.headers.get("X-Example-Scope", ""), raw,
                                   self.headers.get("Content-Type", ""))
            self.send_bytes(status, json.dumps(out, allow_nan=False).encode(), "application/json")
        def do_GET(self):
            if self.path in STATIC:
                file, mime = STATIC[self.path]
                return self.send_bytes(200, (Path(__file__).resolve().parent/file).read_bytes(), mime+"; charset=utf-8")
            self.handle_api()
        def do_POST(self):
            self.handle_api()
    return Handler

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="dedicated example SQLite file")
    parser.add_argument("--port", type=int, default=5535)
    parser.add_argument("--seed", action="store_true", help="add fictional records to a new file only")
    args = parser.parse_args()
    if args.seed and args.db.exists():
        parser.error("--seed requires a new database path")
    init(args.db)
    if args.seed:
        seed(args.db)
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(args.db)) as server:
        print(f"Fictional example only: http://127.0.0.1:{args.port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
