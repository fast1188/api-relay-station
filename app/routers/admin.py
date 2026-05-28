## ============================================================
## routers/admin.py — 管理后台（管理包月 + 按量用户）
## ============================================================

from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from app.database import SessionLocal, SubUser, PayGoUser, UsageLog, RechargeLog
from app.config_routes import ADMIN_PASSWORD
from app.config_subscription import SUBSCRIPTION_TIERS, get_subscription_tier
from app.config_paygo import PAYGO_PRICING, RECHARGE_PLANS
from app.key_utils import generate_api_key, mask_key

router = APIRouter()


def verify_admin(request: Request):
    auth = request.headers.get("Authorization", "")
    if auth != f"Bearer {ADMIN_PASSWORD}":
        raise HTTPException(401, "Invalid admin password")


# ══════════════════════════════════════════
# 包月制管理
# ══════════════════════════════════════════

@router.post("/admin/sub/keys")
async def create_sub_key(request: Request):
    """创建包月制 API Key"""
    verify_admin(request)
    data = await request.json()
    tier = data.get("tier", "basic")
    name = data.get("name", "")

    cfg = get_subscription_tier(tier)
    if not cfg:
        raise HTTPException(400, f"Invalid subscription tier: {tier}")

    db = SessionLocal()
    try:
        api_key = generate_api_key()
        user = SubUser(
            api_key=api_key,
            name=name,
            tier=tier,
            qps=cfg["qps"],
            daily_tokens=cfg["daily_tokens"],
            expires_at=datetime.utcnow() + timedelta(days=cfg["days"]),
        )
        db.add(user)
        db.commit()
        return {
            "billing_type": "subscription",
            "api_key": api_key,
            "api_key_masked": mask_key(api_key),
            "tier": tier,
            "tier_name": cfg["name"],
            "price": cfg["price"],
            "qps": cfg["qps"],
            "daily_tokens": cfg["daily_tokens"],
            "expires_at": user.expires_at.isoformat(),
        }
    finally:
        db.close()


@router.get("/admin/sub/keys")
async def list_sub_keys(request: Request, page: int = 1, size: int = 20):
    """列出所有包月制用户"""
    verify_admin(request)
    db = SessionLocal()
    try:
        total = db.query(SubUser).count()
        users = db.query(SubUser).order_by(SubUser.id.desc()).offset((page - 1) * size).limit(size).all()
        return {
            "total": total,
            "page": page,
            "size": size,
            "keys": [
                {
                    "id": u.id,
                    "api_key_masked": mask_key(u.api_key),
                    "name": u.name,
                    "tier": u.tier,
                    "is_active": bool(u.is_active),
                    "qps": u.qps,
                    "daily_tokens": u.daily_tokens,
                    "total_spent": u.total_spent,
                    "created_at": u.created_at.isoformat() if u.created_at else "",
                    "expires_at": u.expires_at.isoformat() if u.expires_at else "",
                }
                for u in users
            ],
        }
    finally:
        db.close()


@router.put("/admin/sub/keys/{key_id}")
async def update_sub_key(key_id: int, request: Request):
    """更新包月制用户"""
    verify_admin(request)
    data = await request.json()
    db = SessionLocal()
    try:
        user = db.query(SubUser).filter(SubUser.id == key_id).first()
        if not user:
            raise HTTPException(404, "Key not found")
        if "tier" in data:
            cfg = get_subscription_tier(data["tier"])
            if cfg:
                user.tier = data["tier"]
                user.qps = cfg["qps"]
                user.daily_tokens = cfg["daily_tokens"]
        if "is_active" in data:
            user.is_active = 1 if data["is_active"] else 0
        if "name" in data:
            user.name = data["name"]
        db.commit()
        return {"status": "ok", "id": key_id, "billing_type": "subscription"}
    finally:
        db.close()


# ══════════════════════════════════════════
# 按量计费管理
# ══════════════════════════════════════════

@router.post("/admin/paygo/keys")
async def create_paygo_key(request: Request):
    """创建按量计费 API Key"""
    verify_admin(request)
    data = await request.json()
    name = data.get("name", "")
    initial_balance = data.get("initial_balance", 0.0)

    db = SessionLocal()
    try:
        api_key = generate_api_key()
        user = PayGoUser(
            api_key=api_key,
            name=name,
            balance=initial_balance,
        )
        db.add(user)
        db.commit()
        return {
            "billing_type": "paygo",
            "api_key": api_key,
            "api_key_masked": mask_key(api_key),
            "initial_balance": initial_balance,
            "created_at": user.created_at.isoformat() if user.created_at else "",
        }
    finally:
        db.close()


@router.get("/admin/paygo/keys")
async def list_paygo_keys(request: Request, page: int = 1, size: int = 20):
    """列出所有按量计费用户"""
    verify_admin(request)
    db = SessionLocal()
    try:
        total = db.query(PayGoUser).count()
        users = db.query(PayGoUser).order_by(PayGoUser.id.desc()).offset((page - 1) * size).limit(size).all()
        return {
            "total": total,
            "page": page,
            "size": size,
            "keys": [
                {
                    "id": u.id,
                    "api_key_masked": mask_key(u.api_key),
                    "name": u.name,
                    "balance": u.balance,
                    "total_recharged": u.total_recharged,
                    "total_spent": u.total_spent,
                    "is_active": bool(u.is_active),
                    "created_at": u.created_at.isoformat() if u.created_at else "",
                }
                for u in users
            ],
        }
    finally:
        db.close()


@router.post("/admin/paygo/recharge")
async def admin_recharge(request: Request):
    """管理员为用户充值"""
    verify_admin(request)
    data = await request.json()
    api_key = data.get("api_key", "")
    amount = data.get("amount", 0)
    if amount <= 0:
        raise HTTPException(400, "Invalid amount")

    db = SessionLocal()
    try:
        user = db.query(PayGoUser).filter(PayGoUser.api_key == api_key).first()
        if not user:
            raise HTTPException(404, "User not found")

        user.balance = round(user.balance + amount, 2)
        user.total_recharged = round(user.total_recharged + amount, 2)

        log = RechargeLog(
            user_id=user.id,
            api_key=api_key,
            amount=amount,
            bonus=0,
            method="admin",
            created_at=datetime.utcnow(),
        )
        db.add(log)
        db.commit()
        return {"status": "ok", "new_balance": user.balance}
    finally:
        db.close()


# ══════════════════════════════════════════
# 统计
# ══════════════════════════════════════════

@router.get("/admin/stats")
async def admin_stats(request: Request):
    """全局统计"""
    verify_admin(request)
    db = SessionLocal()
    try:
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        return {
            "subscription_users": db.query(SubUser).count(),
            "subscription_active": db.query(SubUser).filter(SubUser.is_active == 1).count(),
            "paygo_users": db.query(PayGoUser).count(),
            "paygo_active": db.query(PayGoUser).filter(PayGoUser.is_active == 1).count(),
            "today_requests": db.query(UsageLog).filter(UsageLog.created_at >= today_start).count(),
            "today_tokens": int(
                db.query(func.sum(UsageLog.total_tokens))
                .filter(UsageLog.created_at >= today_start)
                .scalar() or 0
            ),
        }
    finally:
        db.close()


@router.get("/admin/usage")
async def admin_usage(request: Request, days: int = 7):
    """用量排行"""
    verify_admin(request)
    db = SessionLocal()
    try:
        since = datetime.utcnow() - timedelta(days=days)
        logs = (
            db.query(
                UsageLog.api_key,
                UsageLog.billing_type,
                func.sum(UsageLog.total_tokens).label("total_tokens"),
                func.count(UsageLog.id).label("requests"),
            )
            .filter(UsageLog.created_at >= since)
            .group_by(UsageLog.api_key, UsageLog.billing_type)
            .order_by(func.sum(UsageLog.total_tokens).desc())
            .limit(50)
            .all()
        )
        return {
            "days": days,
            "data": [
                {
                    "api_key_masked": mask_key(l.api_key),
                    "billing_type": l.billing_type,
                    "total_tokens": int(l.total_tokens),
                    "requests": l.requests,
                }
                for l in logs
            ],
        }
    finally:
        db.close()
