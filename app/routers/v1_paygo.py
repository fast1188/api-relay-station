## ============================================================
## routers/v1_paygo.py — 按量计费 API 路由（独立模块）
## ============================================================

from fastapi import APIRouter, Request, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from app.database import get_db, PayGoUser, RechargeLog, UsageLog
from app.auth import verify_paygo_key
from app.proxy import forward_request
from app.config_routes import MODEL_ROUTES
from app.config_paygo import (
    PAYGO_PRICING, RECHARGE_PLANS, FREE_TIER, calculate_cost, get_concurrency_tier
)

router = APIRouter()


@router.get("/v1/paygo/models")
async def list_models(auth=Depends(verify_paygo_key)):
    """按量计费用户可用的模型列表"""
    models_data = []
    for name, route in MODEL_ROUTES.items():
        if name in PAYGO_PRICING:
            price = PAYGO_PRICING[name]
            models_data.append({
                "id": name,
                "object": "model",
                "created": int(datetime.utcnow().timestamp()),
                "owned_by": route["provider"],
                "pricing": {
                    "input": price["input_price"],
                    "output": price["output_price"],
                    "unit": "¥/Mt",
                },
            })
    return {"object": "list", "data": models_data}


@router.post("/v1/paygo/chat/completions")
async def chat_completion(request: Request, body: dict, auth=Depends(verify_paygo_key)):
    """按量计费用户调用 API"""
    user = auth
    model = body.get("model", "")

    # 检查模型是否在定价表中
    if model not in PAYGO_PRICING:
        return {
            "error": {
                "message": f"Model '{model}' not available in pay-as-you-go mode",
                "type": "invalid_request_error",
            }
        }

    # 检查余额
    if user.balance <= 0 and user.total_spent >= FREE_TIER["initial_balance"]:
        return {
            "error": {
                "message": "Insufficient balance. Please recharge.",
                "type": "insufficient_balance",
                "recharge_url": "/v1/paygo/recharge",
            }
        }

    return await forward_request(model, body, user.api_key, billing_type="paygo", user_id=user.id)


@router.get("/v1/paygo/balance")
async def my_balance(auth=Depends(verify_paygo_key)):
    """查看余额和用量"""
    user = auth
    concurrency = get_concurrency_tier(user.balance)
    return {
        "balance": user.balance,
        "total_recharged": user.total_recharged,
        "total_spent": user.total_spent,
        "concurrency_tier": concurrency["name"],
        "qps": concurrency["qps"],
    }


@router.get("/v1/paygo/pricing")
async def get_pricing():
    """获取所有模型定价"""
    result = []
    for model, price in PAYGO_PRICING.items():
        result.append({
            "model": model,
            "input_price": price["input_price"],
            "output_price": price["output_price"],
            "unit": "¥/Mt",
            "provider": price["provider"],
        })
    return {"data": result}


@router.get("/v1/paygo/recharge/plans")
async def recharge_plans():
    """获取充值方案"""
    return {"data": RECHARGE_PLANS}


@router.post("/v1/paygo/recharge")
async def recharge(request: Request, auth=Depends(verify_paygo_key)):
    """充值（管理员手动充值，后续对接支付）"""
    user = auth
    body = await request.json()
    amount = body.get("amount", 0)
    if amount <= 0:
        raise HTTPException(400, "Invalid amount")

    # 查找对应充值档位
    plan = None
    for p in RECHARGE_PLANS:
        if p["amount"] == amount:
            plan = p
            break

    bonus = plan["bonus"] if plan else 0
    total = amount + bonus

    db = next(get_db())
    try:
        paygo_user = db.query(PayGoUser).filter(PayGoUser.id == user.id).first()
        paygo_user.balance = round(paygo_user.balance + total, 2)
        paygo_user.total_recharged = round(paygo_user.total_recharged + amount, 2)

        log = RechargeLog(
            user_id=user.id,
            api_key=user.api_key,
            amount=amount,
            bonus=bonus,
            method="manual",
            created_at=datetime.utcnow(),
        )
        db.add(log)
        db.commit()
        return {
            "status": "ok",
            "amount": amount,
            "bonus": bonus,
            "total_added": total,
            "new_balance": paygo_user.balance,
        }
    finally:
        db.close()
