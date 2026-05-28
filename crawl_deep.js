const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = "C:/Users/Administrator/Documents/Codex/2026-05-28/token-relay";
const SS = path.join(BASE, "screenshots");
const DATA = {};

async function crawlSite(browser, name, url, pages) {
  console.log(`\n========== ${name} (${url}) ==========`);
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    locale: "zh-CN",
    userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36"
  });
  const results = { name, url, pages: {} };

  for (const p of pages) {
    console.log(`\n>>> ${p.label} (${p.url})`);
    const page = await context.newPage();
    try {
      await page.goto(p.url, { waitUntil: "domcontentloaded", timeout: 20000 });
      await page.waitForTimeout(4000);
      await page.screenshot({ path: path.join(SS, `${name}_${p.label}.png`), fullPage: true });

      const title = await page.title().catch(() => "");
      const text = await page.evaluate(() => document.body.innerText || "");
      
      // Extract all links and buttons
      const interactions = await page.evaluate(() => {
        const links = Array.from(document.querySelectorAll("a")).map(a => ({
          text: a.innerText?.trim()?.substring(0, 60),
          href: a.href?.substring(0, 120),
        })).filter(x => x.text);
        
        const buttons = Array.from(document.querySelectorAll("button")).map(b => ({
          text: b.innerText?.trim()?.substring(0, 60),
          type: b.type || "",
        })).filter(x => x.text);
        
        const inputs = Array.from(document.querySelectorAll("input")).map(i => ({
          name: i.name,
          type: i.type,
          placeholder: i.placeholder,
        }));
        
        return { links: links.slice(0, 40), buttons: buttons.slice(0, 20), inputs };
      });

      results.pages[p.label] = {
        title,
        url: page.url(),
        text_length: text.length,
        text: text.substring(0, 5000),
        interactions,
        has_login_form: interactions.inputs.some(i => i.type === "password"),
        has_register_form: interactions.inputs.some(i => i.name?.toLowerCase().includes("mail") || i.placeholder?.toLowerCase().includes("邮箱")),
      };

      console.log(`  Title: ${title}`);
      console.log(`  Links: ${interactions.links.length}, Buttons: ${interactions.buttons.length}`);
      
      // Print key business model indicators
      const lines = text.split("\n").map(l => l.trim()).filter(l => l);
      const kw = ["充值", "余额", "支付", "套餐", "订阅", "包月", "按量", "按次", "免费", "定价", "价格", "模型", "API"];
      for (const line of lines) {
        if (kw.some(k => line.includes(k)) && line.length < 100) {
          console.log(`  > ${line}`);
        }
      }

    } catch (err) {
      console.log(`  ERROR: ${err.message}`);
      results.pages[p.label] = { error: err.message };
    }
    await page.close();
  }
  await context.close();
  return results;
}

async function main() {
  console.log("=== DEEP COMPETITOR ANALYSIS ===\n");
  const browser = await chromium.launch({ headless: true, channel: "chrome" });

  // 1. zzztoken - 全面扒
  DATA.zzztoken = await crawlSite(browser, "zzztoken", "https://zzztoken.cn", [
    { label: "首页", url: "https://zzztoken.cn/" },
    { label: "定价页", url: "https://zzztoken.cn/pricing" },
    { label: "注册页", url: "https://zzztoken.cn/register" },
    { label: "登录页", url: "https://zzztoken.cn/login" },
  ]);

  // 2. api2d - 行业老大哥
  DATA.api2d = await crawlSite(browser, "api2d", "https://api2d.com", [
    { label: "首页", url: "https://api2d.com" },
    { label: "定价页", url: "https://api2d.com/pricing" },
    { label: "FAQ", url: "https://api2d.com/pricing" },
  ]);

  // 3. aihubmix - 最多模型
  DATA.aihubmix = await crawlSite(browser, "aihubmix", "https://aihubmix.com", [
    { label: "首页", url: "https://aihubmix.com" },
    { label: "定价页", url: "https://aihubmix.com/pricing" },
  ]);

  // 4. jiekou.ai - 后起之秀
  DATA.jiekou = await crawlSite(browser, "jiekou", "https://jiekou.ai", [
    { label: "首页", url: "https://jiekou.ai/" },
    { label: "定价页", url: "https://jiekou.ai/pricing" },
  ]);

  // 5. next-api (API Grip) - 免费引流
  DATA.nextapi = await crawlSite(browser, "nextapi", "https://next-api.com", [
    { label: "首页", url: "https://next-api.com" },
    { label: "定价页", url: "https://next-api.com/pricing" },
    { label: "注册页", url: "https://next-api.com/register" },
  ]);

  // 6. getgoapi - 全球化
  DATA.getgoapi = await crawlSite(browser, "getgoapi", "https://getgoapi.com", [
    { label: "首页", url: "https://getgoapi.com" },
    { label: "定价页", url: "https://getgoapi.com/pricing" },
  ]);

  // 7. chatanywhere (yunwu.ai) - 云雾API
  DATA.chatanywhere = await crawlSite(browser, "chatanywhere", "https://yunwu.ai", [
    { label: "首页", url: "https://yunwu.ai" },
    { label: "定价页", url: "https://yunwu.ai/pricing" },
    { label: "登录页", url: "https://yunwu.ai/login" },
  ]);

  await browser.close();

  // Save
  const outPath = path.join(BASE, "deep_analysis.json");
  fs.writeFileSync(outPath, JSON.stringify(DATA, null, 2), "utf-8");
  
  console.log("\n\n========== SUMMARY ==========");
  for (const [name, d] of Object.entries(DATA)) {
    const pageNames = Object.keys(d.pages || {});
    console.log(`\n${name}:`);
    for (const pn of pageNames) {
      const p = d.pages[pn];
      if (p.error) console.log(`  ${pn}: ERROR ${p.error}`);
      else console.log(`  ${pn}: ${p.title} (${p.text_length}chars, links=${p.interactions.links.length})`);
    }
  }
  console.log(`\nFull data saved: ${outPath}`);
}
main().catch(err => { console.error("FATAL:", err); process.exit(1); });
