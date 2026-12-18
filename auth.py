"""Password authentication and server-side sessions."""
import hashlib
import hmac
import re
import secrets
import time
from http.cookies import SimpleCookie, CookieError
from urllib.parse import urlparse
import os

SECURE_COOKIE = os.environ.get("COOKIE_SECURE", "0") == "1"
SESSION_TTL = 30 * 24 * 3600


def normalize_phone(value):
    if not isinstance(value, str) or not re.fullmatch(r"[+0-9 ()-]{10,30}", value):
        raise ValueError("Введите номер в формате +7 999 123-45-67")
    digits = re.sub(r"[^0-9]", "", value)
    if len(digits) == 10:
        digits = "7" + digits
    elif len(digits) == 11 and digits[0] == "8":
        digits = "7" + digits[1:]
    if len(digits) != 11 or digits[0] != "7":
        raise ValueError("Введите номер в формате +7 999 123-45-67")
    return "+" + digits


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def password_hash(password, salt=None):
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        raise ValueError("Пароль должен содержать от 8 до 128 символов")
    salt = salt or secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=32)
    return salt.hex() + ":" + key.hex()


def check_password(password, stored):
    try:
        salt, _ = stored.split(":", 1)
        return hmac.compare_digest(password_hash(password, bytes.fromhex(salt)), stored)
    except (ValueError, TypeError):
        return False


def init_auth(db):
    db.execute("""CREATE TABLE IF NOT EXISTS sessions (
        token_hash TEXT PRIMARY KEY, phone TEXT NOT NULL, expires INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS credentials (
        phone TEXT PRIMARY KEY, password_hash TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS auth_attempts (
        phone TEXT NOT NULL, ip TEXT NOT NULL, created INTEGER NOT NULL)""")
    db.execute("CREATE INDEX IF NOT EXISTS auth_attempt_phone ON auth_attempts(phone, created)")
    db.execute("CREATE INDEX IF NOT EXISTS auth_attempt_ip ON auth_attempts(ip, created)")


def session_cookie(token, max_age):
    cookie = SimpleCookie()
    cookie["freshclean_session"] = token
    item = cookie["freshclean_session"]
    item["path"] = "/"
    item["httponly"] = True
    item["samesite"] = "Lax"
    item["max-age"] = max_age
    if SECURE_COOKIE:
        item["secure"] = True
    return item.OutputString()


def cookie_token(headers):
    try:
        cookie = SimpleCookie(headers.get("Cookie", ""))
        return cookie["freshclean_session"].value if "freshclean_session" in cookie else ""
    except CookieError:
        return ""


def new_session(db, phone):
    token = secrets.token_hex(32)
    now = int(time.time())
    db.execute("DELETE FROM sessions WHERE expires<=?", (now,))
    db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (digest(token), phone, now + SESSION_TTL))
    return token


class AuthMixin:
    def session_phone(self):
        token = cookie_token(self.headers)
        if not re.fullmatch(r"[0-9a-f]{64}", token):
            return None
        with self.db() as db:
            row = db.execute("SELECT phone FROM sessions WHERE token_hash=? AND expires>?",
                             (digest(token), int(time.time()))).fetchone()
        return row["phone"] if row else None

    def auth_get(self, path):
        if path != "/api/auth/me":
            return False
        phone = self.session_phone()
        with self.db() as db:
            has_password = bool(phone and db.execute("SELECT 1 FROM credentials WHERE phone=?", (phone,)).fetchone())
        self.send_json(200, {"phone": phone, "authenticated": bool(phone),
                             "needs_password": bool(phone and not has_password)})
        return True

    def auth_post(self, path):
        if path not in ("/api/auth/register", "/api/auth/login", "/api/auth/password", "/api/auth/logout"):
            return False
        try:
            data = self.read_json()
            if path == "/api/auth/logout":
                token = cookie_token(self.headers)
                with self.db() as db:
                    db.execute("DELETE FROM sessions WHERE token_hash=?", (digest(token),))
                self.send_json(200, {"authenticated": False}, {"Set-Cookie": session_cookie("", 0)})
                return True
            if path == "/api/auth/password":
                phone = self.session_phone()
                if not phone:
                    self.send_json(401, {"error": "Войдите в аккаунт"})
                    return True
                hashed = password_hash(data.get("password"))
                with self.db() as db:
                    db.execute("BEGIN IMMEDIATE")
                    if db.execute("SELECT 1 FROM credentials WHERE phone=?", (phone,)).fetchone():
                        raise ValueError("Пароль уже установлен")
                    db.execute("INSERT INTO credentials VALUES (?, ?)", (phone, hashed))
                self.send_json(200, {"phone": phone, "needs_password": False})
                return True
            phone = normalize_phone(data.get("phone"))
            password = data.get("password")
            if not isinstance(password, str) or not 8 <= len(password) <= 128:
                raise ValueError("Пароль должен содержать от 8 до 128 символов")
            now, ip = int(time.time()), self.client_address[0]
            with self.db() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("DELETE FROM auth_attempts WHERE created<?", (now - 900,))
                count = db.execute("SELECT COUNT(*) FROM auth_attempts WHERE phone=?", (phone,)).fetchone()[0]
                ip_count = db.execute("SELECT COUNT(*) FROM auth_attempts WHERE ip=?", (ip,)).fetchone()[0]
                if count >= 10 or ip_count >= 50:
                    self.send_json(429, {"error": "Слишком много попыток. Попробуйте позже."})
                    return True
                db.execute("INSERT INTO auth_attempts VALUES (?, ?, ?)", (phone, ip, now))
            if path == "/api/auth/register":
                hashed = password_hash(password)
                with self.db() as db:
                    db.execute("BEGIN IMMEDIATE")
                    # Legacy SMS accounts cannot be claimed by an unverified registration.
                    occupied = any(db.execute(query, (phone,)).fetchone() for query in (
                        "SELECT 1 FROM credentials WHERE phone=?",
                        "SELECT 1 FROM profiles WHERE phone=?",
                        "SELECT 1 FROM orders WHERE user_phone=?",
                        "SELECT 1 FROM sessions WHERE phone=?"))
                    if occupied:
                        self.send_json(409, {"error": "Этот номер уже используется. Войдите в существующий аккаунт."})
                        return True
                    db.execute("INSERT INTO credentials VALUES (?, ?)", (phone, hashed))
                    token = new_session(db, phone)
            else:
                with self.db() as db:
                    row = db.execute("SELECT password_hash FROM credentials WHERE phone=?", (phone,)).fetchone()
                if not row or not check_password(password, row["password_hash"]):
                    self.send_json(401, {"error": "Неверный номер или пароль"})
                    return True
                with self.db() as db:
                    token = new_session(db, phone)
                    db.execute("DELETE FROM auth_attempts WHERE phone=?", (phone,))
            self.send_json(200, {"phone": phone, "authenticated": True, "needs_password": False},
                           {"Set-Cookie": session_cookie(token, SESSION_TTL)})
        except (ValueError, TypeError) as exc:
            self.send_json(400, {"error": str(exc)})
        return True

    def same_origin(self):
        if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlparse(origin)
            if parsed.scheme not in ("http", "https") or parsed.netloc.lower() != self.headers.get("Host", "").lower():
                return False
        return self.headers.get("Sec-Fetch-Site", "same-origin") in ("same-origin", "none")
