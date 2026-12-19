import puppeteer from '../review/pp/node_modules/puppeteer-core/lib/esm/puppeteer/puppeteer-core.js';
import { fileURLToPath } from 'url';
import path from 'path';
const here = path.dirname(fileURLToPath(import.meta.url));
const browser = await puppeteer.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: 'new', args: ['--no-sandbox', '--allow-file-access-from-files'] });
const page = await browser.newPage();
await page.setViewport({ width: Number(process.env.VW || 1200), height: 2000, deviceScaleFactor: Number(process.env.DPR || 1) });
await page.goto('file://' + path.join(here, process.env.ADS || 'ads.html'), { waitUntil: 'networkidle0', timeout: 60000 });
await page.evaluate(() => document.fonts.ready);
await new Promise(r => setTimeout(r, 1200));
const only = (process.env.ONLY || '').split(',').filter(Boolean);
const ids = (await page.$$eval('.ad', els => els.map(e => e.id))).filter(id => !only.length || only.some(o => id.startsWith(o)));
for (const id of ids) {
  const el = await page.$('#' + id);
  await el.screenshot({ path: path.join(here, process.env.OUT || 'out', `${id}.jpg`), type: 'jpeg', quality: Number(process.env.QUALITY || 92) });
  console.log('rendered', id);
}
await browser.close();
