const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = "C:/Users/Administrator/Documents/Codex/2026-05-28/token-relay";
const SCREENSHOT_DIR = path.join(BASE, "screenshots");
if (!fs.existsSync(SCREENSHOT_DIR)) fs.mkdirSync(SCREENSHOT_DIR);

const TARGETS = [
  { name: "api2d.com", url: "https://api2d.com/pricing" },
  { name: "zzztoken.cn", url: "https://zzztoken.cn" },
  { name: "aihubmix.com", url: "https://aihubmix.com/pricing" },
  { name: "siliconflow", url: "https://cloud.siliconflow.cn" },
  { name: "deepseek-pricing", url: "https://platform.deepseek.com/api-docs/pricing" },
];

async function extractPageData(page, name) {
  const data = {
    name,
    url: page.url(),
    title: await page.title().catch(() => ""),
    timestamp: new Date().toISOString(),
    pricing_texts: [],
    model_list: [],
    visible_text_snapshot: "",
  };

  // 1. Get all visible text
  const bodyText = await page.evaluate(() => document.body.innerText).catch(() => "");
  data.visible_text_snapshot = bodyText.substring(0, 5000);

  // 2. Extract pricing patterns
  const pricePatterns = [
    /[¥￥]\s*[\d,.]+/g,
    /\$\s*[\d,.]+/g,
    /[\d.]+(\s*元|\s*美元|\s*美金|\/月|\/年|\/M|\/K)/g,
  ];
  for (const pat of pricePatterns) {
    const matches = bodyText.match(pat);
    if (matches) {
      data.pricing_texts.push(...matches.map(m => m.trim()).filter(m => m.length < 30));
    }
  }

  // 3. Extract model names
  const modelPat = /(deepseek[\w-]*|gpt-[\w.]*|qwen[\w-]*|claude[\w-]*|glm[\w-]*)/gi;
  const modelMatches = bodyText.match(modelPat);
  if (modelMatches) {
    data.model_list = [...new Set(modelMatches.map(m => m.toLowerCase()))];
  }

  return data;
}

async function main() {
  console.log("=== Playwright 真实渲染抓取 ===");
  console.log("启动浏览器...\n");

  const browser = await chromium.launch({
    headless: true,
    channel: "chrome",
  });

  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    locale: "zh-CN",
    timezoneId: "Asia/Shanghai",
    userAgent:
      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
  });

  const allData = {};

  for (const target of TARGETS) {
    console.log(`\n>>> ${target.name} (${target.url})`);
    const page = await context.newPage();

    try {
      await page.goto(target.url, { waitUntil: "networkidle", timeout: 30000 });
      // 额外等 JS 渲染
      await page.waitForTimeout(3000);

      // 截图
      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, `${target.name}.png`),
        fullPage: true,
      });
      console.log(`  截图保存: ${target.name}.png`);

      // 提取数据
      const data = await extractPageData(page, target.name);
      allData[target.name] = data;

      console.log(`  标题: ${data.title}`);
      console.log(`  可见文本长度: ${data.visible_text_snapshot.length} chars`);
      console.log(`  价格文本: ${JSON.stringify(data.pricing_texts.slice(0, 15))}`);
      console.log(`  模型: ${data.model_list.join(", ")}`);
    } catch (err) {
      console.log(`  ERROR: ${err.message}`);
      allData[target.name] = { error: err.message, name: target.name, url: target.url };
      // 出错也截个图
      try {
        await page.screenshot({
          path: path.join(SCREENSHOT_DIR, `${target.name}_error.png`),
        });
      } catch (_) {}
    } finally {
      await page.close();
    }
  }

  await browser.close();

  // 保存结果
  const outputPath = path.join(BASE, "playwright_crawl_data.json");
  fs.writeFileSync(outputPath, JSON.stringify(allData, null, 2), "utf-8");
  console.log(`\n=== 全部完成 ===`);
  console.log(`数据保存: ${outputPath}`);
  console.log(`截图目录: ${SCREENSHOT_DIR}`);

  // 打印摘要
  console.log("\n=== 摘要 ===");
  for (const [name, data] of Object.entries(allData)) {
    if (data.error) {
      console.log(`  ${name}: ❌ ${data.error}`);
    } else {
      console.log(`  ${name}: ${data.pricing_texts.length} 条价格, ${data.model_list.length} 个模型`);
    }
  }
}

main().catch((err) => {
  console.error("Fatal:", err.message);
  process.exit(1);
});
