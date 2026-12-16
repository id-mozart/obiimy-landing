#!/usr/bin/env python3
"""«Весільні салони» — a page of the editor service (16.12.2026, the client: «давай на маркетинг marketing.obiimy.world выводи страницу
и пдфку чтобы с нее можно было скачать»). It shows the proposal for wedding salons in both forms: the landing page b2b-wedding (a live
preview and its link) and the five-page PDF (page previews, download). Nothing is written here: the texts, prices and photos live in
src/build-b2b-extra.py (wedding()) and src/build-wedding-pdf.py, which also saves the page previews photo/wed/pdf-1…5.jpg.
Mounted by src/deck-editor.py: GET /wedding (the manager's key or the guest password, like /partners) and
GET /wedding/obiimy-vesilnym-salonam.pdf (the repo file obiimy-vesilnym-salonam.pdf as a download; ?inline=1 opens it in the tab)."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
PDF = ROOT / "obiimy-vesilnym-salonam.pdf"
PDF_NAME = "Obiimy-vesilnym-salonam.pdf"
SITE = "https://obiimy-landing-production.up.railway.app/b2b-wedding"
N_PAGES = 5

def pdf_bytes(): return PDF.read_bytes() if PDF.exists() else None

PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Весільні салони — пропозиція OBIIMY</title>
<style>
@font-face{font-family:'Montserrat';font-weight:400;src:url(/brand/fonts/Montserrat-Regular.ttf) format('truetype');font-display:swap}
@font-face{font-family:'Montserrat';font-weight:500;src:url(/brand/fonts/Montserrat-Medium.ttf) format('truetype');font-display:swap}
@font-face{font-family:'Montserrat';font-weight:600;src:url(/brand/fonts/Montserrat-SemiBold.ttf) format('truetype');font-display:swap}
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--gold:#F2B705}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 'Montserrat',-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1240px;margin:0 auto;padding:28px 20px 70px}h1{font-weight:500;font-size:26px;margin:0 0 8px}
.how{font-size:14px;color:var(--muted);margin:0 0 22px;max-width:70em}
.cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px;align-items:start}
.box{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px}
.box h2{font-weight:500;font-size:19px;margin:0 0 4px}.box p{margin:0 0 14px;font-size:13.5px;color:var(--muted)}
.acts{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:16px}
a.btn,button.btn{appearance:none;border:1px solid var(--ink);border-radius:999px;background:var(--ink);color:#fff;font:inherit;font-size:14px;font-weight:500;padding:11px 20px;min-height:44px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:8px}
a.btn:hover,button.btn:hover{background:#2a2420}a.btn.gold{background:var(--gold);border-color:var(--gold);color:var(--ink)}a.btn.gold:hover{background:#e0a900}
a.btn.line,button.btn.line{background:transparent;color:var(--ink)}a.btn.line:hover,button.btn.line:hover{background:#efe9df}
.url{display:block;font-size:12.5px;color:var(--muted);word-break:break-all;margin:-6px 0 14px}
.frame{border:1px solid var(--line);border-radius:12px;overflow:hidden;height:640px;background:#f4f3ef;position:relative}
.frame iframe{border:0;width:200%;height:200%;transform:scale(.5);transform-origin:0 0;display:block}
.pages{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.pages a{display:block;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:#f4f3ef;position:relative}
.pages img{display:block;width:100%;height:auto}.pages span{position:absolute;left:8px;bottom:8px;background:rgba(20,17,16,.78);color:#fff;font-size:11.5px;border-radius:999px;padding:3px 9px}
.list{margin:22px 0 0;padding:18px 20px;background:#fff;border:1px solid var(--line);border-radius:16px}
.list h2{font-weight:500;font-size:17px;margin:0 0 8px}.list ol{margin:0;padding-left:20px;columns:2;column-gap:36px;font-size:14px}.list li{margin:0 0 6px;break-inside:avoid}.list li b{font-weight:500}
.list p{font-size:13px;color:var(--muted);margin:12px 0 0}
@media(max-width:900px){.cols{grid-template-columns:minmax(0,1fr)}.frame{height:520px}.list ol{columns:1}}
@media(max-width:520px){main{padding:20px 14px 60px}.box{padding:16px}.acts .btn{flex:1 1 100%;justify-content:center}}
</style></head><body>
<main>
  <h1>Весільні салони</h1>
  <p class="how">Пропозиція OBIIMY для весільних салонів: сім форматів співпраці, добірка для нареченої й паше для нареченого. Є у двох видах — сторінка, яку можна надіслати посиланням, і PDF на п’ять сторінок, який можна прикріпити до листа чи повідомлення.</p>
  <div class="cols">
    <section class="box"><h2>PDF, 5 сторінок</h2><p>A4, з роздрібними цінами й контактами. Завантажується файлом __NAME__.</p>
      <div class="acts"><a class="btn gold" href="/wedding/obiimy-vesilnym-salonam.pdf" data-k download="__NAME__">Завантажити PDF</a><a class="btn line" href="/wedding/obiimy-vesilnym-salonam.pdf?inline=1" data-k target="_blank" rel="noopener">Відкрити у вкладці</a></div>
      <div class="pages">__PAGES__</div>
    </section>
    <section class="box"><h2>Сторінка</h2><p>Відкривається без пароля — посилання можна надсилати салонам.</p>
      <div class="acts"><a class="btn" href="__SITE__" target="_blank" rel="noopener">Відкрити сторінку ↗</a><button class="btn line" type="button" id="cp">Скопіювати посилання</button></div>
      <span class="url">__SITE__</span>
      <div class="frame"><iframe src="__SITE__" title="Сторінка для весільних салонів" loading="lazy"></iframe></div>
    </section>
  </div>
  <section class="list"><h2>Що всередині</h2>
    <ol><li><b>Комплімент до сукні</b> — салон дарує нареченій шовкову річ</li><li><b>Сертифікат від салону</b> — без товару на полиці</li><li><b>Промокод салону</b> — за домовленістю</li><li><b>Полиця Obiimy в салоні</b> — оптова закупівля</li><li><b>Готові фото</b> для соцмереж салону</li><li><b>Подія в салоні</b> — день наречених, майстер-клас</li><li><b>Персоналізація</b> — підпис, бирка, принт</li></ol>
    <p>Ціни в пропозиції — роздрібні з obiimy.world, перевірені 16.12.2026. Оптовий прайс, мінімальне замовлення й умови для салону в пропозиції не названі: їх надсилає менеджер у відповідь на запит.</p>
  </section>
</main>
<script>
(()=>{const k=new URLSearchParams(location.search).get('key');if(k)document.querySelectorAll('a[data-k]').forEach(a=>{a.href+=(a.href.includes('?')?'&':'?')+'key='+encodeURIComponent(k)});
const b=document.getElementById('cp');b.addEventListener('click',async()=>{const u='__SITE__';try{await navigator.clipboard.writeText(u)}catch(e){const t=document.createElement('textarea');t.value=u;document.body.appendChild(t);t.select();document.execCommand('copy');t.remove()}
const o=b.textContent;b.textContent='Скопійовано';setTimeout(()=>{b.textContent=o},1800)});})();
</script>
</body></html>""".replace("__SITE__", SITE).replace("__NAME__", PDF_NAME).replace("__PAGES__", "".join(
    f'<a href="/wedding/obiimy-vesilnym-salonam.pdf?inline=1#page={n}" data-k target="_blank" rel="noopener"><img src="/photo/wed/pdf-{n}.jpg" alt="Сторінка {n} PDF" width="700" height="990" loading="lazy"><span>стор. {n}</span></a>' for n in range(1, N_PAGES + 1)))
