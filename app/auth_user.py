# -*- coding: utf-8 -*-
"""Web 登录认证 — JWT"""

import jwt, time, os
from fastapi import HTTPException, Request

JWT_SECRET = os.environ.get("JWT_SECRET", "relay-secret-change-me")
JWT_EXPIRE = 86400 * 7  # 7天

def create_token(user_id: int) -> str:
    payload = {"user_id": user_id, "exp": int(time.time()) + JWT_EXPIRE}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def verify_token(request: Request) -> int:
    token = request.cookies.get("token") or request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="未登录")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return payload["user_id"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="登录已过期")
    except:
        raise HTTPException(status_code=401, detail="无效的Token")
