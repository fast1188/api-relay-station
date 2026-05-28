import requests, re, json

# DeepSeek 文档站 - 尝试获取定价页的 raw content
print("=== DeepSeek 定价页深度解析 ===")
r = requests.get("https://platform.deepseek.com/api-docs/pricing", timeout=10,
    headers={"User-Agent": "Mozilla/5.0"})
text = r.text

# 找 JSON-LD 或嵌入数据
for pat in [r'<script[^>]*>window\.__INITIAL_STATE__\s*=\s*({.*?});', 
            r'<script[^>]*>window\.__DATA__\s*=\s*({.*?});',
            r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>',
            r'<script[^>]*id="__docusaurus"[^>]*>(.*?)</script>']:
    m = re.search(pat, text, re.DOTALL)
    if m:
        print("Found embedded data: " + m.group(0)[:200])

# 找所有模型名称
models = re.findall(r'deepseek[\w-]+', text)
print("\nDeepSeek 模型列表 (从页面提取):")
for m in sorted(set(models)):
    print("  " + m)

# 找版本号
vers = re.findall(r'v?\d+\.\d+\.\d+', text)
print("\n版本号:", vers[:10])

# 找数字+单位组合 (价格)
prices = re.findall(r'\d+\.?\d*\s*(?:美元|美金|USD|CNY|元|人民币|cents|美分)', text)
print("\n价格文本:", prices[:10])

# 找所有 JSON 对象
json_objects = re.findall(r'{[^{}]*"model"[^{}]*"price"[^{}]*}', text, re.DOTALL)
print("\nJSON 价格对象:", len(json_objects))
for j in json_objects[:5]:
    try:
        d = json.loads(j)
        print("  " + json.dumps(d, ensure_ascii=False)[:150])
    except:
        pass

# 尝试直接访问 DeepSeek 的 OpenAPI 规范
print("\n\n=== DeepSeek OpenAPI/Swagger ===")
for url in [
    "https://api.deepseek.com/openapi.json",
    "https://api.deepseek.com/swagger.json",
    "https://platform.deepseek.com/api-docs/openapi.json",
]:
    try:
        r = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        print("{}: HTTP {}".format(url.split("/")[-1], r.status_code))
        if r.status_code == 200:
            data = r.json()
            # 找价格信息
            price_refs = re.findall(r'price|cost|charge|free', json.dumps(data), re.I)
            print("  价格相关引用: {} 处".format(len(price_refs)))
    except Exception as e:
        print("{}: {}".format(url.split("/")[-1], str(e)[:40]))

# 尝试找 DeepSeek 模型列表和定价的 API
print("\n\n=== DeepSeek 模型列表 (公开) ===")
try:
    # 有些模型列表不需要认证
    r = requests.get("https://api.deepseek.com/models", timeout=8,
        headers={"User-Agent": "Mozilla/5.0"})
    print("/models: HTTP {} ({})".format(r.status_code, r.text[:200]))
except Exception as e:
    print("/models: {}".format(str(e)[:40]))

# 尝试 DeepSeek 中文文档站
print("\n\n=== DeepSeek 中文站 ===")
try:
    r = requests.get("https://platform.deepseek.com/zh-cn/api-docs/pricing", timeout=10,
        headers={"User-Agent": "Mozilla/5.0"})
    print("HTTP {} ({} chars)".format(r.status_code, len(r.text)))
    text = r.text
    # 找中文价格的模式
    for kw in ["每百万", "每千", "输入", "输出", "免费", "价格", "¥", "元"]:
        idx = text.find(kw)
        if idx > 0:
            s = text[max(0,idx-20):idx+40].replace("\n"," ").strip()
            print("  [{}] {}".format(kw, s[:100]))
except Exception as e:
    print("Error: {}".format(str(e)[:40]))
