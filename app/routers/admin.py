# -*- coding: utf-8 -*-
"""管理后台 — 用户管理 / 封禁 / 统计"""

from fastapi import APIRouter, Depends, HTTPException, Request
from app.database import get_db, get_user_by_id, get_user_by_email

router = APIRouter(prefix="/admin", tags=["管理"])

ADMIN_EMAILS = {"admin@skillai.top"}  # 管理员列表

def check_admin(request: Request):
    """简易管理员校验"""
    email = request.headers.get("X-Admin-Email", "")
    if email not in ADMIN_EMAILS:
        raise HTTPException(status_code=403, detail="无权限")

@router.get("/users")
async def list_users(request: Request, limit: int = 50):
    check_admin(request)
    with get_db() as db:
        users = db.execute("SELECT id, email, remaining_calls, paygo_balance, role, banned, created_at FROM users ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(u) for u in users]

@router.post("/users/{user_id}/ban")
async def ban_user(user_id: int, request: Request):
    check_admin(request)
    with get_db() as db:
        db.execute("UPDATE users SET banned = 1 WHERE id = ?", (user_id,))
        return {"ok": True, "message": f"用户 {user_id} 已封禁"}

@router.post("/users/{user_id}/unban")
async def unban_user(user_id: int, request: Request):
    check_admin(request)
    with get_db() as db:
        db.execute("UPDATE users SET banned = 0 WHERE id = ?", (user_id,))
        return {"ok": True, "message": f"用户 {user_id} 已解封"}

@router.get("/stats")
async def stats(request: Request):
    check_admin(request)
    with get_db() as db:
        total_users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_package = db.execute("SELECT SUM(amount) FROM recharge_logs WHERE mode='package'").fetchone()[0] or 0
        total_paygo = db.execute("SELECT SUM(amount) FROM recharge_logs WHERE mode='paygo'").fetchone()[0] or 0
        today_calls = db.execute("SELECT COALESCE(SUM(calls_used),0) FROM usage_logs WHERE date(created_at,'unixepoch') = date('now')").fetchone()[0]
        return {
            "total_users": total_users,
            "revenue_package": total_package,
            "revenue_paygo": total_paygo,
            "today_calls": today_calls,
        }
