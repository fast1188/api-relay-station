# -*- coding: utf-8 -*-
\"\"\"上游转发 — httpx 异步代理\"\"\"

import httpx, time, os
from typing import Optional
from app.config_routes import get_route

# 环境变量中的上游 API Key
UPSTREAM_KEYS = {
    \"minimax\":  os.environ.get(\"MINIMAX_API_KEY\", \"\"),
    \"deepseek\": os.environ.get(\"DEEPSEEK_API_KEY\", \"\"),
    \"qwen\":     os.environ.get(\"QWEN_API_KEY\", \"\"),
    \"kimi\":     os.environ.get(\"KIMI_API_KEY\", \"\"),
    \"hunyuan\":  os.environ.get(\"HUNYUAN_API_KEY\", \"\"),
    \"baidu\":    os.environ.get(\"BAIDU_API_KEY\", \"\"),
    \"doubao\":   os.environ.get(\"DOUBAO_API_KEY\", \"\"),
}

async def proxy_request(model: str, body: dict, timeout: int = 60) -> dict:
    \"\"\"转发请求到上游并返回结果\"\"\"
    route = get_route(model)
    provider = route[\"provider\"]
    api_key = UPSTREAM_KEYS.get(provider, \"\")
    
    headers = {
        \"Authorization\": f\"Bearer {api_key}\",
        \"Content-Type\": \"application/json\",
    }
    
    url = f\"{route['base_url']}/chat/completions\"
    
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(url, json=body, headers=headers)
        resp.raise_for_status()
        return resp.json()

def count_tokens(response: dict) -> int:
    \"\"\"从响应中提取 token 用量\"\"\"
    usage = response.get(\"usage\", {})
    return usage.get(\"prompt_tokens\", 0) + usage.get(\"completion_tokens\", 0)
