# -*- coding: utf-8 -*-
"""计费配置 — 次数资源包（主推） + 按量计费（开发者模式）"""

# ══════════════════════════════════════════════════════════
# 零、注册风控（批量注册防刷）
# ══════════════════════════════════════════════════════════

REGISTER_IP_HOURLY_LIMIT = 3      # 同一IP每小时最多注册数
REGISTER_IP_DAILY_LIMIT = 5       # 同一IP每天最多注册数
REGISTER_COOLDOWN_SECONDS = 30    # 同IP两次注册最小间隔
ENABLE_EMAIL_VERIFY = True        # 开启邮箱验证才送次数
ENABLE_INVITE_CODE = False        # 是否开启邀请码模式（二选一：邮箱验证 or 邀请码）
INVITE_CODES = {}                 # {\"code\": {\"used\": False, \"created_by\": user_id}}
SIGNUP_FREE_CALLS = 50            # 新用户赠送次数（需验证后才能激活）
SIGNUP_BONUS_DESC = "注册需邮箱验证后激活 50 次免费调用"
UNVERIFIED_GRACE_DAYS = 2         # 未验证账号保留天数

# ══════════════════════════════════════════════════════════
# 零-A、Key 泄露防护
# ══════════════════════════════════════════════════════════

KEY_ANOMALY_IP_COUNT = 5          # 同一Key短时间内从超过N个不同IP调用=异常
KEY_ANOMALY_MINUTES = 60          # 异常检测窗口（分钟）
KEY_ANOMALY_AUTO_FREEZE = True    # 异常时自动冻结Key并邮件通知
KEY_LEAK_CHECK_INTERVAL = 300     # GitHub泄露扫描间隔（秒），接入GitHub Secret Scanning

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
    "sensenova-u1-fast",\n    "deepseek-chat",\n    "deepseek-v4-flash",
    "qwen-plus", "qwen-turbo",
    "hunyuan-turbo",
    "ernie-speed",
    "doubao-lite", "doubao-pro",
]

# 软上限：单次超过此 token 算多次
SOFT_LIMIT = 8000          # ≤8000 tokens = 1次
SOFT_LIMIT_TIER2 = 32000   # 8001-32000 tokens = 2次
# >32000 tokens = 3次（或引导到按量模式）

# 次数包模型单次 input token 硬上限
PACKAGE_INPUT_TOKEN_MAX = 16000   # 超过此值拒绝，引导到按量模式
PACKAGE_LONG_REJECT_MSG = "当前请求内容过长（超过16000 token），请切换到开发者按量模式使用长文本模型（kimi-k2 / deepseek-v4-pro 等）"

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
    "sensenova-u1-fast",\n    "deepseek-chat",\n    "sensenova-u1-fast": 1.0,\n    "deepseek-chat": 1.0,\n    "deepseek-v4-flash": 1.625,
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

# SIGNUP_FREE_CALLS 在顶部已定义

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
# 邀请裂变
REFERRAL_REWARD_CALLS = 100      # 邀请人奖励次数
REFERRAL_REFEREE_BONUS = 50      # 被邀请人额外奖励（叠加在验证赠送之上）
REFERRAL_CODE_LENGTH = 8         # 邀请码长度
REFERRAL_LINK_BASE = "https://www.skillai.top/register?ref="  # 邀请链接前缀

