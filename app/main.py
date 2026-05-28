## ============================================================
## main.py — 主入口（包月 + 按量 双模式）
## ============================================================

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routers import v1_sub, v1_paygo, admin, user_routes

app = FastAPI(
    title="AI API Relay",
    description="双模式 API 中转站 — 包月制 + 按量计费",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 路由注册 ──
# 包月制 API (主产品)
app.include_router(v1_sub.router)

# 按量计费 API (副线)
app.include_router(v1_paygo.router)

# 管理后台 (双模式管理)
app.include_router(admin.router)

# 用户注册/登录/仪表盘
app.include_router(user_routes.router)


@app.on_event("startup")
async def startup():
    init_db()


@app.get("/")
async def root():
    return {
        "name": "AI API Relay",
        "version": "2.0.0",
        "billing_modes": ["subscription", "pay_as_you_go"],
        "docs": "/docs",
        "status": "running",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
