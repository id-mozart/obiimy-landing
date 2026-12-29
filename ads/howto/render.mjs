import { createRequire } from "module";
const require = createRequire("/Users/ivan/obiimy/review/pp/");
const puppeteer = require("puppeteer-core");
const dir = process.argv[2]; const keys = process.argv.slice(3);
const b = await puppeteer.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: "new", args: ["--allow-file-access-from-files"] });
const p = await b.newPage();
for (const k of keys) {
  await p.setViewport({ width: 1600, height: k.endsWith("-sq") ? 1600 : 2000, deviceScaleFactor: 1 });
  await p.goto("file://" + dir + "/cards/" + k + ".html", { waitUntil: "networkidle0" });
  await p.evaluate(async () => { await document.fonts.ready; });
  await p.screenshot({ path: dir + "/cards/" + k + ".png" });
  console.log(k);
}
await b.close();
