"""Set a password for a legacy account after the operator verifies ownership."""
import getpass
import sys
from auth import normalize_phone, password_hash
from server import connect, init_db


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "set-legacy-password":
        sys.exit("Использование: python manage.py set-legacy-password +79991234567")
    phone = normalize_phone(sys.argv[2])
    init_db()
    with connect() as db:
        if db.execute("SELECT 1 FROM credentials WHERE phone=?", (phone,)).fetchone():
            sys.exit("У аккаунта уже есть пароль.")
        exists = any(db.execute(query, (phone,)).fetchone() for query in (
            "SELECT 1 FROM profiles WHERE phone=?",
            "SELECT 1 FROM orders WHERE user_phone=?",
            "SELECT 1 FROM sessions WHERE phone=?"))
        if not exists:
            sys.exit("Старый аккаунт не найден.")
    password = getpass.getpass("Новый пароль: ")
    if password != getpass.getpass("Повторите пароль: "):
        sys.exit("Пароли не совпадают.")
    hashed = password_hash(password)
    with connect() as db:
        db.execute("INSERT INTO credentials VALUES (?, ?)", (phone, hashed))
        db.execute("DELETE FROM sessions WHERE phone=?", (phone,))
    print("Пароль установлен. Старые сессии завершены.")


if __name__ == "__main__":
    main()
