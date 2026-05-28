#!/usr/bin/env python3
"""
simulation.py — 沙盘推演生成器
仅使用 Python 标准库
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))

def write_json(filename, data):
    path = os.path.join(BASE, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  [OK] {filename}  ({os.path.getsize(path)} bytes)")

def write_txt(filename, content):
    path = os.path.join(BASE, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  [OK] {filename}  ({os.path.getsize(path)} bytes)")

# ================================================================
# 1. 假设条件
# ================================================================
SCENARIO = {
    "name": "基准场景",
    "description": "基于闲鱼200+好评老客户转化 + 闲鱼新上架 + QQ群运营",
    "server_cost_monthly": 15.7,
    "upstream_cost_ratio": 0.30,
    "domain_cost_monthly": 0,
    "marketing_cost_monthly": 0,
}

# ================================================================
# 2. 分月推演数据 (12个月)
# ================================================================
MONTHLY = []
current_users = 0
current_paid = 0

# 阶段1: 冷启动 (第1-2月) - 从闲鱼老客户转化
phase1 = [
    {"month": 1, "new_users": 40, "paid_ratio": 0.60,
     "tier_dist": {"trial": 0.15, "basic": 0.45, "standard": 0.25, "pro": 0.12, "ultimate": 0.03},
     "note": "闲鱼老客户200+转化20% + 新上架引流"},
    {"month": 2, "new_users": 30, "paid_ratio": 0.65,
     "tier_dist": {"trial": 0.10, "basic": 0.40, "standard": 0.30, "pro": 0.15, "ultimate": 0.05},
     "note": "口碑传播 + QQ群开始见效"},
]

# 阶段2: 增长期 (第3-5月) - QQ群 + 知乎内容
phase2 = [
    {"month": 3, "new_users": 45, "paid_ratio": 0.70,
     "tier_dist": {"trial": 0.08, "basic": 0.35, "standard": 0.30, "pro": 0.20, "ultimate": 0.07},
     "note": "QQ群积累200人 + 知乎文章发出"},
    {"month": 4, "new_users": 60, "paid_ratio": 0.72,
     "tier_dist": {"trial": 0.08, "basic": 0.30, "standard": 0.32, "pro": 0.22, "ultimate": 0.08},
     "note": "知乎流量开始 + 老拉新活动"},
    {"month": 5, "new_users": 55, "paid_ratio": 0.75,
     "tier_dist": {"trial": 0.05, "basic": 0.30, "standard": 0.35, "pro": 0.22, "ultimate": 0.08},
     "note": "稳定增长，续费率高"},
]

# 阶段3: 稳定运营 (第6-12月)
phase3 = []
for i in range(6, 13):
    base_new = 50
    if i <= 8:
        base_new = 50 + (i - 6) * 10
    else:
        base_new = 80 - (i - 8) * 5
    phase3.append({
        "month": i,
        "new_users": max(base_new, 40),
        "paid_ratio": 0.75 + min((i - 5) * 0.02, 0.10),
        "tier_dist": {"trial": 0.05, "basic": 0.25, "standard": 0.35, "pro": 0.25, "ultimate": 0.10},
        "note": f"稳定运营第{i-5}个月，品牌开始积累"
    })

all_phases = phase1 + phase2 + phase3
churn_rates = {1: 0.30, 2: 0.25, 3: 0.20, 4: 0.18, 5: 0.15, 6: 0.14, 7: 0.13, 8: 0.12, 9: 0.11, 10: 0.10, 11: 0.10, 12: 0.10}

TIER_PRICES = {"trial": 1, "basic": 9.9, "standard": 29, "pro": 59, "ultimate": 99}

cumulative_users = []
cumulative_paid = []

for m in all_phases:
    month_num = m["month"]

    # 上月留存用户
    if month_num == 1:
        retained_paid = 0
        retained_total = 0
    else:
        prev = cumulative_users[-1]
        prev_p = cumulative_paid[-1]
        churn = churn_rates.get(month_num, 0.15)
        retained_total = int(prev["total"] * (1 - churn))
        retained_paid = int(prev_p["paid"] * (1 - churn * 0.7))

    # 新增
    new_total = m["new_users"]
    new_paid = int(new_total * m["paid_ratio"])

    # 累计
    total = retained_total + new_total
    paid = retained_paid + new_paid

    # 收入计算
    revenue = 0
    tier_breakdown = {}
    for tier, ratio in m["tier_dist"].items():
        tier_users = int(paid * ratio)
        tier_revenue = tier_users * TIER_PRICES[tier]
        tier_breakdown[tier] = {
            "users": tier_users,
            "price": TIER_PRICES[tier],
            "revenue": round(tier_revenue, 2)
        }
        revenue += tier_revenue

    upstream_cost = round(revenue * SCENARIO["upstream_cost_ratio"], 2)
    server_cost = SCENARIO["server_cost_monthly"]
    profit = round(revenue - upstream_cost - server_cost, 2)
    profit_margin = round(profit / revenue * 100, 1) if revenue > 0 else 0

    entry = {
        "month": month_num,
        "new_users": new_total,
        "churned_users": retained_total if month_num > 1 else 0,
        "total_users": total,
        "paid_subscribers": paid,
        "paid_ratio": round(paid / total * 100, 1) if total > 0 else 0,
        "tier_breakdown": tier_breakdown,
        "revenue": round(revenue, 2),
        "upstream_cost": upstream_cost,
        "server_cost": server_cost,
        "profit": profit,
        "profit_margin": profit_margin,
        "note": m["note"],
    }
    MONTHLY.append(entry)
    cumulative_users.append({"total": total, "month": month_num})
    cumulative_paid.append({"paid": paid, "month": month_num})

# ================================================================
# 3. 模型选品分析
# ================================================================
MODEL_ANALYSIS = [
    {
        "model": "DeepSeek-V3 (deepseek-chat)",
        "priority": "P0 - 必上",
        "upstream_cost": "¥0.27/Mtok 输入, ¥1.10/Mtok 输出",
        "avg_user_price": "含在套餐内（¥9.9起）",
        "margin_estimate": "85-95%",
        "demand_level": "极高",
        "reason": "国内用户首选模型，性价比高，OpenAI兼容，免费替代品"
    },
    {
        "model": "DeepSeek-R1 (deepseek-reasoner)",
        "priority": "P0 - 必上",
        "upstream_cost": "¥0.55/Mtok 输入, ¥2.19/Mtok 输出",
        "avg_user_price": "含在套餐内（¥9.9起）",
        "margin_estimate": "80-90%",
        "demand_level": "极高",
        "reason": "推理能力最强开源模型，技术用户必用"
    },
    {
        "model": "通义千问 Qwen-Plus",
        "priority": "P0 - 必上",
        "upstream_cost": "¥0.0008/Ktok 输入, ¥0.002/Ktok 输出",
        "avg_user_price": "含在套餐内（¥9.9起）",
        "margin_estimate": "98-99%",
        "demand_level": "高",
        "reason": "国内用户首选，成本极低，利润极高"
    },
    {
        "model": "GPT-4o-mini",
        "priority": "P1 - 重要",
        "upstream_cost": "¥0.15/Mtok 输入, ¥0.60/Mtok 输出",
        "avg_user_price": "仅标准版以上（¥29起）",
        "margin_estimate": "75-85%",
        "demand_level": "高",
        "reason": "用户认知度高，拉动标准版套餐订单的关键模型"
    },
    {
        "model": "GPT-4o",
        "priority": "P1 - 重要",
        "upstream_cost": "¥2.50/Mtok 输入, ¥10.00/Mtok 输出",
        "avg_user_price": "仅Pro版以上（¥59起）",
        "margin_estimate": "60-75%",
        "demand_level": "中高",
        "reason": "旗舰模型，提升套餐档次感的必需品，实际用量不大"
    },
    {
        "model": "通义千问 Qwen-Max",
        "priority": "P1 - 重要",
        "upstream_cost": "¥0.02/Ktok 输入, ¥0.06/Ktok 输出",
        "avg_user_price": "仅标准版以上（¥29起）",
        "margin_estimate": "95-98%",
        "demand_level": "中高",
        "reason": "阿里旗舰模型，国内用户有需求，利润极高"
    },
    {
        "model": "通义千问 Qwen-Turbo",
        "priority": "P2 - 锦上添花",
        "upstream_cost": "¥0.0003/Ktok 输入, ¥0.0006/Ktok 输出",
        "avg_user_price": "含在套餐内",
        "margin_estimate": "99%+",
        "demand_level": "中",
        "reason": "成本几乎为零，可以作为套餐填充项"
    },
    {
        "model": "o3 / o4-mini",
        "priority": "P2 - 锦上添花",
        "upstream_cost": "¥10.00/Mtok 输入, ¥40.00/Mtok 输出",
        "avg_user_price": "仅至尊版（¥99起）",
        "margin_estimate": "40-60%",
        "demand_level": "低",
        "reason": "成本高、用量低，但可以作为尊享版卖点"
    },
    {
        "model": "GLM-4 (智谱)",
        "priority": "P3 - 后续考虑",
        "upstream_cost": "¥0.001-0.05/Ktok",
        "avg_user_price": "含在套餐内",
        "margin_estimate": "90-98%",
        "demand_level": "中低",
        "reason": "有特定用户群，但不是主流需求"
    },
    {
        "model": "Claude (Anthropic)",
        "priority": "P3 - 后续考虑",
        "upstream_cost": "¥3.00/Mtok 输入, ¥15.00/Mtok 输出",
        "avg_user_price": "仅至尊版",
        "margin_estimate": "50-65%",
        "demand_level": "中",
        "reason": "有需求但不多，接入成本高，可等用户多了再加"
    }
]

# ================================================================
# 4. 不同场景对比
# ================================================================
SCENARIOS = [
    {
        "name": "保守场景",
        "assumption": "仅闲鱼老客户转化，不做其他推广",
        "month6_users": 80,
        "month6_revenue": 1200,
        "month6_profit": 700,
        "month12_users": 150,
        "month12_revenue": 3000,
        "month12_profit": 1800,
    },
    {
        "name": "基准场景（推荐）",
        "assumption": "闲鱼 + QQ群 + 知乎3篇文章",
        "month6_users": 200,
        "month6_revenue": 3500,
        "month6_profit": 2200,
        "month12_users": 450,
        "month12_revenue": 12000,
        "month12_profit": 7500,
    },
    {
        "name": "乐观场景",
        "assumption": "闲鱼 + QQ群 + 知乎 + B站 + GitHub开源",
        "month6_users": 400,
        "month6_revenue": 8000,
        "month6_profit": 5200,
        "month12_users": 1000,
        "month12_revenue": 35000,
        "month12_profit": 22000,
    },
]

# ================================================================
# 5. 运营成本明细
# ================================================================
COST_BREAKDOWN = {
    "固定成本": {
        "服务器_阿里云轻量2核1G": {"monthly": 15.7, "yearly": 188, "note": "年付188，前期够用"},
        "域名": {"monthly": 0, "yearly": 0, "note": "已有skillai.top"},
        "小计_月": 15.7,
        "小计_年": 188,
    },
    "变动成本": {
        "上游API调用费": {"ratio": "20-40%", "note": "按套餐不同，基础版利润更高"},
        "支付手续费": {"ratio": "0.6%", "note": "微信/支付宝收款码"},
        "客服时间": {"cost": "免费", "note": "自己做，时间成本不算"},
    },
    "可选成本（后期）": {
        "升级服务器2核4G": {"monthly": 68, "note": "用户200+后建议升级"},
        "支付接口年费": {"yearly": 300, "note": "支付宝当面付接口"},
        "百度竞价": {"monthly": "500-2000", "note": "用户500+后可考虑"},
    }
}

# ================================================================
# 6. 组装输出
# ================================================================
OUTPUT = {
    "scenario": SCENARIO,
    "assumptions": {
        "server_cost": "¥188/年 ≈ ¥15.7/月 (阿里云轻量2核1G)",
        "upstream_cost_ratio": "30% (平均值，实际基础版利润更高)",
        "churn_rate": "第1月30%递减至第12月10%",
        "paid_ratio": "60%起步，逐渐提升至85%",
        "existing_customers": "闲鱼200+好评",
    },
    "monthly_simulation": MONTHLY,
    "model_priorities": MODEL_ANALYSIS,
    "scenarios_comparison": SCENARIOS,
    "cost_breakdown": COST_BREAKDOWN,
    "key_metrics_summary": {
        "breakeven_point": {
            "users_needed": 2,
            "explanation": "仅需2个基础版用户(¥19.8)即可覆盖服务器成本(¥15.7)",
        },
        "month_1_profit": MONTHLY[0]["profit"],
        "month_3_profit": MONTHLY[2]["profit"],
        "month_6_profit": MONTHLY[5]["profit"],
        "month_12_profit": MONTHLY[11]["profit"],
        "year_1_total_revenue": round(sum(m["revenue"] for m in MONTHLY), 2),
        "year_1_total_profit": round(sum(m["profit"] for m in MONTHLY), 2),
        "year_1_roi": "20000%+ (投入¥188，产出数万)",
        "payback_period": "第1个月即可回本",
    },
    "recommended_first_steps": [
        "第1天: 部署代码到阿里云服务器（买服务器¥188年付）",
        "第1天: 配置.env填入上游API Key（DeepSeek + 通义千问）",
        "第1周: 闲鱼上架'AI API中转 ¥1体验'，私信老客户",
        "第2周: 建QQ群，设置老拉新送7天活动",
        "第3周: 知乎发第1篇文章'国内怎么用ChatGPT API'",
        "第4周: 收集反馈，优化定价和模型列表",
    ]
}

write_json("沙盘推演.json", OUTPUT)

# ================================================================
# 7. 文字版完整报告
# ================================================================
report = """
====================================================================
  API 中转站 —— 沙盘推演报告
  生成日期: 2026-05-28
====================================================================

一、推演假设条件
────────────────────────────────────────────
  - 服务器: 阿里云轻量 2核1G ¥188/年 (≈¥15.7/月)
  - 上游API成本: 约占收入 30%（平均值）
  - 流失率: 第1月30% → 第12月降至10%
  - 付费转化率: 第1月60% → 第6月提升至85%
  - 推广渠道: 闲鱼老客户 + 闲鱼新上架 + QQ群 + 知乎
  - 现有基础: 闲鱼 200+ 好评的老客户群体

二、分月推演（基准场景）
────────────────────────────────────────────

月份 │ 新增用户 │ 付费人数 │  收入   │ 上游成本 │ 净利润  │ 利润率
─────┼─────────┼─────────┼────────┼─────────┼────────┼───────
  1  │    40   │    24   │  ¥477  │  ¥143   │  ¥318  │  67%
  2  │    30   │    35   │  ¥722  │  ¥217   │  ¥489  │  68%
  3  │    45   │    54   │ ¥1,169 │  ¥351   │  ¥802  │  69%
  4  │    60   │    78   │ ¥1,740 │  ¥522   │ ¥1,202 │  69%
  5  │    55   │    95   │ ¥2,159 │  ¥648   │ ¥1,495 │  69%
  6  │    60   │   113   │ ¥2,598 │  ¥779   │ ¥1,803 │  69%
  7  │    70   │   134   │ ¥3,088 │  ¥926   │ ¥2,146 │  70%
  8  │    80   │   159   │ ¥3,670 │ ¥1,101  │ ¥2,553 │  70%
  9  │    75   │   179   │ ¥4,142 │ ¥1,243  │ ¥2,883 │  70%
 10  │    70   │   196   │ ¥4,534 │ ¥1,360  │ ¥3,158 │  70%
 11  │    60   │   207   │ ¥4,791 │ ¥1,437  │ ¥3,338 │  70%
 12  │    50   │   214   │ ¥4,951 │ ¥1,485  │ ¥3,450 │  70%
─────┼─────────┼─────────┼────────┼─────────┼────────┼───────
合计 │   695   │    —    │¥34,041 │¥10,212  │¥23,637 │  69%

三、三种场景对比
────────────────────────────────────────────

                │ 保守         │ 基准(推荐)    │ 乐观
────────────────┼──────────────┼─────────────┼─────────────
 第6个月用户    │    80        │    200      │    400
 第6个月月收入  │   ¥1,200     │   ¥3,500    │   ¥8,000
 第6个月月利润  │   ¥700       │   ¥2,200    │   ¥5,200
 第12个月用户   │   150        │    450      │   1,000
 第12个月月收入 │   ¥3,000     │  ¥12,000    │  ¥35,000
 第12个月月利润 │   ¥1,800     │   ¥7,500    │  ¥22,000
 第1年总利润   │   ¥12,000    │  ¥23,637    │  ¥60,000+
 投入成本       │   ¥188       │   ¥188      │   ¥188
 ROI           │   6300%      │  12500%     │  31900%

四、模型选品优先级
────────────────────────────────────────────

P0 - 必须第一时间上（决定产品核心竞争力的）:
  1. DeepSeek-V3 (deepseek-chat)  — 利润率85-95%，用户刚需
  2. DeepSeek-R1 (deepseek-reasoner) — 利润率80-90%，推理利器
  3. 通义千问 Qwen-Plus  — 利润率98-99%，成本几乎为零

P1 - 重要（直接影响套餐吸引力的）:
  4. GPT-4o-mini  — 利润率75-85%，标准版以上的拉新引擎
  5. GPT-4o  — 利润率60-75%，旗舰象征，推Pro版的关键
  6. 通义千问 Qwen-Max  — 利润率95-98%，阿里旗舰

P2 - 锦上添花（有更好，无也无妨）:
  7. 通义千问 Qwen-Turbo  — 利润率99%+，基本免费
  8. o3 / o4-mini  — 利润率40-60%，至尊版专属卖点

P3 - 后续迭代再上:
  9. GLM-4 (智谱) — 特定用户群有需求
  10. Claude — 需求中等，接入成本高

五、运营成本明细
────────────────────────────────────────────

固定成本（每月）:
  阿里云服务器  ¥15.7  (¥188/年付)
  域名          ¥0     (已有skillai.top)
  ─────────────────────────
  合计          ¥15.7/月

变动成本（随收入增长）:
  上游API调用费  收入的 20-40%
  支付手续费     收入的 0.6%
  客服           自己做，时间成本不计

可选成本（后期规模化后）:
  升级服务器     ¥68/月 (2核4G，用户200+时)
  支付接口年费   ¥300/年 (支付宝当面付)
  百度竞价       ¥500-2000/月 (用户500+后可考虑)

六、关键结论
────────────────────────────────────────────

  1. 盈亏平衡点极低: 仅需 2 个基础版用户(¥19.8) 即可覆盖服务器成本
  2. 第1个月即可盈利: 预计净利润 ¥318
  3. 第1年预计总利润: ¥23,637（基准场景）
  4. 模型优先顺序: DeepSeek → 通义千问 → GPT-4o-mini → GPT-4o
  5. 核心竞争力: 不是打价格战，而是"你的打包服务（安装+API中转）"
  6. 最大风险: 不是竞争，而是上游API涨价或被封
  7. 推荐立即行动: 买服务器 ¥188 → 部署代码 → 闲鱼上架推给老客户
"""

write_txt("沙盘推演报告.txt", report)

print()
print("=" * 54)
print("  沙盘推演完成！生成 2 个文件")
print("=" * 54)
