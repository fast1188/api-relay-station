## ============================================================
## config_subscription.py — 包月制套餐配置（独立模块）
## 综合对标 7 家竞品数据
## ============================================================

# 竞品对标:
#   GetGoAPI:  $10-$99/月 (唯一有包月的)
#   zzztoken:  按次 $0.010-$0.500/次, 月均约¥30+
#   aihubmix:  按量 $0.003-$0.009/Mt, 重度月均>¥100
#   api2d:     按量 OpenAI官方1.5倍
#   jiekou.ai: 按量 Claude $4.75/Mt
#   next-api:  按量 Free→$1000升级
#   DeepSeek:  官方按量
#
# 策略: 包月制蓝海 + 低价渗透
#   体验版 ¥1   → 对标 zzztoken 限时0.0001元引流
#   基础版 ¥9.9 → 对标 zzztoken 月均¥30, 降67%
#   标准版 ¥29  → 对标 GetGoAPI $10≈¥72, 降60%
#   Pro   ¥59  → 对标 aihubmix 重度月均>¥100
#   至尊  ¥99  → 对标 GetGoAPI $99≈¥712

SUBSCRIPTION_TIERS = {
    "trial": {
        "name": "体验版",
        "price": 1,
        "models": ["minimax-abab5.5s", "deepseek-chat"],
        "qps": 1,
        "daily_tokens": 100000,
        "days": 3,
    },
    "basic": {
        "name": "基础版",
        "price": 9.9,
        "models": ["minimax-abab6.5s", "minimax-abab5.5s", "deepseek-chat", "qwen-turbo", "qwen-plus"],
        "qps": 2,
        "daily_tokens": 500000,
        "days": 30,
    },
    "standard": {
        "name": "标准版",
        "price": 29,
        "models": ["minimax-abab6.5s", "minimax-abab5.5s", "deepseek-chat", "deepseek-reasoner", "deepseek-v4-flash", "gpt-4o-mini", "qwen-plus"],
        "qps": 5,
        "daily_tokens": 2000000,
        "days": 30,
    },
    "pro": {
        "name": "专业版",
        "price": 59,
        "models": "__all__",
        "qps": 10,
        "daily_tokens": 5000000,
        "days": 30,
    },
    "ultimate": {
        "name": "至尊版",
        "price": 99,
        "models": "__all__",
        "qps": 20,
        "daily_tokens": 20000000,
        "days": 30,
    },
}

# 并发等级（参考 next-api.com 的 5 级体系）
#   Tier 1: $0     → 3 req/s
#   Tier 2: $50+   → 10 req/s
#   Tier 3: $200+  → 30 req/s + 5%折扣
#   Tier 4: $500+  → 60 req/s + 8%折扣
#   Tier 5: $1000+ → 100 req/s + 10%折扣
SUBSCRIPTION_CONCURRENCY_TIERS = [
    {"min_spend": 0,     "qps": 3,   "discount": 0},
    {"min_spend": 50,    "qps": 10,  "discount": 0},
    {"min_spend": 200,   "qps": 30,  "discount": 5},
    {"min_spend": 500,   "qps": 60,  "discount": 8},
    {"min_spend": 1000,  "qps": 100, "discount": 10},
]

def get_subscription_tier(tier_name: str):
    return SUBSCRIPTION_TIERS.get(tier_name)

def list_subscription_tiers():
    return [{"id": k, **v} for k, v in SUBSCRIPTION_TIERS.items()]
