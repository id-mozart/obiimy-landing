#!/usr/bin/env python3
"""«Весільні салони» — a page of the editor service.

Since 27.12.2026 it shows the concept of cooperation for Armonia and Lanesta (src/weddingoffer.py — the same text as the PDF
obiimy-armonia-lanesta.pdf): the client found the general proposal of 16.12 «стандартизована, не персоналізована» and asked for text,
no prices, no pictures. The general proposal (the landing page b2b-wedding and the five-page PDF from src/build-wedding-pdf.py) stays
reachable at the bottom of the page.
Mounted by src/deck-editor.py: GET /wedding (the manager's key or the guest password, like /partners) and GET /wedding/<file>.pdf for the
files in PDFS (a download; ?inline=1 opens it in the tab)."""
import pathlib
import weddingoffer as W
ROOT = pathlib.Path(__file__).resolve().parent.parent
PDFS = {   # served name → (repo file, download name)
    "obiimy-armonia-lanesta.pdf": (W.PDF, W.PDF_NAME),
    "obiimy-vesilnym-salonam.pdf": (ROOT / "obiimy-vesilnym-salonam.pdf", "Obiimy-vesilnym-salonam.pdf"),
}
SITE = "https://obiimy-landing-production.up.railway.app/b2b-wedding"

def pdf(name):
    """(bytes, download name) of a served PDF, or None."""
    f = PDFS.get(name)
    return (f[0].read_bytes(), f[1]) if f and f[0].exists() else None

def _pages():
    try:
        import fitz
        return fitz.open(str(W.PDF)).page_count
    except Exception: return None

N = _pages()
PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Весільні салони — OBIIMY × Armonia · Lanesta</title>
<style>
__FONTS__
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--gold:#F2B705}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 'Montserrat',-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 20px 70px}h1.pg{font-weight:500;font-size:26px;margin:0 0 8px;font-family:'Montserrat',sans-serif}
.how{font-size:14px;color:var(--muted);margin:0 0 18px;max-width:62em}
.acts{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 18px}
a.btn{appearance:none;border:1px solid var(--ink);border-radius:999px;background:var(--ink);color:#fff;font:inherit;font-size:14px;font-weight:500;padding:11px 20px;min-height:44px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:8px}
a.btn:hover{background:#2a2420}a.btn.gold{background:var(--gold);border-color:var(--gold);color:var(--ink)}a.btn.gold:hover{background:#e0a900}
a.btn.line{background:transparent;color:var(--ink)}a.btn.line:hover{background:#efe9df}
.doc{background:#fff;border:1px solid var(--line);border-radius:16px;padding:44px 52px 40px}
__TYPE__
.wo{--u:1.6px}
.old{margin-top:22px;background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px 20px;font-size:14px}
.old summary{cursor:pointer;font-weight:500}.old p{color:var(--muted);margin:10px 0 12px;font-size:13.5px}.old .acts{margin:0}
@media(max-width:760px){.doc{padding:26px 20px 24px}.wo{--u:1.5px}.wo h1{font-size:34px}.wo-lead{font-size:22px}.wo-who{grid-template-columns:1fr}
  .wo-f{padding-left:0}.wo-n{position:static;display:block;margin-bottom:4px}.wo dl,.wo-story dl{grid-template-columns:1fr;gap:2px}.wo dd{margin-bottom:10px}
  .wo-steps th,.wo-steps td{display:block;width:auto;white-space:normal}.wo-steps th{padding-bottom:0}.wo-steps td{border-top:0;padding-top:2px}
  .wo-steps td.wo-fx{text-align:left;padding:0 0 8px}.wo-steps tr:last-child th{border-bottom:0}}
@media(max-width:520px){main{padding:20px 14px 60px}.acts .btn{flex:1 1 100%;justify-content:center}}
</style></head><body>
<main>
  <h1 class="pg">Весільні салони</h1>
  <p class="how">Концепція співпраці для Armonia і Lanesta — двох брендів весільних суконь зі спільним власником: Armonia працює на Україну, Lanesta — на Європу. Після першої зустрічі з ними: текст без цін і фото — п’ять форматів, що кожен дає обом сторонам, і кроки до Barcelona Bridal Fashion Week 2027.</p>
  <div class="acts"><a class="btn gold" href="/wedding/obiimy-armonia-lanesta.pdf" data-k download="__NAME__">Завантажити PDF__NP__</a><a class="btn line" href="/wedding/obiimy-armonia-lanesta.pdf?inline=1" data-k target="_blank" rel="noopener">Відкрити у вкладці</a></div>
  <div class="doc">__ARTICLE__</div>
  <details class="old"><summary>Попередня загальна пропозиція для салонів (16.12.2026)</summary>
    <p>Сім форматів, добірка для нареченої й паше з роздрібними цінами й фото. Замінена концепцією для Armonia і Lanesta — залишена для довідки.</p>
    <div class="acts"><a class="btn line" href="/wedding/obiimy-vesilnym-salonam.pdf?inline=1" data-k target="_blank" rel="noopener">PDF, 5 сторінок</a><a class="btn line" href="__SITE__" target="_blank" rel="noopener">Сторінка ↗</a></div>
  </details>
</main>
<script>
(()=>{const k=new URLSearchParams(location.search).get('key');if(k)document.querySelectorAll('a[data-k]').forEach(a=>{a.href+=(a.href.includes('?')?'&':'?')+'key='+encodeURIComponent(k)});})();
</script>
</body></html>""".replace("__FONTS__", W.FONTS.replace("__F__", "/brand/fonts")).replace("__TYPE__", W.TYPE).replace("__ARTICLE__", W.article()) \
    .replace("__NAME__", W.PDF_NAME).replace("__NP__", f", {N} стор." if N else "").replace("__SITE__", SITE)
