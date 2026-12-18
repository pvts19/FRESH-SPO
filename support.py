"""Local support inbox and configurable hotline."""
import hashlib
import hmac
import os
import secrets
import time
from auth import normalize_phone

SECRET = secrets.token_bytes(32)


def hotline():
    raw = os.environ.get("HOTLINE_PHONE", "").strip()
    if raw:
        try:
            phone = normalize_phone(raw)
            return {"display": raw, "tel": phone, "demo": False}
        except ValueError:
            pass
    return {"display": "+7 (800) 000-00-00", "tel": None, "demo": True}


def init_support(db):
    db.execute("""CREATE TABLE IF NOT EXISTS support_tickets (
        code TEXT PRIMARY KEY, created INTEGER NOT NULL, question TEXT NOT NULL,
        reply TEXT NOT NULL DEFAULT '', ip_hash TEXT NOT NULL)""")
    db.execute("CREATE INDEX IF NOT EXISTS support_ip_time ON support_tickets(ip_hash, created)")


def ticket_data(row):
    return {"code": row["code"], "created": row["created"],
            "question": row["question"], "reply": row["reply"]}


def create_ticket(db, question, ip):
    if not isinstance(question, str) or not 5 <= len(question.strip()) <= 1000:
        raise ValueError("Введите вопрос от 5 до 1000 символов")
    now = int(time.time())
    ip_hash = hmac.new(SECRET, ip.encode(), hashlib.sha256).hexdigest()
    db.execute("BEGIN IMMEDIATE")
    db.execute("UPDATE support_tickets SET ip_hash='' WHERE created<=? AND ip_hash<>''", (now - 3600,))
    count = db.execute("SELECT COUNT(*) FROM support_tickets WHERE ip_hash=? AND created>?",
                       (ip_hash, now - 3600)).fetchone()[0]
    if count >= 10:
        raise ValueError("Слишком много вопросов. Попробуйте позже.")
    code = secrets.token_hex(16).upper()
    db.execute("INSERT INTO support_tickets(code,created,question,ip_hash) VALUES(?,?,?,?)",
               (code, now, question.strip(), ip_hash))
    return code


def save_reply(db, code, reply):
    if not isinstance(reply, str) or not 1 <= len(reply.strip()) <= 1000:
        raise ValueError("Введите ответ до 1000 символов")
    return db.execute("UPDATE support_tickets SET reply=? WHERE code=?", (reply.strip(), code)).rowcount
