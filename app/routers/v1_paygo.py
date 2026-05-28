# -*- coding: utf-8 -*-
"""API 路由 — 次数包 + 按量双模式代理"""

import time
from fastapi import APIRouter, Depends, HTTPException, Request
from app.auth import authenticate
from app.config_paygo import (
    PACKAGES, PACKAGE_MODELS, PAYGO_ONLY_MODELS,
    PAYGO_TIERS, UPSTREAM_COST, SOFT_LIMIT, SOFT_LIMIT_TIER2,
    SIGNUP_FREE_CALLS, IP_DAILY_LIMIT, USER_DAILY_CALLS, RPM_LIMIT,
)
from app.config_routes import get_route, list_models
from app.proxy import proxy_request, count_tokens
from app.database import get_db, deduct_calls, deduct_balance, get_user_daily_usage

router = APIRouter(prefix="/v1", tags=["API"])

# ── 简易 IP 限流 ──
_ip_counters: dict = {}

def check_rate_limit(request: Request, user: dict):
    """IP + 用户双重限流"""
    client_ip = request.client.host
    
    # IP 限制
    key = f"ip:{client_ip}:{int(time.time()) // 60}"
    count = _ip_counters.get(key, 0)
    if count > RPM_LIMIT:
        raise HTTPException(status_code=429, detail="请求过于频繁，请稍后再试")
    _ip_counters[key] = count + 1
    
    # 用户日限制
    with get_db() as db:
        daily = get_user_daily_usage(db, user["id"])
        if daily >= USER_DAILY_CALLS:
            raise HTTPException(status_code=429, detail="今日调用已达上限")


@router.get("/models")
async def list_all_models():
    """列出所有可用模型"""
    all_models = []
    for m in list_models():
        route = get_route(m)
        cost = UPSTREAM_COST.get(m, 0)
        all_models.append({
            "id": m,
            "provider": route["provider"],
            "package_eligible": route.get("package_eligible", False),
            "desc": f"官方成本 ¥{cost}/百万token",
        })
    return {"object": "list", "data": all_models}


@router.post("/chat/completions")
async def chat_completions(request: Request, body: dict, user: dict = Depends(authenticate)):
    """OpenAI 兼容聊天接口 — 双模式计费"""
    model = body.get("model", "")
    if model not in list_models():
        raise HTTPException(status_code=400, detail=f"不支持的模型: {model}")
    
    check_rate_limit(request, user)
    route = get_route(model)
    
    # 转发到上游
    resp = await proxy_request(model, body)
    total_tokens = count_tokens(resp)
    
    with get_db() as db:
        # 判断计费模式
        if route["package_eligible"] and user["remaining_calls"] > 0:
            # ── 次数包模式 ──
            calls = 1
            if total_tokens > SOFT_LIMIT:
                calls = 2
            if total_tokens > SOFT_LIMIT_TIER2:
                calls = 3
            
            if not deduct_calls(db, user["id"], calls):
                # 次数不足，降级到按量
                cost_price = UPSTREAM_COST.get(model, 1.0)
                tier = user["vip_tier"] or 10
                multiplier = PAYGO_TIERS.get(tier, {}).get("multiplier", 1.6)
                amount = total_tokens / 1_000_000 * cost_price * multiplier
                if not deduct_balance(db, user["id"], amount):
                    raise HTTPException(status_code=402, detail="次数余额不足，按量余额也不足，请充值")
                mode = "paygo_fallback"
                calls_used = 0
            else:
                mode = "package"
                calls_used = calls
                amount = 0
        else:
            # ── 按量模式 ──
            cost_price = UPSTREAM_COST.get(model, 1.0)
            tier = user["vip_tier"] or 10
            multiplier = PAYGO_TIERS.get(tier, {}).get("multiplier", 1.6)
            amount = total_tokens / 1_000_000 * cost_price * multiplier
            if not deduct_balance(db, user["id"], amount):
                raise HTTPException(status_code=402, detail="余额不足，请充值")
            mode = "paygo"
            calls_used = 0
        
        # 记录用量
        db.execute(
            "INSERT INTO usage_logs (user_id, model, tokens_in, tokens_out, calls_used, cost, mode) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], model, 
             resp.get("usage", {}).get("prompt_tokens", 0),
             resp.get("usage", {}).get("completion_tokens", 0),
             calls_used, round(amount, 6), mode)
        )
    
    return resp
