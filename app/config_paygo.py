# -*- coding: utf-8 -*-
"""计费配置 — 次数资源包（主推） + 按量计费（开发者模式）"""

# ══════════════════════════════════════════════════════════
# 一、次数资源包（主推）
# ══════════════════════════════════════════════════════════

PACKAGES = {
    "trial":   {"name": "体验包", "price": 9.9,  "calls": 300,   "desc": "拉新入门"},
    "basic":   {"name": "普通包", "price": 29,   "calls": 1000,  "desc": "主力套餐"},
    "pro":     {"name": "进阶包", "price": 68,   "calls": 2500,  "desc": "高频使用"},
    "max":     {"name": "重度包", "price": 128,  "calls": 5000,  "desc": "工作室级别"},
}

# 次数包适用模型（对话模型）
PACKAGE_MODELS = [
    "deepseek-v4-flash",
    "qwen-plus", "qwen-turbo",
    "hunyuan-turbo",
    "ernie-speed",
    "doubao-lite", "doubao-pro",
]

# 软上限：单次超过此 token 算多次
SOFT_LIMIT = 8000          # ≤8000 tokens = 1次
SOFT_LIMIT_TIER2 = 32000   # 8001-32000 tokens = 2次
# >32000 tokens = 3次（或引导到按量模式）

def calc_call_cost(total_tokens: int) -> int:
    """根据 token 消耗计算扣除次数"""
    if total_tokens <= SOFT_LIMIT:
        return 1
    elif total_tokens <= SOFT_LIMIT_TIER2:
        return 2
    else:
        return 3

# ══════════════════════════════════════════════════════════
# 二、按量计费（开发者模式，弱显示）
# ══════════════════════════════════════════════════════════

PAYGO_TIERS = {
    10:  {"name": "小额", "multiplier": 1.60},
    50:  {"name": "常规", "multiplier": 1.45},
    100: {"name": "进阶", "multiplier": 1.30},
    300: {"name": "大额", "multiplier": 1.15},
}

# 仅按量的模型（长文本 / 推理）
PAYGO_ONLY_MODELS = [
    "deepseek-v4-pro",
    "qwen-max",
    "kimi-k2",
    "hunyuan-pro",
    "ernie-4.0-turbo",
]

# 上游官方成本（¥/百万token，blended 1:3 输入输出比）
UPSTREAM_COST = {
    "deepseek-v4-flash": 1.625,
    "deepseek-v4-pro":   6.5,
    "qwen-plus":         1.0,
    "qwen-max":          2.45,
    "qwen-turbo":        0.487,
    "kimi-k2":           4.875,
    "hunyuan-turbo":     1.475,
    "hunyuan-pro":       3.25,
    "ernie-4.0-turbo":   2.3,
    "ernie-speed":       0.825,
    "doubao-lite":       0.487,
    "doubao-pro":        1.225,
}

# ══════════════════════════════════════════════════════════
# 三、注册福利
# ══════════════════════════════════════════════════════════

SIGNUP_FREE_CALLS = 50   # 新用户送 50 次
SIGNUP_BONUS_DESC = "新用户赠送 50 次免费调用，覆盖所有对话模型"

# ══════════════════════════════════════════════════════════
# 四、风控限制
# ══════════════════════════════════════════════════════════

IP_DAILY_LIMIT = 2000     # 单 IP 日请求上限
USER_DAILY_CALLS = 5000   # 单账号日消耗上限
RPM_LIMIT = 60            # 每分钟请求数
TPM_LIMIT = 500000        # 每分钟 token 数

# ══════════════════════════════════════════════════════════
# 五、私域引流
# ══════════════════════════════════════════════════════════

QQ_GROUP_TEXT = "加入QQ群获取配置教程、最新模型动态、专属技术支持"
QQ_GROUP_NUMBER = ""  # 建群后填入

BACKEND_SERVICES = [
    {"name": "远程安装服务", "price": 19.9,  "desc": "NextChat / OpenWebUI / OpenClaw 远程部署"},
    {"name": "AI入门教程",   "price": 9.9,   "desc": "Prompt合集 + AI工具使用指南"},
    {"name": "全托管配置",   "price": 50,    "desc": "API接入 + 客户端配置一站式服务"},
]
