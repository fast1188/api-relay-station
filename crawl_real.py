# -*- coding: utf-8 -*-
import requests, json, re, sys, os

BASE = r"C:\Users\Administrator\Documents\Codex\2026-05-28\token-relay"
results = {}

# 解决 GBK 编码问题
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def report(category, msg):
    safe_msg = msg.encode('utf-8', errors='replace').decode('utf-8')
    print(safe_msg)
    if category not in results:
        results[category] = []
    results[category].append(safe_msg)

report("HEADER", "=" * 60)
report("HEADER", "API 中转站 —— 真实市场数据采集（非虚构）")
report("HEADER", "=" * 60)

# ================================================================
# 1. GitHub 真实数据 — 开源中转项目
# ================================================================
report("SECTION", "\n--- [1/5] GitHub 开源项目真实数据 ---")

github_repos = [
    ("songquanpeng/one-api", "OneAPI - 开源中转面板"),
    ("MartialBE/one-hub", "One-Hub - 开源中转面板"),
    ("ChatGPTNextWeb/ChatGPT-Next-Web", "NextWeb - 聊天前端"),
    ("lobehub/lobe-chat", "LobeChat - 聊天前端"),
]

for repo, desc in github_repos:
    try:
        r = requests.get(f"https://api.github.com/repos/{repo}", timeout=10,
            headers={"Accept": "application/vnd.github.v3+json", "User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            data = r.json()
            report("GITHUB", f"{desc} ({repo}):")
            report("GITHUB", f"  Stars: {data['stargazers_count']:,}")
            report("GITHUB", f"  Forks: {data['forks_count']:,}")
            report("GITHUB", f"  最近更新: {data['pushed_at'][:10]}")
            report("GITHUB", f"  语言: {data.get('language', 'N/A')}")
            report("GITHUB", f"  开源协议: {data.get('license', {}).get('spdx_id', 'N/A')}")
        else:
            report("GITHUB", f"{desc}: HTTP {r.status_code} - 无法获取")
    except Exception as e:
        report("GITHUB", f"{desc}: 请求失败 - {str(e)[:50]}")

# ================================================================
# 2. 竞品网站真实数据 — 尝试多种方式获取定价
# ================================================================
report("SECTION", "\n--- [2/5] 竞品网站真实数据采集 ---")

sites = [
    ("api2d.com", "https://api2d.com"),
    ("api2d.com 价格API", "https://api2d.com/api/v1/prices"),
    ("zzztoken.cn", "https://zzztoken.cn"),
    ("cloud.siliconflow.cn", "https://cloud.siliconflow.cn"),
    ("aihubmix.com", "https://aihubmix.com"),
]

for name, url in sites:
    report("CRAWL", f"\n>>> {name} ({url})")
    try:
        r = requests.get(url, timeout=10,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/json,*/*",
            },
            allow_redirects=True)
        report("CRAWL", f"  Status: {r.status_code}")
        report("CRAWL", f"  Content-Type: {r.headers.get('Content-Type', 'N/A')}")
        report("CRAWL", f"  Server: {r.headers.get('Server', 'N/A')}")
        report("CRAWL", f"  页面大小: {len(r.text)} 字符")
        
        text = r.text
        
        # 尝试 JSON 解析
        if 'application/json' in r.headers.get('Content-Type', ''):
            try:
                jdata = r.json()
                report("CRAWL", f"  JSON 数据: {json.dumps(jdata, ensure_ascii=False)[:300]}")
            except:
                pass
        
        # 找价格相关
        price_patterns = [
            (r"[¥￥]\s*[\d.]+", "人民币价格"),
            (r"\d+\.?\d*\s*元", "元"),
            (r"\d+\.?\d*\s*/月", "/月"),
            (r"\d+\.?\d*\s*包月", "包月"),
        ]
        for pat, label in price_patterns:
            matches = re.findall(pat, text)
            for m in matches[:5]:
                report("CRAWL", f"  [价格] {m}")

        # 找套餐关键词附近文本
        for kw in ["套餐", "定价", "模型", "GPT-4o", "DeepSeek", "Qwen", "API"]:
            idx = text.find(kw)
            if idx > 0:
                chunk = text[max(0,idx-10):idx+40].replace("\n"," ").strip()
                if chunk:
                    report("CRAWL", f"  [{kw}] {chunk[:80]}")

    except Exception as e:
        report("CRAWL", f"  ERROR: {type(e).__name__}: {str(e)[:60]}")

# ================================================================
# 3. DeepSeek 官方真实定价
# ================================================================
report("SECTION", "\n--- [3/5] DeepSeek 官方真实价格 ---")

try:
    r = requests.get("https://api.deepseek.com/v1/models", timeout=10,
        headers={"User-Agent": "Mozilla/5.0"})
    report("DEEPSEEK", f"模型列表接口: HTTP {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        for m in data.get('data', []):
            report("DEEPSEEK", f"  模型: {m.get('id', 'N/A')}")
except Exception as e:
    report("DEEPSEEK", f"模型列表接口: {str(e)[:50]}")

# 直接访问 DeepSeek 费用页面
try:
    r = requests.get("https://api.deepseek.com/price", timeout=10,
        headers={"User-Agent": "Mozilla/5.0"})
    report("DEEPSEEK", f"价格页: HTTP {r.status_code}, {len(r.text)} 字符")
    text = r.text
    # 提取价格信息
    for pat in [r"\$\d+\.?\d*", r"[¥￥]\d+\.?\d*", r"\d+\.?\d*/M"]:
        matches = re.findall(pat, text)
        for m in matches[:10]:
            report("DEEPSEEK", f"  价格信息: {m}")
except Exception as e:
    report("DEEPSEEK", f"价格页: {str(e)[:50]}")

# ================================================================
# 4. 闲鱼真实数据
# ================================================================
report("SECTION", "\n--- [4/5] 闲鱼公开数据 ---")

try:
    r = requests.get("https://www.goofish.com/search?q=API%E4%B8%AD%E8%BD%AC&page=1",
        timeout=10,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.goofish.com/",
        })
    report("XIANYU", f"搜索 'API中转': HTTP {r.status_code}, {len(r.text)} 字符")
    text = r.text
    
    # 找商品数量
    for pat in [r"\d+\s*个商品", r"\d+\s*个宝贝", r"\d+\s*条结果", r'"total":(\d+)']:
        m = re.search(pat, text)
        if m:
            report("XIANYU", f"  商品数量: {m.group(0)}")
    
    # 找价格区间
    prices = re.findall(r"[¥￥]\s*[\d.]+", text)
    if prices:
        report("XIANYU", f"  价格区间示例: {prices[:10]}")
    
except Exception as e:
    report("XIANYU", f"闲鱼搜索: {str(e)[:50]}")

# ================================================================
# 5. 保存原始数据
# ================================================================
report("SECTION", "\n--- [5/5] 保存原始数据 ---")

output = {
    "github_data": results.get("GITHUB", []),
    "crawl_results": results.get("CRAWL", []),
    "deepseek_prices": results.get("DEEPSEEK", []),
    "xianyu_data": results.get("XIANYU", []),
    "metadata": {
        "采集时间": __import__('time').strftime("%Y-%m-%d %H:%M:%S"),
        "采集工具": "Python requests",
        "数据真实性声明": "本文件所有数据均来自公开网络请求，非虚构"
    }
}

path = os.path.join(BASE, "真实市场数据.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)
report("SAVE", f"原始数据已保存: {path}")
report("SAVE", f"文件大小: {os.path.getsize(path)} bytes")
report("DONE", "\n=== 采集完成 ===")
