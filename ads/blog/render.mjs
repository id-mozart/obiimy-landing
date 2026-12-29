// English covers for the two SOLO articles of the Shopify blog (29.12.2026, the client: «на шопифай в блоге иллюстрации надо с английскими
// текстами поставить»). The Horoshop covers (1200 × 400) carry the lock-up in Ukrainian; here the photo stays and the ink panel on the left
// (x 0–329) is drawn again with the English lock-up of obiimy.world/en and the Shopify collection «Solo: A Journey Within».
//   cd ads/blog && node render.mjs      → blog-solo-meaning-cover-en.jpg, blog-solo-wartime-cover-en.jpg (2400 × 800, DPR 2)
// The source frames are fetched from obiimy.world when missing (src/ is not in git).
import { createRequire } from "module";
import fs from "fs";
import { execFileSync } from "child_process";
const require = createRequire("/Users/ivan/obiimy/review/pp/node_modules/");
const puppeteer = require("puppeteer-core");
const SRC = {
  meaning: "https://obiimy.world/content/images/39/solo-shliakh-do-sebe-kolektsiia-28997444570547.jpg",
  wartime: "https://obiimy.world/content/images/38/solo-shliakh-do-sebe-pravo-vidchuvaty-krasu-90497038378523.jpg",
};
fs.mkdirSync("src", { recursive: true });
for (const [n, u] of Object.entries(SRC)) {
  const f = `src/${n}.png`;
  if (!fs.existsSync(f)) fs.writeFileSync(f, Buffer.from(await (await fetch(u, { headers: { "User-Agent": "Mozilla/5.0" } })).arrayBuffer()));
}
const b = await puppeteer.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", args: ["--allow-file-access-from-files"] });
const p = await b.newPage();
await p.setViewport({ width: 1200, height: 400, deviceScaleFactor: 2 });
for (const n of Object.keys(SRC)) {
  await p.goto(`file://${process.cwd()}/cover.html?src=src/${n}.png`, { waitUntil: "networkidle0" });
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: `src/${n}-en.png`, clip: { x: 0, y: 0, width: 1200, height: 400 } });
  execFileSync("sips", ["-s", "format", "jpeg", "-s", "formatOptions", "88", `src/${n}-en.png`, "--out", `blog-solo-${n}-cover-en.jpg`]);
  console.log(`blog-solo-${n}-cover-en.jpg`);
}
await b.close();
