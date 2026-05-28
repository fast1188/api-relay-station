## ============================================================
## proxy.py — 代理转发（双模式支持）
## ============================================================

import httpx
from fastapi import HTTPException
from app.config_routes import MODEL_ROUTES, UPSTREAM_KEYS
from app.config_paygo import calculate_cost, FREE_TIER
from app.database import UsageLog, SessionLocal
from datetime import datetime


async def forward_request(
    model: str,
    body: dict,
    user_api_key: str,
    billing_type: str = "sub",  # "sub" = 包月, "paygo" = 按量
    user_id: int = 0,
):
    """转发请求到上游，并记录用量"""
    route = MODEL_ROUTES.get(model)
    if not route:
        raise HTTPException(400, f"Unsupported model: {model}")

    api_key = UPSTREAM_KEYS.get(route["provider"])
    if not api_key:
        raise HTTPException(502, f"Upstream {route['provider']} not configured")

    upstream_body = {**body, "model": route["upstream"]}
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(route["url"], json=upstream_body, headers=headers)
    except httpx.TimeoutException:
        raise HTTPException(504, "Upstream timeout after 120s")
    except Exception as e:
        raise HTTPException(502, f"Upstream error: {str(e)}")

    if resp.status_code != 200:
        raise HTTPException(resp.status_code, f"Upstream {resp.status_code}: {resp.text[:500]}")

    data = resp.json()
    usage = data.get("usage", {})

    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)
    total_tokens = usage.get("total_tokens", 0)

    # 计算费用（仅按量计费模式）
    cost = 0.0
    if billing_type == "paygo":
        cost = calculate_cost(model, prompt_tokens, completion_tokens)

    # 记录日志
    db = SessionLocal()
    try:
        log = UsageLog(
            user_id=user_id,
            billing_type=billing_type,
            api_key=user_api_key,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cost=cost,
            created_at=datetime.utcnow(),
        )
        db.add(log)

        # 按量模式：扣费
        if billing_type == "paygo" and cost > 0:
            from app.database import PayGoUser
            paygo_user = db.query(PayGoUser).filter(PayGoUser.api_key == user_api_key).first()
            if paygo_user:
                paygo_user.balance = round(paygo_user.balance - cost, 6)
                paygo_user.total_spent = round(paygo_user.total_spent + cost, 6)

        db.commit()
    finally:
        db.close()

    return data
