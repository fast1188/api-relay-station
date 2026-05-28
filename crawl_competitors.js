const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = "C:/Users/Administrator/Documents/Codex/2026-05-28/token-relay";
const SS_DIR = path.join(BASE, "competitor_analysis");
if (!fs.existsSync(SS_DIR)) fs.mkdirSync(SS_DIR);

const KEYWORDS = [
  "远程安装 AI",
  "OpenClaw 安装",
  "Hermes 安装",
  "AI 工具 远程安装",
  "Codex 安装",
  "AI 私人助理 安装",
  "自动发卡 AI 安装",
  "AI 部署 远程",
];

async function crawlKeyword(page, kw, results) {
  console.log(`\n>>> ${kw}`);
  await page.goto(`https://www.goofish.com/search?q=${encodeURIComponent(kw)}&page=1`, {
    waitUntil: "networkidle", timeout: 30000
  });
  await page.waitForTimeout(3000);

  // Screenshot
  await page.screenshot({ path: path.join(SS_DIR, `search_${kw.replace(/[\\/:*?"<>|]/g,"_")}.png`) });

  // Extract items
  const items = await page.evaluate(() => {
    const allText = document.body.innerText || "";
    const lines = allText.split("\n").filter(l => l.trim().length > 10);
    // Find product-like entries (contain price patterns)
    const products = [];
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      if (/[¥￥]/.test(line) && line.length < 200) {
        products.push({
          text: line.trim().substring(0, 150),
          context_before: (i > 0 ? lines[i-1].trim().substring(0, 80) : ""),
          context_after: (i < lines.length-1 ? lines[i+1].trim().substring(0, 80) : ""),
        });
      }
    }
    return products.slice(0, 20);
  });

  console.log(`  找到 ${items.length} 个商品`);
  items.forEach((item, i) => {
    console.log(`  #${i+1}: ${item.text}`);
    if (item.context_before) console.log(`       前: ${item.context_before}`);
  });
  results[kw] = items;
}

async function main() {
  console.log("=== 闲鱼远程安装类目竞品调研 ===");
  const browser = await chromium.launch({ headless: true, channel: "chrome" });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    locale: "zh-CN",
    userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
  });
  const page = await context.newPage();

  // First go to goofish to set cookies
  await page.goto("https://www.goofish.com", { waitUntil: "networkidle", timeout: 30000 });

  const results = {};
  for (const kw of KEYWORDS) {
    try {
      await crawlKeyword(page, kw, results);
    } catch (err) {
      console.log(`  ERROR: ${err.message}`);
      results[kw] = { error: err.message };
    }
  }

  await browser.close();

  const outPath = path.join(BASE, "competitor_raw_data.json");
  fs.writeFileSync(outPath, JSON.stringify(results, null, 2), "utf-8");
  console.log(`\n=== 完成 === 结果保存到 ${outPath}`);
}

main().catch(err => { console.error("Fatal:", err.message); process.exit(1); });
