# -*- coding: utf-8 -*-
"""风控中间件 — IP限流 + TPM + 账号日限 + 注册限流 + Key异常检测 + 自动封禁"""

import time, os
from collections import defaultdict
from fastapi import Request, HTTPException
from app.config_paygo import (
    IP_DAILY_LIMIT, USER_DAILY_CALLS, RPM_LIMIT, TPM_LIMIT, SOFT_LIMIT,
    REGISTER_IP_HOURLY_LIMIT, REGISTER_IP_DAILY_LIMIT, REGISTER_COOLDOWN_SECONDS,
    KEY_ANOMALY_IP_COUNT, KEY_ANOMALY_MINUTES,
)

# ═══════════════════════════════════════════════════
# 内存计数器（生产环境建议换 Redis）
# ═══════════════════════════════════════════════════

_ip_minute: dict = {}
_ip_day: dict = {}
_user_minute: dict = {}
_user_tpm: dict = {}
_ip_bans: dict = {}
_suspicious: defaultdict = defaultdict(int)

# 注册专用
_registration_cooldown: dict = {}  # { "ip": last_register_timestamp }

def _clean_expired(counter: dict, ttl_seconds: int):
    now = int(time.time())
    expired = [k for k, v in counter.items() if now - int(k.split(":")[-1]) > ttl_seconds]
    for k in expired:
        del counter[k]

# ═══════════════════════════════════════════════════
# IP 封禁
# ═══════════════════════════════════════════════════

def is_ip_banned(ip: str) -> bool:
    now = int(time.time())
    ban_until = _ip_bans.get(ip, 0)
    if now < ban_until:
        return True
    elif ban_until > 0:
        del _ip_bans[ip]
    return False

def ban_ip(ip: str, minutes: int = 30):
    _ip_bans[ip] = int(time.time()) + minutes * 60

# ═══════════════════════════════════════════════════
# 注册限流（专门针对批量注册脚本）
# ═══════════════════════════════════════════════════

def check_registration_rate(client_ip: str) -> None:
    """检查 IP 注册频率"""
    now = int(time.time())

    # 冷却期：同IP两次注册最小间隔
    last_time = _registration_cooldown.get(client_ip, 0)
    elapsed = now - last_time
    if elapsed < REGISTER_COOLDOWN_SECONDS:
        raise HTTPException(
            status_code=429,
            detail=f"注册过于频繁，请 {REGISTER_COOLDOWN_SECONDS - elapsed} 秒后再试"
        )

    _registration_cooldown[client_ip] = now

    # 清理过期冷却记录
    expired_ips = [ip for ip, ts in _registration_cooldown.items() if now - ts > 7200]
    for ip in expired_ips:
        del _registration_cooldown[ip]

# ═══════════════════════════════════════════════════
# IP 限流（API调用）
# ═══════════════════════════════════════════════════

def check_ip_rate(ip: str) -> None:
    now = int(time.time())
    minute_key = f"{ip}:{now // 60}"
    day_key = f"{ip}:{now // 86400}"

    _clean_expired(_ip_minute, 120)
    minute_count = _ip_minute.get(minute_key, 0)
    if minute_count >= RPM_LIMIT:
        raise HTTPException(status_code=429, detail="请求过于频繁（IP 每分钟限制）")
    _ip_minute[minute_key] = minute_count + 1

    _clean_expired(_ip_day, 172800)
    day_count = _ip_day.get(day_key, 0)
    if day_count >= IP_DAILY_LIMIT:
        _suspicious[ip] += 1
        if _suspicious[ip] >= 3:
            ban_ip(ip, 60)
            raise HTTPException(status_code=403, detail="异常流量，IP 已临时封禁")
        raise HTTPException(status_code=429, detail="IP 日请求已达上限")
    _ip_day[day_key] = day_count + 1

def check_user_rate(user_id: int, tokens_used: int) -> None:
    now = int(time.time())
    minute_key = f"{user_id}:{now // 60}"
    _clean_expired(_user_tpm, 120)
    current_tpm = _user_tpm.get(minute_key, 0)
    if current_tpm + tokens_used > TPM_LIMIT:
        raise HTTPException(status_code=429, detail="Token 消耗过快（TPM 限制）")
    _user_tpm[minute_key] = current_tpm + tokens_used

def check_user_daily(user_id: int, current_daily: int) -> None:
    if current_daily >= USER_DAILY_CALLS:
        raise HTTPException(status_code=429, detail="今日调用已达上限（单账号 5000次/天）")

# ═══════════════════════════════════════════════════
# Key 异常检测（Key leak detection）
# ═══════════════════════════════════════════════════

_key_ip_memory: dict = {}  # { "sk_xxx": {"ip1": ts, "ip2": ts, ...} }

def check_key_multi_ip(api_key: str, client_ip: str) -> bool:
    """检查 Key 是否短时间内被多个不同 IP 使用。返回 True = 异常"""
    now = int(time.time())
    key_prefix = api_key[:24]  # 只用前24位做索引

    if key_prefix not in _key_ip_memory:
        _key_ip_memory[key_prefix] = {}

    ip_map = _key_ip_memory[key_prefix]
    ip_map[client_ip] = now

    # 清理过期 IP 记录
    cutoff = now - KEY_ANOMALY_MINUTES * 60
    for ip in list(ip_map.keys()):
        if ip_map[ip] < cutoff:
            del ip_map[ip]

    distinct_recent = len(ip_map)
    if distinct_recent >= KEY_ANOMALY_IP_COUNT:
        return True
    return False

# ═══════════════════════════════════════════════════
# 统一入口
# ═══════════════════════════════════════════════════

def apply_rate_limits(request: Request, user_id: int, estimated_tokens: int, current_daily: int):
    client_ip = request.client.host if request.client else "unknown"

    if is_ip_banned(client_ip):
        raise HTTPException(status_code=403, detail="IP 已被临时封禁，请稍后再试")

    check_ip_rate(client_ip)
    check_user_daily(user_id, current_daily)
    check_user_rate(user_id, estimated_tokens or 0)

def report_tokens(user_id: int, actual_tokens: int):
    now = int(time.time())
    minute_key = f"{user_id}:{now // 60}"
    _user_tpm[minute_key] = _user_tpm.get(minute_key, 0) + actual_tokens

def get_rate_stats() -> dict:
    now = int(time.time())
    return {
        "banned_ips": len(_ip_bans),
        "active_ip_counters": len(_ip_minute),
        "suspicious_ips": dict(_suspicious),
        "registration_cooldowns": len(_registration_cooldown),
        "key_watchlist": len(_key_ip_memory),
        "uptime": int(time.time()),
    }
