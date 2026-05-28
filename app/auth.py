# -*- coding: utf-8 -*-
"""认证 — API Key Bearer Token"""

from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.database import get_db, get_user_by_api_key

security = HTTPBearer(auto_error=False)

def authenticate(credentials: HTTPAuthorizationCredentials = Security(security)):
    """API Key 认证中间件"""
    if not credentials:
        raise HTTPException(status_code=401, detail="缺少 API Key")
    api_key = credentials.credentials.replace("Bearer ", "").strip()
    with get_db() as db:
        user = get_user_by_api_key(db, api_key)
        if not user:
            raise HTTPException(status_code=403, detail="无效的 API Key")
        if user["banned"]:
            raise HTTPException(status_code=403, detail="账号已被封禁")
        return dict(user)
