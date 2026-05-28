const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = "C:/Users/Administrator/Documents/Codex/2026-05-28/token-relay";
const SS_DIR = path.join(BASE, "zzztoken_crawl");
if (!fs.existsSync(SS_DIR)) fs.mkdirSync(SS_DIR);

const COOKIES = [
  { name: "session", value: "MTc3OTkxMzQwMXxEWDhFQVFMX2dBQUJFQUVRQUFEX2t2LUFBQVVHYzNSeWFXNW5EQWNBQldkeWIzVndCbk4wY21sdVp3d0pBQWRrWldaaGRXeDBCbk4wY21sdVp3d0VBQUpwWkFOcGJuUUVBd0RfbkFaemRISnBibWNNQ2dBSWRYTmxjbTVoYldVR2MzUnlhVzVuREFvQUNHWmhjM1F4TVRnNEJuTjBjbWx1Wnd3R0FBUnliMnhsQTJsdWRBUUNBQUlHYzNSeWFXNW5EQWdBQm5OMFlYUjFjd05wYm5RRUFnQUN8yZZLDJZDQrFsVuD7NxPnH6gVmJITnPYOwCo40ao_njc=", domain: "zzztoken.cn", path: "/" },
];

async function main() {
  console.log("=== zzztoken.cn 登录抓取 ===");
  const browser = await chromium.launch({ headless: true, channel: "chrome" });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    locale: "zh-CN",
  });
  
  await context.addCookies(COOKIES);
  const page = await context.newPage();

  const pagesToVisit = [
    { name: "首页", url: "https://zzztoken.cn" },
    { name: "定价页", url: "https://zzztoken.cn/pricing" },
    { name: "模型广场", url: "https://zzztoken.cn/models" },
    { name: "用量", url: "https://zzztoken.cn/usage" },
    { name: "令牌", url: "https://zzztoken.cn/token" },
    { name: "个人中心", url: "https://zzztoken.cn/user" },
  ];

  const allData = {};

  for (const p of pagesToVisit) {
    console.log(`\n>>> ${p.name} (${p.url})`);
    try {
      await page.goto(p.url, { waitUntil: "networkidle", timeout: 30000 });
      await page.waitForTimeout(3000);
      
      // Screenshot
      await page.screenshot({ path: path.join(SS_DIR, `${p.name}.png`), fullPage: true });
      
      // Get all visible text
      const text = await page.evaluate(() => document.body.innerText || "");
      
      // Get page title
      const title = await page.title();
      
      // Get all links
      const links = await page.evaluate(() => {
        return Array.from(document.querySelectorAll("a")).map(a => ({
          text: a.innerText.trim().substring(0, 50),
          href: a.href,
        })).filter(x => x.text);
      });

      allData[p.name] = {
        title,
        url: page.url(),
        text_length: text.length,
        text_snapshot: text.substring(0, 5000),
        links: links.slice(0, 30),
      };

      console.log(`  Title: ${title}`);
      console.log(`  Text: ${text.length} chars`);
      
      // Print price-related lines
      const lines = text.split("\n");
      for (const line of lines) {
        const l = line.trim();
        if (!l) continue;
        const kws = ["价格", "套餐", "模型", "免费", "订阅", "月", "¥", "$", "元", "QPS", "token", "充值", "余额"];
        if (kws.some(k => l.includes(k))) {
          console.log(`  > ${l.substring(0, 150)}`);
        }
      }
      
      // Print first 5 links
      console.log("  Links:");
      links.slice(0, 10).forEach(l => console.log(`    ${l.text} -> ${l.href.substring(0, 60)}`));
      
    } catch (err) {
      console.log(`  ERROR: ${err.message}`);
      allData[p.name] = { error: err.message, url: p.url };
    }
  }

  await browser.close();

  // Save
  const outPath = path.join(BASE, "zzztoken_data.json");
  fs.writeFileSync(outPath, JSON.stringify(allData, null, 2), "utf-8");
  console.log(`\n=== 完成 === 结果保存到 ${outPath}`);
}

main().catch(err => { console.error("Fatal:", err.message); process.exit(1); });
