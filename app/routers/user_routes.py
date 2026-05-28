# -*- coding: utf-8 -*-
"""用户路由 — 注册(含邮箱验证/邀请码) + 登录 + 控制台 + 充值 + Key轮换 + IP绑定 + 裂变邀请"""

import hashlib, secrets, os, time
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from app.database import get_db, create_user, get_user_by_email, get_user_by_id
from app.database import add_calls, add_balance, get_user_daily_usage
from app.database import set_verify_token, verify_email, use_invite_code
from app.database import set_referral_code, get_user_by_referral_code, apply_referral, get_referral_stats
from app.database import rotate_api_key, set_ip_bind, log_registration, get_ip_reg_count
from app.auth_user import create_token, verify_token
from app.config_payment import PAYMENT_MODE, WECHAT_QR_URL, ALIPAY_QR_URL, PAYMENT_REMARK, ADMIN_CONTACT_QQ, REFUND_POLICY, COMPLIANCE_TEXT
from app.database import create_pending_recharge, get_pending_recharges, approve_recharge, reject_recharge
from app.config_paygo import (
    PACKAGES, PAYGO_TIERS, SIGNUP_FREE_CALLS, SIGNUP_BONUS_DESC,
    QQ_GROUP_TEXT, QQ_GROUP_NUMBER, BACKEND_SERVICES,
    REGISTER_IP_HOURLY_LIMIT, REGISTER_IP_DAILY_LIMIT, REGISTER_COOLDOWN_SECONDS,
    ENABLE_EMAIL_VERIFY, ENABLE_INVITE_CODE,
    REFERRAL_REWARD_CALLS, REFERRAL_REFEREE_BONUS, REFERRAL_CODE_LENGTH, REFERRAL_LINK_BASE,
)

router = APIRouter(prefix="/user", tags=["用户"])

TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "..", "templates")

def render(template: str, **kwargs) -> HTMLResponse:
    path = os.path.join(TEMPLATE_DIR, template)
    if not os.path.exists(path):
        return HTMLResponse(f"<h1>{template} 模板不存在</h1>", status_code=404)
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    for k, v in kwargs.items():
        html = html.replace("{{" + k + "}}", str(v))
    return HTMLResponse(content=html, media_type="text/html; charset=utf-8")


# ═══════════════════════════════════════════════════════
# 注册
# ═══════════════════════════════════════════════════════

@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request, ref: str = ""):
    bonus_html = ""
    if ref:
        bonus_html = f"""<div class="bonus-box">🎉 好友邀请链接！注册并验证邮箱后，你额外得 <strong>50</strong> 次，邀请人也得 <strong>100</strong> 次</div>"""
    else:
        bonus_html = """<div class="bonus-box">📧 注册并验证邮箱后，自动赠送 <strong>50</strong> 次免费调用<br><span style="font-size:12px;color:#888;">覆盖 DeepSeek / 通义千问 / Kimi / 混元 / 文心 / 豆包</span></div>"""
    return render("register.html", bonus_html=bonus_html)

@router.post("/register")
async def register(request: Request, email: str = Form(...), password: str = Form(...), password2: str = Form(...)):
    client_ip = request.client.host if request.client else "0.0.0.0"

    if password != password2:
        return JSONResponse({"error": "两次密码不一致"}, status_code=400)
    if len(password) < 6:
        return JSONResponse({"error": "密码至少6位"}, status_code=400)
    if "@" not in email or "." not in email:
        return JSONResponse({"error": "邮箱格式不正确"}, status_code=400)

    with get_db() as db:
        hourly = get_ip_reg_count(db, client_ip, 3600)
        daily = get_ip_reg_count(db, client_ip, 86400)
        if hourly >= REGISTER_IP_HOURLY_LIMIT:
            log_registration(db, client_ip, email, False, f"IP小时上限({hourly})")
            return JSONResponse({"error": "注册过于频繁，请稍后再试"}, status_code=429)
        if daily >= REGISTER_IP_DAILY_LIMIT:
            log_registration(db, client_ip, email, False, f"IP日上限({daily})")
            return JSONResponse({"error": "该网络今日注册已达上限"}, status_code=429)

        existing = get_user_by_email(db, email)
        if existing:
            log_registration(db, client_ip, email, False, "邮箱已注册")
            return JSONResponse({"error": "邮箱已注册"}, status_code=400)

        password_hash = hashlib.sha256(password.encode()).hexdigest()
        api_key = "sk-" + secrets.token_hex(24)
        user = create_user(db, email, password_hash, api_key)
        log_registration(db, client_ip, email, True, "成功")

        verify_token_str = secrets.token_urlsafe(32)
        set_verify_token(db, user["id"], verify_token_str)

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


# ═══════════════════════════════════════════════════════
# 邮箱验证
# ═══════════════════════════════════════════════════════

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
            if user and not user["referral_code"]:
                ref_code = secrets.token_hex(REFERRAL_CODE_LENGTH // 2)[:REFERRAL_CODE_LENGTH]
                set_referral_code(db, user["id"], ref_code)
                user = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()

            return render("verify_success.html",
                          api_key=user["api_key"] if user else "",
                          site_name="SkillAI",
                          qq_group_text=QQ_GROUP_TEXT)
        return HTMLResponse("<h2>验证链接无效或已过期</h2><p>请重新登录后发送验证邮件。</p>", status_code=400)


# ═══════════════════════════════════════════════════════
# 邀请码激活
# ═══════════════════════════════════════════════════════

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
# 充值页面
# ═══════════════════════════════════════════════════════

@router.get("/recharge", response_class=HTMLResponse)
async def recharge_page(request: Request):
    try:
        verify_token(request)
    except:
        return RedirectResponse("/user/login")

    return render("recharge.html",
                  wechat_qr=WECHAT_QR_URL or "/static/qr-placeholder.png",
                  alipay_qr=ALIPAY_QR_URL or "/static/qr-placeholder.png",
                  payment_remark=PAYMENT_REMARK,
                  admin_qq=ADMIN_CONTACT_QQ or "待配置",
                  refund_policy=REFUND_POLICY,
                  compliance_text=COMPLIANCE_TEXT,
                  )

@router.post("/recharge/manual")
async def recharge_manual(
    request: Request,
    mode: str = Form(...),
    tier: str = Form(...),
    txn_ref: str = Form(""),
    note: str = Form(""),
):
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)

    from app.config_paygo import PACKAGES, PAYGO_TIERS

    if mode == "package":
        if tier not in PACKAGES:
            return JSONResponse({"error": "无效套餐"}, status_code=400)
        pkg = PACKAGES[tier]
        amount = pkg["price"]
        detail = f"{pkg['name']} {pkg['calls']}次"
    elif mode == "paygo":
        tier_int = int(tier)
        if tier_int not in PAYGO_TIERS:
            return JSONResponse({"error": "无效档位"}, status_code=400)
        t = PAYGO_TIERS[tier_int]
        amount = tier_int
        detail = f"{t['name']}档 ¥{tier_int} {t['multiplier']}x"
    else:
        return JSONResponse({"error": "mode 必须为 package 或 paygo"}, status_code=400)

    if not txn_ref:
        return JSONResponse({"error": "请填写交易参考号"}, status_code=400)

    with get_db() as db:
        create_pending_recharge(db, user_id, amount, mode, tier, detail, txn_ref, note)

    print(f"[RECHARGE] 用户{user_id} 提交充值: {detail} | 参考号: {txn_ref}")
    return JSONResponse({"ok": True, "message": "付款凭证已提交，管理员核对后到账"})


@router.get("/recharge/history")
async def recharge_history(request: Request):
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)

    with get_db() as db:
        rows = get_pending_recharges(db, user_id)
        orders = []
        for r in rows:
            orders.append({
                "id": r["id"],
                "amount": r["amount"],
                "detail": r["detail"],
                "txn_ref": r["txn_ref"],
                "status": r["status"],
                "created_at": r["created_at"],
            })
        return {"orders": orders}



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
# 控制台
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

    referral_html = ""
    if user.get("referral_code"):
        stats = get_referral_stats(db, user_id)
        referral_html = f"""<div class="referral-box" style="background:#f6ffed;border:1px solid #b7eb8f;border-radius:10px;padding:16px;margin-bottom:16px;">
            <h3 style="margin:0 0 8px 0;">🎁 邀请好友，双方各得奖励</h3>
            <p>你的邀请链接：<code style="background:#fff;padding:4px 8px;border-radius:4px;">{REFERRAL_LINK_BASE}{user['referral_code']}</code></p>
            <p>已邀请 <b>{stats['total_invites']}</b> 人，累计获得 <b>{stats['total_earned_calls']}</b> 次奖励 | 每邀请1人奖 <b>{REFERRAL_REWARD_CALLS}</b> 次，对方也得 <b>{REFERRAL_REFEREE_BONUS}</b> 次</p>
        </div>"""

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
                  referral_html=referral_html,
                  email_verified="是" if user["email_verified"] else "否",
                  ip_bound=user["ip_bound"] or "未绑定",
                  )


# ═══════════════════════════════════════════════════════
# Key 管理
# ═══════════════════════════════════════════════════════

@router.post("/rotate-key")
async def rotate_key(request: Request):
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
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)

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
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)
    with get_db() as db:
        set_ip_bind(db, user_id, "")
    return JSONResponse({"ok": True, "message": "IP 绑定已取消"})


# ═══════════════════════════════════════════════════════
# 裂变邀请
# ═══════════════════════════════════════════════════════

@router.post("/apply-referral")
async def apply_ref(request: Request, code: str = Form(...)):
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)

    with get_db() as db:
        ok = apply_referral(db, user_id, code)
        if not ok:
            return JSONResponse({"error": "邀请码无效或已被使用"}, status_code=400)
        user = get_user_by_id(db, user_id)
        return JSONResponse({
            "ok": True,
            "message": f"邀请成功！你额外获得 {REFERRAL_REFEREE_BONUS} 次，邀请人获得 {REFERRAL_REWARD_CALLS} 次 🎉",
            "remaining_calls": user["remaining_calls"],
        })

@router.get("/referral-stats")
async def referral_stats(request: Request):
    try:
        user_id = verify_token(request)
    except:
        return JSONResponse({"error": "请先登录"}, status_code=401)

    with get_db() as db:
        user = get_user_by_id(db, user_id)
        stats = get_referral_stats(db, user_id)
        return {
            "referral_code": user.get("referral_code", ""),
            "referral_link": f"{REFERRAL_LINK_BASE}{user.get('referral_code', '')}",
            "total_invites": stats["total_invites"],
            "total_earned_calls": stats["total_earned_calls"],
            "reward_per_invite": REFERRAL_REWARD_CALLS,
            "recent": stats["recent"],
        }


# ═══════════════════════════════════════════════════════
# 充值
# ═══════════════════════════════════════════════════════

@router.post("/recharge")
async def recharge(request: Request, mode: str = Form(...), tier: str = Form(...)):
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
            return JSONResponse({
                "ok": True, "message": f"购买成功，+{pkg['calls']}次",
                "remaining_calls": str(user["remaining_calls"])
            })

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
            return JSONResponse({
                "ok": True, "message": f"充值成功 ¥{tier_int}",
                "balance": f'{user["paygo_balance"]:.2f}'
            })
        else:
            return JSONResponse({"error": "mode 必须为 package 或 paygo"}, status_code=400)


# ═══════════════════════════════════════════════════════
# 其他
# ═══════════════════════════════════════════════════════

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

    print(f"[EMAIL] 验证链接: /user/verify-email?token={verify_token_str}")
    return JSONResponse({"ok": True, "message": "验证邮件已重新发送，请查收"})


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
