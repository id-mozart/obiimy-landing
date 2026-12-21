#!/usr/bin/env python3
"""«B2B: коментар до звіту» — our reading of the B2B manager's report (21.12.2026; request: «отдельно страницу с комментарием к отчету
и отдельно страницу с рекомендациями»). The recommendations are src/b2bplan.py.

The commentary quotes the manager's sales figures partner by partner and judges the report, and the repository is public — so the
text is not here. It lives on the volume as data/b2b/report-review.html (an HTML fragment: what goes inside <main>), uploaded with the
manager's key: POST /api/b2b/report-review, body = the fragment. This module is only the frame: the same look as «B2B: рекомендації»,
the key carried into in-page links, and a placeholder until something is uploaded. Mounted by src/deck-editor.py as GET /b2b-report."""
import time
import b2bplan
from b2bpanel import DIR, Problem

FILE = DIR / "report-review.html"
CSS = b2bplan.PAGE.split("<style>", 1)[1].split("</style>", 1)[0] + (
    "#app td:not(.num){white-space:normal}#app td.wide{min-width:300px}#app td.name{min-width:170px}"
    ".v{display:inline-block;padding:1px 9px;border-radius:999px;font-size:12.5px;border:1px solid;white-space:nowrap}"
    ".v-ok{color:#1f7a3a;border-color:#b9dcc3;background:#effaf2}.v-part{color:#7a5a00;border-color:#ecd98a;background:#fff8e1}"
    ".v-no{color:#b3261e;border-color:#efc2bd;background:#fdf1ef}.v-na,.v-calc{color:#6b645c;border-color:var(--line);background:#fbf9f5}"
    ".rec p b{font-weight:500}.box ul{max-width:960px}"
    "@media(max-width:760px){#app td.name{min-width:120px;max-width:160px}#app td.wide{min-width:240px}}")
SHELL = ('<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>Звіт B2B: коментар</title><style>' + CSS + '</style></head><body><main id="app"><!--BODY--></main>'
         "<script>(()=>{const k=new URLSearchParams(location.search).get('key');if(k)document.querySelectorAll('#app a[href^=\"/\"]').forEach(a=>{const u=new URL(a.href);u.searchParams.set('key',k);a.href=u.href});"
         "document.querySelectorAll('#app .chart').forEach(c=>{if(c.scrollWidth>c.clientWidth+4){c.scrollLeft=c.scrollWidth;const h=document.createElement('div');h.className='swipe';h.textContent='Графік ширший за екран — гортайте вбік ←';c.before(h)}});"
         "document.querySelectorAll('#app .card').forEach(c=>{if(c.scrollWidth>c.clientWidth+4){const h=document.createElement('div');h.className='swipe';h.textContent='Таблиця ширша за екран — гортайте вбік →';c.before(h)}});"
         "document.querySelectorAll('.chart').forEach(ch=>{const tip=document.createElement('div');tip.className='tip';ch.appendChild(tip);"
         "ch.querySelectorAll('[data-tip]').forEach(el=>{el.addEventListener('mousemove',ev=>{const L=el.dataset.tip.split('\\n');tip.replaceChildren();L.forEach((s,i)=>{const d=document.createElement(i?'div':'b');d.textContent=s;tip.appendChild(d)});"
         "tip.style.display='block';const b=ch.getBoundingClientRect();let x=ev.clientX-b.left+14;if(x+tip.offsetWidth>b.width)x=ev.clientX-b.left-tip.offsetWidth-14;tip.style.left=x+'px';tip.style.top=(ev.clientY-b.top-10)+'px'});"
         "el.addEventListener('mouseleave',()=>tip.style.display='none')})})})();</script></body></html>")


def page():
    try: body = FILE.read_text(encoding="utf-8")
    except FileNotFoundError: body = '<p class="empty">Коментар ще не завантажено.</p>'
    return SHELL.replace("<!--BODY-->", body)


def save(raw):
    if len(raw) > 4 * 1048576: raise Problem("Завеликий файл (понад 4 МБ).", 413)
    try: text = raw.decode("utf-8")
    except UnicodeDecodeError: raise Problem("Файл не в UTF-8.")
    if "<h1" not in text or "<script" in text.lower(): raise Problem("Це не фрагмент коментаря: потрібен заголовок <h1> і жодних скриптів.")
    DIR.mkdir(parents=True, exist_ok=True); tmp = FILE.with_suffix(".tmp"); tmp.write_text(text, encoding="utf-8"); tmp.replace(FILE)
    return dict(ok=True, bytes=len(raw), at=time.strftime("%Y-%m-%d %H:%M"))
