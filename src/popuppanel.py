#!/usr/bin/env python3
"""«Попап підписки» — the switch of the newsletter popup of shop.obiimy.world, a page of the marketing service in the menu group
«Промо» (05.12.2026: «красивий попап — підпишись на розсилку й отримай промокод на 15 %»; «додаємо не на сторінку промокодів, а
окремим підрозділом, у новий розділ „Промо“»).

The popup itself is a snippet in the store's theme (src/shopify_popup.py builds and installs it). What it does is decided by one shop
metafield, `obiimy.popup` (JSON): {"mode": "off" | "preview" | "on", "code": "WELCOME15", "percent": 15}. This page reads and writes
that metafield, shows whether the snippet stands in the theme (and can put it there), and counts the subscribers the popup brought —
customers with the tag «popup».
The page also shows the popup itself, in a frame: GET /popup/preview?state=ask|done|chip&code=…&pct=… is the theme's own card as a
static page (SP.embed), so what is chosen in the form is seen before it is saved (05.12.2026: «у налаштуваннях одразу прев'ю»).
Mounted by src/deck-editor.py: GET /popup, GET /popup/preview, GET|POST /api/popup, POST /api/popup/install."""
import json, pathlib, re, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); import horoshop as H, promopanel as P, shopify_popup as SP
MODES = ("off", "preview", "on")

def _cfg(shop):
    d = shop.gql('{ shop { id metafield(namespace: "obiimy", key: "popup") { value } } }')["shop"]
    try: cfg = json.loads((d.get("metafield") or {}).get("value") or "{}")
    except ValueError: cfg = {}
    return d["id"], dict(mode=cfg.get("mode") if cfg.get("mode") in MODES else "off", code=str(cfg.get("code") or ""), percent=cfg.get("percent") or 15)

def _theme(shop):
    """Is the snippet in the live theme, is it the current build, is it rendered by the layout."""
    t = next(x for x in shop.gql("{ themes(first: 20) { nodes { id name role } } }")["themes"]["nodes"] if x["role"] == "MAIN")
    names = ["snippets/%s.liquid" % SP.SNIPPET, "layout/theme.liquid"]
    fs = {f["filename"]: (f.get("body") or {}).get("content") or "" for f in shop.gql(
        'query($id: ID!, $n: [String!]!) { theme(id: $id) { files(filenames: $n) { nodes { filename body { ... on OnlineStoreThemeFileBodyText { content } } } } } }', {"id": t["id"], "n": names})["theme"]["files"]["nodes"]}
    have = names[0] in fs; rendered = ("render '%s'" % SP.SNIPPET) in fs.get(names[1], "")
    return dict(theme=t["name"], installed=have and rendered, current=have and fs[names[0]].strip() == SP.snippet().strip())

def state():
    """GET /api/popup → the mode, the code, the theme status, the codes to choose from, the number of subscribers the popup brought."""
    try:
        shop = H._shop(); _, cfg = _cfg(shop); th = _theme(shop)
        n, cur = 0, None                                             # customersCount ignores a tag filter (it answered the whole base, 05.12.2026): count the search results instead
        while n < 5000:
            d = shop.gql('query($c: String) { customers(first: 250, after: $c, query: "tag:popup") { pageInfo { hasNextPage endCursor } nodes { tags } } }', {"c": cur})["customers"]
            n += sum(1 for x in d["nodes"] if "popup" in [t.lower() for t in x.get("tags") or []])
            if not d["pageInfo"]["hasNextPage"]: break
            cur = d["pageInfo"]["endCursor"]
    except Exception as e: return dict(ok=False, error=P._why(e))
    c = P.codes(); codes = [dict(code=r["code"], percent=r["percent"], status=r["status"], once=r["once"]) for r in (c.get("rows") or []) if r.get("percent") is not None and not r.get("archived")]
    return dict(ok=True, at=time.strftime("%d.%m, %H:%M"), cfg=cfg, theme=th, codes=codes, subscribers=n, shop=P.SHOP,
                preview=dict(ask=P.SHOP + "/?popup=1", done=P.SHOP + "/?popup=done"))

def preview(q):
    """GET /popup/preview → the card for the frame. Only letters, digits, «-» and «_» of the code and a plain number reach the page."""
    code = re.sub(r"[^A-Za-z0-9_-]", "", str(q.get("code") or ""))[:40].upper() or "CODE"
    pct = str(q.get("pct") or "15"); pct = pct if re.fullmatch(r"\d{1,3}(\.\d{1,2})?", pct) else "15"
    return SP.embed(q.get("state") or "ask", code, pct)

def save(body, who=None):
    """POST /api/popup {mode, code} → the metafield. «on» and «preview» need a code that exists and works; the percentage shown in the
    popup is taken from that code, never typed by hand, so the popup cannot promise what the code does not give."""
    mode = body.get("mode"); code = str(body.get("code") or "").strip().upper()
    if mode not in MODES: return dict(ok=False, error="Невідомий режим.")
    try:
        shop = H._shop(); sid, old = _cfg(shop); pct = old["percent"]
        if mode != "off":
            rows = P.codes().get("rows") or []; r = next((x for x in rows if x["code"].upper() == code), None)
            if not r: return dict(ok=False, error="Такого промокоду в магазині немає.")
            if r.get("percent") is None: return dict(ok=False, error="Попап показує відсоток: виберіть код зі знижкою у відсотках.")
            if mode == "on" and r["status"] != "ACTIVE": return dict(ok=False, error="Код %s зараз не діє — увімкніть його на сторінці «Промокоди» або виберіть інший." % code)
            if mode == "on" and not _theme(shop)["installed"]: return dict(ok=False, error="Попап ще не встановлено в тему магазину — спершу «Встановити в тему».")
            pct = int(r["percent"]) if float(r["percent"]).is_integer() else r["percent"]
        else: code = code or old["code"]
        cfg = dict(mode=mode, code=code, percent=pct)
        r = shop.gql("mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { field message } } }",
                     {"m": [{"ownerId": sid, "namespace": "obiimy", "key": "popup", "type": "json", "value": json.dumps(cfg)}]})["metafieldsSet"]
    except Exception as e: return dict(ok=False, error=P._why(e))
    if r["userErrors"]: return dict(ok=False, error="Shopify: " + "; ".join(e["message"] for e in r["userErrors"]))
    P._log(dict(kind="popup", cfg=cfg, was=old, who=who or {}))
    return dict(ok=True, cfg=cfg)

def install(body=None, who=None):
    """POST /api/popup/install → the snippet and the photo into the live theme, one render line into the layout. The popup stays
    invisible until the mode says otherwise."""
    try: SP.install()
    except Exception as e: return dict(ok=False, error=P._why(e))
    P._log(dict(kind="popup-install", who=who or {}))
    return dict(ok=True)

PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Попап підписки</title>
<style>
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--yel:#f4c430;--ok:#1f7a3a;--bad:#b3261e}
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1000px;margin:0 auto;padding:28px 20px 60px}h1{font-weight:500;font-size:26px;margin:0}h2{font-weight:500;font-size:18px;margin:0 0 12px}
.hd{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:6px}.hd .sp{flex:1}.sub{color:var(--muted);margin:0 0 18px;font-size:14px;max-width:760px}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:0 0 16px}.warn{border-color:#ecc9c5;background:#fdf6f5;color:var(--bad)}.warn p{margin:0}
.two{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:16px;align-items:start}
label.m{display:flex;gap:12px;align-items:flex-start;padding:12px 14px;border:1px solid var(--line);border-radius:12px;margin:0 0 8px;cursor:pointer;min-height:48px}label.m:has(input:checked){border-color:var(--ink);background:#fbf9f5}
label.m input{width:20px;height:20px;margin:2px 0 0;accent-color:#141110;flex:none}label.m b{font-weight:500}label.m small{display:block;color:var(--muted);font-size:13px;margin-top:2px}
label.f{display:block;font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);margin:14px 0 0}select{display:block;width:100%;margin-top:5px;min-height:44px;border:1px solid var(--line);border-radius:10px;padding:8px 12px;font:inherit;font-size:16px;color:var(--ink);background:#fff}
button{font:inherit;cursor:pointer}button.go{appearance:none;border:0;border-radius:999px;background:var(--yel);color:var(--ink);font-weight:500;padding:12px 24px;min-height:44px}button.go:disabled{background:#d9d3c8;color:#8a8378;cursor:default}
button.ghost,a.ghost{appearance:none;display:inline-flex;align-items:center;border:1px solid var(--line);border-radius:999px;background:#fff;color:var(--ink);padding:8px 14px;min-height:44px;font-size:14px;text-decoration:none}
.acts{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:16px}.msg{font-size:14px}.msg.ok{color:var(--ok)}.msg.bad{color:var(--bad)}
.kv{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px 14px;font-size:14.5px;margin:0}.kv dt{color:var(--muted)}.kv dd{margin:0}.big{font-size:30px;font-weight:500;line-height:1.1}
.st{display:inline-block;border-radius:999px;padding:3px 10px;font-size:12.5px;background:#eef6ef;color:var(--ok)}.st.off{background:#f1ece3;color:var(--muted)}.st.sch{background:#fff3c4;color:#6b5600}
.note{color:var(--muted);font-size:13.5px;margin:10px 0 0}.links{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:999px;background:#fff;padding:3px;gap:2px}.seg button{appearance:none;border:0;border-radius:999px;background:none;color:var(--muted);padding:0 16px;min-height:38px;font-size:14px}.seg button[aria-pressed=true]{background:var(--ink);color:#fff}
.pvh{display:flex;gap:10px 14px;align-items:center;flex-wrap:wrap;margin-bottom:14px}.pvh h2{margin:0}.pvh .sp{flex:1}
.pvbox{position:relative;overflow:hidden;border:1px solid var(--line);border-radius:10px;background:#f1ece3;margin:0 auto}.pvbox iframe{position:absolute;left:0;top:0;border:0;transform-origin:0 0;pointer-events:none;background:#fff}
details.how{color:var(--muted);font-size:14px}details.how summary{cursor:pointer;min-height:44px;display:flex;align-items:center}details.how p{margin:0 0 10px;max-width:780px}
dialog{border:0;border-radius:16px;padding:0;max-width:520px;width:calc(100vw - 32px);box-shadow:0 24px 64px rgba(0,0,0,.25)}dialog::backdrop{background:rgba(20,17,16,.45)}.dh{padding:18px 22px 6px;font-size:18px;font-weight:500}.db{padding:0 22px;font-size:14.5px}.db p{margin:8px 0}.da{display:flex;gap:10px;justify-content:flex-end;padding:14px 22px 18px}
@media(max-width:820px){.two{grid-template-columns:minmax(0,1fr)}}@media(max-width:480px){main{padding:16px 12px 48px}h1{font-size:22px}.card{padding:14px}.acts .go{flex:1}}
</style></head><body><main>
<div class="hd"><h1>Попап підписки</h1><span class="st off" id="badge">…</span><span class="sp"></span><button class="ghost" id="reload">Оновити</button></div>
<p class="sub">Вікно в магазині shop.obiimy.world: відвідувач залишає e-mail, підписується на розсилку й одразу бачить промокод. Тут вмикається показ і вибирається код.</p>
<div class="card warn" id="err" hidden><p></p></div>
<div class="two">
 <section class="card"><h2>Показ у магазині</h2>
  <label class="m"><input type="radio" name="mode" value="off"><span><b>Вимкнено</b><small>Попап ніхто не бачить.</small></span></label>
  <label class="m"><input type="radio" name="mode" value="preview"><span><b>Лише перегляд</b><small>Покупці не бачать. Ви бачите за посиланнями нижче — щоб перевірити вигляд і тексти в справжньому магазині.</small></span></label>
  <label class="m"><input type="radio" name="mode" value="on"><span><b>Увімкнено для всіх</b><small>Кожен новий відвідувач бачить попап один раз: через 12 секунд на комп’ютері, 20 на телефоні або після прокрутки 40 % сторінки. Не показується в кошику, в акаунті, поверх банера cookie й тим, хто вже купував. Після «No, thank you» — пауза 14 днів.</small></span></label>
  <label class="f">Промокод, який видає попап<select id="code"></select></label>
  <p class="note" id="codenote"></p>
  <div class="acts"><button class="go" id="save" disabled>Зберегти</button><span class="msg" id="msg"></span></div>
 </section>
 <div>
  <section class="card"><h2>Підписалися через попап</h2><div class="big" id="subs">—</div><p class="note">Покупці магазину з позначкою «popup» — її ставить форма попапа. Самі адреси — в адмінці Shopify: Customers → фільтр за тегом popup.</p></section>
  <section class="card"><h2>Подивитися в магазині</h2><p class="note" style="margin-top:0" id="pvnote"></p><div class="links"><a class="ghost" id="pv1" target="_blank" rel="noopener">Вікно з формою ↗</a><a class="ghost" id="pv2" target="_blank" rel="noopener">Вікно з кодом ↗</a></div></section>
  <section class="card"><h2>Тема магазину</h2><dl class="kv"><dt>Тема</dt><dd id="thname">—</dd><dt>Попап</dt><dd id="thst">—</dd></dl><div class="acts"><button class="ghost" id="inst" hidden>Встановити в тему</button></div></section>
 </div>
</div>
<section class="card" id="pvcard"><div class="pvh"><h2>Як виглядає попап</h2><span class="sp"></span>
  <div class="seg" id="pvstate" role="group" aria-label="Стан вікна"><button type="button" data-v="ask" aria-pressed="true">Форма</button><button type="button" data-v="done" aria-pressed="false">Код</button><button type="button" data-v="chip" aria-pressed="false">Плашка</button></div>
  <div class="seg" id="pvdev" role="group" aria-label="Пристрій"><button type="button" data-v="d" aria-pressed="true">Комп’ютер</button><button type="button" data-v="m" aria-pressed="false">Телефон</button></div></div>
 <div class="pvbox" id="pvbox"><iframe id="pvframe" title="Прев’ю попапа" tabindex="-1" loading="lazy"></iframe></div>
 <p class="note" id="pvcap"></p>
</section>
<details class="how"><summary>Як це працює</summary>
 <p>Попап — частина теми магазину. Форма в ньому — стандартна форма підписки Shopify: e-mail потрапляє в Customers як підписник розсилки з позначками «newsletter» і «popup». Після підписки вікно показує промокод, кнопку «Copy» і кнопку, що застосовує код до кошика.</p>
 <p>Відсоток у заголовку попапа береться з вибраного промокоду — змінили код або його відсоток на сторінці <a href="/promo" id="lnk">Промокоди</a>, збережіть тут ще раз. Якщо вибраний код вимкнути або видалити, попап для всіх зберегти не вдасться, а вже ввімкнений треба вимкнути вручну.</p>
</details>
</main>
<dialog id="dlg"><div class="dh" id="dlgh"></div><div class="db" id="dlgb"></div><div class="da"><button class="ghost" id="dlgx">Скасувати</button><button class="go" id="dlgok">Так</button></div></dialog>
<script>
const KEY=new URLSearchParams(location.search).get('key')||'';const api=(u,o={})=>fetch(u+(u.includes('?')?'&':'?')+'key='+encodeURIComponent(KEY),o);
const $=id=>document.getElementById(id),esc=s=>String(s).replace(/[<>&"]/g,m=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[m]));
const post=(u,b)=>api(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})}).then(r=>r.json()).catch(()=>({ok:false,error:'Сервіс не відповідає.'}));
const MODE={off:['вимкнено','off'],preview:['лише перегляд','sch'],on:['увімкнено для всіх','']};let D=null;
function ask(title,html,ok,fn){$('dlgh').textContent=title;$('dlgb').innerHTML=html;$('dlgok').textContent=ok;$('dlgok').onclick=()=>{$('dlg').close();fn()};$('dlgx').onclick=()=>$('dlg').close();$('dlg').showModal();}
function fail(t){$('err').hidden=!t;$('err').querySelector('p').textContent=t||'';}
const cur=()=>({mode:(document.querySelector('[name=mode]:checked')||{}).value,code:$('code').value});
function dirty(){if(!D)return;const c=cur();$('save').disabled=c.mode===D.cfg.mode&&c.code===D.cfg.code;const r=D.codes.find(x=>x.code===c.code);
 $('codenote').textContent=r?('Попап напише «'+r.percent+'% off». Код '+(r.status==='ACTIVE'?'діє':(r.status==='SCHEDULED'?'запланований, ще не діє':'вимкнений'))+', '+(r.once?'по одному на покупця.':'без обмеження на покупця.')):'Немає промокодів у відсотках — створіть код на сторінці «Промокоди».';}
const PV={state:'ask',dev:innerWidth<700?'m':'d',src:''},PVCAP={ask:'Це бачить новий відвідувач. ',done:'Це бачить відвідувач одразу після підписки. ',chip:'Плашка в кутку сторінки: 14 днів нагадує код тому, хто підписався й закрив вікно. '};
function pvfit(){const b=$('pvbox'),f=$('pvframe'),W=PV.dev==='d'?1200:390,H=PV.dev==='d'?720:780;b.style.maxWidth=PV.dev==='d'?'':'390px';const k=Math.min(1,b.clientWidth/W);f.style.width=W+'px';f.style.height=H+'px';f.style.transform='scale('+k+')';b.style.height=Math.round(H*k)+'px';}
function pv(){if(!D)return;const c=cur(),r=D.codes.find(x=>x.code===c.code);document.querySelectorAll('#pvstate button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===PV.state));document.querySelectorAll('#pvdev button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===PV.dev));
 $('pvcard').hidden=!r;if(!r)return;const src='/popup/preview?state='+PV.state+'&code='+encodeURIComponent(r.code)+'&pct='+encodeURIComponent(r.percent)+'&key='+encodeURIComponent(KEY);pvfit();if(src!==PV.src){PV.src=src;$('pvframe').src=src}
 const same=c.code===D.cfg.code;$('pvcap').textContent=PVCAP[PV.state]+(same?'Код '+r.code+', −'+r.percent+'% — як зараз у налаштуваннях.':'Код '+r.code+', −'+r.percent+'% — ще не збережено.')+' Кнопки в прев’ю не натискаються.';}
document.querySelectorAll('#pvstate button').forEach(b=>b.onclick=()=>{PV.state=b.dataset.v;pv()});document.querySelectorAll('#pvdev button').forEach(b=>b.onclick=()=>{PV.dev=b.dataset.v;pv()});addEventListener('resize',pvfit);
async function load(){let d;try{d=await (await api('/api/popup',{cache:'no-store'})).json()}catch(e){d={ok:false,error:'Сервіс не відповідає.'}}
 if(!d.ok){fail(d.error||'Помилка');return}fail('');D=d;const m=MODE[d.cfg.mode];$('badge').textContent=m[0];$('badge').className='st '+m[1];
 document.querySelectorAll('[name=mode]').forEach(i=>i.checked=i.value===d.cfg.mode);
 $('code').innerHTML=d.codes.map(r=>'<option value="'+esc(r.code)+'"'+(r.code===d.cfg.code?' selected':'')+'>'+esc(r.code)+' — −'+r.percent+'%'+(r.status==='ACTIVE'?'':' (не діє)')+'</option>').join('')||'<option value="">немає кодів</option>';
 $('subs').textContent=d.subscribers;$('pv1').href=d.preview.ask;$('pv2').href=d.preview.done;
 $('pvnote').textContent=d.cfg.mode==='off'?'Посилання запрацюють, коли режим буде «Лише перегляд» або «Увімкнено».':'Відкриваються в справжньому магазині й показують попап одразу.';
 $('thname').textContent=d.theme.theme;$('thst').innerHTML=d.theme.installed?(d.theme.current?'<span class="st">встановлено</span>':'<span class="st sch">встановлено, є новіша версія</span>'):'<span class="st off">не встановлено</span>';
 $('inst').hidden=d.theme.installed&&d.theme.current;$('inst').textContent=d.theme.installed?'Оновити в темі':'Встановити в тему';dirty();pv();}
document.addEventListener('change',e=>{if(e.target.name==='mode'||e.target.id==='code'){dirty();pv()}});
$('reload').onclick=load;
$('save').onclick=()=>{const c=cur(),go=async()=>{$('save').disabled=true;$('msg').textContent='Зберігаю…';$('msg').className='msg';const d=await post('/api/popup',c);if(!d.ok){$('msg').textContent=d.error||'Помилка';$('msg').className='msg bad';dirty();return}$('msg').textContent='Збережено.';$('msg').className='msg ok';load()};
 if(c.mode==='on')ask('Увімкнути попап для всіх відвідувачів?','<p>Кожен новий відвідувач shop.obiimy.world побачить вікно з пропозицією підписатися й отримати код <b>'+esc(c.code)+'</b>.</p><p>Вимкнути можна тут же в будь-який момент.</p>','Увімкнути',go);else go();};
$('inst').onclick=()=>ask($('inst').textContent+'?','<p>У тему магазину буде записано файл попапа, фото й один рядок у макет сторінки (копія макета зберігається). Покупці нічого не побачать, доки показ не ввімкнено.</p>','Так',async()=>{$('inst').disabled=true;const d=await post('/api/popup/install');$('inst').disabled=false;if(!d.ok){fail(d.error||'Помилка');return}load()});
if(KEY){const l=$('lnk');if(l)l.href+='?key='+encodeURIComponent(KEY);}
load();
</script></body></html>"""
