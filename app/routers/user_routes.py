# -*- coding: utf-8 -*-
"""用户路由 — 注册 / 登录 / 控制台 / 充值"""

import hashlib, secrets, os
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from app.database import get_db, create_user, get_user_by_email, get_user_by_id
from app.database import add_calls, add_balance, get_user_daily_usage
from app.auth_user import create_token, verify_token
from app.config_paygo import (
    PACKAGES, PAYGO_TIERS, SIGNUP_FREE_CALLS,
    QQ_GROUP_TEXT, QQ_GROUP_NUMBER, BACKEND_SERVICES,
)

router = APIRouter(prefix="/user", tags=["用户"])

# ── 模板目录 ──
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "..", "templates")

def render(template: str, **kwargs) -> str:
    """简易模板渲染"""
    path = os.path.join(TEMPLATE_DIR, template)
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    for k, v in kwargs.items():
        html = html.replace("{{" + k + "}}", str(v))
    return html


# ── 注册 ──
@router.get("/register", response_class=HTMLResponse)
async def register_page():
    return render("register.html")

@router.post("/register")
async def register(
    email: str = Form(...),
    password: str = Form(...),
    password2: str = Form(...)
):
    if password != password2:
        return JSONResponse({"error": "两次密码不一致"}, status_code=400)
    if len(password) < 6:
        return JSONResponse({"error": "密码至少6位"}, status_code=400)
    
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    api_key = "sk-" + secrets.token_hex(24)
    
    with get_db() as db:
        existing = get_user_by_email(db, email)
        if existing:
            return JSONResponse({"error": "邮箱已注册"}, status_code=400)
        user = create_user(db, email, password_hash, api_key)
    
    token = create_token(user["id"])
    resp = JSONResponse({
        "ok": True,
        "message": f"注册成功，赠送 {SIGNUP_FREE_CALLS} 次免费调用",
        "api_key": api_key,
        "qq_group": QQ_GROUP_TEXT,
        "qq_number": QQ_GROUP_NUMBER,
        "services": BACKEND_SERVICES,
    })
    resp.set_cookie("token", token, httponly=True, max_age=86400*7)
    return resp


# ── 登录 ──
@router.get("/login", response_class=HTMLResponse)
async def login_page():
    return render("login.html")

@router.post("/login")
async def login(email: str = Form(...), password: str = Form(...)):
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    with get_db() as db:
        user = get_user_by_email(db, email)
        if not user or user["password_hash"] != password_hash:
            return JSONResponse({"error": "邮箱或密码错误"}, status_code=401)
        if user["banned"]:
            return JSONResponse({"error": "账号已被封禁"}, status_code=403)
    
    token = create_token(user["id"])
    resp = JSONResponse({"ok": True, "api_key": user["api_key"]})
    resp.set_cookie("token", token, httponly=True, max_age=86400*7)
    return resp


# ── 控制台/仪表盘 ──
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    try:
        user_id = verify_token(request)
    except:
        return RedirectResponse("/user/login")
    
    with get_db() as db:
        user = get_user_by_id(db, user_id)
        daily_used = get_user_daily_usage(db, user_id)
    
    # 构建服务列表 HTML
    services_html = ""
    for s in BACKEND_SERVICES:
        services_html += f'<div class="service-item"><b>{s["name"]}</b> ¥{s["price"]} — {s["desc"]}</div>'
    
    return render("dashboard.html",
        email=user["email"],
        api_key=user["api_key"],
        remaining_calls=str(user["remaining_calls"]),
        paygo_balance=f'{user["paygo_balance"]:.2f}',
        daily_used=str(daily_used),
        vip_tier=str(user["vip_tier"]),
        qq_group_text=QQ_GROUP_TEXT,
        qq_group_number=QQ_GROUP_NUMBER,
        services_html=services_html,
    )


# ── 充值（模拟，接支付后替换） ──
@router.post("/recharge")
async def recharge(
    request: Request,
    mode: str = Form(...),      # "package" or "paygo"
    tier: str = Form(...),      # "trial"/"basic"/"pro"/"max" or "10"/"50"/"100"/"300"
):
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)
    
    with get_db() as db:
        if mode == "package":
            if tier not in PACKAGES:
                return JSONResponse({"error": "无效套餐"}, status_code=400)
            pkg = PACKAGES[tier]
            add_calls(db, user_id, pkg["calls"])
            db.execute(
                "INSERT INTO recharge_logs (user_id, amount, mode, detail) VALUES (?, ?, ?, ?)",
                (user_id, pkg["price"], "package", f"{pkg['name']} {pkg['calls']}次")
            )
            return JSONResponse({"ok": True, "message": f"购买成功，+{pkg['calls']}次", "remaining_calls": str(get_user_by_id(db, user_id)["remaining_calls"])})
        
        elif mode == "paygo":
            tier_int = int(tier)
            if tier_int not in PAYGO_TIERS:
                return JSONResponse({"error": "无效充值档位"}, status_code=400)
            t = PAYGO_TIERS[tier_int]
            add_balance(db, user_id, tier_int)
            # 更新 vip_tier
            db.execute("UPDATE users SET vip_tier = ? WHERE id = ?", (tier_int, user_id))
            db.execute(
                "INSERT INTO recharge_logs (user_id, amount, mode, detail) VALUES (?, ?, ?, ?)",
                (user_id, tier_int, "paygo", f"{t['name']}档 {tier_int}元 {t['multiplier']}x")
            )
            return JSONResponse({"ok": True, "message": f"充值成功 ¥{tier_int}", "balance": f'{get_user_by_id(db, user_id)["paygo_balance"]:.2f}'})
        
        else:
            return JSONResponse({"error": "mode 必须为 package 或 paygo"}, status_code=400)


# ── API ──
@router.get("/me")
async def me(request: Request):
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "未登录"}, status_code=401)
    with get_db() as db:
        u = get_user_by_id(db, user_id)
        return {
            "email": u["email"],
            "api_key": u["api_key"],
            "remaining_calls": u["remaining_calls"],
            "paygo_balance": u["paygo_balance"],
            "vip_tier": u["vip_tier"],
        }
