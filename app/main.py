# -*- coding: utf-8 -*-
"""API 中转站 — 次数资源包 + 按量开发者模式"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routers import v1_paygo, admin, user_routes

app = FastAPI(
    title="API Relay Station",
    description="国内大模型统一接入 — 按次购买 / 按量计费",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_paygo.router)   # API 代理 + 计费
app.include_router(admin.router)      # 管理后台
app.include_router(user_routes.router) # 注册/登录/控制台

@app.on_event("startup")
async def startup():
    init_db()

@app.get("/")
async def root():
    return {
        "name": "API Relay Station",
        "billing": ["package", "paygo"],
        "models": "DeepSeek / Qwen / Kimi / 混元 / 文心 / 豆包",
        "docs": "/docs",
        "status": "running",
    }
