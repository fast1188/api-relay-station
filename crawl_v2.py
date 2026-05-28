import requests, json, re

print("=" * 60)
print("真实数据采集 v2 — 直连可公开访问的数据源")
print("=" * 60)

# 1. GitHub 公开数据
print("\n--- [1] GitHub 开源项目 ---")
repos = [
    "songquanpeng/one-api",
    "MartialBE/one-hub",
    "lobehub/lobe-chat",
    "ChatGPTNextWeb/ChatGPT-Next-Web",
]
for repo in repos:
    try:
        r = requests.get("https://api.github.com/repos/" + repo, timeout=10,
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github.v3+json"})
        if r.status_code == 200:
            d = r.json()
            print("  {:<35} Stars={:<8} Forks={:<6} Updated={}".format(
                repo, d["stargazers_count"], d["forks_count"], d["pushed_at"][:10]))
        elif r.status_code == 403:
            print("  {:<35} Rate limited".format(repo))
        else:
            print("  {:<35} HTTP {}".format(repo, r.status_code))
    except Exception as e:
        print("  {:<35} Error: {}".format(repo, str(e)[:40]))

# 2. 竞品站点 - 寻找公开的 JSON 端点
print("\n--- [2] 探针竞品 JSON 端点 ---")
json_endpoints = [
    ("api2d.com/models", "https://api2d.com/api/models"),
    ("aihubmix 状态", "https://aihubmix.com/status"),
    ("siliconflow 模型", "https://api.siliconflow.cn/v1/models"),
]
for name, url in json_endpoints:
    try:
        r = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        print("  {:<25} HTTP {} ({})".format(name, r.status_code, len(r.text)))
        if "json" in r.headers.get("Content-Type", ""):
            print("    JSON: " + r.text[:200])
    except Exception as e:
        print("  {:<25} Error: {}".format(name, str(e)[:40]))

# 3. DeepSeek 文档页面 - 找价格
print("\n--- [3] DeepSeek 文档 (公开页面) ---")
try:
    # 试试文档站
    r = requests.get("https://platform.deepseek.com/api-docs/pricing", timeout=10,
        headers={"User-Agent": "Mozilla/5.0"})
    print("  pricing page: HTTP {} ({} chars)".format(r.status_code, len(r.text)))
    text = r.text
    for kw in ["$", "price", "输入", "输出", "token", "M", "0."]:
        idx = text.find(kw)
        if idx > 0:
            s = text[max(0,idx-5):idx+30].replace("\n"," ").strip()
            print("    [{}] {}".format(kw, s[:80]))
except Exception as e:
    print("  Error: {}".format(str(e)[:50]))

try:
    r = requests.get("https://api-docs.deepseek.com/zh-cn/", timeout=10,
        headers={"User-Agent": "Mozilla/5.0"})
    print("\n  中文文档: HTTP {} ({} chars)".format(r.status_code, len(r.text)))
except Exception as e:
    print("  Error: {}".format(str(e)[:50]))

# 4. 试试百度/谷歌找竞争对手信息
print("\n--- [4] 搜索引擎快照 (竞争对手公开资料) ---")
try:
    # 一些竞品有公开的 GitBook 文档站
    docs_sites = [
        ("api2d 文档", "https://doc.api2d.com"),
        ("closeai 文档", "https://doc.closeai-asia.com"),
    ]
    for name, url in docs_sites:
        r = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        print("  {}: HTTP {} ({} chars)".format(name, r.status_code, len(r.text)))
        text = r.text
        for kw in ["价格", "套餐", "模型", "收费"]:
            idx = text.find(kw)
            if idx > 0:
                s = text[max(0,idx-10):idx+50].replace("\n"," ").strip()
                print("    [{}] {}".format(kw, s[:80]))
except Exception as e:
    print("  Error: {}".format(str(e)[:50]))

# 5. 闲鱼 - 尝试找商品数据
print("\n--- [5] 闲鱼公开页 ---")
try:
    r = requests.get("https://www.goofish.com/search?q=API%E4%B8%AD%E8%BD%AC", timeout=10,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml",
        })
    text = r.text
    print("  搜索页: HTTP {} ({} chars)".format(r.status_code, len(text)))
    
    # 找 window.__INITIAL_STATE__ 等
    import re
    # 找 JSON 数据
    jmatch = re.search(r'window\.__INITIAL_STATE__\s*=\s*({.*?});', text, re.DOTALL)
    if jmatch:
        try:
            data = json.loads(jmatch.group(1))
            print("  发现初始状态数据!")
            print("  Keys: " + str(list(data.keys()))[:100])
        except:
            print("  发现初始状态但解析失败")
    
    # 找商品数据
    item_matches = re.findall(r'"priceDisplay":"([^"]+)"', text)
    if item_matches:
        print("  价格数据: " + str(item_matches[:10]))
    
    item_matches = re.findall(r'"title":"([^"]+)"', text)
    if item_matches:
        print("  标题数据: " + str(item_matches[:5]))
    
    # 其他价格线索
    for name in re.findall(r'"[¥￥]?\d+[\.\d]*"', text):
        print("  价格字段: " + name)
        
except Exception as e:
    print("  Error: {}".format(str(e)[:50]))

print("\n" + "=" * 60)
print("采集完成")
