"""Customer profiles and saved delivery addresses."""
import json
import re
import secrets

ADDRESS_FIELDS = {
    "label": 40, "line": 180, "apartment": 30, "entrance": 20,
    "floor": 20, "intercom": 30, "notes": 300
}


def init_profiles(db):
    db.execute("""CREATE TABLE IF NOT EXISTS profiles (
        phone TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
        addresses TEXT NOT NULL)""")


def load_profile(db, phone):
    row = db.execute("SELECT * FROM profiles WHERE phone=?", (phone,)).fetchone()
    if not row:
        return {"phone": phone, "name": "", "email": "", "addresses": [], "complete": False}
    return {"phone": phone, "name": row["name"], "email": row["email"],
            "addresses": json.loads(row["addresses"]), "complete": True}


def clean_text(value, label, maximum, minimum=0):
    if not isinstance(value, str):
        raise ValueError("Проверьте поле «" + label + "»")
    value = value.strip()
    if len(value) < minimum or len(value) > maximum or any(ord(c) < 32 for c in value):
        raise ValueError("Проверьте поле «" + label + "»")
    return value


def save_profile(db, phone, data):
    name = clean_text(data.get("name", ""), "Имя", 100, 2)
    email = clean_text(data.get("email", ""), "Email", 254)
    if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Проверьте email")
    raw = data.get("addresses")
    if not isinstance(raw, list) or not 1 <= len(raw) <= 10:
        raise ValueError("Добавьте от 1 до 10 адресов")
    db.execute("BEGIN IMMEDIATE")
    old = load_profile(db, phone)
    existing = {a["id"] for a in old["addresses"]}
    addresses, used = [], set()
    for entry in raw:
        if not isinstance(entry, dict):
            raise ValueError("Проверьте адреса")
        ident = entry.get("id")
        if ident:
            if not isinstance(ident, str) or ident not in existing or ident in used:
                raise ValueError("Некорректный адрес")
        else:
            ident = secrets.token_hex(8)
        used.add(ident)
        a = {"id": ident}
        for field, limit in ADDRESS_FIELDS.items():
            a[field] = clean_text(entry.get(field, ""), field, limit,
                                  2 if field == "label" else 5 if field == "line" else 0)
        a["default"] = entry.get("default") is True
        addresses.append(a)
    defaults = [a for a in addresses if a["default"]]
    if len(defaults) > 1:
        raise ValueError("Выберите один основной адрес")
    if not defaults:
        addresses[0]["default"] = True
    db.execute("""INSERT INTO profiles(phone,name,email,addresses) VALUES(?,?,?,?)
        ON CONFLICT(phone) DO UPDATE SET name=excluded.name, email=excluded.email,
        addresses=excluded.addresses""", (phone, name, email, json.dumps(addresses, ensure_ascii=False)))
    return {"phone": phone, "name": name, "email": email, "addresses": addresses, "complete": True}


def format_address(a):
    parts = [a["line"]]
    for key, label in [("apartment", "кв."), ("entrance", "подъезд"),
                       ("floor", "этаж"), ("intercom", "домофон")]:
        if a.get(key):
            parts.append(label + " " + a[key])
    if a.get("notes"):
        parts.append("Комментарий: " + a["notes"])
    return ", ".join(parts)
