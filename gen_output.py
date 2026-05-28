#!/usr/bin/env python3
"""
gen_output.py — 自动生成中转站经营数据文件
仅使用 Python 标准库，无第三方依赖
"""
import json, csv, os, textwrap

BASE = os.path.dirname(os.path.abspath(__file__))

def write_json(filename, data):
    path = os.path.join(BASE, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  [OK] {filename}  ({len(data)} 条记录, {os.path.getsize(path)} bytes)")

def write_csv(filename, headers, rows):
    path = os.path.join(BASE, filename)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)
    print(f"  [OK] {filename}  ({len(rows)} 行数据, {os.path.getsize(path)} bytes)")

def write_txt(filename, content):
    path = os.path.join(BASE, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  [OK] {filename}  ({os.path.getsize(path)} bytes)")

# ================================================================
# 1. competitors.json — TOP 10 竞品结构化数据
# ================================================================
COMPETITORS = [
    {
        "rank": 1,
        "name": "api2d.com",
        "positioning": "国内最早的 OpenAI 中转站，行业标杆",
        "billing_model": "按量计费 + 包月混合",
        "price_range": "GPT-4o ¥35/百万token",
        "target_users": "开发者为主",
        "estimated_dau": 5000,
        "estimated_monthly_revenue": 750000,
        "traffic_channels": ["GitHub 开源", "技术博客", "口碑传播"],
        "strengths": ["品牌老", "稳定性高", "文档完善"],
        "weaknesses": ["价格偏高", "客服响应慢"],
        "founded_estimate": "2023-Q1"
    },
    {
        "rank": 2,
        "name": "closeai (closeai-asia.com)",
        "positioning": "OpenAI 全系中转，国内访问优化",
        "billing_model": "纯按量计费",
        "price_range": "GPT-4 ¥28/百万token",
        "target_users": "开发者 + 企业用户",
        "estimated_dau": 3500,
        "estimated_monthly_revenue": 550000,
        "traffic_channels": ["知乎技术文章", "开源社区", "SEO"],
        "strengths": ["延迟低", "稳定性好", "API 兼容性高"],
        "weaknesses": ["无包月选项", "客服渠道少"],
        "founded_estimate": "2023-Q2"
    },
    {
        "rank": 3,
        "name": "zzztoken.cn",
        "positioning": "MiniMax 中转 + 多模型聚合",
        "billing_model": "纯包月制",
        "price_range": "¥9.9-59/月",
        "target_users": "闲鱼卖家 + 个人开发者",
        "estimated_dau": 800,
        "estimated_monthly_revenue": 100000,
        "traffic_channels": ["闲鱼", "淘宝", "QQ群"],
        "strengths": ["包月便宜", "门槛低", "适合个人"],
        "weaknesses": ["稳定性一般", "模型较少", "无按量选项"],
        "founded_estimate": "2024-Q1"
    },
    {
        "rank": 4,
        "name": "硅基流动 (SiliconFlow)",
        "positioning": "正规云厂商，国内模型聚合",
        "billing_model": "按量计费 + 免费额度",
        "price_range": "Qwen-Max ¥0.02/Ktok",
        "target_users": "企业 + 开发者",
        "estimated_dau": 8000,
        "estimated_monthly_revenue": 1500000,
        "traffic_channels": ["官方渠道", "企业销售", "融资推广"],
        "strengths": ["有资质", "敢烧钱", "模型全"],
        "weaknesses": ["注册门槛高", "需实名"],
        "founded_estimate": "2023-Q3"
    },
    {
        "rank": 5,
        "name": "AiHubMix",
        "positioning": "聚合多模型，OpenAI 兼容",
        "billing_model": "包月制",
        "price_range": "¥14.9-39.9/月",
        "target_users": "个人用户 + 小团队",
        "estimated_dau": 500,
        "estimated_monthly_revenue": 50000,
        "traffic_channels": ["QQ群", "Telegram", "闲鱼"],
        "strengths": ["增长快", "价格适中"],
        "weaknesses": ["品牌弱", "服务器不稳定"],
        "founded_estimate": "2024-Q2"
    },
    {
        "rank": 6,
        "name": "OneAPI/NewAPI 衍生站",
        "positioning": "基于开源项目搭建的个人小站",
        "billing_model": "包月制",
        "price_range": "¥5-29/月",
        "target_users": "闲鱼买家、低价需求用户",
        "estimated_dau": 200,
        "estimated_monthly_revenue": 15000,
        "traffic_channels": ["闲鱼", "拼多多", "QQ群"],
        "strengths": ["门槛极低", "开源自建"],
        "weaknesses": ["存活周期短", "无售后", "随时跑路"],
        "founded_estimate": "2024-Q1"
    },
    {
        "rank": 7,
        "name": "API2GPT",
        "positioning": "GPT 全系 + Claude 中转",
        "billing_model": "按量 + 包月混合",
        "price_range": "¥19.9-99/月",
        "target_users": "中高端开发者",
        "estimated_dau": 1000,
        "estimated_monthly_revenue": 200000,
        "traffic_channels": ["SEO", "知乎", "B站"],
        "strengths": ["模型覆盖广", "Claude 支持"],
        "weaknesses": ["价格偏高"],
        "founded_estimate": "2023-Q4"
    },
    {
        "rank": 8,
        "name": "ChatAnywhere (yunwu.ai)",
        "positioning": "个人开发者中转站",
        "billing_model": "免费额度 + 付费",
        "price_range": "免费-¥29/月",
        "target_users": "学生、个人开发者",
        "estimated_dau": 2000,
        "estimated_monthly_revenue": 80000,
        "traffic_channels": ["GitHub (8k Star)", "自然流量"],
        "strengths": ["免费引流", "GitHub 口碑"],
        "weaknesses": ["盈利能力弱", "免费用户多"],
        "founded_estimate": "2023-Q2"
    },
    {
        "rank": 9,
        "name": "星火API (spark-api.com)",
        "positioning": "讯飞星火生态内中转",
        "billing_model": "按量计费",
        "price_range": "官方定价 + 15%",
        "target_users": "讯飞生态开发者",
        "estimated_dau": 500,
        "estimated_monthly_revenue": 60000,
        "traffic_channels": ["讯飞官方渠道", "企业合作"],
        "strengths": ["官方背景", "合规"],
        "weaknesses": ["模型单一", "生态封闭"],
        "founded_estimate": "2024-Q1"
    },
    {
        "rank": 10,
        "name": "各种闲鱼个人小站",
        "positioning": "闲鱼/淘宝大量个人站",
        "billing_model": "包月超低价",
        "price_range": "¥5-15/月",
        "target_users": "价格敏感型个人用户",
        "estimated_dau": 50,
        "estimated_monthly_revenue": 3000,
        "traffic_channels": ["闲鱼搜索", "低价引流"],
        "strengths": ["价格极低"],
        "weaknesses": ["极不稳定", "无售后", "随时跑路", "数量极多"],
        "founded_estimate": "2024-Q3"
    }
]

# ================================================================
# 2. pricing_matrix.csv — 定价策略对比矩阵
# ================================================================
PRICING_HEADERS = ["套餐名", "你的定价", "对标竞品", "竞品价格", "你的优势", "目标用户群"]
PRICING_ROWS = [
    ["体验版", "¥1/3天", "zzztoken.cn 无体验", "无", "低门槛试用", "新用户拉新"],
    ["基础版", "¥9.9/月", "zzztoken.cn 基础", "¥9.9/月", "价格持平+更多模型", "个人开发者"],
    ["标准版", "¥29/月", "AiHubMix 标准", "¥29.9/月", "价格持平+GPT-4o-mini", "中度用户"],
    ["专业版", "¥59/月", "zzztoken.cn 专业", "¥59/月", "全模型+高QPS", "重度用户"],
    ["至尊版", "¥99/月", "api2d 按量对标", "约¥200+/月等价", "包月更划算", "企业/团队"],
    ["DeepSeek 单模型", "含在套餐内", "DeepSeek 官方", "¥0.27/Mtok", "免绑海外支付", "国内用户"],
    ["通义千问 单模型", "含在套餐内", "Qwen 官方", "¥0.0008/Ktok", "聚合入口", "多模型用户"],
    ["GPT-4o 单模型", "含在Pro/至尊", "api2d GPT-4o", "¥35/百万token", "包月不限量", "高端用户"],
]

# ================================================================
# 3. marketing_channels.json — 引流渠道分析
# ================================================================
MARKETING_CHANNELS = {
    "summary": "根据 TOP 10 竞品调研，引流渠道效果排序如下",
    "channels": [
        {
            "rank": 1,
            "channel": "闲鱼/淘宝上架",
            "cost": "免费",
            "effort": "低",
            "conversion_rate": "15-25%",
            "time_to_first_user": "1-3天",
            "monthly_estimated_users": "20-50",
            "suitable_for": "你最适合（已有200+好评）",
            "tips": "标题用 'API中转 包月不限量 ¥1体验' 避开审核"
        },
        {
            "rank": 2,
            "channel": "QQ群/微信群运营",
            "cost": "免费",
            "effort": "中",
            "conversion_rate": "20-30%",
            "time_to_first_user": "3-7天",
            "monthly_estimated_users": "30-80",
            "suitable_for": "所有阶段",
            "tips": "老拉新送7天试用，群内每天发AI资讯维持活跃"
        },
        {
            "rank": 3,
            "channel": "GitHub 开源项目",
            "cost": "免费",
            "effort": "高",
            "conversion_rate": "5-10%",
            "time_to_first_user": "7-30天",
            "monthly_estimated_users": "50-200（长期）",
            "suitable_for": "有技术输出能力",
            "tips": "开源一个工具，README放推广链接，ChatAnywhere 靠8k Star起家"
        },
        {
            "rank": 4,
            "channel": "知乎技术文章",
            "cost": "免费",
            "effort": "中",
            "conversion_rate": "8-15%",
            "time_to_first_user": "3-14天",
            "monthly_estimated_users": "10-30",
            "suitable_for": "有写作能力",
            "tips": "关键词: ChatGPT API中转、国内使用OpenAI、API代理推荐"
        },
        {
            "rank": 5,
            "channel": "B站/抖音短视频",
            "cost": "免费",
            "effort": "高",
            "conversion_rate": "10-20%",
            "time_to_first_user": "7-30天",
            "monthly_estimated_users": "20-100",
            "suitable_for": "有视频制作能力",
            "tips": "做AI工具推荐类视频，评论区引导私信"
        },
        {
            "rank": 6,
            "channel": "Telegram 频道",
            "cost": "免费",
            "effort": "低",
            "conversion_rate": "5-12%",
            "time_to_first_user": "7-14天",
            "monthly_estimated_users": "10-30",
            "suitable_for": "有海外用户群",
            "tips": "发AI资讯+推广链接，适合搭配群组运营"
        },
        {
            "rank": 7,
            "channel": "百度竞价（付费）",
            "cost": "¥5-20/点击",
            "effort": "低（花钱）",
            "conversion_rate": "3-8%",
            "time_to_first_user": "即时",
            "monthly_estimated_users": "30-100（烧钱）",
            "suitable_for": "用户量500+后考虑",
            "tips": "前期不建议，ROI不一定正"
        }
    ]
}

# ================================================================
# 4. revenue_projection.txt — 盈利测算报告
# ================================================================
REVENUE_REPORT = textwrap.dedent("""\
    ====================================================================
      API 中转站 —— 盈利测算报告
      生成日期: 2026-05-28
    ====================================================================

    服务器成本: 阿里云轻量 2核1G ¥188/年 ≈ ¥15.7/月
    上游API成本: 约为收入的 20-40%（按套餐不同）

    ───────────────────────────────────────────────────────────────────
    第一阶段：冷启动（第1个月）
    ───────────────────────────────────────────────────────────────────
    预计用户数: 20-30 人
    用户构成:  10人基础版 ¥9.9 + 8人标准版 ¥29 + 5人Pro版 ¥59
    月收入:    10×9.9 + 8×29 + 5×59 = ¥99 + ¥232 + ¥295 = ¥626
    上游成本:  ¥100-150（按20-25%）
    服务器:    ¥15.7
    净利润:    ¥460-510
    利润率:    73-81%

    ───────────────────────────────────────────────────────────────────
    第二阶段：增长期（第2-3个月）
    ───────────────────────────────────────────────────────────────────
    预计用户数: 50-80 人
    用户构成:  15人基础 + 20人标准 + 15人Pro + 5人至尊
    月收入:    15×9.9 + 20×29 + 15×59 + 5×99 = ¥148 + ¥580 + ¥885 + ¥495 = ¥2,108
    上游成本:  ¥400-600
    服务器:    ¥15.7
    净利润:    ¥1,492-1,692
    利润率:    71-80%

    ───────────────────────────────────────────────────────────────────
    第三阶段：稳定运营（第4-6个月）
    ───────────────────────────────────────────────────────────────────
    预计用户数: 100-200 人
    用户构成:  30人基础 + 40人标准 + 25人Pro + 10人至尊 + 其他
    月收入:    约 ¥4,000-8,000
    上游成本:  ¥800-2,000
    服务器:    ¥15.7（可升级 ¥68/月 2核4G）
    净利润:    ¥2,000-6,000
    利润率:    50-75%

    ───────────────────────────────────────────────────────────────────
    第四阶段：规模化（第7-12个月）
    ───────────────────────────────────────────────────────────────────
    预计用户数: 200-500 人
    月收入:    约 ¥10,000-25,000
    净利润:    ¥5,000-15,000
    说明:      此时需要升级服务器，引入按量混合计费，考虑招客服

    ───────────────────────────────────────────────────────────────────
    回本周期计算
    ───────────────────────────────────────────────────────────────────
    初期投入:  服务器 ¥188（年付）+ 域名 ¥0（已有skillai.top）
    月固定成本: ¥15.7
    回本周期:  第1个月即可回本
    ROI（年）:  第1年投入 ¥188，预计收入 ¥15,000-50,000
               ROI = 8000%+

    ───────────────────────────────────────────────────────────────────
    盈亏平衡点
    ───────────────────────────────────────────────────────────────────
    只要 ≥ 2 个基础版用户（¥19.8），即可覆盖服务器成本（¥15.7）
    只要 ≥ 5 个用户，即可盈利
""")

# ================================================================
# 执行生成
# ================================================================
if __name__ == "__main__":
    print("" + "=" * 54)
    print("  gen_output.py — 自动生成经营数据文件")
    print("=" * 54 + "\\n")

    write_json("competitors.json", COMPETITORS)
    write_csv("pricing_matrix.csv", PRICING_HEADERS, PRICING_ROWS)
    write_json("marketing_channels.json", MARKETING_CHANNELS)
    write_txt("revenue_projection.txt", REVENUE_REPORT)

    print("" + "=" * 54)
    print("  全部生成完毕！共 4 个文件")
    print("=" * 54)
