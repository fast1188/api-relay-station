# -*- coding: utf-8 -*-
"""数据库 — 用户表 + 用量记录 + 充值记录"""

import sqlite3, os, time
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "relay.db")

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                api_key TEXT UNIQUE NOT NULL,
                remaining_calls INTEGER DEFAULT 50,  -- 次数包余额
                paygo_balance REAL DEFAULT 0.0,       -- 按量余额
                vip_tier INTEGER DEFAULT 0,           -- 0=次数包模式, 1-4=按量档位
                role TEXT DEFAULT 'user',
                created_at INTEGER DEFAULT (strftime('%s','now')),
                banned INTEGER DEFAULT 0
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                model TEXT NOT NULL,
                tokens_in INTEGER DEFAULT 0,
                tokens_out INTEGER DEFAULT 0,
                calls_used INTEGER DEFAULT 0,    -- 消耗次数
                cost REAL DEFAULT 0.0,            -- 按量消耗
                mode TEXT DEFAULT 'package',       -- package / paygo
                created_at INTEGER DEFAULT (strftime('%s','now'))
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS recharge_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                mode TEXT NOT NULL,                -- package / paygo
                detail TEXT,                       -- 套餐名/档位
                created_at INTEGER DEFAULT (strftime('%s','now'))
            )
        """)
    print(f"[DB] 数据库就绪: {DB_PATH}")

# ── 用户操作 ──
def create_user(db, email: str, password_hash: str, api_key: str) -> dict:
    cur = db.execute(
        "INSERT INTO users (email, password_hash, api_key) VALUES (?, ?, ?)",
        (email, password_hash, api_key)
    )
    return {"id": cur.lastrowid, "email": email, "remaining_calls": 50, "paygo_balance": 0.0}

def get_user_by_email(db, email: str):
    return db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

def get_user_by_api_key(db, api_key: str):
    return db.execute("SELECT * FROM users WHERE api_key = ?", (api_key,)).fetchone()

def get_user_by_id(db, user_id: int):
    return db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

# ── 次数操作 ──
def deduct_calls(db, user_id: int, count: int) -> bool:
    """扣次数，余额不足返回 False"""
    user = get_user_by_id(db, user_id)
    if user["remaining_calls"] < count:
        return False
    db.execute(
        "UPDATE users SET remaining_calls = remaining_calls - ? WHERE id = ?",
        (count, user_id)
    )
    return True

def add_calls(db, user_id: int, count: int):
    db.execute(
        "UPDATE users SET remaining_calls = remaining_calls + ? WHERE id = ?",
        (count, user_id)
    )

# ── 按量操作 ──
def deduct_balance(db, user_id: int, amount: float) -> bool:
    user = get_user_by_id(db, user_id)
    if user["paygo_balance"] < amount:
        return False
    db.execute(
        "UPDATE users SET paygo_balance = paygo_balance - ? WHERE id = ?",
        (amount, user_id)
    )
    return True

def add_balance(db, user_id: int, amount: float):
    db.execute(
        "UPDATE users SET paygo_balance = paygo_balance + ? WHERE id = ?",
        (amount, user_id)
    )

# ── 风控 ──
def get_user_daily_usage(db, user_id: int) -> int:
    """今日用量（次数）"""
    today_start = int(time.time()) - (int(time.time()) % 86400)
    row = db.execute(
        "SELECT COALESCE(SUM(calls_used), 0) FROM usage_logs WHERE user_id = ? AND created_at >= ?",
        (user_id, today_start)
    ).fetchone()
    return row[0]
