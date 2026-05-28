# -*- coding: utf-8 -*-
"""认证 — API Key Bearer Token（含 IP 绑定 + 冻结检查 + Key 泄露检测）"""

from fastapi import HTTPException, Security, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.database import get_db, get_user_by_api_key

security = HTTPBearer(auto_error=False)


def authenticate(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Security(security)
):
    """API Key 认证中间件 + 三重安全检查"""
    if not credentials:
        raise HTTPException(status_code=401, detail="缺少 API Key")

    api_key = credentials.credentials.replace("Bearer ", "").strip()

    with get_db() as db:
        user = get_user_by_api_key(db, api_key)
        if not user:
            raise HTTPException(status_code=403, detail="无效的 API Key")

        # 封禁检查
        if user["banned"]:
            raise HTTPException(status_code=403, detail="账号已被封禁")

        # 冻结检查（Key 泄露自动冻结）
        if user.get("frozen"):
            raise HTTPException(status_code=403,
                                detail="安全检测：您的 API Key 可能已泄露，已自动冻结。请登录控制台轮换 Key 或联系客服解冻。")

        # IP 绑定检查
        bound_ips = user.get("ip_bound", "")
        if bound_ips:
            client_ip = request.client.host if request.client else ""
            if client_ip not in bound_ips.split(","):
                raise HTTPException(status_code=403,
                                    detail=f"IP {client_ip} 未在绑定列表中，请登录控制台更新 IP 绑定")

        return dict(user)
