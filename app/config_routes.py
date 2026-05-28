## ============================================================
## config_routes.py — 上游模型路由（独立层）
## 所有模型供应商在此定义，与计费模式完全解耦
## ============================================================

import os
from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123456")

# ========== 上游 API Key ==========
UPSTREAM_KEYS = {
    # MiniMax 官方（直连）
    "minimax_official":   os.getenv("MINIMAX_API_KEY", ""),
    # MiniMax 中转站版（通过第三方中转，如 vultr 渠道）
    "minimax_relay":      os.getenv("MINIMAX_RELAY_KEY", ""),
    "deepseek":           os.getenv("DEEPSEEK_API_KEY", ""),
    "qwen":               os.getenv("QWEN_API_KEY", ""),
    "openai":             os.getenv("OPENAI_API_KEY", ""),
}

# ========== 模型路由表 ==========
# 每个模型指向具体供应商 + 上游模型名 + API 地址
# 注意: MiniMax 官方 和 MiniMax 中转站版 是两个不同的供应商
MODEL_ROUTES = {
    # ── MiniMax 官方（直连 api.minimax.chat）──
    "minimax-abab6.5s": {
        "provider": "minimax_official",
        "upstream": "abab6.5s",
        "url": "https://api.minimax.chat/v1/chat/completions",
        "base_model": "abab6.5s",
    },
    "minimax-abab5.5s": {
        "provider": "minimax_official",
        "upstream": "abab5.5s",
        "url": "https://api.minimax.chat/v1/chat/completions",
        "base_model": "abab5.5s",
    },
    "minimax-abab5.5": {
        "provider": "minimax_official",
        "upstream": "abab5.5",
        "url": "https://api.minimax.chat/v1/chat/completions",
        "base_model": "abab5.5",
    },

    # ── MiniMax 中转站版（通过第三方渠道，如 vultr）──
    # 参考 zzztoken 的 MiniMax-M2.5（vultr 提供）
    "minimax-relay-m2.5": {
        "provider": "minimax_relay",
        "upstream": "minimax-m2.5",
        "url": "https://api.minimax.chat/v1/chat/completions",  # 实际地址可能不同
        "base_model": "minimax-m2.5",
    },
    "minimax-relay-m2.7": {
        "provider": "minimax_relay",
        "upstream": "minimax-m2.7",
        "url": "https://api.minimax.chat/v1/chat/completions",
        "base_model": "minimax-m2.7",
    },

    # ── DeepSeek ──
    "deepseek-chat": {
        "provider": "deepseek",
        "upstream": "deepseek-chat",   # 将于 2026/07/24 弃用
        "url": "https://api.deepseek.com/v1/chat/completions",
        "base_model": "deepseek-chat",
    },
    "deepseek-reasoner": {
        "provider": "deepseek",
        "upstream": "deepseek-reasoner",  # 将于 2026/07/24 弃用
        "url": "https://api.deepseek.com/v1/chat/completions",
        "base_model": "deepseek-reasoner",
    },
    "deepseek-v4-flash": {
        "provider": "deepseek",
        "upstream": "deepseek-v4-flash",  # 新一代
        "url": "https://api.deepseek.com/v1/chat/completions",
        "base_model": "deepseek-v4-flash",
    },
    "deepseek-v4-pro": {
        "provider": "deepseek",
        "upstream": "deepseek-v4-pro",  # 新一代
        "url": "https://api.deepseek.com/v1/chat/completions",
        "base_model": "deepseek-v4-pro",
    },

    # ── 通义千问 ──
    "qwen-max": {
        "provider": "qwen",
        "upstream": "qwen-max",
        "url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "base_model": "qwen-max",
    },
    "qwen-plus": {
        "provider": "qwen",
        "upstream": "qwen-plus",
        "url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "base_model": "qwen-plus",
    },
    "qwen-turbo": {
        "provider": "qwen",
        "upstream": "qwen-turbo",
        "url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "base_model": "qwen-turbo",
    },

    # ── OpenAI ──
    "gpt-4o": {
        "provider": "openai",
        "upstream": "gpt-4o",
        "url": "https://api.openai.com/v1/chat/completions",
        "base_model": "gpt-4o",
    },
    "gpt-4o-mini": {
        "provider": "openai",
        "upstream": "gpt-4o-mini",
        "url": "https://api.openai.com/v1/chat/completions",
        "base_model": "gpt-4o-mini",
    },
}

# ========== 辅助函数 ==========
def get_available_models():
    """获取所有可用模型列表"""
    return list(MODEL_ROUTES.keys())

def get_provider_list():
    """获取所有供应商列表"""
    return list(set(r["provider"] for r in MODEL_ROUTES.values()))
