import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

with open("C:/Users/Administrator/Documents/Codex/2026-05-28/token-relay/playwright_crawl_data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

for site, d in data.items():
    print("=" * 60)
    print("  " + site + "  --  " + d.get("url", ""))
    print("=" * 60)
    if "error" in d:
        print("  ERROR: " + d["error"])
        continue
    print("  Title: " + d.get("title", ""))
    print("  Prices: " + str(d.get("pricing_texts", [])))
    models = d.get("model_list", [])
    if models:
        print("  Models (" + str(len(models)) + "): " + ", ".join(models[:20]))
    text = d.get("visible_text_snapshot", "")
    lines = text.split("\n")
    print("\n  Key text:")
    for line in lines:
        line = line.strip()
        if not line:
            continue
        kws = ["价格", "套餐", "免费", "订阅", "月", "token", "模型", "QPS", "¥", "$", "元", "并发"]
        if any(k in line for k in kws):
            clean = line.replace("\u2732", "").replace("\u2714", "[OK]")
            print("    " + clean[:200])
    print()
