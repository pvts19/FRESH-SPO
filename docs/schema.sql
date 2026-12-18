-- Схема новой базы FreshClean. Обновления существующей базы выполняет init_db().

CREATE TABLE auth_attempts (
        phone TEXT NOT NULL, ip TEXT NOT NULL, created INTEGER NOT NULL);

CREATE TABLE credentials (
        phone TEXT PRIMARY KEY, password_hash TEXT NOT NULL);

CREATE TABLE orders (
            code TEXT PRIMARY KEY, created TEXT NOT NULL, name TEXT NOT NULL,
            phone TEXT NOT NULL, address TEXT NOT NULL, pickup_date TEXT NOT NULL,
            slot TEXT NOT NULL, items TEXT NOT NULL, total INTEGER NOT NULL,
            status INTEGER NOT NULL DEFAULT 0, user_phone TEXT, return_date TEXT, return_time TEXT);

CREATE TABLE profiles (
        phone TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
        addresses TEXT NOT NULL);

CREATE TABLE sessions (
        token_hash TEXT PRIMARY KEY, phone TEXT NOT NULL, expires INTEGER NOT NULL);

CREATE TABLE support_tickets (
        code TEXT PRIMARY KEY, created INTEGER NOT NULL, question TEXT NOT NULL,
        reply TEXT NOT NULL DEFAULT '', ip_hash TEXT NOT NULL);

CREATE INDEX auth_attempt_ip ON auth_attempts(ip, created);

CREATE INDEX auth_attempt_phone ON auth_attempts(phone, created);

CREATE INDEX orders_user ON orders(user_phone);

CREATE INDEX support_ip_time ON support_tickets(ip_hash, created);
