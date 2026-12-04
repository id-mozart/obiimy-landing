// An A4 PDF of a ready HTML file: node src/html-pdf.mjs <in.html> <out.pdf>
// Used by the «Знижки» page for the PDF of a selection (src/discountpanel.py, selection_html). puppeteer-core is the one installed for
// review/pp (the editor image has it); CHROME_PATH points at Chromium on Railway.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(path.resolve(here, '../review/pp/package.json'));
const puppeteer = require('puppeteer-core');
const [html, out] = process.argv.slice(2);
const b = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: 'new', args: ['--no-sandbox', '--disable-dev-shm-usage', '--allow-file-access-from-files'] });
try {
  const p = await b.newPage();
  await p.setViewport({ width: 1240, height: 1754, deviceScaleFactor: 1 });
  await p.goto('file://' + path.resolve(html), { waitUntil: 'networkidle0', timeout: 150000 });
  const bad = await p.evaluate(async () => {
    await document.fonts.ready;
    const imgs = [...document.querySelectorAll('img')];
    await Promise.all(imgs.map(i => i.complete ? null : new Promise(r => { i.onload = i.onerror = r; })));
    return imgs.filter(i => !i.naturalWidth).length;
  });
  await p.emulateMediaType('print');
  await p.pdf({ path: out, format: 'A4', printBackground: true, preferCSSPageSize: true });
  console.log('images missing', bad, 'bytes', fs.statSync(out).size);
} finally { await b.close(); }
