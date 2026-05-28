import requests, re

# DeepSeek 定价页 - 尝试提取真实定价
r = requests.get("https://platform.deepseek.com/api-docs/pricing", timeout=10,
    headers={"User-Agent": "Mozilla/5.0"})
text = r.text

print("=== DeepSeek 官方定价页 ===")
print("页面大小: {} chars".format(len(text)))

# 找所有美元金额
dollar_amounts = re.findall(r'\$\s*\d+\.?\d*', text)
print("\n美元金额: {}".format(dollar_amounts[:20]))

# 找所有数字 + M 组合 (per million tokens)
per_m = re.findall(r'\$[\d.]+/M', text)
print("Per Million: {}".format(per_m))

# 找所有包含 price/priceing 的段落
for kw in ["price", "pricing", "cost", "free", "$", "token", "输入", "输出", "缓存"]:
    indices = [i for i in range(len(text)) if text.startswith(kw, i)]
    for idx in indices[:3]:
        s = text[max(0,idx-10):idx+80].replace("\n"," ").strip()
        print("  [{}] {}".format(kw, s[:120]))

# 找表格数据
tables = re.findall(r'<tr[^>]*>.*?</tr>', text, re.DOTALL)
print("\n表格行数: {}".format(len(tables)))
for t in tables[:15]:
    clean = re.sub(r'<[^>]+>', ' ', t).strip()
    clean = re.sub(r'\s+', ' ', clean)
    if any(kw in clean.lower() for kw in ["$", "price", "model", "deepseek", "token"]):
        print("  TABLE: {}".format(clean[:150]))

print("\n\n=== closeai 文档页 ===")
r2 = requests.get("https://doc.closeai-asia.com", timeout=10,
    headers={"User-Agent": "Mozilla/5.0"})
text2 = r2.text
print("大小: {} chars".format(len(text2)))
for kw in ["价格", "套餐", "模型", "收费", "免费", "注册", "token"]:
    idx = text2.find(kw)
    if idx > 0:
        s = text2[max(0,idx-10):idx+60].replace("\n"," ").strip()
        print("  [{}] {}".format(kw, s[:100]))

print("\n\n=== api2d 缓存页面 (archive.org 快照) ===")
try:
    r3 = requests.get("https://web.archive.org/web/2025/https://api2d.com/pricing", timeout=15,
        headers={"User-Agent": "Mozilla/5.0"})
    print("HTTP {} ({} chars)".format(r3.status_code, len(r3.text)))
    text3 = r3.text
    for kw in ["价格", "套餐", "模型", "GPT", "收费", "$", "¥"]:
        idx = text3.find(kw)
        if idx > 0:
            s = text3[max(0,idx-15):idx+50].replace("\n"," ").strip()
            print("  [{}] {}".format(kw, s[:100]))
except Exception as e:
    print("Error: {}".format(str(e)[:50]))
