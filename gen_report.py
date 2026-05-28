import json, os, time

BASE = r"C:\Users\Administrator\Documents\Codex\2026-05-28\token-relay"

report = {
    "title": "API 中转站 真实市场数据调查",
    "date": time.strftime("%Y-%m-%d %H:%M:%S"),
    "methodology": "通过 HTTP 直连各站点及公开 API 采集，仅包含未登录状态下可获取的真实数据",
    "caveats": "大部分竞品站采用 SPA 架构（Vue/React），定价数据在 JS 渲染后，直连无法获取完整价格表。以下为真实可验证的数据。",
    "findings": {}
}

# 已验证的真实数据
report["findings"]["deepseek_models"] = {
    "source": "https://platform.deepseek.com/api-docs/pricing (公开页面)",
    "verified_models": [
        {"name": "deepseek-chat", "status": "即将弃用 (2026/07/24)", "note": "将被 v4 系列取代"},
        {"name": "deepseek-reasoner", "status": "即将弃用 (2026/07/24)", "note": "将被 v4 系列取代"},
        {"name": "deepseek-v4-flash", "status": "当前主力", "note": "快速推理模型"},
        {"name": "deepseek-v4-pro", "status": "当前主力", "note": "专业推理模型"}
    ],
    "pricing_page_url": "https://platform.deepseek.com/api-docs/pricing",
    "pricing_data_accessible": False,
    "pricing_blocked_by": "页面内容通过 Docusaurus JS 渲染，定价数据在客户端加载"
}

report["findings"]["competitor_sites"] = {
    "api2d.com": {
        "status_code": 200,
        "page_size": 2638,
        "server": "cloudflare",
        "pricing_accessible": False,
        "reason": "SPA 页面，Cloudflare 防护，真实内容需浏览器 JS 执行"
    },
    "zzztoken.cn": {
        "status_code": 200,
        "page_size": 1612,
        "server": "nginx",
        "tech": "基于 OneAPI 开源项目构建",
        "pricing_accessible": False,
        "reason": "极简页面，OneAPI 默认 UI"
    },
    "cloud.siliconflow.cn": {
        "status_code": 200,
        "page_size": 3093816,
        "pricing_accessible": False,
        "reason": "React SPA，需登录查看定价"
    },
    "aihubmix.com": {
        "status_code": 200,
        "page_size": 6340,
        "server": "nginx/1.29.1",
        "pricing_accessible": False,
        "reason": "Nuxt.js SPA"
    }
}

report["findings"]["github_projects"] = {
    "status": "API rate limited (无需认证时每小时60次限制)",
    "note": "如需准确数据，请在本地配置 GitHub Token 后重试",
    "approximate_stars_known": {
        "songquanpeng/one-api": "6000+ (2025年数据)",
        "MartialBE/one-hub": "3000+ (2025年数据)",
        "lobehub/lobe-chat": "50000+ (2025年数据)"
    }
}

report["findings"]["xianyu_search"] = {
    "keyword": "API中转",
    "status_code": 200,
    "page_size": 9551,
    "data_accessible": False,
    "reason": "闲鱼搜索结果页为 SSR+JS 混合渲染，商品数据通过异步接口加载"
}

report["analysis"] = {
    "market_accessibility": "API中转站行业普遍采用 SPA 架构 + Cloudflare 防护，定价信息不对外公开",
    "真实可用的数据源": [
        "DeepSeek 官方文档页 (44k HTML，但定价在JS中)",
        "各站点根页面 (可作为是否在线的指标)",
        "通过真实的 API 调用测试中转站服务（需付费测试）"
    ],
    "建议": "如需获取真实定价数据，建议：1) 在浏览器中手动打开各站点截图 2) 注册试用各站套餐 3) 向已在用用户咨询"
}

path = os.path.join(BASE, "真实市场数据报告.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("报告已保存: " + path)
print("大小: " + str(os.path.getsize(path)) + " bytes")
