## ============================================================
## auth.py — 双模式认证（包月 + 按量）
## ============================================================

from fastapi import Request, HTTPException
from sqlalchemy.orm import Session
from app.database import SessionLocal, SubUser, PayGoUser
from app.config_subscription import SUBSCRIPTION_TIERS
from app.config_paygo import FREE_TIER, get_concurrency_tier


async def verify_sub_key(request: Request):
    """验证包月制用户的 API Key"""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(401, "Missing or invalid Authorization header")
    api_key = auth[7:]
    db = SessionLocal()
    try:
        user = db.query(SubUser).filter(SubUser.api_key == api_key, SubUser.is_active == 1).first()
        if not user:
            raise HTTPException(401, "Invalid or inactive subscription API key")
        tier_config = SUBSCRIPTION_TIERS.get(user.tier)
        if not tier_config:
            raise HTTPException(403, f"Unknown tier: {user.tier}")
        return user, tier_config
    finally:
        db.close()


async def verify_paygo_key(request: Request):
    """验证按量计费用户的 API Key"""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(401, "Missing or invalid Authorization header")
    api_key = auth[7:]
    db = SessionLocal()
    try:
        user = db.query(PayGoUser).filter(PayGoUser.api_key == api_key, PayGoUser.is_active == 1).first()
        if not user:
            raise HTTPException(401, "Invalid or inactive pay-as-you-go API key")
        if user.balance <= 0:
            # 检查免费额度
            if user.total_spent >= FREE_TIER["initial_balance"]:
                raise HTTPException(402, "Insufficient balance. Please recharge.")
        return user
    finally:
        db.close()
