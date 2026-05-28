## ============================================================
## routers/v1_sub.py — 包月制 API 路由（独立模块）
## ============================================================

from fastapi import APIRouter, Request, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from app.database import get_db, SubUser, UsageLog
from app.auth import verify_sub_key
from app.proxy import forward_request
from app.config_routes import MODEL_ROUTES
from app.config_subscription import SUBSCRIPTION_TIERS

router = APIRouter()


@router.get("/v1/sub/models")
async def list_models(auth=Depends(verify_sub_key)):
    """包月制用户可用的模型列表"""
    user, tier = auth
    models_data = []
    for name, route in MODEL_ROUTES.items():
        if tier["models"] == "__all__" or name in tier["models"]:
            models_data.append({
                "id": name,
                "object": "model",
                "created": int(datetime.utcnow().timestamp()),
                "owned_by": route["provider"],
            })
    return {"object": "list", "data": models_data}


@router.post("/v1/sub/chat/completions")
async def chat_completion(request: Request, body: dict, auth=Depends(verify_sub_key)):
    """包月制用户调用 API"""
    user, tier = auth
    model = body.get("model", "")

    # 检查模型是否在套餐内
    if tier["models"] != "__all__" and model not in tier["models"]:
        return {
            "error": {
                "message": f"Model '{model}' not available in your {tier['name']} plan",
                "type": "invalid_request_error",
            }
        }

    # 检查每日限额
    db = next(get_db())
    try:
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_usage = db.query(func.sum(UsageLog.total_tokens)).filter(
            UsageLog.api_key == user.api_key,
            UsageLog.billing_type == "sub",
            UsageLog.created_at >= today_start,
        ).scalar() or 0

        if today_usage >= tier["daily_tokens"]:
            return {
                "error": {
                    "message": f"Daily token limit reached ({tier['daily_tokens']:,}). Upgrade your plan.",
                    "type": "quota_exceeded_error",
                }
            }

        return await forward_request(model, body, user.api_key, billing_type="sub", user_id=user.id)
    finally:
        db.close()


@router.get("/v1/sub/usage")
async def my_usage(auth=Depends(verify_sub_key)):
    """包月制用户查看自己的用量"""
    user, tier = auth
    db = next(get_db())
    try:
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_tokens = db.query(func.sum(UsageLog.total_tokens)).filter(
            UsageLog.api_key == user.api_key,
            UsageLog.billing_type == "sub",
            UsageLog.created_at >= today_start,
        ).scalar() or 0

        return {
            "tier": user.tier,
            "tier_name": tier["name"],
            "daily_tokens_limit": tier["daily_tokens"],
            "daily_tokens_used": int(today_tokens),
            "daily_tokens_remaining": max(0, tier["daily_tokens"] - int(today_tokens)),
            "qps": tier["qps"],
            "expires_at": user.expires_at.isoformat() if user.expires_at else "",
        }
    finally:
        db.close()
