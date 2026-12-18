import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, date, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, unquote
from auth import AuthMixin, init_auth, normalize_phone
from profiles import init_profiles, load_profile, save_profile, format_address
from support import hotline, init_support, ticket_data, create_ticket, save_reply

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get("DATABASE_PATH", str(ROOT / "data" / "orders.db")))
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "freshclean-local")
TZ = timezone(timedelta(hours=3))
CATALOG = [
    {"id": "coat", "name": "Пальто", "price": 1600},
    {"id": "jacket", "name": "Куртки", "price": 1200},
    {"id": "dress", "name": "Платья", "price": 1400},
    {"id": "suit", "name": "Костюмы", "price": 1800},
    {"id": "shoes", "name": "Обувь", "price": 1100},
    {"id": "linen", "name": "Текстиль", "price": 900},
]
STATUSES = ["Принят", "Курьер назначен", "В чистке", "Готов к доставке", "Доставлен"]
SLOTS = ["09:00–12:00", "12:00–15:00", "15:00–18:00", "18:00–21:00"]
RETURN_TIMES = [f"{hour:02d}:00" for hour in range(9, 21)]
MIN_CLEANING_DAYS = 2
MAX_RETURN_DAYS = 30


def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS orders (
            code TEXT PRIMARY KEY, created TEXT NOT NULL, name TEXT NOT NULL,
            phone TEXT NOT NULL, address TEXT NOT NULL, pickup_date TEXT NOT NULL,
            slot TEXT NOT NULL, items TEXT NOT NULL, total INTEGER NOT NULL,
            status INTEGER NOT NULL DEFAULT 0)""")
        columns = {row["name"] for row in db.execute("PRAGMA table_info(orders)")}
        if "user_phone" not in columns:
            db.execute("ALTER TABLE orders ADD COLUMN user_phone TEXT")
            for row in db.execute("SELECT code, phone FROM orders").fetchall():
                try:
                    phone = normalize_phone(row["phone"])
                except ValueError:
                    continue
                db.execute("UPDATE orders SET user_phone=? WHERE code=?", (phone, row["code"]))
        if "return_date" not in columns:
            db.execute("ALTER TABLE orders ADD COLUMN return_date TEXT")
        if "return_time" not in columns:
            db.execute("ALTER TABLE orders ADD COLUMN return_time TEXT")
        db.execute("CREATE INDEX IF NOT EXISTS orders_user ON orders(user_phone)")
        init_auth(db)
        init_profiles(db)
        init_support(db)


def serialize(row, private=False):
    data = {"code": row["code"], "created": row["created"],
            "pickup_date": row["pickup_date"], "slot": row["slot"],
            "return_date": row["return_date"], "return_time": row["return_time"],
            "items": json.loads(row["items"]), "total": row["total"],
            "status": STATUSES[row["status"]], "status_index": row["status"]}
    if private:
        data.update(name=row["name"], phone=row["phone"], address=row["address"])
    return data


class Handler(AuthMixin, BaseHTTPRequestHandler):
    db = staticmethod(connect)

    def send_json(self, status, data, headers=None):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        supplied = self.headers.get("X-Admin-Password", "")
        return hmac.compare_digest(supplied.encode(), ADMIN_PASSWORD.encode())

    def read_json(self):
        size = int(self.headers.get("Content-Length", "0"))
        if size < 1 or size > 20000:
            raise ValueError("Некорректный размер запроса")
        data = json.loads(self.rfile.read(size))
        if not isinstance(data, dict):
            raise ValueError("Некорректный запрос")
        return data

    def do_GET(self):
        path = urlparse(self.path).path
        if self.auth_get(path):
            return
        if path == "/api/contact":
            return self.send_json(200, hotline())
        if path.startswith("/api/support/"):
            code = unquote(path.rsplit("/", 1)[-1]).upper()
            with connect() as db:
                row = db.execute("SELECT * FROM support_tickets WHERE code=?", (code,)).fetchone()
            return self.send_json(200, ticket_data(row)) if row else self.send_json(404, {"error": "Вопрос не найден"})
        if path == "/api/admin/tickets":
            if not self.authorized():
                return self.send_json(401, {"error": "Неверный пароль"})
            with connect() as db:
                rows = db.execute("SELECT * FROM support_tickets ORDER BY created DESC").fetchall()
            return self.send_json(200, {"tickets": [ticket_data(row) for row in rows]})
        if path == "/api/profile":
            phone = self.session_phone()
            if not phone:
                return self.send_json(401, {"error": "Войдите в аккаунт"})
            with connect() as db:
                profile = load_profile(db, phone)
            return self.send_json(200, profile)
        if path == "/api/my/orders":
            phone = self.session_phone()
            if not phone:
                return self.send_json(401, {"error": "Войдите в аккаунт"})
            with connect() as db:
                rows = db.execute("SELECT * FROM orders WHERE user_phone=? ORDER BY created DESC", (phone,)).fetchall()
            return self.send_json(200, {"orders": [serialize(row) for row in rows]})
        if path == "/api/catalog":
            return self.send_json(200, {"items": CATALOG, "slots": SLOTS,
                "return_times": RETURN_TIMES, "min_cleaning_days": MIN_CLEANING_DAYS,
                "max_return_days": MAX_RETURN_DAYS,
                "today": datetime.now(TZ).date().isoformat()})
        if path.startswith("/api/orders/"):
            code = unquote(path.rsplit("/", 1)[-1]).upper()
            phone = self.session_phone()
            if not phone:
                return self.send_json(401, {"error": "Войдите в аккаунт"})
            with connect() as db:
                row = db.execute("SELECT * FROM orders WHERE code = ? AND user_phone = ?", (code, phone)).fetchone()
            if not row:
                return self.send_json(404, {"error": "Заказ не найден"})
            result = serialize(row)
            result["address"] = row["address"]
            return self.send_json(200, result)
        if path == "/api/admin/orders":
            if not self.authorized():
                return self.send_json(401, {"error": "Неверный пароль"})
            with connect() as db:
                rows = db.execute("SELECT * FROM orders ORDER BY created DESC").fetchall()
            return self.send_json(200, {"orders": [serialize(r, True) for r in rows]})
        if path.startswith("/api/"):
            return self.send_json(404, {"error": "Не найдено"})
        relative = "index.html" if path == "/" else "admin.html" if path == "/admin" else unquote(path.lstrip("/"))
        target = (ROOT / "static" / relative).resolve()
        if not target.is_relative_to(ROOT / "static") or not target.is_file():
            return self.send_error(404)
        import mimetypes
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", (mimetypes.guess_type(target.name)[0] or "application/octet-stream") + ("; charset=utf-8" if target.suffix in [".html", ".css", ".js", ".svg"] else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        path = urlparse(self.path).path
        if not self.same_origin():
            return self.send_json(403, {"error": "Недопустимый запрос"})
        if path == "/api/support":
            try:
                data = self.read_json()
                with connect() as db:
                    code = create_ticket(db, data.get("question"), self.client_address[0])
                return self.send_json(201, {"code": code})
            except (ValueError, TypeError) as exc:
                return self.send_json(400, {"error": str(exc)})
        if self.auth_post(path):
            return
        if path != "/api/orders":
            return self.send_json(404, {"error": "Не найдено"})
        phone = self.session_phone()
        if not phone:
            return self.send_json(401, {"error": "Войдите в аккаунт"})
        try:
            data = self.read_json()
            with connect() as db:
                profile = load_profile(db, phone)
            if not profile["complete"]:
                return self.send_json(409, {"error": "Заполните профиль"})
            address_id = data.get("address_id")
            chosen = next((a for a in profile["addresses"] if a["id"] == address_id), None)
            if not chosen:
                raise ValueError("Выберите сохранённый адрес")
            name = profile["name"]
            address = format_address(chosen)
            pickup = date.fromisoformat(str(data.get("pickup_date", "")))
            slot = data.get("slot")
            today = datetime.now(TZ).date()
            if not today <= pickup <= today + timedelta(days=30) or slot not in SLOTS:
                raise ValueError("Выберите доступную дату и время")
            try:
                return_date = date.fromisoformat(str(data.get("return_date", "")))
            except ValueError:
                raise ValueError("Выберите дату обратной доставки")
            return_time = data.get("return_time")
            if not pickup + timedelta(days=MIN_CLEANING_DAYS) <= return_date <= pickup + timedelta(days=MAX_RETURN_DAYS):
                raise ValueError(f"Выберите день возврата через {MIN_CLEANING_DAYS}–{MAX_RETURN_DAYS} дней после забора")
            if return_time not in RETURN_TIMES:
                raise ValueError("Выберите время обратной доставки")
            raw = data.get("items")
            if not isinstance(raw, dict):
                raise ValueError("Выберите вещи")
            prices = {i["id"]: i for i in CATALOG}
            items = []
            for key, qty in raw.items():
                if key not in prices or type(qty) is not int or not 1 <= qty <= 20:
                    raise ValueError("Некорректное количество вещей")
                items.append({**prices[key], "qty": qty})
            if not items:
                raise ValueError("Выберите хотя бы одну вещь")
            total = sum(i["price"] * i["qty"] for i in items)
            code = secrets.token_hex(8).upper()
            with connect() as db:
                db.execute("""INSERT INTO orders
                    (code, created, name, phone, address, pickup_date, slot, items, total, status, user_phone, return_date, return_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (code, datetime.now(TZ).isoformat(), name, phone, address,
                     pickup.isoformat(), slot, json.dumps(items, ensure_ascii=False), total, 0, phone,
                     return_date.isoformat(), return_time))
            return self.send_json(201, {"code": code, "total": total})
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            return self.send_json(400, {"error": str(exc) or "Некорректные данные"})

    def do_PUT(self):
        if not self.same_origin():
            return self.send_json(403, {"error": "Недопустимый запрос"})
        if urlparse(self.path).path != "/api/profile":
            return self.send_json(404, {"error": "Не найдено"})
        phone = self.session_phone()
        if not phone:
            return self.send_json(401, {"error": "Войдите в аккаунт"})
        try:
            data = self.read_json()
            with connect() as db:
                profile = save_profile(db, phone, data)
            return self.send_json(200, profile)
        except (ValueError, TypeError) as exc:
            return self.send_json(400, {"error": str(exc)})

    def do_PATCH(self):
        if not self.same_origin():
            return self.send_json(403, {"error": "Недопустимый запрос"})
        path = urlparse(self.path).path
        if path.startswith("/api/admin/tickets/"):
            if not self.authorized():
                return self.send_json(401, {"error": "Неверный пароль"})
            try:
                data = self.read_json()
                with connect() as db:
                    changed = save_reply(db, path.rsplit("/", 1)[-1], data.get("reply"))
                return self.send_json(200, {"saved": True}) if changed else self.send_json(404, {"error": "Вопрос не найден"})
            except (ValueError, TypeError) as exc:
                return self.send_json(400, {"error": str(exc)})
        if not path.startswith("/api/admin/orders/"):
            return self.send_json(404, {"error": "Не найдено"})
        if not self.authorized():
            return self.send_json(401, {"error": "Неверный пароль"})
        try:
            status = self.read_json().get("status")
            if type(status) is not int or not 0 <= status < len(STATUSES):
                raise ValueError("Некорректный статус")
            code = path.rsplit("/", 1)[-1]
            with connect() as db:
                result = db.execute("UPDATE orders SET status = ? WHERE code = ?", (status, code))
                if not result.rowcount:
                    return self.send_json(404, {"error": "Заказ не найден"})
            return self.send_json(200, {"status": STATUSES[status]})
        except (ValueError, TypeError) as exc:
            return self.send_json(400, {"error": str(exc)})

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    init_db()
    ThreadingHTTPServer((os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
