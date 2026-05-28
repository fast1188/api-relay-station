import requests, re
r = requests.get("https://skillai.top", timeout=15, headers={"User-Agent":"Mozilla/5.0"})
t = r.text
print("HTTP:", r.status_code)
print("Size:", len(t), "chars")
print("Server:", r.headers.get("Server",""))
m = re.search(r"<title>(.*?)</title>", t)
print("Title:", m.group(1) if m else "N/A")
print()
# Check all pages
pages = ["/", "/index", "/about", "/pricing", "/community", "/download"]
for p in pages:
    try:
        rp = requests.get("https://skillai.top" + p, timeout=8, headers={"User-Agent":"Mozilla/5.0"})
        status = "OK" if rp.status_code == 200 else ("REDIRECT " + str(rp.status_code) + "->" + rp.url)
        print("  " + p + ": HTTP " + str(rp.status_code) + " (" + str(len(rp.text)) + " chars)")
    except Exception as e:
        print("  " + p + ": " + type(e).__name__)
# Show body preview
body = re.search(r"<body[^>]*>(.*?)</body>", t, re.DOTALL)
if body:
    content = body.group(1)[:800]
    print("\nBody preview:")
    import html
    print(html.unescape(content[:800]))
