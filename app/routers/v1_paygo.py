# -*- coding: utf-8 -*-
"""API 路由 — 次数包 + 按量双模式代理（含 input token 上限 + paygo-only 强制 + Key泄露检测）"""

import time
from fastapi import APIRouter, Depends, HTTPException, Request
from app.auth import authenticate
from app.config_paygo import (
    PACKAGES, PACKAGE_MODELS, PAYGO_ONLY_MODELS,
    PAYGO_TIERS, UPSTREAM_COST, SOFT_LIMIT, SOFT_LIMIT_TIER2,
    PACKAGE_INPUT_TOKEN_MAX, PACKAGE_LONG_REJECT_MSG,
    USER_DAILY_CALLS, RPM_LIMIT, SIGNUP_FREE_CALLS,
    KEY_ANOMALY_IP_COUNT, KEY_ANOMALY_MINUTES, KEY_ANOMALY_AUTO_FREEZE,
)
from app.config_routes import get_route, list_models
from app.proxy import proxy_request, count_tokens
from app.database import get_db, deduct_calls, deduct_balance, get_user_daily_usage
from app.database import log_key_ip, get_key_ip_count, freeze_user_by_key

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


def check_key_anomaly(db, api_key: str, client_ip: str):
    """Key 泄露检测：短时间内从多个不同IP调用 → 自动冻结"""
    log_key_ip(db, api_key, client_ip)
    distinct_ips = get_key_ip_count(db, api_key, KEY_ANOMALY_MINUTES)
    if distinct_ips >= KEY_ANOMALY_IP_COUNT:
        if KEY_ANOMALY_AUTO_FREEZE:
            freeze_user_by_key(db, api_key)
            raise HTTPException(
                status_code=403,
                detail="安全检测：您的 API Key 可能已泄露（短时间内多IP调用），已自动冻结。请联系客服解冻。"
            )
        else:
            print(f"[SECURITY] Key {api_key[:12]}... 异常：{distinct_ips} 个不同 IP")


def check_ip_bound(user: dict, client_ip: str):
    """IP 绑定校验"""
    bound = user.get("ip_bound", "")
    if bound and client_ip not in bound.split(","):
        raise HTTPException(
            status_code=403,
            detail="IP 不在绑定列表中。请登录控制台更新 IP 绑定，或取消 IP 绑定。"
        )


# ═══════════════════════════════════════════════════
# 路由
# ═══════════════════════════════════════════════════

@router.get("/models")
async def list_all_models():
    """列出所有可用模型"""
    all_models = []
    for m in list_models():
        route = get_route(m)
        cost = UPSTREAM_COST.get(m, 0)
        is_paygo_only = m in PAYGO_ONLY_MODELS
        all_models.append({
            "id": m,
            "provider": route["provider"],
            "package_eligible": route.get("package_eligible", False) and not is_paygo_only,
            "paygo_only": is_paygo_only,
            "desc": f"官方成本 ¥{cost}/百万token" + ("（仅按量）" if is_paygo_only else ""),
        })
    return {"object": "list", "data": all_models}


@router.post("/chat/completions")
async def chat_completions(request: Request, body: dict, user: dict = Depends(authenticate)):
    """OpenAI 兼容聊天接口 — 双模式计费 + 三重防护"""
    model = body.get("model", "")
    if model not in list_models():
        raise HTTPException(status_code=400, detail=f"不支持的模型: {model}")

    client_ip = request.client.host if request.client else "0.0.0.0"

    # 基础限流
    check_rate_limit(request, user)

    # IP 绑定校验
    check_ip_bound(user, client_ip)

    # 账号冻结检查
    if user.get("frozen"):
        raise HTTPException(status_code=403, detail="账号因安全原因被临时冻结，请联系客服解冻")

    route = get_route(model)

    # ═══════ 强制 paygo-only 模型 ═══════
    if model in PAYGO_ONLY_MODELS and user["remaining_calls"] > 0:
        # 有次数但模型只能用按量 → 不拦，但不会走次数包逻辑
        pass

    # ═══════ 次数包模型 input token 上限 ═══════
    if route.get("package_eligible") and model not in PAYGO_ONLY_MODELS and user["remaining_calls"] > 0:
        # 估算 input token（消息文本长度 / 4，中文约 / 1.5）
        messages = body.get("messages", [])
        est_input = sum(len(str(m.get("content", ""))) for m in messages) // 2  # 粗略估计
        if est_input > PACKAGE_INPUT_TOKEN_MAX:
            raise HTTPException(
                status_code=400,
                detail=PACKAGE_LONG_REJECT_MSG
            )

    # 转发到上游
    resp = await proxy_request(model, body)
    total_tokens = count_tokens(resp)

    with get_db() as db:
        # Key 泄露检测
        check_key_anomaly(db, user["api_key"], client_ip)

        # 判断计费模式
        is_paygo_only = model in PAYGO_ONLY_MODELS
        is_package_eligible = route.get("package_eligible", False) and not is_paygo_only

        if is_package_eligible and user["remaining_calls"] > 0:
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
            "INSERT INTO usage_logs (user_id, model, tokens_in, tokens_out, calls_used, cost, mode, client_ip) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], model,
             resp.get("usage", {}).get("prompt_tokens", 0),
             resp.get("usage", {}).get("completion_tokens", 0),
             calls_used, round(amount, 6), mode, client_ip)
        )

    return resp
