# -*- coding: utf-8 -*-
"""数据库 — 用户表 + 用量记录 + 充值记录 + 风控表"""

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
                remaining_calls INTEGER DEFAULT 0,      -- 默认0，验证后加50
                paygo_balance REAL DEFAULT 0.0,
                vip_tier INTEGER DEFAULT 0,
                role TEXT DEFAULT 'user',
                created_at INTEGER DEFAULT (strftime('%s','now')),
                banned INTEGER DEFAULT 0,
                email_verified INTEGER DEFAULT 0,       -- 0=未验证 1=已验证
                email_verify_token TEXT,                -- 邮箱验证令牌
                invite_code_used TEXT,                  -- 邀请码
                ip_bound TEXT,                          -- IP绑定(多个IP用逗号分隔)
                last_key_rotation INTEGER DEFAULT 0,    -- 上次Key轮换时间戳
                frozen INTEGER DEFAULT 0                -- 0=正常 1=冻结(Key泄露自动冻结)
            )
        """)
        # 兼容旧表：补字段
        _migrate_users(db)
        
        db.execute("""
            CREATE TABLE IF NOT EXISTS usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                model TEXT NOT NULL,
                tokens_in INTEGER DEFAULT 0,
                tokens_out INTEGER DEFAULT 0,
                calls_used INTEGER DEFAULT 0,
                cost REAL DEFAULT 0.0,
                mode TEXT DEFAULT 'package',
                client_ip TEXT DEFAULT '',
                created_at INTEGER DEFAULT (strftime('%s','now'))
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS recharge_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                mode TEXT NOT NULL,
                detail TEXT,
                created_at INTEGER DEFAULT (strftime('%s','now'))
            )
        """)
        # 注册风控表
        db.execute("""
            CREATE TABLE IF NOT EXISTS registration_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_ip TEXT NOT NULL,
                email TEXT,
                success INTEGER DEFAULT 0,
                reason TEXT,
                created_at INTEGER DEFAULT (strftime('%s','now'))
            )
        """)
        # Key使用IP轨迹（泄露检测用）
        db.execute("""
            CREATE TABLE IF NOT EXISTS key_ip_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                api_key TEXT NOT NULL,
                client_ip TEXT NOT NULL,
                created_at INTEGER DEFAULT (strftime('%s','now'))
            )
        """)
    print(f"[DB] 数据库就绪: {DB_PATH}")

def _migrate_users(db):
    """兼容旧表，补字段"""
    existing = db.execute("PRAGMA table_info(users)").fetchall()
    cols = [r[1] for r in existing]
    migrations = [
        ("email_verified", "INTEGER DEFAULT 0"),
        ("email_verify_token", "TEXT"),
        ("invite_code_used", "TEXT"),
        ("ip_bound", "TEXT"),
        ("last_key_rotation", "INTEGER DEFAULT 0"),
        ("frozen", "INTEGER DEFAULT 0"),
    ]
    for col, typ in migrations:
        if col not in cols:
            db.execute(f"ALTER TABLE users ADD COLUMN {col} {typ}")

# ── 用户操作 ──
def create_user(db, email: str, password_hash: str, api_key: str) -> dict:
    cur = db.execute(
        "INSERT INTO users (email, password_hash, api_key, remaining_calls) VALUES (?, ?, ?, 0)",
        (email, password_hash, api_key)
    )
    return {"id": cur.lastrowid, "email": email, "remaining_calls": 0, "paygo_balance": 0.0}

def get_user_by_email(db, email: str):
    return db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

def get_user_by_api_key(db, api_key: str):
    return db.execute("SELECT * FROM users WHERE api_key = ?", (api_key,)).fetchone()

def get_user_by_id(db, user_id: int):
    return db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

# ── 邮箱验证 ──
def set_verify_token(db, user_id: int, token: str):
    db.execute("UPDATE users SET email_verify_token = ? WHERE id = ?", (token, user_id))

def verify_email(db, token: str) -> bool:
    """验证邮箱，成功返回 True 并加次数"""
    user = db.execute("SELECT * FROM users WHERE email_verify_token = ? AND email_verified = 0", (token,)).fetchone()
    if not user:
        return False
    db.execute("UPDATE users SET email_verified = 1, remaining_calls = remaining_calls + 50 WHERE id = ?", (user["id"],))
    return True

# ── 邀请码 ──
def use_invite_code(db, user_id: int, code: str) -> bool:
    """使用邀请码激活次数"""
    from app.config_paygo import INVITE_CODES
    if code not in INVITE_CODES or INVITE_CODES[code].get("used"):
        return False
    INVITE_CODES[code]["used"] = True
    db.execute("UPDATE users SET invite_code_used = ?, remaining_calls = remaining_calls + 50 WHERE id = ?", (code, user_id))
    return True

# ── Key 轮换 ──
def rotate_api_key(db, user_id: int, new_key: str):
    db.execute("UPDATE users SET api_key = ?, last_key_rotation = ? WHERE id = ?",
               (new_key, int(time.time()), user_id))

# ── IP 绑定 ──
def set_ip_bind(db, user_id: int, ips: str):
    db.execute("UPDATE users SET ip_bound = ? WHERE id = ?", (ips, user_id))

# ── 次数操作 ──
def deduct_calls(db, user_id: int, count: int) -> bool:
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
    today_start = int(time.time()) - (int(time.time()) % 86400)
    row = db.execute(
        "SELECT COALESCE(SUM(calls_used), 0) FROM usage_logs WHERE user_id = ? AND created_at >= ?",
        (user_id, today_start)
    ).fetchone()
    return row[0]

# ── 注册风控 ──
def log_registration(db, ip: str, email: str, success: bool, reason: str = ""):
    db.execute("INSERT INTO registration_log (client_ip, email, success, reason) VALUES (?, ?, ?, ?)",
               (ip, email, 1 if success else 0, reason))

def get_ip_reg_count(db, ip: str, seconds: int) -> int:
    since = int(time.time()) - seconds
    row = db.execute(
        "SELECT COUNT(*) FROM registration_log WHERE client_ip = ? AND created_at >= ? AND success = 1",
        (ip, since)
    ).fetchone()
    return row[0]

# ── Key 泄露检测 ──
def log_key_ip(db, api_key: str, ip: str):
    db.execute("INSERT INTO key_ip_log (api_key, client_ip) VALUES (?, ?)", (api_key, ip))

def get_key_ip_count(db, api_key: str, minutes: int) -> int:
    since = int(time.time()) - minutes * 60
    row = db.execute(
        "SELECT COUNT(DISTINCT client_ip) FROM key_ip_log WHERE api_key = ? AND created_at >= ?",
        (api_key, since)
    ).fetchone()
    return row[0]

def freeze_user_by_key(db, api_key: str):
    db.execute("UPDATE users SET frozen = 1 WHERE api_key = ?", (api_key,))
