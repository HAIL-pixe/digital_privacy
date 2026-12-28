"""Database layer.

Supports SQLite (default, zero-setup demo) and MySQL (practicum spec).
All application code uses '?' placeholders; they are translated to '%s'
for MySQL. Rows are returned as dicts.
"""
import os
import sqlite3

from flask import current_app, has_app_context

SQLITE_DDL = [
    """CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name VARCHAR(120) NOT NULL,
        email VARCHAR(255) UNIQUE NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        telegram_chat_id VARCHAR(64),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS cases (
        case_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(user_id),
        title VARCHAR(255) NOT NULL,
        category VARCHAR(100),
        description TEXT,
        platform VARCHAR(50) DEFAULT 'Telegram',
        content_type VARCHAR(50),
        message_reference VARCHAR(500),
        status VARCHAR(50) DEFAULT 'open',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS telegram_sources (
        source_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(user_id),
        chat_id VARCHAR(50) NOT NULL,
        chat_title VARCHAR(255),
        chat_type VARCHAR(20),
        username VARCHAR(255),
        is_active BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, chat_id)
    )""",
    """CREATE TABLE IF NOT EXISTS telegram_events (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_id INTEGER NOT NULL REFERENCES telegram_sources(source_id),
        case_id INTEGER REFERENCES cases(case_id),
        update_id BIGINT UNIQUE NOT NULL,
        message_id BIGINT NOT NULL,
        content_type VARCHAR(50),
        message_reference VARCHAR(500),
        review_status VARCHAR(20) DEFAULT 'new',
        received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS telegram_reports (
        telegram_report_id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER NOT NULL REFERENCES cases(case_id),
        event_id INTEGER NOT NULL REFERENCES telegram_events(event_id),
        report_status VARCHAR(20) DEFAULT 'draft',
        platform_reference VARCHAR(255),
        report_text TEXT,
        submitted_at DATETIME,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS telegram_notifications (
        notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(user_id),
        event_id INTEGER REFERENCES telegram_events(event_id),
        message TEXT NOT NULL,
        is_read BOOLEAN DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
]

MYSQL_DDL = [
    """CREATE TABLE IF NOT EXISTS users (
        user_id INT AUTO_INCREMENT PRIMARY KEY,
        full_name VARCHAR(120) NOT NULL,
        email VARCHAR(255) UNIQUE NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        telegram_chat_id VARCHAR(64),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS cases (
        case_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        title VARCHAR(255) NOT NULL,
        category VARCHAR(100),
        description TEXT,
        platform VARCHAR(50) DEFAULT 'Telegram',
        content_type VARCHAR(50),
        message_reference VARCHAR(500),
        status ENUM('open','under_review','reported','closed') DEFAULT 'open',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS telegram_sources (
        source_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        chat_id VARCHAR(50) NOT NULL,
        chat_title VARCHAR(255),
        chat_type ENUM('group','supergroup','channel'),
        username VARCHAR(255),
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE KEY unique_source_user (user_id, chat_id),
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS telegram_events (
        event_id INT AUTO_INCREMENT PRIMARY KEY,
        source_id INT NOT NULL,
        case_id INT NULL,
        update_id BIGINT UNIQUE NOT NULL,
        message_id BIGINT NOT NULL,
        content_type VARCHAR(50),
        message_reference VARCHAR(500),
        review_status ENUM('new','under_review','potential_harm','not_harmful','reported') DEFAULT 'new',
        received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_id) REFERENCES telegram_sources(source_id),
        FOREIGN KEY (case_id) REFERENCES cases(case_id)
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS telegram_reports (
        telegram_report_id INT AUTO_INCREMENT PRIMARY KEY,
        case_id INT NOT NULL,
        event_id INT NOT NULL,
        report_status ENUM('draft','ready','submitted','under_review','removed','rejected') DEFAULT 'draft',
        platform_reference VARCHAR(255),
        report_text TEXT,
        submitted_at DATETIME NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (case_id) REFERENCES cases(case_id),
        FOREIGN KEY (event_id) REFERENCES telegram_events(event_id)
    ) ENGINE=InnoDB""",
    """CREATE TABLE IF NOT EXISTS telegram_notifications (
        notification_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        event_id INT,
        message TEXT NOT NULL,
        is_read BOOLEAN DEFAULT FALSE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id),
        FOREIGN KEY (event_id) REFERENCES telegram_events(event_id)
    ) ENGINE=InnoDB""",
]


def _cfg(key, default=None):
    if has_app_context():
        return current_app.config.get(key, default)
    return os.getenv(key, default)


def _engine():
    return str(_cfg("DB_ENGINE", "sqlite") or "sqlite").lower()


def _connect():
    if _engine() == "mysql":
        import mysql.connector

        return mysql.connector.connect(
            host=_cfg("DB_HOST", "localhost"),
            port=int(_cfg("DB_PORT", 3306)),
            user=_cfg("DB_USER", "root"),
            password=_cfg("DB_PASSWORD", ""),
            database=_cfg("DB_NAME", "digital_privacy_protection"),
        )
    path = _cfg("DATABASE_PATH", "instance/app.db")
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _sql(sql):
    return sql.replace("?", "%s") if _engine() == "mysql" else sql


def _rows(cursor):
    if cursor.description is None:
        return []
    cols = [d[0] for d in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def fetch_one(sql, params=()):
    conn = _connect()
    try:
        cur = conn.cursor(dictionary=True) if _engine() == "mysql" else conn.cursor()
        cur.execute(_sql(sql), params)
        if _engine() == "mysql":
            row = cur.fetchone()
            return dict(row) if row else None
        row = cur.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def fetch_all(sql, params=()):
    conn = _connect()
    try:
        cur = conn.cursor(dictionary=True) if _engine() == "mysql" else conn.cursor()
        cur.execute(_sql(sql), params)
        if _engine() == "mysql":
            return [dict(r) for r in cur.fetchall()]
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def execute(sql, params=()):
    """Run a write statement; return lastrowid."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(_sql(sql), params)
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    conn = _connect()
    try:
        cur = conn.cursor()
        for stmt in MYSQL_DDL if _engine() == "mysql" else SQLITE_DDL:
            cur.execute(stmt)
        conn.commit()
    finally:
        conn.close()
