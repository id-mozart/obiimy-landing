#!/usr/bin/env python3
"""«Підсумки року» — what sold over the year and who sold it (27.12.2026, the owner: «анализ того что было за год — что продавалось, какие
товары и узоры, какие партнеры продавали какие нет — максимум конкретики и рекомендаций»).

Every figure comes from /api/year (src/yeardata.py: the KeyCRM orders on the volume, counted on the server); the repository is public, so
this file holds no sum and no partner's name. The conclusions and recommendations cite figures and names, so their text lives on the
volume too: data/year/review.html, uploaded with the team key (POST /api/year/review) and dated; the page shows it at the top and the live
tables under it. Mounted by src/deck-editor.py: GET /year, GET /api/year[?year=], GET /api/year/stock, GET /api/year/status,
POST /api/year/refresh, GET|POST /api/year/review — all behind the team key."""
import json, pathlib, re, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
REVIEW = ROOT / "data" / "year" / "review.html"


def review():
    try: return dict(ok=True, html=REVIEW.read_text(encoding="utf-8"), at=time.strftime("%Y-%m-%d %H:%M", time.localtime(REVIEW.stat().st_mtime)))
    except OSError: return dict(ok=True, html="", at=None)


def save_review(raw):
    html = raw.decode("utf-8")
    html = re.sub(r"(?is)<script.*?</script>", "", html)   # the text of the conclusions, nothing that runs
    html = re.sub(r"(?i)\son\w+\s*=", " data-x=", html)
    if len(html) > 400_000: raise ValueError("Завеликий текст.")
    REVIEW.parent.mkdir(parents=True, exist_ok=True); tmp = REVIEW.with_suffix(".tmp"); tmp.write_text(html, encoding="utf-8"); tmp.replace(REVIEW)
    return review()


PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Підсумки року — OBIIMY</title><link rel="icon" href="data:,">
<style>
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--mark:#fff3c4;--bad:#a8321e;--ok:#1f6e3a;--prev:#968a78}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15.5px/1.55 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1180px;margin:0 auto;padding:28px 20px 80px}
h1{font-weight:500;font-size:31px;line-height:1.2;margin:0 0 6px;letter-spacing:-.01em}h2{font-weight:500;font-size:23px;margin:44px 0 6px;letter-spacing:-.005em;scroll-margin-top:110px}
h3{font-weight:500;font-size:18px;margin:22px 0 8px}p{margin:0 0 10px}.sub{color:var(--muted);font-size:14px;margin:0 0 12px;max-width:900px}
.meta{color:var(--muted);font-size:13.5px;margin:0 0 16px;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center}
.btn{font:inherit;font-size:13.5px;border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 14px;cursor:pointer;color:var(--ink)}.btn[disabled]{opacity:.55;cursor:default}
.lnk{font:inherit;font-size:13.5px;border:0;background:none;padding:0;color:var(--muted);text-decoration:underline;text-underline-offset:3px;cursor:pointer}.lnk[disabled]{text-decoration:none;cursor:default}
.jump{position:sticky;top:52px;z-index:5;background:rgba(247,243,236,.94);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);margin:0 -20px;padding:8px 20px;border-bottom:1px solid var(--line);display:flex;gap:6px;overflow-x:auto;scrollbar-width:none}
.jump{-webkit-mask-image:linear-gradient(90deg,transparent,#000 18px,#000 calc(100% - 18px),transparent);mask-image:linear-gradient(90deg,transparent,#000 18px,#000 calc(100% - 18px),transparent)}.jump::-webkit-scrollbar{display:none}.jump a{flex:none;font-size:13.5px;color:var(--ink);text-decoration:none;border:1px solid var(--line);background:#fff;border-radius:999px;padding:4px 12px;white-space:nowrap}.jump a[aria-current]{background:var(--ink);border-color:var(--ink);color:#fff}
@media(max-width:400px){#atab td.name{min-width:0}#atab td .nt{max-width:120px}}
@media(min-width:1200px){.jump{gap:4px}.jump a{padding:4px 8px}}
@media(hover:hover){.jump a:not([aria-current]):hover,.btn:hover{border-color:#cfc6b8}}
.kp{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0}.kp>div{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px;min-width:0}
.kp .l{display:block;color:var(--muted);font-size:12.5px;line-height:1.35}.kp b{display:block;font-weight:500;font-size:23px;margin-top:4px;white-space:nowrap;font-variant-numeric:tabular-nums}.kp b em{font-style:normal;font-size:14px;font-weight:600;margin-left:8px;vertical-align:2px}.kp i{display:block;font-style:normal;font-size:12.5px;color:var(--muted);margin-top:2px}
.up{color:var(--ok)}.dn{color:var(--bad)}
#atab.card.fit{overflow:clip}#atab.fit th{top:97px}.ttip{position:absolute;z-index:30;max-width:min(320px,90vw);background:#141110;color:#fff;font-size:13px;line-height:1.4;padding:8px 10px;border-radius:8px;box-shadow:0 6px 20px rgba(0,0,0,.18)}.card{border:1px solid var(--line);border-radius:12px;overflow:auto;margin:10px 0 6px;-webkit-overflow-scrolling:touch;background:linear-gradient(90deg,#fff 30%,rgba(255,255,255,0)) left/40px 100% no-repeat local,linear-gradient(270deg,#fff 30%,rgba(255,255,255,0)) right/40px 100% no-repeat local,radial-gradient(farthest-side at 0 50%,rgba(20,17,16,.16),transparent) left/12px 100% no-repeat scroll,radial-gradient(farthest-side at 100% 50%,rgba(20,17,16,.16),transparent) right/12px 100% no-repeat scroll;background-color:#fff}
.more{display:block;width:100%;font:inherit;font-size:13.5px;border:0;border-top:1px solid var(--line);background:#fbf9f5;padding:10px;cursor:pointer;color:var(--ink)}
table{width:100%;border-collapse:collapse}th,td{padding:7px 10px;border-top:1px solid var(--line);text-align:left;font-size:13.5px;white-space:nowrap;vertical-align:top}
th{border-top:0;color:var(--muted);font-weight:500;font-size:12px;text-transform:uppercase;letter-spacing:.04em;white-space:normal;vertical-align:bottom;position:sticky;top:0;background:#fff;z-index:1}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}.mo{display:none!important}@media(max-width:700px){.mo{display:block!important}}td.name{white-space:normal;min-width:170px}td.wrap{white-space:normal;min-width:200px;color:var(--muted)}
th.srt{cursor:pointer;user-select:none;-webkit-user-select:none}th.srt:hover{color:var(--ink)}th.srt:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}th.srt::after{content:'';display:inline-block;width:1em;text-align:center;opacity:.45}th.srt:hover::after{content:'↕'}th[aria-sort=descending]::after,th[aria-sort=descending]:hover::after{content:'↓';opacity:1}th[aria-sort=ascending]::after,th[aria-sort=ascending]:hover::after{content:'↑';opacity:1}tr.tot td{font-weight:500;background:#fbf9f5}tr.muted td{color:var(--muted)}tr.muted .up,tr.muted .dn{color:inherit}tr.hot td{background:#fff8e1}
tr.grp td{background:#f4efe6;font-weight:500;font-size:13px;padding-top:9px}td .nt{display:block;font-size:12.5px;color:var(--muted);max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}td .nt.w{white-space:normal;overflow:visible}td .nt.dn{color:var(--bad)}th .nt{display:block;font-size:11px;font-weight:400;text-transform:none;letter-spacing:0;margin-top:1px}
.box td:first-child{white-space:normal}
.bar{position:relative;height:6px;border-radius:4px;background:#efe9df;min-width:90px;margin-top:7px}.bar i{position:absolute;left:0;top:0;bottom:0;border-radius:4px;background:var(--ink)}
.chip{display:inline-block;font-size:12px;border-radius:999px;padding:1px 9px;border:1px solid var(--line);white-space:nowrap;background:#fff}.chip.new{background:var(--mark);border-color:#ecd98a}
.chip.ok{border-color:#b9d8c3;background:#eef7f0}.chip.warn{border-color:#ecd98a;background:#fff8e1}.chip.bad{border-color:#ecc0b6;background:#fbefec}
.seg{display:inline-flex;flex-wrap:wrap;max-width:100%;border:1px solid var(--line);border-radius:999px;background:#fff;padding:2px;gap:2px;margin:4px 0}.seg button{font:inherit;font-size:13px;border:0;background:none;border-radius:999px;padding:4px 12px;cursor:pointer;color:var(--ink)}.seg button[aria-pressed=true]{background:var(--ink);color:#fff}
.chart{position:relative;background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 10px 6px;margin:10px 0;touch-action:pan-y}.chart svg{display:block;width:100%;height:auto}
.tip{position:absolute;pointer-events:none;background:#fff;border:1px solid var(--line);border-radius:10px;box-shadow:0 8px 24px -10px rgba(20,17,16,.35);padding:8px 11px;font-size:13px;line-height:1.45;white-space:nowrap;display:none;z-index:3}.tip b{font-weight:500}
.lg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;color:var(--muted);margin:2px 6px 6px}.lg i{display:inline-block;width:14px;height:2px;vertical-align:middle;margin-right:6px;border-radius:2px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px}@media(max-width:860px){.two{grid-template-columns:1fr}}
.box{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px;min-width:0;overflow-x:auto}.box h3{margin-top:0}.box h3:not(:first-child){margin-top:20px}
.how{font-size:13.5px;color:var(--muted);max-width:940px}.how li{margin:0 0 6px}.how b{color:var(--ink);font-weight:500}
#review:empty{display:none}.rv{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 24px;margin:16px 0;scroll-margin-top:110px}.rv [id]{scroll-margin-top:110px}
.rv h2{margin:0 0 8px}.rv h3{font-size:17.5px;margin:20px 0 6px}.rv ol,.rv ul{padding-left:22px;margin:0 0 10px}.rv li{margin:0 0 8px;max-width:980px}.rv .st{color:var(--muted);font-size:13px;margin:0 0 12px}
.rv .rec{border-top:1px solid var(--line);padding:14px 0 4px}.rv .rec:first-of-type{border-top:0}.rv .rec h4{font-size:16.5px;font-weight:500;margin:0 0 6px;display:flex;gap:10px;align-items:flex-start}
.rv .rec h4 .tt{font-weight:inherit}.rv .rec h4 span{flex:none;width:26px;height:26px;border-radius:50%;background:var(--ink);color:#fff;display:inline-flex;align-items:center;justify-content:center;font-size:13px;margin-top:-1px}
.rv .why{background:#fbf9f5;border-radius:10px;padding:9px 13px;margin:0 0 8px;font-size:14.5px}.rv .kpi{font-size:14px;color:var(--muted)}.rv .kpi b{color:var(--ink);font-weight:500}
.rv .key{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:8px 0 6px}.rv .key div{border:1px solid var(--line);border-radius:12px;padding:12px 14px;font-size:14.5px;background:#fbf9f5}.rv .key b{display:block;font-weight:600;font-size:16.5px;line-height:1.3;margin-bottom:4px}
.rv details{border-top:1px solid var(--line)}.rv details>summary{cursor:pointer;list-style:none;padding:12px 0;display:flex;gap:10px;align-items:flex-start}.rv details>summary::-webkit-details-marker{display:none}
.rv details>summary::after{content:'';flex:none;width:8px;height:8px;border-right:1.5px solid var(--muted);border-bottom:1.5px solid var(--muted);transform:rotate(45deg);margin:7px 4px 0 auto;transition:transform .15s}.rv details[open]>summary::after{transform:rotate(-135deg);margin-top:11px}
.rv details>summary h3,.rv details>summary h4{margin:0}.rv details.rec{padding:0}.rv details.rec>div{padding:0 0 12px 36px}.rv .recs{margin-top:6px}.rv details>div{padding:0 0 12px}.rv .rec h4{flex:1}.rv .rec h4 em.tag{margin-left:6px}.rv .rec h4 em.tag:first-of-type{margin-left:auto}.rv .tag.jan{background:var(--ink);color:#fff;border-color:var(--ink)}.rv .sep{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);padding:18px 0 2px;border-top:2px solid var(--ink)}
.rv .tag{display:inline-block;font-size:11.5px;font-weight:500;font-style:normal;line-height:1.5;border-radius:999px;padding:0 8px;background:#eef7f0;color:#1f6e3a;border:1px solid #b9d8c3;vertical-align:1px;white-space:nowrap}.rv .tag.q{background:#fff8e1;color:#6e5200;border-color:#ecd98a}.rv .tools{display:flex;justify-content:flex-end;margin:-4px 0 2px}
.note{font-size:13px;color:var(--muted);margin:6px 0 0}.err{background:#fbefec;border:1px solid #ecc0b6;border-radius:12px;padding:10px 14px;margin:12px 0}
.ld{color:var(--muted);padding:40px 0}
.rk{display:inline-block;min-width:24px;color:var(--muted);font-variant-numeric:tabular-nums;font-size:12.5px}
@media(pointer:coarse){.lnk{padding:10px 6px;margin:-10px -6px}}
.top{position:fixed;right:18px;bottom:18px;z-index:6;width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:#fff;box-shadow:0 6px 18px -8px rgba(20,17,16,.35);font-size:18px;cursor:pointer;display:none;color:var(--ink)}.top.on{display:block}
@media(max-width:980px){.kp{grid-template-columns:repeat(2,1fr)}.rv .key{grid-template-columns:1fr 1fr}}
@media(max-width:700px){#atab.fit th{top:105px}#rtab td:first-child .nt{white-space:normal}main{padding:20px 14px 60px}h1{font-size:25px}.jump{top:48px;margin:0 -14px;padding:8px 14px}.jump a{padding:10px 14px}.seg button{padding:10px 13px}.rv{padding:16px}.rv .key{grid-template-columns:1fr}.rv details.rec>div{padding-left:0}.kp{gap:8px}.kp>div{padding:10px 11px}.kp b{font-size:18px}.kp b em{display:block;margin:2px 0 0;font-size:13px}
.opt{display:none}td.name{min-width:120px;max-width:170px}td:first-child,th:first-child{position:sticky;left:0;background:#fff;z-index:1}th:first-child{z-index:2}tr.tot td:first-child{background:#fbf9f5}tr.hot td:first-child{background:#fff8e1}tr.grp td:first-child{background:#f4efe6}td .nt{max-width:160px}
tr.grp td:first-child,tr.tot td:first-child{white-space:normal;min-width:120px;max-width:170px}#rtab td:first-child{white-space:normal;max-width:92px}th,td{padding:7px 6px;font-size:13px}.card td .u{display:none}.box td{white-space:normal}
.seg{display:flex;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}.seg::-webkit-scrollbar{display:none}.seg button{flex:none}
.rv .rec h4{display:block;position:relative;padding-left:36px}.rv .rec h4 span{position:absolute;left:0;top:0}.rv .rec h4 em.tag,.rv .rec h4 em.tag:first-of-type{margin:4px 6px 0 0}.rv .rec h4 .tt{display:block}}
@media print{.jump,.btn,.mk{display:none!important}body{background:#fff}.card{overflow:visible}}
</style></head><body><main>
<h1 id="ttl">Підсумки року</h1>
<div class="meta" id="meta">Завантажую дані KeyCRM…</div>
<nav class="jump" id="jump" aria-label="Розділи сторінки"></nav>
<div id="kpis"></div>
<div id="review"></div>
<div id="app"><div class="ld">Рахую продажі за рік…</div></div>
</main><button class="top" id="top" type="button" aria-label="Вгору" onclick="scrollTo({top:0,behavior:'smooth'})">↑</button>
<script>
const K=new URLSearchParams(location.search).get('key');const KQ=K?'key='+encodeURIComponent(K):'';
const Q=(p,extra)=>p+(KQ||extra?'?':'')+[KQ,extra].filter(Boolean).join('&');
const YR=new URLSearchParams(location.search).get('year');
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const n0=v=>Math.round(+v||0).toLocaleString('uk-UA');
const gr=v=>n0(v)+'<span class="u">\u00a0грн</span>';const grt=v=>n0(v)+'\u00a0грн';
const mln=v=>Math.abs(v)>=1e6?(v/1e6).toFixed(2).replace('.',',')+'\u00a0млн\u00a0грн':Math.abs(v)>=1e4?Math.round(v/1e3).toLocaleString('uk-UA')+'\u00a0тис.\u00a0грн':gr(v);
const pc=(a,b)=>{if(!b)return a?'<span class="up">нове</span>':'';const d=a/b-1;const s=Math.round(d*100);if(s>300)return '<span class="up">×'+(a/b).toFixed(a/b<10?1:0).replace('.',',')+'</span>';return '<span class="'+(s>0?'up':s<0?'dn':'')+'">'+(s>0?'+':s<0?'−':'')+Math.abs(s)+'\u00a0%</span>'};
const sh=(a,b)=>!b?'—':a/b>=10?'×'+Math.round(a/b):a&&a/b<.005?'<1\u00a0%':Math.round(a/b*100)+'\u00a0%';
const fd=s=>s?s.slice(8,10)+'.'+s.slice(5,7)+'.'+s.slice(0,4):'—';
const MON=['січ','лют','бер','кві','тра','чер','лип','сер','вер','жов','лис','гру'];
const MONG=['січня','лютого','березня','квітня','травня','червня','липня','серпня','вересня','жовтня','листопада','грудня'];
const MONF=['Січень','Лютий','Березень','Квітень','Травень','Червень','Липень','Серпень','Вересень','Жовтень','Листопад','Грудень'];
const bar=(v,max)=>'<div class="bar"><i style="width:'+Math.max(0,Math.min(100,max?v/max*100:0)).toFixed(1)+'%"></i></div>';
const plural=(n,a,b,c)=>{n=Math.abs(n)%100;const m=n%10;return n>10&&n<20?c:m===1?a:m>=2&&m<=4?b:c};
let D=null;

function load(){
  fetch(Q('/api/year',YR?'year='+encodeURIComponent(YR):'')).then(r=>r.json()).then(d=>{D=d;if(!d.ok)throw new Error(d.error||'помилка');render(d)}).catch(e=>{document.getElementById('app').innerHTML='<div class="err">Не вдалося порахувати: '+esc(e.message)+'</div>'});
  fetch(Q('/api/year/review')).then(r=>r.json()).then(d=>{const el=document.getElementById('review');if(d.html){el.innerHTML='<section class="rv" id="main">'+d.html+'</section>';const rc=el.querySelector('.recs');if(rc){const t=document.createElement('div');t.className='tools';t.innerHTML='<button class="lnk" type="button">Розгорнути всі</button>';rc.before(t);const b=t.firstChild;b.onclick=()=>{const ds=rc.querySelectorAll('details');const op=[...ds].some(x=>!x.open);ds.forEach(x=>x.open=op);b.textContent=op?'Згорнути всі':'Розгорнути всі'}}addJump();if(location.hash){const x=document.getElementById(location.hash.slice(1));if(x)x.scrollIntoView()}}}).catch(()=>{});
}
let JIDS=[],spyT=0;
function addJump(){
  const items=[['kpi','Коротко'],['main','Висновки'],['recs','Рекомендації'],['channels','Канали'],['months','Місяці'],['cats','Категорії'],['prints','Узори'],['skus','Товари'],['partners','Партнери'],['customers','Клієнти'],['site','Сайт'],['pay','Оплата'],['basket','Кошик'],['geo','Географія'],['holidays','Свята'],['intl','Закордон'],['stock','Склади'],['how','Як рахуємо']];
  JIDS=items.filter(([id])=>document.getElementById(id));
  document.getElementById('jump').innerHTML=JIDS.map(([id,t])=>'<a href="#'+id+'" data-id="'+id+'">'+t+'</a>').join('');
  spy();
}
function spy(){
  const nav=document.getElementById('jump');let cur=null;
  for(const [id] of JIDS){const el=document.getElementById(id);if(el&&el.getBoundingClientRect().top<innerHeight*.3)cur=id}
  if(JIDS.length&&innerHeight+scrollY>=document.documentElement.scrollHeight-4)cur=JIDS[JIDS.length-1][0];
  nav.querySelectorAll('a').forEach(a=>{const on=a.dataset.id===cur;
    if(on&&!a.hasAttribute('aria-current')){a.setAttribute('aria-current','true');if(nav.scrollWidth>nav.clientWidth)nav.scrollTo({left:a.offsetLeft-(nav.clientWidth-a.offsetWidth)/2,behavior:'smooth'})}
    else if(!on&&a.hasAttribute('aria-current'))a.removeAttribute('aria-current')});
  document.getElementById('top').classList.toggle('on',scrollY>1400);
}
addEventListener('scroll',()=>{if(!spyT)spyT=requestAnimationFrame(()=>{spyT=0;spy()})},{passive:true});
function refresh(btn){
  if(!confirm('Завантажити свіжі замовлення з KeyCRM? Це 1–3 хвилини, сторінка оновиться сама.'))return;
  btn.disabled=true;btn.textContent='Оновлюю з KeyCRM…';
  fetch(Q('/api/year/refresh'),{method:'POST'}).then(r=>r.json()).then(()=>{const t=setInterval(()=>{fetch(Q('/api/year/status')).then(r=>r.json()).then(s=>{if(s.loading){btn.textContent='Оновлюю з KeyCRM… сторінка '+(s.loading.page||0)+(s.loading.last?' з '+s.loading.last:'')}else{clearInterval(t);if(s.error){btn.textContent='Не вдалося: '+s.error.slice(0,80);btn.disabled=false}else location.reload()}})},2500)}).catch(e=>{btn.textContent='Не вдалося';btn.disabled=false});
}

function waitData(d){
  document.getElementById('meta').textContent='';
  document.getElementById('app').innerHTML='<div class="box" style="margin:20px 0"><h3>Завантажую замовлення з KeyCRM</h3><p class="note" id="wst">Перший раз — кілька хвилин: усі замовлення з 01.01.2025 з товарами. Потім дані оновлюються щодня самі.</p></div>';
  const t=setInterval(()=>fetch(Q('/api/year/status')).then(r=>r.json()).then(s=>{if(s.loading){document.getElementById('wst').textContent='Завантажую: сторінка '+(s.loading.page||0)+(s.loading.last?' з '+s.loading.last:'')+'. Сторінка оновиться сама.'}else if(s.count){clearInterval(t);location.reload()}else if(s.error){clearInterval(t);document.getElementById('wst').textContent='Не вдалося завантажити: '+s.error}}),4000);
}
function render(d){
  if(!d.count)return waitData(d);
  const Y=d.year,P=d.prev_year,cut=d.cut;
  document.getElementById('ttl').textContent='Підсумки '+Y+' року';
  document.title='Підсумки '+Y+' року — OBIIMY';
  const full=d.end.slice(5)==='12-31';
  const kyiv=v=>{try{return new Date(v.replace(' ','T')+'Z').toLocaleString('uk-UA',{timeZone:'Europe/Kyiv',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'})}catch(e){return v}};
  document.getElementById('meta').innerHTML='<span>Період: '+fd(d.start)+' — '+fd(d.end)+(full?'':' · порівняння з тими самими днями '+P+' року (01.01 — '+cut+'.'+P+')')+'</span>'
    +'<span>Дані KeyCRM на '+(d.at?kyiv(d.at):'—')+' · оновлюються щодня'+(d.loading?' · зараз оновлюються…':' · <button class="lnk" onclick="refresh(this)">оновити зараз</button>')+'</span>'
    +(d.error?'<span class="dn">Останнє оновлення не вдалося: '+esc(d.error.slice(0,120))+'</span>':'');
  const C=Object.fromEntries(d.channels.map(c=>[c.key,c]));
  const g=k=>C[k]||{orders:0,revenue:0,prev_orders:0,prev_revenue:0};
  const T=d.total;
  let h='';
  const tile=(lab,v,pv,sub)=>'<div><span class="l">'+lab+'</span><b>'+v+(pv?'<em>'+pv+'</em>':'')+'</b><i>'+(sub||'')+'</i></div>';
  const rt=d.customers.cur;
  document.getElementById('kpis').innerHTML='<h2 id="kpi">Коротко</h2><p class="sub">Продажі — усі канали, де товар купили: сайт, шоурум, особисті, Etsy, Shopify, партнери (наша частка), корпоративні. Передачі партнерам на реалізацію й розіграші — окремо, це не продаж.</p><div class="kp">'
    +tile('Продажі за рік',mln(T.cur.revenue),pc(T.cur.revenue,T.prev.revenue),P+': '+mln(T.prev.revenue))
    +tile('Замовлень',n0(T.cur.orders),pc(T.cur.orders,T.prev.orders),'середній чек '+gr(T.cur.revenue/Math.max(1,T.cur.orders)))
    +tile('Сайт obiimy.world',mln(g('site').revenue),pc(g('site').revenue,g('site').prev_revenue),n0(g('site').orders)+' замовл.')
    +tile('Etsy',mln(g('etsy').revenue),pc(g('etsy').revenue,g('etsy').prev_revenue),n0(g('etsy').orders)+' замовл.')
    +tile('Партнери, наша частка',mln(g('partners').revenue),pc(g('partners').revenue,g('partners').prev_revenue),n0(g('partners').orders)+' звітів про продаж')
    +tile('Корпоративні',mln(g('corporate').revenue),pc(g('corporate').revenue,g('corporate').prev_revenue),n0(g('corporate').orders)+' замовл.')
    +tile('Роздрібні покупці в Україні',n0(rt.buyers),pc(rt.buyers,d.customers.prev.buyers),n0(rt.new)+' нових')
    +tile('Розіграші й подарунки',mln(d.giveaways.value),null,n0(d.giveaways.orders)+' видач за роздрібними цінами')
    +'</div>';
  // channels
  const sales=d.channels.filter(c=>c.sale),other=d.channels.filter(c=>!c.sale);
  const mx=Math.max(...sales.map(c=>c.revenue));
  const src=c=>' title="Джерела KeyCRM: '+esc(c.sources.join(', '))+'"';
  h+='<h2 id="channels">Канали продажу</h2><p class="sub">Сума замовлень у гривнях; доларові — за курсом НБУ на 15-те число місяця. Частка — від продажів усіх каналів. Джерела KeyCRM видно, якщо '+(matchMedia('(hover:hover)').matches?'навести на назву':'торкнутися назви')+' каналу.</p><div class="card"><table><thead><tr><th>Канал</th><th class="num opt">Замовлень</th><th class="num">Сума '+Y+'</th><th class="opt"></th><th class="num opt">Частка</th><th class="num">'+P+(full?'':' (той самий період)')+'</th><th class="num">Зміна</th><th class="num opt">Середній чек</th><th class="num opt">Чек '+P+'</th></tr></thead><tbody>'
    +sales.sort((a,b)=>b.revenue-a.revenue).map(c=>'<tr><td class="name"'+src(c)+'>'+esc(c.name)+'</td><td class="num opt">'+n0(c.orders)+'</td><td class="num">'+gr(c.revenue)+'</td><td class="opt" style="width:120px">'+bar(c.revenue,mx)+'</td><td class="num opt">'+sh(c.revenue,T.cur.revenue)+'</td><td class="num">'+gr(c.prev_revenue)+'</td><td class="num">'+pc(c.revenue,c.prev_revenue)+'</td><td class="num opt">'+(c.orders?gr(c.revenue/c.orders):'—')+'</td><td class="num opt">'+(c.prev_orders?gr(c.prev_revenue/c.prev_orders):'—')+'</td></tr>').join('')
    +'<tr class="tot"><td>Усі продажі</td><td class="num opt">'+n0(T.cur.orders)+'</td><td class="num">'+gr(T.cur.revenue)+'</td><td class="opt"></td><td class="num opt">100 %</td><td class="num">'+gr(T.prev.revenue)+'</td><td class="num">'+pc(T.cur.revenue,T.prev.revenue)+'</td><td class="num opt">'+gr(T.cur.revenue/Math.max(1,T.cur.orders))+'</td><td class="num opt">'+gr(T.prev.revenue/Math.max(1,T.prev.orders))+'</td></tr>'
    +other.map(c=>'<tr class="muted"><td class="name"'+src(c)+'>'+esc(c.name)+'<span class="nt">не продаж</span></td><td class="num opt">'+n0(c.orders)+'</td><td class="num">'+gr(c.revenue)+'</td><td class="opt"></td><td class="opt"></td><td class="num">'+gr(c.prev_revenue)+'</td><td class="num">'+pc(c.revenue,c.prev_revenue)+'</td><td class="opt"></td><td class="opt"></td></tr>').join('')
    +'</tbody></table></div><p class="note">«Партнери» — наша частка з того, що партнери продали з полиці (знижка в замовленні — це націнка партнера). «Передано партнерам» — справжні передачі в роздрібних цінах документів, без повернень і переоформлення цін.</p>'
    +'<h3>За джерелами KeyCRM</h3><p class="sub">Канали складаються з джерел замовлень. Тут видно, що саме змінилося всередині: виставки, FB, шоурум, дзвінки.</p><div class="card"><table><thead><tr><th>Джерело</th><th class="opt">Канал</th><th class="num opt">Замовлень</th><th class="num">Сума '+Y+'</th><th class="num">'+P+'</th><th class="num">Зміна</th><th class="num opt">Різниця</th></tr></thead><tbody>'
    +d.sources.filter(x=>x.revenue||x.prev_revenue).sort((a,b)=>(b.sale-a.sale)||(Math.abs(b.revenue-b.prev_revenue)-Math.abs(a.revenue-a.prev_revenue))).map(x=>'<tr'+(x.sale?'':' class="muted"')+'><td class="name">'+esc(x.name)+(x.sale?'':'<span class="nt">не продаж</span>')+'</td><td class="opt">'+esc((C[x.channel]||{}).name||x.channel)+'</td><td class="num opt">'+n0(x.orders)+'</td><td class="num">'+gr(x.revenue)+'</td><td class="num">'+gr(x.prev_revenue)+'</td><td class="num">'+pc(x.revenue,x.prev_revenue)+'</td><td class="num opt">'+(x.revenue-x.prev_revenue>0?'+':x.revenue-x.prev_revenue<0?'−':'')+n0(Math.abs(x.revenue-x.prev_revenue))+'</td></tr>').join('')
    +'</tbody></table></div>';
  // months chart
  const HOV=matchMedia('(hover:hover)').matches?'Наведіть':'Торкніться';
  h+='<h2 id="months">По місяцях</h2><p class="sub">Продажі всіх каналів. '+Y+' — до '+cut+(full?'':'; '+MONF[+d.end.slice(5,7)-1].toLowerCase()+' порівнюємо з тими самими днями '+P)+'. '+(HOV==='Наведіть'?'Наведіть на місяць':'Торкніться місяця')+', щоб побачити суми.</p><div class="chart" id="mchart"></div>'
    +'<div class="card"><table><thead><tr><th>Місяць</th><th class="num">'+Y+'</th><th class="num">'+P+'</th><th class="num">Зміна</th><th class="num opt">Замовлень '+Y+'</th><th class="num opt">Сайт</th><th class="num opt">Etsy</th><th class="num opt">Партнери</th><th class="num opt">Корпоративні</th><th class="num opt">Шоурум і особисті</th></tr></thead><tbody>'
    +d.months.filter(m=>m.revenue||m.m<=+d.end.slice(5,7)).map(m=>{const cmp=(m.m===+d.end.slice(5,7)&&!full)?m.prev_cut:m.prev_revenue;return '<tr><td>'+MONF[m.m-1]+(cmp!==m.prev_revenue?'<span class="nt">'+P+': 1–'+cut.slice(0,2)+' число</span>':'')+'</td><td class="num">'+gr(m.revenue)+'</td><td class="num">'+gr(cmp)+'</td><td class="num">'+pc(m.revenue,cmp)+'</td><td class="num opt">'+n0(m.orders)+'</td><td class="num opt">'+n0(m.by.site)+'</td><td class="num opt">'+n0(m.by.etsy)+'</td><td class="num opt">'+n0(m.by.partners)+'</td><td class="num opt">'+n0(m.by.corporate)+'</td><td class="num opt">'+n0((m.by.showroom||0)+(m.by.personal||0)+(m.by.landing||0))+'</td></tr>'}).join('')+'</tbody></table></div>';
  // categories
  const cm=Math.max(...d.categories.map(c=>c.revenue)),ctot=d.categories.reduce((s,c)=>s+c.revenue,0);
  const chs=[['site','Сайт'],['etsy','Etsy'],['partners','Партнери'],['corporate','Корп.'],['offline','Шоурум і особисті']];
  const cby=(c,k)=>k==='offline'?(c.by.showroom||0)+(c.by.personal||0)+(c.by.landing||0):(c.by[k]||0);
  h+='<h2 id="cats">Що продавалося: категорії</h2><p class="sub">Сума рядків товарів за вирахуванням знижки замовлення; кількість — штуки. Колонки каналів — куди пішла категорія.</p><div class="card"><table><thead><tr><th>Категорія</th><th class="num">Сума '+Y+'</th><th class="opt"></th><th class="num opt">Частка</th><th class="num opt">Штук</th><th class="num">Сума '+P+'</th><th class="num">Зміна</th><th class="num opt">Штук '+P+'</th>'+chs.map(c=>'<th class="num opt">'+c[1]+'</th>').join('')+'</tr></thead><tbody>'
    +d.categories.map(c=>'<tr><td class="name">'+esc(c.name)+'</td><td class="num">'+gr(c.revenue)+'</td><td class="opt" style="width:100px">'+bar(c.revenue,cm)+'</td><td class="num opt">'+sh(c.revenue,ctot)+'</td><td class="num opt">'+n0(c.qty)+'</td><td class="num">'+gr(c.prev_revenue)+'</td><td class="num">'+pc(c.revenue,c.prev_revenue)+'</td><td class="num opt">'+n0(c.prev_qty)+'</td>'+chs.map(([k])=>'<td class="num opt">'+(cby(c,k)?sh(cby(c,k),c.revenue):'—')+'</td>').join('')+'</tr>').join('')
    +'</tbody></table></div>';
  // prints
  h+='<h2 id="prints">Узори</h2><p class="sub">Усі вироби з узором разом: хустки, паше, твіллі, маски, резинки, набори. «В асортименті» — рядки без конкретного узору (партнерські й корпоративні замовлення, «на вибір»), він стоїть останнім. Лінії Etsy часто без узору в назві — вони тут не враховані. Якщо узор почали продавати в '+P+' не з січня, зміна рахується за ті самі місяці (позначка «з бер.»).</p>'
    +'<div class="seg" id="pseg"><button aria-pressed="true" data-f="all">Усі</button><button aria-pressed="false" data-f="new">Нові '+Y+'</button><button aria-pressed="false" data-f="up">Зросли</button><button aria-pressed="false" data-f="down">Впали</button></div><div class="card long" id="ptab"></div>';
  // SKU
  h+='<h2 id="skus">Товари-лідери</h2><p class="sub">Артикули з найбільшою сумою за рік. «Останні місяці» — штук з '+MONG[d.recent_from-1]+' — щоб бачити, що продається зараз. Повна назва з KeyCRM — якщо '+(matchMedia('(hover:hover)').matches?'навести на товар':'торкнутися артикула')+'.</p><div class="card long" id="stab"></div>';
  // partners
  h+='<h2 id="partners">Партнери: хто продавав, а хто ні</h2><p class="sub">«Передано» — товар, відданий на реалізацію в '+Y+' (документи «ПАРТНЕРИ», роздрібні ціни). Повернення (статуси «Повертається», «Повернення» або «повернення» в коментарі) показані окремо, а пари «фіктивне повернення + поставка за новими цінами», виставки й переміщення не рахуються зовсім. «Продано» — що партнер продав з полиці (звіти «ПАРТНЕРИ продажі»), у роздрібних цінах; «наша частка» — сума до оплати нам. Продаж може йти й з товару, переданого раніше, тож «продано / передано» може бути понад 100 %.</p>'
    +'<div class="seg" id="aseg"><button aria-pressed="true" data-f="all">Усі за групами</button><button aria-pressed="false" data-f="sell">Продають</button><button aria-pressed="false" data-f="weak">Продають мало</button><button aria-pressed="false" data-f="fresh">Почали недавно</button><button aria-pressed="false" data-f="none">Без продажів</button><button aria-pressed="false" data-f="ended">Повернули товар</button><button aria-pressed="false" data-f="gone">Зникли</button></div><div class="card long" id="atab"></div><p class="note">* «Продано / передано» — без товару, переданого за останні 60 днів: його ще рано оцінювати. «Продають» — продали понад 30 % і мають 4+ місяці з продажами або понад 100 тис. «Почали недавно» — уся передача за останні 60 днів, оцінювати рано. «Повернули товар» — повернень не менше, ніж передач, і немає продажів 90 днів: співпраця завершена або на паузі.</p>';
  // customers
  const cp=d.customers.prev,cu=d.customers.cur;
  h+='<h2 id="customers">Роздрібні покупці в Україні</h2><p class="sub">Сайт, шоурум, особисті продажі й лендинг; покупець — за e-mail, телефоном або карткою KeyCRM. Каси виставок, «Фізична особа», «Клієнт», родина власниці й тестові замовлення — не покупці, їх не рахуємо. Дані KeyCRM у кеші — з '+fd(d.customers.first_data)+', тому «повернулися» рахуються лише для '+Y+'.</p><div class="kp">'
    +tile('Покупців',n0(cu.buyers),pc(cu.buyers,cp.buyers),P+': '+n0(cp.buyers))
    +tile('Нових',n0(cu.new),null,sh(cu.new,cu.buyers)+' усіх покупців')
    +tile('Повернулися з '+P,n0(cu.returning),null,sh(d.customers.prev_new_back,d.customers.prev_new)+' з '+n0(d.customers.prev_new)+' покупців '+P+' · принесли '+mln(cu.returning_revenue))
    +tile('Купили двічі й більше за рік',n0(cu.repeat),null,sh(cu.repeat,cu.buyers)+' · '+P+': '+sh(cp.repeat,cp.buyers))
    +'</div>';
  if(d.entry&&d.entry.buyers){const e=d.entry,b=d.best,row=x=>'<tr><td class="name">'+esc(x.name)+'</td><td class="num">'+n0(x.buyers)+'</td><td class="num">'+sh(x.back,x.buyers)+'</td></tr>';
    h+='<div class="two"><div class="box"><h3>Хто купив ще раз</h3><p class="note" style="margin:0 0 6px">Покупці, які вперше купили у '+e.year+' році (за даними з 01.01.'+e.year+'), — чи купили ще раз до '+cut+'.'+Y+'. Усього '+n0(e.buyers)+', купили ще раз '+n0(e.back)+' ('+sh(e.back,e.buyers)+').</p>'
      +'<table><thead><tr><th>Що купили вперше</th><th class="num">Покупців</th><th class="num">Купили ще</th></tr></thead><tbody>'+e.by_cat.map(row).join('')
      +'<tr class="grp"><td colspan="3">Де купили вперше</td></tr>'+e.by_channel.map(row).join('')+'</tbody></table>'
      +(e.days?'<p class="note">Друга покупка: у чверті з них — протягом '+e.days.q1+' дн. після першої, у половини — протягом '+e.days.median+' дн., у трьох чвертей — протягом '+e.days.q3+' дн.</p>':'')+'</div>'
      +'<div class="box"><h3>Найкращі покупці '+Y+'</h3><table><tbody>'
      +'<tr><td>Покупців у роздробі України</td><td class="num">'+n0(b.buyers)+'</td></tr>'
      +'<tr><td>10 % найкращих принесли</td><td class="num">'+sh(b.top10_share,1)+' суми</td></tr>'
      +'<tr><td>Купили на 10 тис. грн і більше</td><td class="num">'+n0(b.from10k)+' · '+sh(b.from10k_share,1)+' суми</td></tr>'
      +'<tr><td>з них на 20 тис. грн і більше</td><td class="num">'+n0(b.from20k)+'</td></tr></tbody></table>'
      +'<p class="note">Покупець — за e-mail, телефоном або карткою KeyCRM: людина з різними контактами рахується двічі, тож найкращих насправді трохи більше. Частка — від усього роздробу в Україні, з касами виставок.</p></div></div>'}
  // site
  const cc=d.cancels.cur,cpc=d.cancels.prev,dc=d.discounts.cur,dpv=d.discounts.prev,um=Math.max(1,...d.utm.map(u=>u.revenue)),ut=d.utm.reduce((s,u)=>s+u.revenue,0);
  h+='<h2 id="site">Сайт: звідки замовлення, знижки, скасування</h2><div class="two">'
    +'<div class="box"><h3>Звідки прийшли замовлення</h3><p class="note" style="margin:0 0 6px">UTM-мітки замовлення в KeyCRM (перший візит, який записав Хорошоп), не модель атрибуції GA4.</p><table><thead><tr><th>Мітка</th><th class="num">Замовл.</th><th class="num">Сума</th><th class="num">Частка</th></tr></thead><tbody>'+d.utm.map(u=>'<tr><td class="name">'+esc(u.name)+bar(u.revenue,um)+'</td><td class="num">'+n0(u.orders)+'</td><td class="num">'+gr(u.revenue)+'</td><td class="num">'+sh(u.revenue,ut)+'</td></tr>').join('')+'</tbody></table></div>'
    +'<div class="box"><h3>Скасовані замовлення сайту</h3><table><tbody>'
      +'<tr><td>Усього замовлень сайту</td><td class="num">'+n0(cc.all)+'</td><td class="num note">'+P+': '+n0(cpc.all)+'</td></tr>'
      +'<tr><td>Скасовано</td><td class="num">'+n0(cc.cancelled)+' · '+sh(cc.cancelled,cc.all)+'</td><td class="num note">'+n0(cpc.cancelled)+' · '+sh(cpc.cancelled,cpc.all)+'</td></tr>'
      +'<tr><td>з них фейкові й тестові (так у коментарі менеджера або покупець «test»)</td><td class="num">'+n0(cc.fake)+'</td><td class="num note">'+n0(cpc.fake)+'</td></tr>'
      +'<tr><td>дублі («Задвоєні дані»)</td><td class="num">'+n0(cc.duplicates)+'</td><td class="num note">'+n0(cpc.duplicates)+'</td></tr>'
      +'<tr class="hot"><td>справжні скасування й повернення</td><td class="num">'+n0(cc.real)+' · '+gr(cc.real_value)+'</td><td class="num note">'+n0(cpc.real)+' · '+gr(cpc.real_value)+'</td></tr>'
      +'</tbody></table><p class="note">Статуси скасованих '+Y+': '+Object.entries(cc.statuses).map(([k,v])=>esc(STN[k]||k)+' — '+v).join(', ')+'</p>'
      +'<h3>Знижки</h3><table><tbody><tr><td>Замовлень зі знижкою</td><td class="num">'+n0(dc.with_discount)+' · '+sh(dc.with_discount,dc.orders)+'</td><td class="num note">'+P+': '+sh(dpv.with_discount,dpv.orders)+'</td></tr><tr><td>Сума знижок</td><td class="num">'+gr(dc.discount)+' · '+sh(dc.discount,dc.goods)+' товарів</td><td class="num note">'+gr(dpv.discount)+'</td></tr></tbody></table>'
      +'<p class="note">Промокоди: '+(dc.promo.filter(p=>p[1]>1).length?dc.promo.filter(p=>p[1]>1).map(p=>esc(p[0])+' — '+p[1]).join(', '):'немає повторюваних')+(dc.promo.filter(p=>p[1]===1).length?'; ще '+dc.promo.filter(p=>p[1]===1).length+' одноразових кодів (сертифікати й персональні)':'')+'</p></div></div>';
  // the way of payment and the hour of the order
  const RN=['I','II','III','IV'];
  if(d.payments&&d.payments.ready){
    const pk=d.payments.cur,pv=Object.fromEntries(d.payments.prev.kinds.map(k=>[k.key,k]));
    const hb=d.hours.cur.bands,hp=Object.fromEntries(d.hours.prev.bands.map(b=>[b.key,b]));
    const WD=['Пн','Вт','Ср','Чт','Пт','Сб','Нд'],wd=d.hours.cur.weekdays,wmx=Math.max(1,...wd);
    h+='<h2 id="pay">Оплата: як платять на сайті й коли скасовують</h2><p class="sub">Замовлення сайту без фейкових, тестових і дублів — та сама база, що й «справжні скасування» вище. Спосіб оплати — з оплат замовлення в KeyCRM; «оплата при отриманні» — післяплата або картка на Новій пошті.</p><div class="two">'
      +'<div class="box"><h3>Спосіб оплати</h3><table><thead><tr><th>Як платили</th><th class="num">Замовл.</th><th class="num">Скас.</th></tr></thead><tbody>'
      +pk.kinds.map(k=>{const p=pv[k.key]||{orders:0,cancelled:0};return '<tr><td class="name">'+esc(k.name)+'<span class="nt w">продано '+mln(k.kept_revenue)+', чек '+n0(k.avg_check)+'</span><span class="nt w">'+P+': '+n0(p.orders)+' замовл., скасовано '+sh(p.cancelled,p.orders)+'</span></td><td class="num">'+n0(k.orders)+'<span class="nt">'+sh(k.orders,pk.orders)+'</span></td><td class="num">'+n0(k.cancelled)+'<span class="nt'+(k.orders>=30&&k.cancelled/k.orders>=.15?' dn':'')+'">'+sh(k.cancelled,k.orders)+'</span>'+(k.returned?'<span class="nt w">з них повернень\u00a0'+k.returned+'</span>':'')+'</td></tr>'}).join('')
      +'</tbody></table><p class="note">Оплата при отриманні по кварталах '+Y+' — частка замовлень і скільки з них скасовано: '+pk.quarters.map(q=>RN[q.q-1]+' — '+sh(q.cod_share,1)+' і '+(q.cod_cancel==null?'—':sh(q.cod_cancel,1))).join('; ')+'. Онлайн-оплата: скасовано '+pk.quarters.map(q=>q.online_cancel==null?'—':sh(q.online_cancel,1)).join(', ')+'.</p></div>'
      +'<div class="box"><h3>Час замовлення</h3><table><thead><tr><th>Коли оформили</th><th class="num">Замовл.</th><th class="num">Скас.</th></tr></thead><tbody>'
      +hb.map(b=>{const p=hp[b.key]||{orders:0,cancelled:0};return '<tr><td class="name">'+esc(b.name)+'<span class="nt w">при отриманні — '+sh(b.cod_cancelled,b.cod)+' скасовано, онлайн — '+sh(b.online_cancelled,b.online)+'</span></td><td class="num">'+n0(b.orders)+'</td><td class="num">'+n0(b.cancelled)+'<span class="nt">'+sh(b.cancelled,b.orders)+'</span><span class="nt">'+P+': '+sh(p.cancelled,p.orders)+'</span></td></tr>'}).join('')
      +'</tbody></table><h3>Продажі сайту за днями тижня</h3><table><thead><tr><th>День</th><th class="num">Сума</th></tr></thead><tbody>'+wd.map((v,i)=>'<tr><td class="name">'+WD[i]+bar(v,wmx)+'</td><td class="num">'+gr(v)+'</td></tr>').join('')+'</tbody></table></div></div>';
  }else h+='<h2 id="pay">Оплата: як платять на сайті й коли скасовують</h2><p class="sub">Спосіб оплати й місто доставки ще завантажуються з KeyCRM — оновіть сторінку за кілька хвилин.</p>';
  // the basket
  if(d.basket){const bk=d.basket.cur,bp=d.basket.prev;
    const PRI=['Хустки 65×65','Хустки 88×88','Хустки 100×100','Паше й хустинки 44×44','Маски для сну','Твіллі','Набори','Резинки','Кілечка для хусток','Прикраси для твіллі'],pri=n=>{const i=PRI.indexOf(n);return i<0?99:i};
    h+='<h2 id="basket">Кошик: одна річ чи кілька</h2><p class="sub">Замовлення сайту без скасованих. Подарунковий набір рахуємо як кілька речей. Чек однієї речі — '+gr(bk.single_avg)+', кількох — '+gr(bk.multi_avg)+' ('+P+': '+n0(bp.single_avg)+' і '+n0(bp.multi_avg)+').</p><div class="kp">'
      +tile('Середній чек сайту',gr(bk.avg_check),pc(bk.avg_check,bp.avg_check),P+': '+gr(bp.avg_check))
      +tile('Одна річ у замовленні',sh(bk.single,bk.orders),null,P+': '+sh(bp.single,bp.orders))
      +tile('Замовлення з набором',n0(bk.with_set),pc(bk.with_set,bp.with_set),P+': '+n0(bp.with_set))
      +tile('Кілечка для хусток на сайті',n0(bk.ring_units)+'\u00a0шт',pc(bk.ring_units,bp.ring_units),P+': '+n0(bp.ring_units)+'\u00a0шт')
      +'</div><div class="card"><table><thead><tr><th>Що купують разом</th><th class="num">Замовлень '+Y+'</th><th class="num">'+P+'</th><th class="num">Зміна</th></tr></thead><tbody>'
      +bk.pairs.map(p=>{const a=pri(p[0])<=pri(p[1])?[p[0],p[1]]:[p[1],p[0]];return '<tr><td class="name">'+esc(a[0])+' + '+esc((a[1]||'').toLowerCase())+'</td><td class="num">'+n0(p[2])+'</td><td class="num">'+n0(p[3])+'</td><td class="num">'+pc(p[2],p[3])+'</td></tr>'}).join('')+'</tbody></table></div>';}
  // where the site's buyers live
  if(d.geo&&d.geo.cities&&d.geo.cities.length){const ge=d.geo,kc=ge.cities.find(c=>c.name==='Київ')||{revenue:0,prev_revenue:0};
    const kn=ge.cur.revenue-ge.cur.unknown-(ge.cur.abroad||0),knp=ge.prev.revenue-ge.prev.unknown-(ge.prev.abroad||0),gmx=Math.max(...ge.cities.map(c=>c.revenue));
    const ko=ge.regions.find(r=>r.name==='Київська')||{revenue:0,prev_revenue:0},gu=ge.regions.find(r=>r.name==='—')||{revenue:0};
    h+='<h2 id="geo">Географія: звідки покупці сайту</h2><p class="sub">Сайт і лендинг без скасованих; місто — з адреси доставки в KeyCRM, доставки сайту за кордон ('+mln(ge.cur.abroad||0)+' у '+Y+') у частки не входять. Без міста — '+mln(ge.cur.unknown)+' у '+Y+' і '+mln(ge.prev.unknown)+' у '+P+', тому міста й області порівнюйте за часткою від суми з відомим містом, а не за сумою.</p><div class="kp">'
      +tile('Київ',sh(kc.revenue,kn),null,mln(kc.revenue)+' · '+P+': '+sh(kc.prev_revenue,knp))
      +tile('Київська область',sh(ko.revenue,kn),null,mln(ko.revenue)+' · '+P+': '+sh(ko.prev_revenue,knp))
      +tile('Інші області',sh(kn-kc.revenue-ko.revenue,kn),null,mln(kn-kc.revenue-ko.revenue)+' · '+P+': '+sh(knp-kc.prev_revenue-ko.prev_revenue,knp)+(gu.revenue?' · з них без області '+sh(gu.revenue,kn):''))
      +tile('Без міста в KeyCRM',mln(ge.cur.unknown),null,P+': '+mln(ge.prev.unknown))
      +'</div><div class="two"><div class="box"><h3>Міста</h3><table><thead><tr><th>Місто</th><th class="num">Сума</th><th class="num">Частка</th></tr></thead><tbody>'
      +ge.cities.map(c=>'<tr><td class="name">'+esc(c.name)+bar(c.revenue,gmx)+'</td><td class="num">'+gr(c.revenue)+'<span class="nt">'+n0(c.orders)+' замовл.</span></td><td class="num">'+sh(c.revenue,kn)+'<span class="nt">'+P+': '+sh(c.prev_revenue,knp)+'</span></td></tr>').join('')
      +'</tbody></table></div><div class="box"><h3>Області</h3><table><thead><tr><th>Область</th><th class="num">Сума</th><th class="num">Частка</th></tr></thead><tbody>'
      +ge.regions.map(r=>'<tr><td class="name">'+esc(r.name==='—'?'Область не вказана':r.name)+'</td><td class="num">'+gr(r.revenue)+'</td><td class="num">'+sh(r.revenue,kn)+'<span class="nt">'+P+': '+sh(r.prev_revenue,knp)+'</span></td></tr>').join('')+'</tbody></table></div></div>';}
  // holidays
  h+='<h2 id="holidays">Свята: роздріб в Україні</h2><p class="sub">Сайт, шоурум, особисті й лендинг за ті самі вікна перед святом у '+Y+' і '+P+'. Дату Дня матері й Чорної п’ятниці рахуємо за календарем кожного року.</p><div class="card"><table><thead><tr><th>Свято</th><th class="opt">Вікно '+Y+'</th><th class="num">Сума '+Y+'</th><th class="opt">Вікно '+P+'</th><th class="num">Сума '+P+'</th><th class="num">Зміна</th></tr></thead><tbody>'
    +d.holidays.map(x=>'<tr><td class="name">'+esc(x.name)+'<span class="nt mo">'+fd(x.start).slice(0,5)+' — '+fd(x.end).slice(0,5)+'</span></td><td class="opt">'+fd(x.start).slice(0,5)+' — '+fd(x.end).slice(0,5)+'</td><td class="num">'+gr(x.revenue)+'</td><td class="opt">'+fd(x.prev_start).slice(0,5)+' — '+fd(x.prev_end).slice(0,5)+'</td><td class="num">'+gr(x.prev_revenue)+'</td><td class="num">'+pc(x.revenue,x.prev_revenue)+'</td></tr>').join('')+'</tbody></table></div>';
  // international
  h+='<h2 id="intl">Закордон: що купують на Etsy і Shopify</h2><p class="sub">Сума рядків товарів Etsy (ETSY_NEW) і Shopify у гривнях за курсом НБУ.</p><div class="two"><div class="box"><h3>Категорії</h3><table><thead><tr><th>Категорія</th><th class="num">Сума</th></tr></thead><tbody>'+d.intl.cats.map(c=>'<tr><td>'+esc(c[0])+'</td><td class="num">'+gr(c[1])+'</td></tr>').join('')+'</tbody></table></div><div class="box"><h3>Узори</h3><table><thead><tr><th>Узор</th><th class="num">Сума</th></tr></thead><tbody>'+d.intl.prints.map(c=>'<tr><td>'+esc(c[0])+'</td><td class="num">'+gr(c[1])+'</td></tr>').join('')+'</tbody></table><p class="note">'+gr(d.intl.no_print)+' — рядки Etsy без узору в назві (англійські заголовки).</p></div></div>';
  // stock
  h+='<h2 id="stock">Де лежить товар зараз</h2><p class="sub">Залишки KeyCRM за складами на зараз, у роздрібних цінах останнього продажу артикула. Партнерські склади — товар на полицях партнерів.</p><div id="stk" class="card"><div class="ld" style="padding:14px">Читаю залишки…</div></div><h3 id="stockcat">Запас за категоріями</h3><div id="stkc" class="card"><div class="ld" style="padding:14px">Рахую…</div></div>'
    +'<h3 id="reorder">Що закінчується</h3><p class="sub">Артикули, що продаються, поруч із залишком: продано за останні 90 днів (усі канали, крім корпоративних — їх шиють під замовлення), скільки той самий артикул продався торік за наступні 90 днів (сезон, що попереду), і на скільки тижнів вистачить нашого складу за нинішнім темпом. У швачок — готові вироби або заготовки: KeyCRM цього не розрізняє.</p>'
    +'<div class="seg" id="rseg"><button aria-pressed="true" data-f="risk">Закінчується</button><button aria-pressed="false" data-f="dead">Лежить без продажів</button></div><div id="rtab" class="card"><div class="ld" style="padding:14px">Рахую…</div></div>';
  // how
  h+='<h2 id="how">Як рахуємо</h2><ul class="how">'
    +'<li><b>Сортування</b> — натисніть на заголовок стовпця: числа — від більшого, дати — від найновішої, текст — за абеткою; ще раз — навпаки. Рядки «Разом» лишаються внизу. Таблиця, показана частково, спершу розкривається повністю.</li>'
    +'<li><b>Спосіб оплати, місто, час</b> — з оплат і доставки замовлення в KeyCRM: «оплата при отриманні» — післяплата або картка на Новій пошті; місто — з адреси доставки; час — час оформлення за Києвом.</li>'
    +'<li><b>Продаж</b> — замовлення KeyCRM каналу продажу, крім групи статусів «Скасовані» (скасовані, дублі, недодзвони, повернення). Дата — дата замовлення за Києвом.</li>'
    +'<li><b>Сума</b> — сума замовлення (товари мінус знижка плюс доставка й податок Etsy). У таблицях товарів і узорів — сума рядків мінус частка знижки замовлення, без доставки.</li>'
    +'<li><b>Долари</b> — Etsy (ETSY_NEW) і Shopify за курсом НБУ на 15-те число місяця, як на сторінці «Бюджет»'+(d.rate_fallback.length?'; для '+d.rate_fallback.join(', ')+' курс НБУ не отримано — взято найближчий':'')+'.</li>'
    +'<li><b>Etsy</b> — лише ETSY_NEW (доларові замовлення з Etsy). «Etsy_!» — ті самі замовлення, внесені вдруге в гривнях для списання зі складу: вони показані окремим рядком і не входять у продажі, інакше Etsy рахувався б двічі.</li>'
    +'<li><b>Партнери</b>: «ПАРТНЕРИ» — передача на реалізацію (не продаж), «ПАРТНЕРИ продажі» — продаж з полиці (у продажах — наша частка). Розіграші — товар, відданий безкоштовно, за роздрібними цінами.</li>'
    +'<li><b>Категорія й узор</b> — з артикула: розмір або вид, номер узору, -D — двосторонній друк; назва узору — з назв рядків. Pro-ціни й собівартість тут не враховані — див. «B2B-фінанси».</li>'
    +'<li>Сторінка рахується з кешу замовлень KeyCRM на сервері; він оновлюється раз на добу або посиланням «оновити зараз» угорі сторінки. Порівняння — з тими самими днями попереднього року.</li></ul>';
  document.getElementById('app').innerHTML=h;
  addJump();chart(d);prints('all');skus(0);partners('all');stock();reorder('risk');
  const segs=(id,fn)=>document.querySelectorAll('#'+id+' button').forEach(b=>b.onclick=()=>{document.querySelectorAll('#'+id+' button').forEach(x=>x.setAttribute('aria-pressed',x===b));fn(b.dataset.f)});
  segs('pseg',f=>prints(f));segs('aseg',f=>partners(f));segs('rseg',f=>reorder(f));
  if(location.hash){const el=document.getElementById(location.hash.slice(1));if(el)setTimeout(()=>el.scrollIntoView(),50)}
}

const AS='В асортименті';
const STN={canceled:'Скасовано',incorrect_data:'Невірні дані',did_not_arrange_price:'Не влаштувала ціна',underbid:'Недодзвон',not_available:'Немає в наявності',return:'Повернення'};
function prints(f,all){
  const d=D,Y=d.year,P=d.prev_year;let ps=d.prints.filter(p=>p.name!==AS);const as=d.prints.find(p=>p.name===AS);
  const cr=p=>p.comp_from?p.comp_revenue:p.revenue;   // a print first sold last year: this year over the same months
  if(f==='new')ps=ps.filter(p=>p.new);if(f==='up')ps=ps.filter(p=>p.prev_revenue&&cr(p)>p.prev_revenue);if(f==='down')ps=ps.filter(p=>p.prev_revenue&&cr(p)<p.prev_revenue).sort((a,b)=>(cr(a)-a.prev_revenue)-(cr(b)-b.prev_revenue));
  const mx=Math.max(1,...d.prints.filter(p=>p.name!==AS).map(p=>p.revenue)),tot=d.prints.reduce((s,p)=>s+p.revenue,0);
  const LIM=20,n=ps.length;if(!all&&n>LIM+5)ps=ps.slice(0,LIM);
  const row=(p,i,mu)=>'<tr'+(mu?' class="muted"':'')+'><td class="name"><span class="rk">'+(mu?'':i+1)+'</span>'+esc(p.name)+(p.new?' <span class="chip new">новий</span>':'')+(mu?'<span class="nt">без конкретного узору</span>':'')+'</td><td class="num">'+gr(p.revenue)+'</td><td class="opt" style="width:100px">'+(mu?'':bar(p.revenue,mx))+'</td><td class="num opt">'+sh(p.revenue,tot)+'</td><td class="num opt">'+n0(p.qty)+'</td><td class="num">'+gr(p.prev_revenue)+'</td><td class="num">'+pc(cr(p),p.prev_revenue)+(p.comp_from?'<span class="nt" title="У '+P+' узор продавався з '+MONG[p.comp_from-1]+', тому '+Y+' береться за ті самі місяці: '+grt(p.comp_revenue)+'">з '+MON[p.comp_from-1]+'.</span>':'')+'</td><td class="wrap opt">'+Object.entries(p.cats).slice(0,3).map(([k,v])=>esc(d.cat_names[k]||k)+' '+sh(v,p.revenue)).join(', ')+'</td><td class="opt">'+(p.first&&p.first>'2025-01-31'?fd(p.first):'<span class="note">раніше</span>')+'</td></tr>';
  document.getElementById('ptab').innerHTML='<table><thead><tr><th>Узор</th><th class="num">Сума '+Y+'</th><th class="opt"></th><th class="num opt">Частка</th><th class="num opt">Штук</th><th class="num">Сума '+P+'</th><th class="num">Зміна</th><th class="opt">У чому продається</th><th class="opt">Вперше в продажу</th></tr></thead><tbody>'
    +ps.map((p,i)=>row(p,i)).join('')+(f==='all'&&as&&(all||n<=LIM+5)?row(as,0,true):'')
    +(n?'':'<tr><td colspan="9" class="note">Немає таких узорів.</td></tr>')+'</tbody></table>'
    +(!all&&n>LIM+5?'<button class="more" type="button" onclick="prints(\''+f+'\',1)">Показати всі '+n+(f==='all'&&as?' і «'+AS+'»':'')+'</button>':'');
}
function skus(all){
  const d=D,Y=d.year,P=d.prev_year;const LIM=15;const ss=all?d.skus:d.skus.slice(0,LIM);
  document.getElementById('stab').innerHTML='<table><thead><tr><th>Артикул</th><th class="opt">Товар</th><th class="opt">Узор</th><th class="num">Сума '+Y+'</th><th class="num opt">Штук</th><th class="num">Останні місяці, шт</th><th class="num opt">Сума '+P+'</th><th class="num">Зміна</th></tr></thead><tbody>'
    +ss.map(s=>'<tr><td title="'+esc(s.name)+'">'+esc(s.sku)+'<span class="nt mo">'+esc(s.print||'')+'</span></td><td class="name opt" title="'+esc(s.name)+'">'+esc(d.cat_names[s.cat]||s.cat)+(s.dbl?' · двосторонній':'')+'</td><td class="opt">'+esc(s.print||'—')+'</td><td class="num">'+gr(s.revenue)+'</td><td class="num opt">'+n0(s.qty)+'</td><td class="num">'+n0(s.recent_qty)+'</td><td class="num opt">'+gr(s.prev_revenue)+'</td><td class="num">'+pc(s.revenue,s.prev_revenue)+'</td></tr>').join('')+'</tbody></table>'
    +(!all&&d.skus.length>LIM?'<button class="more" type="button" onclick="skus(1)">Показати всі '+d.skus.length+'</button>':'');
}

function partners(f){
  const d=D,Y=d.year,P=d.prev_year;
  const all=d.partners;
  const sum=(a,k)=>a.reduce((s,p)=>s+(p[k]||0),0);
  const row=p=>{const it=Object.entries(p.items).map(([k,v])=>esc(k)+' '+n0(v)).join(', ');
    return '<tr><td class="name">'+esc(p.name)+(it?'<span class="nt" title="Що продає (штук): '+it+'">'+it+'</span>':'')+(p.returned?'<span class="nt w">повернув '+gr(p.returned)+(p.last_return?' · '+fd(p.last_return).slice(0,5):'')+'</span>':'')+(p.status==='gone'&&p.returned_prev?'<span class="nt w">у '+P+' повернув '+gr(p.returned_prev)+'</span>':'')+(p.handed_recent?'<span class="nt w">з них за 60 дн.: '+gr(p.handed_recent)+'</span>':'')+(p.corporate?'<span class="nt w">ще й купив сам: '+gr(p.corporate)+'</span>':'')+'</td><td class="num">'+gr(p.handed)+'</td><td class="num">'+gr(p.sold)+(p.share?'<span class="nt mo">нам '+gr(p.share)+'</span>':'')+'</td><td class="num opt">'+(p.handed-p.handed_recent>0?sh(p.sold,p.handed-p.handed_recent):'—')+'</td><td class="num opt">'+gr(p.share)+'</td><td class="num opt">'+(p.months||'—')+'</td><td class="opt">'+fd(p.last_sale)+'<span class="nt">'+fd(p.last_handed)+'</span></td><td class="num opt">'+gr(p.sold_prev)+'<span class="nt">'+gr(p.handed_prev)+'</span></td></tr>'};
  const line=(a,lab,cls)=>'<tr class="'+cls+'"><td>'+lab+' · '+a.length+'</td><td class="num">'+gr(sum(a,'handed'))+'</td><td class="num">'+gr(sum(a,'sold'))+'<span class="nt mo">нам '+gr(sum(a,'share'))+'</span></td><td class="num opt">'+sh(sum(a,'sold'),sum(a,'handed')-sum(a,'handed_recent'))+'</td><td class="num opt">'+gr(sum(a,'share'))+'</td><td class="opt"></td><td class="opt"></td><td class="num opt">'+gr(sum(a,'sold_prev'))+'<span class="nt">'+gr(sum(a,'handed_prev'))+'</span></td></tr>';
  const G=[['sell','Продають'],['weak','Продають мало'],['fresh','Почали недавно'],['none','Товар є, продажів немає'],['ended','Повернули товар'],['gone','Були в '+P+', у '+Y+' нічого']];
  let body='';
  if(f==='all'){for(const [k,t] of G){const a=all.filter(p=>p.status===k);if(a.length)body+=line(a,t,'grp')+a.map(row).join('')}body+=line(all,'Усі партнери','tot')}
  else{const a=all.filter(p=>p.status===f);body=a.map(row).join('')+line(a,'Разом','tot')}
  document.getElementById('atab').innerHTML='<table><thead><tr><th>Партнер</th><th class="num">Передано '+Y+'</th><th class="num">Продано '+Y+'<span class="nt mo">наша частка</span></th><th class="num opt" title="Без товару, переданого за останні 60 днів">Продано / передано*</th><th class="num opt">Наша частка</th><th class="num opt">Місяців з продажами</th><th class="opt">Останній продаж<span class="nt">остання передача</span></th><th class="num opt">Продано '+P+'<span class="nt">передано '+P+'</span></th></tr></thead><tbody>'+body+'</tbody></table>';
  fitA();
}
function fitA(){const a=document.getElementById('atab');if(!a)return;const t=a.querySelector('table');a.classList.remove('fit');a.classList.toggle('fit',!!t&&t.scrollWidth<=a.clientWidth+1)}
let fitT=0;addEventListener('resize',()=>{clearTimeout(fitT);fitT=setTimeout(fitA,150)});
/* touch screens show no title on a tap: show it in a small tip */
if(matchMedia('(hover:none)').matches)document.addEventListener('click',e=>{let t=document.getElementById('ttip');const el=e.target.closest('[title]');if(!el||el.closest('a,button,svg,.jump')){if(t)t.hidden=true;return}if(!t){t=document.createElement('div');t.id='ttip';t.className='ttip';t.setAttribute('role','status');document.body.appendChild(t)}t.textContent=el.getAttribute('title');t.hidden=false;const r=el.getBoundingClientRect();t.style.left=Math.max(8,Math.min(innerWidth-t.offsetWidth-8,r.left))+'px';let y=r.bottom+6;if(y+t.offsetHeight>innerHeight-8)y=Math.max(8,r.top-6-t.offsetHeight);t.style.top=(y+scrollY)+'px'});

function stock(){
  fetch(Q('/api/year/stock')).then(r=>r.json()).then(s=>{
    if(!s.ok)throw new Error(s.error||'');const G={own:'Наші склади',sewing:'У швачок',partner:'На полицях партнерів',ads:'Реклама (фото, блогери)',usa:'США: фулфілмент'};
    const ws=s.warehouses.filter(w=>w.units>0);const tot=ws.reduce((a,w)=>a+w.value,0);
    const sm=(a,k)=>a.reduce((x,w)=>x+(w[k]||0),0);
    const groups=Object.keys(G).map(k=>({k,ws:ws.filter(w=>w.kind===k)})).filter(x=>x.ws.length);
    const line=(a,lab,cls)=>'<tr class="'+cls+'"><td>'+lab+'</td><td class="num">'+n0(sm(a,'units'))+'</td><td class="num opt">'+(sm(a,'noprice')?n0(sm(a,'noprice')):'—')+'</td><td class="num">'+gr(sm(a,'value'))+'</td><td class="num opt">'+sh(sm(a,'value'),tot)+'</td></tr>';
    document.getElementById('stk').innerHTML='<table><thead><tr><th>Склад</th><th class="num">Штук</th><th class="num opt">З них без ціни, шт</th><th class="num">Вартість у роздрібних цінах</th><th class="num opt">Частка</th></tr></thead><tbody>'
      +groups.map(gp=>line(gp.ws,G[gp.k],'grp')+(gp.ws.length<2?'':gp.ws.sort((a,b)=>b.value-a.value).map(w=>'<tr><td class="name">'+esc(w.name)+'</td><td class="num">'+n0(w.units)+'</td><td class="num opt">'+(w.noprice?n0(w.noprice):'—')+'</td><td class="num">'+gr(w.value)+'</td><td class="num opt">'+sh(w.value,tot)+'</td></tr>').join(''))).join('')
      +line(ws,'Усі склади','tot')
      +'</tbody></table><p class="note" style="padding:0 10px 10px">Залишки на '+esc(s.at)+'. «Без ціни» — артикули, яких не продавали (пакування, нові): їх штуки враховані, вартість — ні.</p>';
    const bc=(s.by_cat||[]).filter(c=>c.own||c.sewing),f1=v=>v==null?'—':Number(v).toFixed(1).replace('.',',');
    const kv=v=>v>=1e6?mln(v):Math.round(v/1e3).toLocaleString('uk-UA')+'\u00a0тис.\u00a0грн';
    if(bc.length)document.getElementById('stkc').innerHTML='<table><thead><tr><th>Категорія</th><th class="num">Вистачить, міс.</th><th class="num">Наш склад, шт</th><th class="num opt">У швачок, шт</th><th class="num opt">Продано за рік, шт<span class="nt">без корпоративних</span></th></tr></thead><tbody>'
      +bc.map(c=>'<tr><td class="name">'+esc(c.name)+'</td><td class="num'+(c.months_own!=null&&c.months_own<2?' dn':'')+'">'+f1(c.months_own)+'<span class="nt w">+швачки '+f1(c.months_all)+'</span></td><td class="num">'+n0(c.own)+'<span class="nt">'+kv(c.own_value)+'</span></td><td class="num opt">'+n0(c.sewing)+'</td><td class="num opt">'+n0(c.sold)+'</td></tr>').join('')
      +'</tbody></table><p class="note" style="padding:0 10px 10px">«Вистачить» — наш склад ÷ середні продажі за місяць цього року (продажі за '+f1(s.months)+' міс., усі канали, крім корпоративних — їх шиють під замовлення). Вартість — за останньою роздрібною ціною. У швачок — готові вироби або заготовки: KeyCRM цього не розрізняє.</p>';
  }).catch(e=>{document.getElementById('stk').innerHTML='<div class="note" style="padding:12px">Залишки зараз недоступні: '+esc(e.message)+'</div>'});
}

function reorder(f){
  const el=document.getElementById('rtab');el.innerHTML='<div class="ld" style="padding:14px">Рахую…</div>';
  fetch(Q('/api/year/reorder','sort='+f)).then(r=>r.json()).then(s=>{
    if(!s.ok||s.error)throw new Error(s.error||'немає даних');
    const dead=f==='dead';
    const wk=r=>!r.stock_own?'<span class="dn">немає</span>':r.weeks_own==null?'—':r.weeks_own<1?'<span class="dn">менше тижня</span>':r.weeks_own<8?'<span class="dn">'+String(r.weeks_own).replace('.',',')+'</span>':String(Math.round(r.weeks_own));
    const wkm=r=>!r.stock_own?'<span class="nt mo dn">немає</span>':r.weeks_own==null?'':'<span class="nt mo'+(r.weeks_own<8?' dn':'')+'">≈'+(r.weeks_own<1?'менше тиж.':Math.round(r.weeks_own)+' тиж.')+'</span>';
    const art=r=>esc(r.sku)+'<span class="nt mo">'+esc(r.print||r.kind)+'</span>';
    const nm=r=>'<td class="name opt">'+esc(r.kind)+(r.print?' · '+esc(r.print):'')+(dead?'':'<span class="nt" title="'+esc(Object.entries(r.by_channel).map(([k,v])=>k+' '+n0(v)).join(', '))+'">'+esc(Object.entries(r.by_channel).slice(0,2).map(([k,v])=>k.split(':')[0].replace(' obiimy.world','')+' '+n0(v)).join(', '))+'</span>')+'</td>';
    const head=dead?'<th>Артикул</th><th class="opt">Товар</th><th class="num">Торік<span class="nt">90 дн. далі</span></th><th class="num">Наш склад</th><th class="num">Швачки</th><th class="num opt">У партнерів</th><th class="num">Вартість<span class="nt">склад і швачки</span></th>'
      :'<th>Артикул</th><th class="opt">Товар</th><th class="num">Продано<span class="nt">за 90 дн.</span><span class="nt mo">торік далі</span></th><th class="num opt">Торік<span class="nt">90 дн. далі</span></th><th class="num">Наш склад<span class="nt mo">вистачить</span></th><th class="num">Швачки</th><th class="num opt">У партнерів</th><th class="num opt">США</th><th class="num opt">Вистачить складу, тижнів</th>';
    const row=r=>dead?'<tr><td>'+art(r)+'</td>'+nm(r)+'<td class="num">'+n0(r.sold_same_window_last_year)+'</td><td class="num">'+n0(r.stock_own)+'</td><td class="num">'+(r.stock_sewing?n0(r.stock_sewing):'—')+'</td><td class="num opt">'+(r.stock_partners?n0(r.stock_partners):'—')+'</td><td class="num">'+(r.value_own_sewing!=null?gr(r.value_own_sewing):'—')+'</td></tr>'
      :'<tr><td>'+art(r)+'</td>'+nm(r)+'<td class="num">'+n0(r.sold)+'<span class="nt mo">торік '+n0(r.sold_same_window_last_year)+'</span></td><td class="num opt">'+n0(r.sold_same_window_last_year)+'</td><td class="num'+(r.stock_own?'':' dn')+'">'+n0(r.stock_own)+wkm(r)+'</td><td class="num">'+(r.stock_sewing?n0(r.stock_sewing):'—')+'</td><td class="num opt">'+(r.stock_partners?n0(r.stock_partners):'—')+'</td><td class="num opt">'+(r.stock_usa?n0(r.stock_usa):'—')+'</td><td class="num opt">'+wk(r)+'</td></tr>';
    el.innerHTML='<table><thead><tr>'+head+'</tr></thead><tbody>'+s.rows.map(row).join('')
      +(s.rows.length?'':'<tr><td colspan="9" class="note">Нічого не знайдено.</td></tr>')+'</tbody></table><p class="note" style="padding:0 10px 10px">Продажі '+fd(s.window[0])+' — '+fd(s.window[1])+'; торік — '+fd(s.same_window_last_year[0])+' — '+fd(s.same_window_last_year[1])+'. Показано '+s.rows.length+' з '+s.found+'. «Наш склад» — «1 Склад Світлана» і «Швея склад Сагайдачного»'+(dead?'; вартість — за останньою роздрібною ціною, «—» — виріб не продавався в роздрібі, ціни немає':'')+'. Повний список — у ІІ-маркетолога («що закінчується»).</p>';
  }).catch(e=>{el.innerHTML='<div class="note" style="padding:12px">Зараз не вдалося порахувати: '+esc(e.message)+'</div>'});
}

let CHT=0;
addEventListener('resize',()=>{clearTimeout(CHT);CHT=setTimeout(()=>{if(D&&D.count)chart(D)},150)});
function chart(d){
  const el=document.getElementById('mchart');if(!el)return;
  const W=Math.max(300,Math.round(el.clientWidth-20)),nw=W<640,H=nw?250:300,l=nw?46:64,r=nw?40:56,t=18,b=34,iw=W-l-r,ih=H-t-b,fs=nw?11:12;
  const em=+d.end.slice(5,7),part=d.end.slice(5)!=='12-31',ci=em-1;
  const cur=d.months.map(m=>m.m<=em?m.revenue:null),fullp=d.months.map(m=>m.prev_revenue);
  const prv=d.months.map((m,i)=>part&&i===ci?m.prev_cut:m.prev_revenue);
  const mx=Math.max(...fullp,...cur.filter(v=>v!=null))*1.1||1;const step=mx>2e6?5e5:mx>8e5?2e5:1e5;
  const x=i=>l+iw*(i+.5)/12,y=v=>t+ih-ih*v/mx;
  let g='';for(let v=0;v<=mx;v+=step*(nw&&mx/step>6?2:1)){g+='<line x1="'+l+'" x2="'+(W-r)+'" y1="'+y(v)+'" y2="'+y(v)+'" stroke="#eee8de"/><text x="'+(l-6)+'" y="'+(y(v)+4)+'" text-anchor="end" font-size="'+fs+'" fill="#6b645c">'+(v>=1e6?(v/1e6).toString().replace('.',',')+' млн':Math.round(v/1e3)+(nw?' т':' тис.'))+'</text>'}
  const path=a=>a.map((v,i)=>v==null?'':(i&&a[i-1]!=null?'L':'M')+x(i).toFixed(1)+' '+y(v).toFixed(1)).join(' ');
  const dots=(a,c,cls)=>a.map((v,i)=>v==null?'':'<circle class="'+cls+'" data-i="'+i+'" cx="'+x(i)+'" cy="'+y(v)+'" r="4" fill="'+c+'" stroke="#fff" stroke-width="2"/>').join('');
  const lx=cur.filter(v=>v!=null).length-1;
  let s='<svg viewBox="0 0 '+W+' '+H+'" width="'+W+'" height="'+H+'" role="img" aria-label="Продажі по місяцях: '+d.year+' і '+d.prev_year+'">'+g
    +MON.map((m,i)=>nw&&i%2?'':'<text x="'+x(i)+'" y="'+(H-10)+'" text-anchor="middle" font-size="'+fs+'" fill="#6b645c">'+m+'</text>').join('')
    +'<line id="mguide" x1="0" x2="0" y1="'+t+'" y2="'+(t+ih)+'" stroke="#cfc6b8" stroke-dasharray="3 3" style="display:none"/>'
    +'<path d="'+path(prv)+'" fill="none" stroke="#968a78" stroke-width="2"/>'+dots(prv,'#968a78','dp')
    +(part?'<circle cx="'+x(ci)+'" cy="'+y(fullp[ci])+'" r="4" fill="#fff" stroke="#968a78" stroke-width="1.5"/>':'')
    +'<path d="'+path(cur)+'" fill="none" stroke="#141110" stroke-width="2"/>'+dots(cur,'#141110','dc')
    +'<text x="'+(x(11)+8)+'" y="'+(y(prv[11])+4)+'" font-size="'+fs+'" fill="#6b645c">'+d.prev_year+'</text>'
    +(lx>=0?'<text x="'+(x(lx)+8)+'" y="'+(y(cur[lx])+(lx===11&&Math.abs(y(cur[lx])-y(prv[11]))<14?(cur[lx]>prv[11]?-8:16):4))+'" font-size="'+fs+'" font-weight="600" fill="#141110">'+d.year+'</text>':'')+'</svg>';
  el.innerHTML='<div class="lg"><span><i style="background:#141110"></i>'+d.year+'</span><span><i style="background:#968a78"></i>'+d.prev_year+'</span>'+(part?'<span>'+MONF[ci].toLowerCase()+' '+d.prev_year+': лінія — до '+d.cut.slice(0,2)+' числа, кружечок — увесь місяць</span>':'')+'</div>'+s+'<div class="tip" id="mtip"></div>';
  const svg=el.querySelector('svg'),tip=el.querySelector('#mtip'),gd=el.querySelector('#mguide');
  const hide=()=>{tip.style.display='none';gd.style.display='none';svg.querySelectorAll('circle[r="6"]').forEach(c=>c.setAttribute('r',4))};
  const show=e=>{const bx=svg.getBoundingClientRect(),sx=(e.clientX-bx.left)*W/bx.width;const i=Math.max(0,Math.min(11,Math.floor((sx-l)/(iw/12))));const m=d.months[i];const pi=part&&i===ci;const cmp=pi?m.prev_cut:m.prev_revenue;
    tip.innerHTML='<b>'+MONF[i]+'</b><br>'+d.year+': '+(i<=ci?gr(m.revenue):'—')+'<br>'+d.prev_year+': '+gr(m.prev_revenue)+(pi?'<br>'+d.prev_year+' до '+d.cut.slice(0,2)+' числа: '+gr(m.prev_cut):'')+(i<=ci?'<br>Зміна: '+pc(m.revenue,cmp):'');
    gd.setAttribute('x1',x(i));gd.setAttribute('x2',x(i));gd.style.display='';
    svg.querySelectorAll('circle.dp,circle.dc').forEach(c=>c.setAttribute('r',+c.dataset.i===i?6:4));
    tip.style.display='block';const eb=el.getBoundingClientRect();const tw=tip.offsetWidth;let px=e.clientX-eb.left+14;if(px+tw>eb.width-6)px=e.clientX-eb.left-tw-14;if(px<6)px=6;tip.style.left=px+'px';tip.style.top=(nw?8:Math.max(8,e.clientY-eb.top-10))+'px'};
  svg.addEventListener('pointermove',show);svg.addEventListener('pointerdown',show);
  svg.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse')hide()});
  if(!window._chartDoc){window._chartDoc=1;document.addEventListener('pointerdown',e=>{const c=document.getElementById('mchart');if(c&&!c.contains(e.target)){const tp=c.querySelector('#mtip'),gl=c.querySelector('#mguide');if(tp)tp.style.display='none';if(gl)gl.style.display='none'}});addEventListener('scroll',()=>{const c=document.getElementById('mchart');const tp=c&&c.querySelector('#mtip');if(tp&&matchMedia('(hover:none)').matches)tp.style.display='none'},{passive:true})}
}


// Sorting (28.12.2026, the owner: «во всех таблицах сделай возможность сортировки»): a click (or Enter) on a column head sorts its table —
// numbers from the biggest, text А–Я, a second click the other way. Totals (tr.tot) stay at the bottom and muted rows (not sales) below
// the rest; group lines (tr.grp) that carry numbers move with their rows, header-only group lines keep their place and their rows are
// sorted inside. A table shown in part («Показати всі») is opened in full first. A table drawn again (a filter, a year) keeps its sort.
const SORTS={};
function cellAt(tr,col){let i=0;for(const td of tr.cells){const n=td.colSpan||1;if(col<i+n)return n>1?null:td;i+=n}return null}
function sval(td,num){
  if(!td)return null;const c=td.cloneNode(true);c.querySelectorAll('.rk,.nt,.chip,.u').forEach(e=>e.remove());
  const t=c.textContent.replace(/[\u00a0\u202f]/g,' ').replace(/\s+/g,' ').trim();
  if(!num&&(!t||/^[—–-]$/.test(t)))return null;if(!num&&/^раніше/i.test(t))return '0000';   // «раніше» in a date column: before the data starts
  if(!num){const d=t.match(/^(\d{2})\.(\d{2})(?:\.(\d{4}))?/);return d?(d[3]||'0000')+d[2]+d[1]+t.slice(d[0].length):(t||null)}   // dates: by the date, not by the day
  if(!t||/^[—–-]$/.test(t))return null;if(/^нов/i.test(t))return Infinity;if(/^<\s*1/.test(t))return 0.5;
  const x=t.match(/^×\s*(\d+(?:[.,]\d+)?)/);if(x)return (parseFloat(x[1].replace(',','.'))-1)*100;
  const m=t.match(/([−+-]?)\s*(\d[\d ]*(?:[.,]\d+)?)\s*(млн|тис)?/);if(!m)return null;
  let v=parseFloat(m[2].replace(/ /g,'').replace(',','.'));if(m[1]==='−'||m[1]==='-')v=-v;if(m[3]==='млн')v*=1e6;else if(m[3]==='тис')v*=1e3;return v}
function scmp(a,b,num,dir){if(a==null&&b==null)return 0;if(a==null)return 1;if(b==null)return -1;return dir*(num?(a<b?-1:a>b?1:0):a.localeCompare(b,'uk',{numeric:true,sensitivity:'base'}))}
function sortTable(tb,col,dir){
  const hr=tb.tHead&&tb.tHead.rows[tb.tHead.rows.length-1];if(!hr)return;const th=cellAt(hr,col);const num=!!th&&th.classList.contains('num');
  hr.querySelectorAll('th').forEach(h=>h.removeAttribute('aria-sort'));if(th)th.setAttribute('aria-sort',dir>0?'ascending':'descending');
  const key=r=>sval(cellAt(r,col),num);
  const order=rs=>{const st=x=>x.map(r=>[r,key(r)]).sort((p,q)=>scmp(p[1],q[1],num,dir)).map(p=>p[0]);
    const fix=rs.filter(r=>r.querySelector('td.note[colspan]')),mu=rs.filter(r=>r.classList.contains('muted')&&!fix.includes(r)),a=rs.filter(r=>!fix.includes(r)&&!mu.includes(r));
    return [...st(a),...st(mu),...fix]};
  for(const body of tb.tBodies){
    const rows=[...body.rows];if(rows.length<2)continue;
    const tot=rows.filter(r=>r.classList.contains('tot')),segs=[{head:null,rows:[]}];
    for(const r of rows){if(r.classList.contains('tot'))continue;if(r.classList.contains('grp'))segs.push({head:r,rows:[]});else segs[segs.length-1].rows.push(r)}
    const lead=segs.shift(),gs=segs;
    if(gs.length&&gs.every(g=>cellAt(g.head,col)))gs.sort((p,q)=>scmp(key(p.head),key(q.head),num,dir));
    const out=[...order(lead.rows)];for(const g of gs)out.push(g.head,...order(g.rows));out.push(...tot);
    out.forEach(r=>body.appendChild(r));
  }
  tb.dataset.sorted=col+':'+dir}
function tkey(tb){const box=tb.closest('[id]');return (box?box.id:'')+'#'+[...(box||document).querySelectorAll('table')].indexOf(tb)}
function onSort(th){
  const tb=th.closest('table'),tr=th.parentElement;let col=0;for(const h of tr.cells){if(h===th)break;col+=h.colSpan||1}
  const date=[...tb.tBodies[0]?.rows||[]].slice(0,20).some(r=>{const td=cellAt(r,col);return !!td&&/^\d{2}\.\d{2}/.test(td.textContent.trim())});
  const k=tkey(tb),was=SORTS[k],num=th.classList.contains('num'),dir=was&&was.col===col?-was.dir:(num||date?-1:1);SORTS[k]={col,dir};   // numbers and dates: the biggest and the newest first
  const more=tb.nextElementSibling;
  if(more&&more.matches('button.more')){more.click();prep()}else sortTable(tb,col,dir)}
function prep(){document.querySelectorAll('main table').forEach(tb=>{
  if(!tb.tHead)return;
  if(!tb.dataset.sp){tb.dataset.sp=1;const hr=tb.tHead.rows[tb.tHead.rows.length-1];[...hr.cells].forEach(h=>{if(h.textContent.trim()){h.classList.add('srt');h.tabIndex=0}})}
  const s=SORTS[tkey(tb)];if(s&&tb.dataset.sorted!==s.col+':'+s.dir)sortTable(tb,s.col,s.dir)})}
document.addEventListener('click',e=>{const th=e.target.closest('main table th.srt');if(th)onSort(th)});
document.addEventListener('keydown',e=>{if(e.key!=='Enter'&&e.key!==' ')return;const th=e.target.closest&&e.target.closest('main table th.srt');if(th){e.preventDefault();onSort(th)}});
let _sp=false;new MutationObserver(()=>{if(_sp)return;_sp=true;requestAnimationFrame(()=>{_sp=false;prep()})}).observe(document.querySelector('main'),{childList:true,subtree:true});

load();
</script></body></html>"""
