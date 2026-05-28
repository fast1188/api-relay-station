const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = "C:/Users/Administrator/Documents/Codex/2026-05-28/token-relay";
const SS_DIR = path.join(BASE, "screenshots");
if (!fs.existsSync(SS_DIR)) fs.mkdirSync(SS_DIR);

// 已知竞品 + 需要探索的潜在站点
const TARGETS = [
  { name: "api2d", url: "https://api2d.com/pricing" },
  { name: "zzztoken", url: "https://zzztoken.cn/pricing" },
  { name: "aihubmix", url: "https://aihubmix.com/pricing" },
  { name: "siliconflow", url: "https://cloud.siliconflow.cn" },
  { name: "deepseek", url: "https://platform.deepseek.com/api-docs/pricing" },
  // 更多竞品
  { name: "closeai", url: "https://closeai-asia.com/pricing" },
  { name: "api2gpt", url: "https://api2gpt.com/pricing" },
  { name: "chatanywhere", url: "https://yunwu.ai/pricing" },
  { name: "oneapi", url: "https://one-api.vercel.app" },
  { name: "gptapi", url: "https://gptapi.io/pricing" },
  { name: "aiproxy", url: "https://aiproxy.io/pricing" },
  { name: "aihub", url: "https://ai-hub.io/pricing" },
  { name: "nextapi", url: "https://next-api.com/pricing" },
  { name: "cherryai", url: "https://cherry-ai.com/pricing" },
];

async function crawlPage(browser, target) {
  console.log(`\n>>> [${target.name}] ${target.url}`);
  const page = await browser.newPage();
  const result = { name: target.name, url: target.url, visited_url: null, status: "ok", pricing: [], models: [], text_snapshot: "" };

  try {
    await page.goto(target.url, { waitUntil: "domcontentloaded", timeout: 20000 });
    await page.waitForTimeout(3000);

    result.visited_url = page.url();

    // Screenshot
    await page.screenshot({ path: path.join(SS_DIR, `${target.name}.png`), fullPage: true });

    // Get all text
    const text = await page.evaluate(() => document.body.innerText || "");
    result.text_snapshot = text.substring(0, 3000);

    // Extract prices
    const priceRegex = /[¥￥\$]\s*[\d,.]+[\s]*[/年/月/次/M/K]?|[\d.]+[\s]*元[\s]*[/年/月/次/M/K]?/g;
    const prices = text.match(priceRegex);
    if (prices) result.pricing = [...new Set(prices.map(p => p.trim()))].slice(0, 20);

    // Extract model names
    const modelRegex = /(gpt[\-\d\.\w]*|claude[\-\d\.\w]*|deepseek[\-\d\.\w]*|qwen[\-\d\.\w]*|glm[\-\d\.\w]*|minimax[\-\d\.\w]*|abab[\-\d\.\w]*|mi[\-\d\.\w]*|llama[\-\d\.\w]*|gemini[\-\d\.\w]*|doubao[\-\d\.\w]*|ernie[\-\d\.\w]*|hunyuan[\-\d\.\w]*)/gi;
    const models = text.match(modelRegex);
    if (models) result.models = [...new Set(models.map(m => m.toLowerCase()))].slice(0, 30);

    // Check if it has subscription or pay-per-call keywords
    const hasSub = /包月|订阅|套餐|月付|月卡|monthly|subscription/i.test(text);
    const hasPaygo = /按量|按次|计费|token|次付|pay-as-you-go|per call/i.test(text);
    const hasFree = /免费|free/i.test(text);
    result.billing_features = { has_subscription: hasSub, has_paygo: hasPaygo, has_free: hasFree };

    console.log(`  ✅ 标题: ${await page.title().catch(() => "")}`);
    console.log(`  价格: ${(result.pricing || []).slice(0, 8).join(" | ")}`);
    console.log(`  模型: ${(result.models || []).slice(0, 8).join(", ")}`);
    console.log(`  计费: 包月=${hasSub} 按次=${hasPaygo} 免费=${hasFree}`);

  } catch (err) {
    result.status = "error";
    result.error = err.message;
    console.log(`  ❌ ${err.message}`);
    try { await page.screenshot({ path: path.join(SS_DIR, `${target.name}_error.png`) }); } catch(_) {}
  }

  await page.close();
  return result;
}

async function searchCompetitors(browser) {
  console.log("\n\n========== 搜索更多竞品 ==========");
  const page = await browser.newPage();
  const discovered = [];

  const searchQueries = [
    "AI API中转站 推荐 2025 2026",
    "token中转 包月 不限量 GPT",
    "OpenAI中转 API代理 国内可用",
    "大模型API中转 排名 哪个好",
    "DeepSeek中转 Qwen中转 便宜",
  ];

  for (const query of searchQueries) {
    console.log(`\n--- 搜索: ${query.substring(0, 30)} ---`);
    try {
      await page.goto(`https://www.google.com/search?q=${encodeURIComponent(query)}&hl=zh-CN`, { waitUntil: "domcontentloaded", timeout: 15000 });
      await page.waitForTimeout(2000);
      const links = await page.evaluate(() => {
        return Array.from(document.querySelectorAll("a[href]"))
          .map(a => ({ text: a.innerText?.trim()?.substring(0, 80), href: a.href }))
          .filter(x => x.text && x.href && x.href.startsWith("http") && !x.href.includes("google") && !x.href.includes("youtube"))
          .slice(0, 15);
      });
      console.log(`  发现 ${links.length} 个链接`);
      discovered.push(...links);
    } catch (err) {
      console.log(`  搜索失败: ${err.message}`);
    }
  }

  await page.close();

  // 去重
  const seen = new Set();
  const unique = discovered.filter(l => {
    const host = new URL(l.href).hostname;
    if (seen.has(host)) return false;
    seen.add(host);
    return true;
  });

  console.log(`\n总共发现 ${unique.length} 个不同站点`);
  return unique;
}

async function main() {
  console.log("=== Playwright 竞品全面搜索 ===");
  const browser = await chromium.launch({ headless: true, channel: "chrome" });

  const results = {};

  // 1) 先爬已知竞品
  console.log("\n========== 爬取已知竞品站点 ==========");
  for (const target of TARGETS) {
    const r = await crawlPage(browser, target);
    results[target.name] = r;
  }

  // 2) 搜索新竞品
  const discovered = await searchCompetitors(browser);

  // 3) 尝试爬新发现的站点（最多5个）
  const newSites = discovered.slice(0, 8);
  console.log(`\n========== 爬取新发现的 ${newSites.length} 个站点 ==========`);
  for (const site of newSites) {
    const hostname = new URL(site.href).hostname.replace(/\./g, "_");
    if (results[hostname]) continue;
    const r = await crawlPage(browser, { name: hostname, url: site.href });
    results[hostname] = r;
  }

  await browser.close();

  // 保存
  const outPath = path.join(BASE, "competitor_raw_data.json");
  fs.writeFileSync(outPath, JSON.stringify({ results, discovered_sites: discovered }, null, 2), "utf-8");
  console.log(`\n\n========== 全部完成 ==========`);
  console.log(`数据保存: ${outPath}`);

  // 汇总
  console.log("\n--- 可正常访问的竞品 ---");
  for (const [k, v] of Object.entries(results)) {
    if (v.status === "ok") {
      console.log(`  ✅ ${k.padEnd(20)} ${(v.pricing||[]).length}条价格 ${(v.models||[]).length}个模型`);
    } else {
      console.log(`  ❌ ${k.padEnd(20)} ${v.error?.substring(0, 60)}`);
    }
  }
}

main().catch(err => { console.error("Fatal:", err.message); process.exit(1); });
