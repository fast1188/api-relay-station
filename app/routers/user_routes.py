## ============================================================
## routers/user_routes.py — 用户注册/登录/仪表盘
## 参考 zzztoken 模式: 邮箱注册 → 登录 → 获取 API Key
## ============================================================

from fastapi import APIRouter, Request, HTTPException, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from pathlib import Path
from app.database import SessionLocal, RegisteredUser
from app.auth_user import hash_password, verify_password, create_access_token, decode_access_token
from app.key_utils import generate_api_key

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))


def get_current_user(request: Request):
    """从 Cookie 中获取当前登录用户"""
    token = request.cookies.get("token")
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        return None
    db = SessionLocal()
    try:
        user = db.query(RegisteredUser).filter(RegisteredUser.id == payload.get("user_id")).first()
        return user
    finally:
        db.close()


# ── 注册页面 ──
@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request, error: str = "", ref: str = ""):
    user = get_current_user(request)
    if user:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse("register.html", {"request": request, "error": error, "ref": ref})


# ── 注册提交 ──
@router.post("/register")
async def register(request: Request, email: str = Form(...), password: str = Form(...), confirm: str = Form(...)):
    if password != confirm:
        return RedirectResponse("/register?error=两次密码输入不一致", status_code=302)
    if len(password) < 6:
        return RedirectResponse("/register?error=密码至少6位", status_code=302)

    db = SessionLocal()
    try:
        existing = db.query(RegisteredUser).filter(RegisteredUser.email == email).first()
        if existing:
            return RedirectResponse("/register?error=该邮箱已注册", status_code=302)

        import secrets
        api_key = generate_api_key()
        referral_code = "REF-" + secrets.token_hex(4).upper()

        user = RegisteredUser(
            email=email,
            username=email.split("@")[0],
            password_hash=hash_password(password),
            api_key=api_key,
            balance=1.0,  # 注册送 ¥1
            referral_code=referral_code,
        )
        db.add(user)
        db.flush()  # Get user.id before commit

        # 处理邀请码
        ref_code = (await request.form()).get("ref", "")
        if ref_code:
            referrer = db.query(RegisteredUser).filter(RegisteredUser.referral_code == ref_code).first()
            if referrer and referrer.id != user.id:
                # 邀请人 +¥2
                referrer.balance = round(referrer.balance + 2.0, 2)
                referrer.referral_earnings = round(referrer.referral_earnings + 2.0, 2)
                # 被邀请人额外 +¥2
                user.balance = round(user.balance + 2.0, 2)
                user.referred_by = ref_code
                # 记录
                log = __import__("app.database", fromlist=["ReferralLog"]).ReferralLog(
                    referrer_id=referrer.id, referee_id=user.id,
                    referrer_code=ref_code, referee_email=email,
                    reward=2.0,
                )
                db.add(log)

        db.commit()

        token = create_access_token({"user_id": user.id, "email": user.email})
        resp = RedirectResponse("/dashboard", status_code=302)
        resp.set_cookie(key="token", value=token, httponly=True, max_age=604800)
        return resp
    finally:
        db.close()


# ── 登录页面 ──
@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, error: str = ""):
    user = get_current_user(request)
    if user:
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse("login.html", {"request": request, "error": error})


# ── 登录提交 ──
@router.post("/login")
async def login(request: Request, email: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    try:
        user = db.query(RegisteredUser).filter(RegisteredUser.email == email).first()
        if not user or not verify_password(password, user.password_hash):
            return RedirectResponse("/login?error=邮箱或密码错误", status_code=302)

        user.last_login_at = __import__("datetime").datetime.utcnow()
        db.commit()

        token = create_access_token({"user_id": user.id, "email": user.email})
        resp = RedirectResponse("/dashboard", status_code=302)
        resp.set_cookie(key="token", value=token, httponly=True, max_age=604800)
        return resp
    finally:
        db.close()


# ── 仪表盘 ──
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=302)

    from app.database import UsageLog
    from sqlalchemy import func
    from datetime import datetime

    db = SessionLocal()
    try:
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_tokens = db.query(func.sum(UsageLog.total_tokens)).filter(
            UsageLog.api_key == user.api_key,
            UsageLog.created_at >= today_start,
        ).scalar() or 0

        # 邀请统计
        from app.database import ReferralLog
        referral_count = db.query(func.count(ReferralLog.id)).filter(
            ReferralLog.referrer_id == user.id
        ).scalar() or 0

        return templates.TemplateResponse("dashboard.html", {
            "request": request,
            "user": user,
            "api_key": user.api_key,
            "balance": user.balance,
            "today_tokens": int(today_tokens),
            "created_at": user.created_at.strftime("%Y-%m-%d") if user.created_at else "",
            "referral_code": user.referral_code or "",
            "referral_count": referral_count,
            "referral_earnings": user.referral_earnings or 0.0,
            "referral_link": f"/register?ref={user.referral_code}" if user.referral_code else "",
        })
    finally:
        db.close()


# ── 退出登录 ──
@router.get("/logout")
async def logout():
    resp = RedirectResponse("/login", status_code=302)
    resp.delete_cookie("token")
    return resp


# ── API: 获取自己的 Key ──
@router.get("/api/user/key")
async def get_my_key(request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(401, "Not logged in")
    return {"api_key": user.api_key, "balance": user.balance}
