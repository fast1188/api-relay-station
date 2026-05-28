import json
# Check existing session
session_path = "C:/Users/Administrator/Documents/Codex/2026-05-28/new-chat-13/xianyu_session.json"
try:
    cookies = json.load(open(session_path, encoding="utf-8"))
    print("闲鱼Session文件存在")
    print("Cookies数量:", len(cookies))
    # Check expiry
    from datetime import datetime
    for c in cookies:
        if "expires" in c and c["expires"] > 0:
            exp = datetime.fromtimestamp(c["expires"])
            now = datetime.now()
            left = (exp - now).days
            if left < 30:
                print("  Cookie:", c["name"], "-> 过期时间:", exp.strftime("%Y-%m-%d"), "(剩余", left, "天)")
            if left > 0 and left < 10:
                print("  WARNING: 即将过期!")
    print()
    # Find session tokens
    for c in cookies:
        if c["name"] in ["_m_h5_tk", "_tb_token_", "cookie2"]:
            print("  Key cookie:", c["name"], "=", c["value"][:20] + "..." if len(c["value"]) > 20 else c["value"])
except FileNotFoundError:
    print("session文件不存在")
except Exception as e:
    print("读取失败:", e)
