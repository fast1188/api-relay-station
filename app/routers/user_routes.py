# -*- coding: utf-8 -*-
"""用户路由 — 注册（含邮箱验证/邀请码）+ 登录 + 控制台 + 充值 + Key轮换 + IP绑定"""

import hashlib, secrets, os, time
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from app.database import get_db, create_user, get_user_by_email, get_user_by_id
from app.database import add_calls, add_balance, get_user_daily_usage
from app.database import set_verify_token, verify_email, use_invite_code
from app.database import rotate_api_key, set_ip_bind, log_registration, get_ip_reg_count
from app.auth_user import create_token, verify_token
from app.config_paygo import (
    PACKAGES, PAYGO_TIERS, SIGNUP_FREE_CALLS, SIGNUP_BONUS_DESC,
    QQ_GROUP_TEXT, QQ_GROUP_NUMBER, BACKEND_SERVICES,
    REGISTER_IP_HOURLY_LIMIT, REGISTER_IP_DAILY_LIMIT, REGISTER_COOLDOWN_SECONDS,
    ENABLE_EMAIL_VERIFY, ENABLE_INVITE_CODE,
)

router = APIRouter(prefix="/user", tags=["用户"])

TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "..", "templates")

def render(template: str, **kwargs) -> str:
    path = os.path.join(TEMPLATE_DIR, template)
    if not os.path.exists(path):
        return f"<h1>{template} 模板不存在</h1>"
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    for k, v in kwargs.items():
        html = html.replace("{{" + k + "}}", str(v))
    return html


# ═══════════════════════════════════════════════════════
# 注册（含风控 + 邮箱验证 / 邀请码）
# ═══════════════════════════════════════════════════════

@router.get("/register", response_class=HTMLResponse)
async def register_page():
    return render("register.html")

@router.post("/register")
async def register(request: Request, email: str = Form(...), password: str = Form(...), password2: str = Form(...)):
    client_ip = request.client.host if request.client else "0.0.0.0"

    # 基础校验
    if password != password2:
        log_registration(get_db().__enter__(), client_ip, email, False, "密码不一致"); return JSONResponse({"error": "两次密码不一致"}, status_code=400)
    if len(password) < 6:
        return JSONResponse({"error": "密码至少6位"}, status_code=400)
    if "@" not in email or "." not in email:
        return JSONResponse({"error": "邮箱格式不正确"}, status_code=400)

    with get_db() as db:
        # IP 注册频率检查
        hourly = get_ip_reg_count(db, client_ip, 3600)
        daily = get_ip_reg_count(db, client_ip, 86400)
        if hourly >= REGISTER_IP_HOURLY_LIMIT:
            log_registration(db, client_ip, email, False, f"IP小时上限({hourly})")
            return JSONResponse({"error": "注册过于频繁，请稍后再试"}, status_code=429)
        if daily >= REGISTER_IP_DAILY_LIMIT:
            log_registration(db, client_ip, email, False, f"IP日上限({daily})")
            return JSONResponse({"error": "该网络今日注册已达上限"}, status_code=429)

        # 邮箱唯一性
        existing = get_user_by_email(db, email)
        if existing:
            log_registration(db, client_ip, email, False, "邮箱已注册")
            return JSONResponse({"error": "邮箱已注册"}, status_code=400)

        # 创建用户
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        api_key = "sk-" + secrets.token_hex(24)
        user = create_user(db, email, password_hash, api_key)
        log_registration(db, client_ip, email, True, "成功")

        # 邮箱验证令牌
        verify_token_str = secrets.token_urlsafe(32)
        set_verify_token(db, user["id"], verify_token_str)

    # JWT 登录
    token = create_token(user["id"])
    resp = JSONResponse({
        "ok": True,
        "message": f"注册成功！请查收邮箱验证邮件（{email}），验证后自动获得 {SIGNUP_FREE_CALLS} 次免费调用",
        "api_key": api_key,
        "verify_required": True,
        "bonus_desc": SIGNUP_BONUS_DESC,
        "qq_group": QQ_GROUP_TEXT,
        "qq_number": QQ_GROUP_NUMBER,
        "services": BACKEND_SERVICES,
    })
    resp.set_cookie("token", token, httponly=True, max_age=86400 * 7)
    return resp


# ── 邮箱验证接口 ──
@router.get("/verify-email", response_class=HTMLResponse)
async def verify_email_route(token: str = ""):
    if not token:
        return HTMLResponse("<h2>缺少验证令牌</h2>", status_code=400)
    with get_db() as db:
        ok = verify_email(db, token)
        if ok:
            user = db.execute(
                "SELECT * FROM users WHERE email_verify_token = ?", (token,)
            ).fetchone()
            return render("verify_success.html",
                          api_key=user["api_key"] if user else "",
                          site_name="SkillAI",
                          qq_group_text=QQ_GROUP_TEXT)
        return HTMLResponse("<h2>验证链接无效或已过期</h2><p>请重新登录后发送验证邮件。</p>", status_code=400)


# ── 邀请码激活 ──
@router.post("/activate-invite")
async def activate_invite(request: Request, code: str = Form(...)):
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)
    with get_db() as db:
        if not use_invite_code(db, user_id, code):
            return JSONResponse({"error": "邀请码无效或已被使用"}, status_code=400)
        return JSONResponse({"ok": True, "message": f"邀请码激活成功，已赠送 {SIGNUP_FREE_CALLS} 次免费调用！"})


# ═══════════════════════════════════════════════════════
# 登录
# ═══════════════════════════════════════════════════════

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
        if user["frozen"]:
            return JSONResponse({"error": "账号因安全原因被临时冻结，请联系客服"}, status_code=403)

    token = create_token(user["id"])
    resp = JSONResponse({
        "ok": True,
        "api_key": user["api_key"],
        "email_verified": bool(user["email_verified"]),
        "remaining_calls": user["remaining_calls"],
        "paygo_balance": user["paygo_balance"],
        "verify_hint": "邮箱未验证，50次免费调用尚未激活" if not user["email_verified"] else "",
    })
    resp.set_cookie("token", token, httponly=True, max_age=86400 * 7)
    return resp


# ═══════════════════════════════════════════════════════
# 控制台 / 仪表盘
# ═══════════════════════════════════════════════════════

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    try:
        user_id = verify_token(request)
    except:
        return RedirectResponse("/user/login")

    with get_db() as db:
        user = get_user_by_id(db, user_id)
        daily_used = get_user_daily_usage(db, user_id)

    services_html = ""
    for s in BACKEND_SERVICES:
        services_html += f'<div class="service-item"><b>{s["name"]}</b> ¥{s["price"]} — {s["desc"]}</div>'

    verify_warning = ""
    if not user["email_verified"]:
        verify_warning = f'<div style="background:#fff3cd;padding:12px;border-radius:6px;margin-bottom:16px;">⚠️ 邮箱未验证，<b>{SIGNUP_FREE_CALLS}</b>次免费调用未激活 — <a href="/user/send-verify">重新发送验证邮件</a></div>'

    frozen_warning = ""
    if user["frozen"]:
        frozen_warning = '<div style="background:#f8d7da;padding:12px;border-radius:6px;margin-bottom:16px;">⚠️ 您的 Key 因安全检测被临时冻结，请联系客服解冻</div>'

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
                  verify_warning=verify_warning,
                  frozen_warning=frozen_warning,
                  email_verified="是" if user["email_verified"] else "否",
                  ip_bound=user["ip_bound"] or "未绑定",
                  )


# ═══════════════════════════════════════════════════════
# Key 管理
# ═══════════════════════════════════════════════════════

@router.post("/rotate-key")
async def rotate_key(request: Request):
    """一键轮换 API Key（旧Key立即失效）"""
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)

    new_key = "sk-" + secrets.token_hex(24)
    with get_db() as db:
        rotate_api_key(db, user_id, new_key)

    return JSONResponse({
        "ok": True,
        "message": "Key 已轮换，旧 Key 已失效，请更新你的客户端配置",
        "new_api_key": new_key,
    })


@router.post("/bind-ip")
async def bind_ip(request: Request, ips: str = Form("")):
    """绑定常用 IP（逗号分隔多个IP），非绑定IP调用将被拒绝"""
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)

    # 自动加入当前请求 IP
    client_ip = request.client.host if request.client else ""
    if client_ip and client_ip not in ips:
        ips = (ips + "," + client_ip).strip(",") if ips else client_ip

    with get_db() as db:
        set_ip_bind(db, user_id, ips)

    return JSONResponse({
        "ok": True,
        "message": f"IP 绑定成功：{ips}。非绑定 IP 的请求将被拒绝。",
        "bound_ips": ips,
    })


@router.post("/unbind-ip")
async def unbind_ip(request: Request):
    """取消 IP 绑定"""
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)

    with get_db() as db:
        set_ip_bind(db, user_id, "")

    return JSONResponse({"ok": True, "message": "IP 绑定已取消"})


# ═══════════════════════════════════════════════════════
# 充值（模拟，接支付后替换）
# ═══════════════════════════════════════════════════════

@router.post("/recharge")
async def recharge(
        request: Request,
        mode: str = Form(...),
        tier: str = Form(...),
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
            user = get_user_by_id(db, user_id)
            return JSONResponse({"ok": True, "message": f"购买成功，+{pkg['calls']}次",
                                 "remaining_calls": str(user["remaining_calls"])})

        elif mode == "paygo":
            tier_int = int(tier)
            if tier_int not in PAYGO_TIERS:
                return JSONResponse({"error": "无效充值档位"}, status_code=400)
            t = PAYGO_TIERS[tier_int]
            add_balance(db, user_id, tier_int)
            db.execute("UPDATE users SET vip_tier = ? WHERE id = ?", (tier_int, user_id))
            db.execute(
                "INSERT INTO recharge_logs (user_id, amount, mode, detail) VALUES (?, ?, ?, ?)",
                (user_id, tier_int, "paygo", f"{t['name']}档 {tier_int}元 {t['multiplier']}x")
            )
            user = get_user_by_id(db, user_id)
            return JSONResponse({"ok": True, "message": f"充值成功 ¥{tier_int}",
                                 "balance": f'{user["paygo_balance"]:.2f}'})
        else:
            return JSONResponse({"error": "mode 必须为 package 或 paygo"}, status_code=400)


# ── 重发验证邮件 ──
@router.get("/send-verify")
async def send_verify(request: Request):
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)

    with get_db() as db:
        user = get_user_by_id(db, user_id)
        if user["email_verified"]:
            return JSONResponse({"ok": True, "message": "邮箱已验证，无需重复验证"})
        verify_token_str = secrets.token_urlsafe(32)
        set_verify_token(db, user_id, verify_token_str)

    # TODO: 实际发送邮件（SMTP）
    print(f"[EMAIL] 验证链接: /user/verify-email?token={verify_token_str}")
    return JSONResponse({"ok": True, "message": "验证邮件已重新发送，请查收"})


# ── API: 获取用户信息 ──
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
            "email_verified": bool(u["email_verified"]),
            "frozen": bool(u["frozen"]),
            "ip_bound": u["ip_bound"] or "",
        }
