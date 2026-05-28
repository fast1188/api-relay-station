# -*- coding: utf-8 -*-
"""数据库 — 用户表 + 用量记录 + 充值记录 + 风控表 + 裂变表"""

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
                remaining_calls INTEGER DEFAULT 0,
                paygo_balance REAL DEFAULT 0.0,
                vip_tier INTEGER DEFAULT 0,
                role TEXT DEFAULT 'user',
                created_at INTEGER DEFAULT (strftime('%s','now')),
                banned INTEGER DEFAULT 0,
                email_verified INTEGER DEFAULT 0,
                email_verify_token TEXT,
                invite_code_used TEXT,
                ip_bound TEXT,
                last_key_rotation INTEGER DEFAULT 0,
                frozen INTEGER DEFAULT 0,
                referral_code TEXT UNIQUE,
                referrer_id INTEGER,
                referral_reward_claimed INTEGER DEFAULT 0
            )
        """)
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
        db.execute("""
            CREATE TABLE IF NOT EXISTS key_ip_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                api_key TEXT NOT NULL,
                client_ip TEXT NOT NULL,
                created_at INTEGER DEFAULT (strftime('%s','now'))
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS referral_rewards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id INTEGER NOT NULL,
                referee_id INTEGER NOT NULL,
                reward_calls INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at INTEGER DEFAULT (strftime('%s','now'))
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS pending_recharges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                mode TEXT NOT NULL,
                tier TEXT NOT NULL,
                detail TEXT,
                txn_ref TEXT,
                note TEXT,
                status TEXT DEFAULT 'pending',
                created_at INTEGER DEFAULT (strftime('%s','now')),
                approved_at INTEGER
            )
        """)
    print(f"[DB] 数据库就绪: {DB_PATH}")

def _migrate_users(db):
    existing = db.execute("PRAGMA table_info(users)").fetchall()
    cols = [r[1] for r in existing]
    migrations = [
        ("email_verified", "INTEGER DEFAULT 0"),
        ("email_verify_token", "TEXT"),
        ("invite_code_used", "TEXT"),
        ("ip_bound", "TEXT"),
        ("last_key_rotation", "INTEGER DEFAULT 0"),
        ("frozen", "INTEGER DEFAULT 0"),
        ("referral_code", "TEXT"),
        ("referrer_id", "INTEGER"),
        ("referral_reward_claimed", "INTEGER DEFAULT 0"),
    ]
    for col, typ in migrations:
        if col not in cols:
            db.execute(f"ALTER TABLE users ADD COLUMN {col} {typ}")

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

def set_verify_token(db, user_id: int, token: str):
    db.execute("UPDATE users SET email_verify_token = ? WHERE id = ?", (token, user_id))

def verify_email(db, token: str) -> bool:
    user = db.execute("SELECT * FROM users WHERE email_verify_token = ? AND email_verified = 0", (token,)).fetchone()
    if not user:
        return False
    db.execute("UPDATE users SET email_verified = 1, remaining_calls = remaining_calls + 50 WHERE id = ?", (user["id"],))
    return True

def use_invite_code(db, user_id: int, code: str) -> bool:
    from app.config_paygo import INVITE_CODES
    if code not in INVITE_CODES or INVITE_CODES[code].get("used"):
        return False
    INVITE_CODES[code]["used"] = True
    db.execute("UPDATE users SET invite_code_used = ?, remaining_calls = remaining_calls + 50 WHERE id = ?", (code, user_id))
    return True

def rotate_api_key(db, user_id: int, new_key: str):
    db.execute("UPDATE users SET api_key = ?, last_key_rotation = ? WHERE id = ?",
               (new_key, int(time.time()), user_id))

def set_ip_bind(db, user_id: int, ips: str):
    db.execute("UPDATE users SET ip_bound = ? WHERE id = ?", (ips, user_id))

def deduct_calls(db, user_id: int, count: int) -> bool:
    user = get_user_by_id(db, user_id)
    if user["remaining_calls"] < count:
        return False
    db.execute("UPDATE users SET remaining_calls = remaining_calls - ? WHERE id = ?", (count, user_id))
    return True

def add_calls(db, user_id: int, count: int):
    db.execute("UPDATE users SET remaining_calls = remaining_calls + ? WHERE id = ?", (count, user_id))

def deduct_balance(db, user_id: int, amount: float) -> bool:
    user = get_user_by_id(db, user_id)
    if user["paygo_balance"] < amount:
        return False
    db.execute("UPDATE users SET paygo_balance = paygo_balance - ? WHERE id = ?", (amount, user_id))
    return True

def add_balance(db, user_id: int, amount: float):
    db.execute("UPDATE users SET paygo_balance = paygo_balance + ? WHERE id = ?", (amount, user_id))

def set_referral_code(db, user_id: int, code: str):
    db.execute("UPDATE users SET referral_code = ? WHERE id = ?", (code, user_id))

def get_user_by_referral_code(db, code: str):
    return db.execute("SELECT * FROM users WHERE referral_code = ?", (code,)).fetchone()

def apply_referral(db, referee_id: int, referrer_code: str) -> bool:
    from app.config_paygo import REFERRAL_REWARD_CALLS, REFERRAL_REFEREE_BONUS
    referrer = get_user_by_referral_code(db, referrer_code)
    if not referrer:
        return False
    if referrer["id"] == referee_id:
        return False
    referee = get_user_by_id(db, referee_id)
    if referee["referrer_id"]:
        return False
    db.execute("UPDATE users SET referrer_id = ?, referral_reward_claimed = 1 WHERE id = ?",
               (referrer["id"], referee_id))
    db.execute("UPDATE users SET remaining_calls = remaining_calls + ? WHERE id = ?",
               (REFERRAL_REFEREE_BONUS, referee_id))
    db.execute("UPDATE users SET remaining_calls = remaining_calls + ? WHERE id = ?",
               (REFERRAL_REWARD_CALLS, referrer["id"]))
    db.execute(
        "INSERT INTO referral_rewards (referrer_id, referee_id, reward_calls, status) VALUES (?, ?, ?, ?)",
        (referrer["id"], referee_id, REFERRAL_REWARD_CALLS, "claimed")
    )
    return True

def get_referral_stats(db, user_id: int) -> dict:
    from app.config_paygo import REFERRAL_REWARD_CALLS
    total = db.execute(
        "SELECT COUNT(*) FROM referral_rewards WHERE referrer_id = ? AND status = 'claimed'",
        (user_id,)
    ).fetchone()[0]
    total_earned = total * REFERRAL_REWARD_CALLS
    recent = db.execute(
        "SELECT r.created_at, u.email FROM referral_rewards r JOIN users u ON r.referee_id = u.id WHERE r.referrer_id = ? ORDER BY r.created_at DESC LIMIT 10",
        (user_id,)
    ).fetchall()
    return {
        "total_invites": total,
        "total_earned_calls": total_earned,
        "recent": [{"email": row[1], "time": row[0]} for row in recent],
    }

def get_user_daily_usage(db, user_id: int) -> int:
    today_start = int(time.time()) - (int(time.time()) % 86400)
    row = db.execute(
        "SELECT COALESCE(SUM(calls_used), 0) FROM usage_logs WHERE user_id = ? AND created_at >= ?",
        (user_id, today_start)
    ).fetchone()
    return row[0]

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

def create_pending_recharge(db, user_id: int, amount: float, mode: str, tier: str, detail: str, txn_ref: str, note: str) -> int:
    cur = db.execute(
        "INSERT INTO pending_recharges (user_id, amount, mode, tier, detail, txn_ref, note) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, amount, mode, tier, detail, txn_ref, note)
    )
    return cur.lastrowid

def get_pending_recharges(db, user_id=None):
    if user_id:
        return db.execute(
            "SELECT p.*, u.email FROM pending_recharges p JOIN users u ON p.user_id = u.id WHERE p.user_id = ? ORDER BY p.created_at DESC LIMIT 50",
            (user_id,)
        ).fetchall()
    return db.execute(
        "SELECT p.*, u.email FROM pending_recharges p JOIN users u ON p.user_id = u.id ORDER BY p.created_at DESC LIMIT 100"
    ).fetchall()

def approve_recharge(db, recharge_id: int) -> bool:
    row = db.execute("SELECT * FROM pending_recharges WHERE id = ? AND status = 'pending'", (recharge_id,)).fetchone()
    if not row:
        return False
    from app.config_paygo import PACKAGES, PAYGO_TIERS
    if row["mode"] == "package":
        pkg = PACKAGES.get(row["tier"])
        if pkg:
            add_calls(db, row["user_id"], pkg["calls"])
    elif row["mode"] == "paygo":
        tier_int = int(row["tier"])
        add_balance(db, row["user_id"], tier_int)
    db.execute("UPDATE pending_recharges SET status = 'approved', approved_at = ? WHERE id = ?",
               (int(time.time()), recharge_id))
    db.execute("INSERT INTO recharge_logs (user_id, amount, mode, detail) VALUES (?, ?, ?, ?)",
               (row["user_id"], row["amount"], row["mode"], row["detail"]))
    return True

def reject_recharge(db, recharge_id: int):
    db.execute("UPDATE pending_recharges SET status = 'rejected' WHERE id = ?", (recharge_id,))
