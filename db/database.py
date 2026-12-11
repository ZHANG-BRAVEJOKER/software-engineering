# -*- coding: utf-8 -*-
"""SQLite 数据库初始化与连接管理。

所有表结构对应 UML 类图的 5 个核心实体 + 1 张操作日志表。
"""
import os
import sqlite3
from typing import Optional


DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "campus_trade.db")


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    student_no      TEXT NOT NULL UNIQUE,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    nickname        TEXT NOT NULL,
    phone           TEXT DEFAULT '',
    wechat          TEXT DEFAULT '',
    dorm            TEXT DEFAULT '',
    role            TEXT NOT NULL DEFAULT 'GUEST',
    auth_status     TEXT NOT NULL DEFAULT 'UNVERIFIED',
    account_status TEXT NOT NULL DEFAULT 'ACTIVE',
    avatar_path     TEXT DEFAULT '',
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    item_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    seller_id      INTEGER NOT NULL,
    title          TEXT NOT NULL,
    category       TEXT NOT NULL,
    condition      TEXT NOT NULL,
    price          REAL NOT NULL DEFAULT 0,
    negotiable     INTEGER NOT NULL DEFAULT 0,
    campus         TEXT NOT NULL,
    detail         TEXT DEFAULT '',
    image_path     TEXT DEFAULT '',
    status         TEXT NOT NULL,
    created_at     TEXT NOT NULL,
    updated_at     TEXT NOT NULL,
    review_note    TEXT DEFAULT '',
    FOREIGN KEY (seller_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id             INTEGER NOT NULL,
    buyer_id            INTEGER NOT NULL,
    seller_id           INTEGER NOT NULL,
    status              TEXT NOT NULL,
    reserved_at         TEXT NOT NULL,
    pickup_confirmed_at TEXT,
    completed_at        TEXT,
    cancelled_at        TEXT,
    cancel_type         TEXT,
    cancel_reason       TEXT DEFAULT '',
    FOREIGN KEY (item_id) REFERENCES items(item_id),
    FOREIGN KEY (buyer_id) REFERENCES users(user_id),
    FOREIGN KEY (seller_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS favorites (
    fav_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    item_id    INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(user_id, item_id)
);

CREATE TABLE IF NOT EXISTS operation_logs (
    log_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    operator_id  INTEGER NOT NULL,
    operator_name TEXT DEFAULT '',
    action       TEXT NOT NULL,
    target_type   TEXT DEFAULT '',
    target_id     INTEGER NOT NULL,
    before_value  TEXT DEFAULT '',
    after_value   TEXT DEFAULT '',
    note          TEXT DEFAULT '',
    created_at    TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_items_status ON items(status);
CREATE INDEX IF NOT EXISTS idx_items_seller ON items(seller_id);
CREATE INDEX IF NOT EXISTS idx_orders_buyer ON orders(buyer_id);
CREATE INDEX IF NOT EXISTS idx_orders_seller ON orders(seller_id);
CREATE INDEX IF NOT EXISTS idx_orders_active ON orders(status);
CREATE INDEX IF NOT EXISTS idx_logs_action ON operation_logs(action);
CREATE INDEX IF NOT EXISTS idx_logs_target ON operation_logs(target_type, target_id);
"""


def get_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    """获取数据库连接，启用外键约束。"""
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Optional[str] = None) -> None:
    """创建所有表。"""
    conn = get_conn(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def reset_db(db_path: Optional[str] = None) -> None:
    """清空所有表（仅开发调试用）。"""
    path = db_path or DB_PATH
    if os.path.exists(path):
        os.remove(path)
    init_db(path)


if __name__ == "__main__":
    init_db()
    print(f"DB initialized at {DB_PATH}")
