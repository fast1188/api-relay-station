import json, colorama
colorama.init()
D = json.load(open("C:/Users/Administrator/Documents/Codex/2026-05-28/token-relay/playwright_crawl_data.json", encoding="utf-8"))

for site, d in D.items():
    e = d.get("error")
    if e:
        print("[" + site + "] 无法采集: " + e)
        continue
    print("[" + site + "]")
    print("  标题: " + d.get("title",""))
    prices = d.get("pricing_texts", [])
    if prices:
        print("  价格: " + str(prices))
    models = d.get("model_list", [])
    if models:
        print("  模型(" + str(len(models)) + "): " + str(models[:10]))
    text = d.get("visible_text_snapshot", "")
    lines = text.split("\n")
    for line in lines:
        line = line.strip()
        if not line: continue
        kws = ["价格","套餐","免费","订阅","月","token","模型","QPS","元","$","充值"]
        if any(k in line for k in kws):
            print("  > " + line[:120])
    print()
