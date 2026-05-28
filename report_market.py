import sys, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

print("┌──────────────────────────────────────────────────────┐")
print("│              推广渠道分析（7个渠道）                  │")
print("└──────────────────────────────────────────────────────┘")
print()
channels = [
    ("01", "闲鱼/淘宝上架", "免费", "低", "15-25%", "1-3天", "你最适合（200+好评老客户）"),
    ("02", "QQ群/微信群", "免费", "中", "20-30%", "3-7天", "老拉新送7天试用"),
    ("03", "GitHub开源项目", "免费", "高", "5-10%", "7-30天", "开源工具，README放链接"),
    ("04", "知乎技术文章", "免费", "中", "8-15%", "3-14天", "关键词'API中转'"),
    ("05", "B站/抖音短视频", "免费", "高", "10-20%", "7-30天", "AI工具推荐视频"),
    ("06", "Telegram频道", "免费", "低", "5-12%", "7-14天", "发AI资讯+推广"),
    ("07", "百度竞价", "付费", "低", "3-8%", "即时", "用户500+后考虑"),
]
print("编号  渠道            成本  精力  转化率  见效时间  适合阶段")
print("----  --------------  ----  ----  ------  --------  --------------")
for n, name, cost, effort, conv, time, note in channels:
    line = n + "    " + name + " " * (14-len(name)) + cost + " " * (6-len(cost)) + effort + " " * (6-len(effort)) + conv + " " * (7-len(conv)) + time + " " * (8-len(time)) + note
    print(line)
print()
print("推荐冷启动组合: 闲鱼 + QQ群 + 知乎（免费、见效快、你最适合）")
print()

print("┌──────────────────────────────────────────────────────┐")
print("│            Playwright真实抓取—竞品数据              │")
print("└──────────────────────────────────────────────────────┘")
print()
# Read crawl data
try:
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
            print("  模型(" + str(len(models)) + "): " + str(models[:8]))
        text = d.get("visible_text_snapshot", "")
        lines = text.split("\n")
        for line in lines:
            line = line.strip()
            if not line: continue
            kws = ["价格","套餐","免费","订阅","月","token","模型","QPS","元","$","充值","限量"]
            if any(k in line for k in kws):
                try:
                    clean = line.encode("utf-8", errors="replace").decode("utf-8")
                    print("  > " + clean[:120])
                except:
                    pass
        print()
except Exception as ex:
    print("读取数据出错: " + str(ex)[:100])
