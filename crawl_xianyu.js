const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = "C:/Users/Administrator/Documents/Codex/2026-05-28/token-relay";
const SS_DIR = path.join(BASE, "screenshots_xianyu");
if (!fs.existsSync(SS_DIR)) fs.mkdirSync(SS_DIR);

const KEYWORDS = [
  "虚拟产品 自动发货",
  "软件 自动发卡",
  "会员 自动充值",
  "课程 资料 虚拟",
  "API 中转",
  "远程安装",
  "激活码 自动发货",
  "模板 素材 虚拟",
];

async function searchXianyu(page, keyword) {
  console.log(`\n>>> 搜索: ${keyword}`);
  await page.goto(`https://www.goofish.com/search?q=${encodeURIComponent(keyword)}`, {
    waitUntil: "networkidle",
    timeout: 30000,
  });
  await page.waitForTimeout(3000);
  
  // 截图
  await page.screenshot({
    path: path.join(SS_DIR, `${keyword.replace(/[\\/:*?"<>|]/g, "_")}.png`),
    fullPage: false,
  });

  // 提取商品列表
  const items = await page.evaluate(() => {
    const results = [];
    // 尝试多种选择器
    const cards = document.querySelectorAll("[class*='item'], [class*='card'], [class*='product'], li, .item-card");
    cards.forEach((el, i) => {
      if (i > 15) return;
      const title = el.textContent?.substring(0, 200) || "";
      const priceMatch = title.match(/[¥￥]?(\d+[\.\d]*)/);
      if (title.length > 20) {
        results.push({
          text: title.replace(/\s+/g, " ").trim().substring(0, 150),
          price: priceMatch ? priceMatch[1] : "?",
        });
      }
    });
    return results.slice(0, 10);
  });

  console.log(`  找到 ${items.length} 个商品`);
  items.forEach((item, i) => {
    console.log(`  ${i+1}. [¥${item.price}] ${item.text.substring(0, 80)}`);
  });
  return items;
}

async function main() {
  console.log("=== 闲鱼虚拟产品调研 ===");
  const browser = await chromium.launch({ headless: true, channel: "chrome" });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    locale: "zh-CN",
    userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
  });
  const page = await context.newPage();

  const allResults = {};
  for (const kw of KEYWORDS) {
    try {
      const items = await searchXianyu(page, kw);
      allResults[kw] = items;
    } catch (err) {
      console.log(`  ERROR: ${err.message}`);
      allResults[kw] = { error: err.message };
    }
  }

  await browser.close();

  // 保存结果
  const outPath = path.join(BASE, "xianyu_research.json");
  fs.writeFileSync(outPath, JSON.stringify(allResults, null, 2), "utf-8");
  console.log(`\n=== 完成 === 结果保存到 ${outPath}`);
}

main().catch(console.error);
