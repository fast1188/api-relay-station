## ============================================================
## config_paygo.py — 按量计费配置（独立模块）
## 参考 zzztoken / aihubmix / jiekou.ai 的按量/按次定价
## ============================================================

# ========== 按量计费定价 ==========
# 参考竞品:
#   aihubmix: $0.003-$0.009/Mt
#   zzztoken: $0.010-$0.500/次
#   jiekou.ai: Claude 4.7 $4.75/Mt 输入 / $23.75/Mt 输出
#   next-api: Free → $50+ → $200+ → $500+ → $1000+

# 按量计费模式: 用户预充值，按 token 消耗扣费
# 价格单位: 人民币 元/百万token (¥/Mt)

PAYGO_PRICING = {
    # ── MiniMax 官方 ──
    "minimax-abab6.5s": {
        "input_price": 0.5,       # ¥0.5/百万输入token
        "output_price": 1.5,      # ¥1.5/百万输出token
        "provider": "minimax_official",
    },
    "minimax-abab5.5s": {
        "input_price": 0.3,
        "output_price": 1.0,
        "provider": "minimax_official",
    },

    # ── MiniMax 中转站版（通过第三方渠道）──
    # 参考 zzztoken: $0.010/次，我们定价更低
    "minimax-relay-m2.5": {
        "input_price": 0.2,
        "output_price": 0.8,
        "provider": "minimax_relay",
    },
    "minimax-relay-m2.7": {
        "input_price": 0.3,
        "output_price": 1.0,
        "provider": "minimax_relay",
    },

    # ── DeepSeek ──
    "deepseek-chat": {
        "input_price": 0.3,
        "output_price": 0.8,
        "provider": "deepseek",
    },
    "deepseek-reasoner": {
        "input_price": 0.5,
        "output_price": 1.5,
        "provider": "deepseek",
    },
    "deepseek-v4-flash": {
        "input_price": 0.4,
        "output_price": 1.2,
        "provider": "deepseek",
    },
    "deepseek-v4-pro": {
        "input_price": 0.8,
        "output_price": 2.5,
        "provider": "deepseek",
    },

    # ── 通义千问 ──
    "qwen-max": {
        "input_price": 1.0,
        "output_price": 3.0,
        "provider": "qwen",
    },
    "qwen-plus": {
        "input_price": 0.5,
        "output_price": 1.5,
        "provider": "qwen",
    },
    "qwen-turbo": {
        "input_price": 0.2,
        "output_price": 0.5,
        "provider": "qwen",
    },

    # ── OpenAI ──
    "gpt-4o": {
        "input_price": 2.0,
        "output_price": 8.0,
        "provider": "openai",
    },
    "gpt-4o-mini": {
        "input_price": 0.5,
        "output_price": 2.0,
        "provider": "openai",
    },
}

# ========== 充值档位 ==========
# 参考 zzztoken 的充值倍率设计、next-api 的消费等级
RECHARGE_PLANS = [
    {"amount": 10,   "bonus": 0,   "name": "小额体验"},
    {"amount": 50,   "bonus": 5,   "name": "标准充值"},    # 送 ¥5
    {"amount": 100,  "bonus": 15,  "name": "超值套餐"},    # 送 ¥15
    {"amount": 500,  "bonus": 100, "name": "专业套餐"},    # 送 ¥100
]

# ========== 免费额度（引流用，参考 next-api 的 Free Tier） ==========
FREE_TIER = {
    "initial_balance": 1.0,      # 注册送 ¥1 体验金
    "daily_free_quota": 10000,   # 每天前 1万 token 免费
    "free_models": [             # 免费可用的模型
        "minimax-abab5.5s",
        "deepseek-chat",
        "qwen-turbo",
    ],
}

# ========== 并发等级（按累计消费自动升级） ==========
# 参考 next-api.com 的 Tier 体系
PAYGO_CONCURRENCY_TIERS = [
    {"min_balance": 0,     "qps": 3,   "name": "Free"},
    {"min_balance": 10,    "qps": 10,  "name": "Bronze"},
    {"min_balance": 50,    "qps": 30,  "name": "Silver"},
    {"min_balance": 200,   "qps": 60,  "name": "Gold"},
    {"min_balance": 500,   "qps": 100, "name": "Platinum"},
]

def get_paygo_price(model: str):
    """获取模型的按量定价"""
    return PAYGO_PRICING.get(model)

def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """计算一次调用的费用"""
    price = PAYGO_PRICING.get(model)
    if not price:
        return 0
    input_cost = (prompt_tokens / 1000000) * price["input_price"]
    output_cost = (completion_tokens / 1000000) * price["output_price"]
    return round(input_cost + output_cost, 6)

def get_concurrency_tier(balance: float):
    """根据余额获取并发等级"""
    for tier in reversed(PAYGO_CONCURRENCY_TIERS):
        if balance >= tier["min_balance"]:
            return tier
    return PAYGO_CONCURRENCY_TIERS[0]
