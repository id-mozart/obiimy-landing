#!/usr/bin/env python3
"""«Набори» — a page of the editor service with an XML feed of the gift sets (24.11.2026, the client: «отдельная страничка в том же
маркетинге, где можно будет скачать xml с текущими наборами — наявність, ціни, фото, артикули, описание, всё что у нас есть, и оно
должно самостоятельно обновляться раз в час»). The sets come live from the Horoshop catalogue (catalog/export, every field): the
products shown on the storefront whose own category or any extra section is «Подарунки» (SETS_SECTIONS overrides the list of
sections), gift certificates aside. Nothing is typed by hand — names, prices, discounts, availability, pictures, descriptions and
characteristics are what the site has at the moment of the refresh.

The feed is YML (`yml_catalog` → `shop` → `offers`), the format Ukrainian marketplaces and price aggregators read: one <offer> per
article, `available`, <price> (what the storefront charges) and <oldprice> (the full price when discounted), <picture> × N,
<vendorCode>, names and descriptions in three languages, <param> for every characteristic.

A daemon thread rebuilds the feed once an hour (SETS_REFRESH_SECONDS); a failed refresh keeps the last good feed and the page says
so. Mounted by src/deck-editor.py: GET /sets (the page), GET /api/sets (the rows for the preview, ?refresh=1 rebuilds now),
GET /sets.xml (the feed; ?download=1 saves it as a file) — all behind the manager's key or the page's own login and
password (SETS_LOGIN, SETS_PASSWORD; HTTP Basic), not the advertisers' guest password.

22.12.2026 (the client: «дополнить страницу не только наборами но и всеми товарами — важно проследить чтобы в файле количество
остатков так же было со склада света 1»): the same refresh builds a second feed, GET /products.xml — every product shown on the
storefront, the sets among them, gift certificates aside — and both feeds carry <stock_quantity>: the quantity on the KeyCRM
warehouse «1 Склад Світлана» (id 1, STOCK_WAREHOUSE_ID; Bimp → KeyCRM every 15 min), read the way the «Знижки» page reads it
(src/discountpanel.py: GET /offers/stocks, the site's 44-xx → P-44-xx codes). A product the warehouse system does not know gets no
<stock_quantity>; when KeyCRM does not answer, the last numbers it gave stay and the page says from when they are. `available`
is still the storefront's own presence. /sets.xml keeps its address and its list of sets."""
import html, json, os, pathlib, re, sys, threading, time
import xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); import horoshop as H

EVERY = int(os.environ.get("SETS_REFRESH_SECONDS") or 3600)
SECTIONS = [s.strip().lower() for s in (os.environ.get("SETS_SECTIONS") or "Подарунки").split("|") if s.strip()]   # category paths under «Каталог», as catalog/export names them
SITE = "https://obiimy.world/"
PARAM = {"sklad": "Склад і догляд", "druk": "Друк", "pakuvannja": "Пакування", "kranaVirobnik": "Країна-виробник", "Rozmir": "Розмір"}
_cache = {"at": 0, "tried": 0, "xml": b"", "xml_all": b"", "rows": [], "error": "", "total": 0, "wh": "", "stock_at": 0, "stock_error": ""}
_lock = threading.Lock()

def configured():
    return all(os.environ.get(k) for k in ("HOROSHOP_LOGIN", "HOROSHOP_PASSWORD")) or H.ENV.exists()

def _paths(p):
    """The category paths of a product in Ukrainian: its own category first, then the extra sections."""
    out = [H.L(p.get("parent"), "ua")] + [H.L(a, "ua") for a in (p.get("alt_parent") or [])]
    return [s.strip() for s in out if isinstance(s, str) and s.strip()]

def is_product(p):
    """A product the storefront shows and sells: hidden products, gift certificates and zero-price service lines aside."""
    if not p.get("article") or not int(p.get("display_in_showcase") or 0): return False              # hidden on the site → not current
    return not (str(p["article"]).lower().startswith("gift") or H.effective_uah(p) <= 0)              # gift certificates, service lines

def is_set(p):
    return is_product(p) and any(s.lower() == sec or s.lower().startswith(sec + "/") for s in _paths(p) for sec in SECTIONS)

def _lang(v, lang):
    """One language of a multi-language value, no fallback to another language."""
    if isinstance(v, dict):
        if "value" in v and "id" in v: return _lang(v["value"], lang)
        v = v.get(lang)
    return v.strip() if isinstance(v, str) else ("" if v is None or isinstance(v, (dict, list)) else str(v))

def _text(s):
    """HTML → plain text for a <param>."""
    s = re.sub(r"(?i)<\s*(br|/p|/li|/div|/h\d)\s*/?>", "\n", s or ""); s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return re.sub(r"[ \t ]+", " ", re.sub(r"\s*\n\s*", "\n", s)).strip()

def _clean(s):
    """Characters XML 1.0 does not allow are dropped."""
    return re.sub(r"[^\x09\x0A\x0D\x20-퟿-�\U00010000-\U0010FFFF]", "", s or "")

def _params(p):
    out = []
    src = dict(p.get("characteristics") or {}) if isinstance(p.get("characteristics"), dict) else {}
    if p.get("Rozmir"): src.setdefault("Rozmir", p["Rozmir"])
    for k, v in src.items():
        vals = v if isinstance(v, list) else [v]
        t = "; ".join(x for x in (_text(_lang(i, "ua") or _lang(i, "ru") or _lang(i, "en")) for i in vals) if x)
        if t: out.append((PARAM.get(k, k), t))
    return out

def _currency(p):
    """The product's currency code: the full export gives it as {"id": 1, "value": "UAH"} (until 22.12.2026 the feed printed that dict as is)."""
    c = p.get("currency")
    if isinstance(c, dict): c = c.get("value") or c.get("code") or c.get("title")
    c = str(c or "").strip().upper()
    return c if re.fullmatch(r"[A-Z]{3}", c) else "UAH"

def _stock():
    """The quantities on the chosen KeyCRM warehouse, as the «Знижки» page reads them: ({KeyCRM sku: {"w": {warehouse id: [quantity,
    reserve]}, …}}, warehouse id, its name, when the numbers were taken, an error line). KeyCRM is asked anew on every refresh; when it
    does not answer, the numbers of its last answer stay (with their time), and with none at all the map is empty."""
    import discountpanel as D
    wid = D.STOCK_WAREHOUSE; before = D._stock_cache["at"]
    try:
        import keycrm as K
        if not K.KEY: return {}, wid, "", 0, "не задано KEYCRM_API_KEY"
        st = D.stock_map(force=True)
    except Exception as e:
        return {}, wid, "", 0, f"{type(e).__name__}: {e}"[:200]
    at = D._stock_cache["at"]
    name = next((w["name"] for w in D._stock_cache["warehouses"] if w["id"] == wid), "")
    if not at: return {}, wid, name, 0, "KeyCRM не відповів"
    return st, wid, name, at, ("" if at > before else "KeyCRM не відповів — залишки з попередньої відповіді")

def row(p, st=None, wid=1):
    """A catalogue product → the flat record the feed and the preview are made of. `st` — the warehouse map of _stock()."""
    import discountpanel as D
    price, full = round(H.effective_uah(p), 2), round(H.full_uah(p), 2)
    pres_en = H.presence(p)
    k = D._crm_key(str(p["article"]), st) if st else None; q = st.get(k) if k else None
    return dict(article=str(p["article"]), group=str(p.get("parent_article") or ""), link=p.get("link") or "", is_set=is_set(p),
                stock=(int(round((q["w"].get(str(wid)) or [0])[0])) if q else None), crm_sku=k or "", thumb=D.thumb(p)[0],
                name={l: (_lang(p.get("mod_title"), l) or _lang(p.get("title"), l)) for l in ("ua", "ru", "en")},
                description={l: _lang(p.get("description"), l) for l in ("ua", "ru", "en")},
                price=price, oldprice=full if full > price else 0, discount=float(p.get("discount") or 0), currency=_currency(p),
                available=pres_en == "In stock", presence=_lang(p.get("presence"), "ua") or pres_en,
                category=(_paths(p) or [""])[0], sections=_paths(p), pictures=H._images(p), params=_params(p))

def _when(t, f):
    """A moment in Kyiv time (the server on Railway runs in UTC); the server's own time when the zone database is missing."""
    try:
        import datetime, zoneinfo; return datetime.datetime.fromtimestamp(t, zoneinfo.ZoneInfo("Europe/Kyiv")).strftime(f)
    except Exception: return time.strftime(f, time.localtime(t))

def _num(x): return ("%.2f" % x).rstrip("0").rstrip(".")

def build_xml(rows, at, wh="", stock_at=0):
    root = ET.Element("yml_catalog", date=_when(at, "%Y-%m-%d %H:%M"))
    shop = ET.SubElement(root, "shop")
    if stock_at:
        shop.append(ET.Comment(" stock_quantity — залишок на складі KeyCRM «%s» на %s (за Києвом) " % (_clean(wh).replace("--", "—"), _when(stock_at, "%d.%m.%Y %H:%M"))))
    for tag, val in (("name", "OBIIMY"), ("company", "OBIIMY"), ("url", SITE)): ET.SubElement(shop, tag).text = val
    cur = ET.SubElement(shop, "currencies")
    for c in sorted({r["currency"] for r in rows} | {"UAH"}): ET.SubElement(cur, "currency", id=c, rate="1" if c == "UAH" else "CB")
    cats = {}; ce = ET.SubElement(shop, "categories")
    for r in rows:
        if r["category"] not in cats:
            cats[r["category"]] = str(len(cats) + 1); ET.SubElement(ce, "category", id=cats[r["category"]]).text = _clean(r["category"])
    offers = ET.SubElement(shop, "offers")
    for r in rows:
        attrs = dict(id=r["article"], available="true" if r["available"] else "false")
        if r["group"] and r["group"] != r["article"]: attrs["group_id"] = r["group"]
        o = ET.SubElement(offers, "offer", attrs)
        def add(tag, val, **kw):
            if val not in ("", None): ET.SubElement(o, tag, kw).text = _clean(str(val))
        add("url", r["link"]); add("price", _num(r["price"]))
        if r["oldprice"]: add("oldprice", _num(r["oldprice"]))
        add("currencyId", r["currency"]); add("categoryId", cats[r["category"]])
        for u in r["pictures"]: add("picture", u)
        add("vendor", "OBIIMY"); add("vendorCode", r["article"])
        add("name", r["name"]["ua"] or r["name"]["ru"] or r["name"]["en"]); add("name_ua", r["name"]["ua"]); add("name_ru", r["name"]["ru"]); add("name_en", r["name"]["en"])
        add("description", r["description"]["ua"] or r["description"]["ru"] or r["description"]["en"])
        add("description_ua", r["description"]["ua"]); add("description_ru", r["description"]["ru"]); add("description_en", r["description"]["en"])
        add("presence", r["presence"])
        if r["stock"] is not None: add("stock_quantity", r["stock"])
        if r["discount"]: add("discount", _num(r["discount"]), unit="%")
        for s in r["sections"][1:]: add("section", s)
        for k, v in r["params"]: add("param", v, name=_clean(k))
    ET.indent(root, space=" ")
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="utf-8") + b"\n"

def refresh(products=None):
    """Rebuild the feed from the live catalogue (or from `products`, for tests). On failure the previous feed stays."""
    with _lock:
        _cache["tried"] = time.time()
        try:
            if products is None:
                if not configured(): raise RuntimeError("не задано HOROSHOP_LOGIN / HOROSHOP_PASSWORD")
                products = H.Horoshop().products()
            st, wid, wh, stock_at, stock_error = _stock()
            rows = sorted((row(p, st, wid) for p in products if is_product(p)), key=lambda r: (r["category"], r["group"] or r["article"], r["article"]))
            sets = sorted((r for r in rows if r["is_set"]), key=lambda r: (r["group"] or r["article"], r["article"]))   # the order /sets.xml always had
            now = time.time()
            _cache.update(at=now, rows=rows, xml=build_xml(sets, now, wh, stock_at), xml_all=build_xml(rows, now, wh, stock_at), error="", total=len(products),
                          wh=wh or ("склад KeyCRM id %d" % wid), stock_at=stock_at, stock_error=stock_error)
        except BaseException as e:                                   # H.Horoshop() leaves with SystemExit when the credentials are missing
            if isinstance(e, KeyboardInterrupt): raise
            _cache["error"] = f"{type(e).__name__}: {e}"[:300]; sys.stderr.write(f"sets feed: {_cache['error']}\n")
    return _cache

def _fresh():
    if not _cache["at"] and time.time() - _cache["tried"] > 60: refresh()   # the first request after a start, or after a failed start
    return _cache

def state(force=False):
    """The rows for the preview on the page; `force` rebuilds the feed now (not more often than once a minute)."""
    if force and time.time() - _cache["tried"] > 60: refresh()
    c = _fresh(); fmt = lambda t: _when(t, "%d.%m.%Y %H:%M") if t else ""
    return dict(ok=bool(c["at"]), error=c["error"], at=fmt(c["at"]), next=fmt(max(c["at"], c["tried"]) + EVERY) if c["tried"] else "", every=EVERY,
                count=sum(1 for r in c["rows"] if r["is_set"]), available=sum(1 for r in c["rows"] if r["is_set"] and r["available"]),   # the sets, as before
                total=c["total"], bytes=len(c["xml"]), bytes_all=len(c["xml_all"]), wh=c["wh"], stock_at=fmt(c["stock_at"]), stock_error=c["stock_error"],
                rows=[dict(article=r["article"], name=r["name"]["ua"] or r["name"]["ru"] or r["name"]["en"], price=r["price"], oldprice=r["oldprice"], currency=r["currency"],
                           available=r["available"], presence=r["presence"], link=r["link"], category=r["category"], pictures=len(r["pictures"]),
                           pic=(r["pictures"] or [""])[0], thumb=r["thumb"], set=r["is_set"], stock=r["stock"], crm=r["crm_sku"],
                           described=bool(r["description"]["ua"] or r["description"]["ru"] or r["description"]["en"])) for r in c["rows"]])

def xml(scope="sets"):
    """A feed as bytes — the sets, or with scope "all" every product — or None while there is none (no credentials, or the first export failed)."""
    return _fresh()["xml_all" if scope == "all" else "xml"] or None

def start_scheduler():
    """One export now and then one every EVERY seconds, in a daemon thread; quiet when Horoshop is not configured (a local run)."""
    if not configured(): return
    def loop():
        while True:
            refresh(); time.sleep(EVERY)
    threading.Thread(target=loop, daemon=True).start()

PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Товари й набори — XML</title>
<style>
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--yel:#f4c430;--ok:#1f7a3a;--bad:#b3261e;--warn:#8a5a00;--gold:#9a7430}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1240px;margin:0 auto;padding:28px 20px 60px}h1{font-weight:500;font-size:26px;margin:0}.hd{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:14px}.hd .sp{flex:1}.hid{color:var(--muted);font-size:12.5px}
button.ghost,a.ghost{appearance:none;border:1px solid var(--line);border-radius:999px;background:#fff;color:var(--ink);font:inherit;padding:7px 14px;cursor:pointer;font-size:13.5px;text-decoration:none;display:inline-block}button.ghost:hover,a.ghost:hover{border-color:var(--ink)}
a.main{background:var(--ink);color:#fff;border-color:var(--ink)}a.main:hover{background:#000}button:disabled{opacity:.5;cursor:default}
.seg{display:inline-flex;background:#ece6db;border-radius:999px;padding:3px;margin:0 0 12px}.seg button{appearance:none;border:0;background:transparent;font:inherit;font-size:14px;padding:8px 16px;border-radius:999px;cursor:pointer;color:var(--ink);white-space:nowrap}
.seg button[aria-pressed=true]{background:#fff;box-shadow:0 1px 3px rgba(20,17,16,.14)}.seg button span{color:var(--muted);margin-left:6px;font-variant-numeric:tabular-nums}
.how{font-size:13.5px;color:var(--muted);margin:0 0 12px;max-width:74em}
.panel{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin:0 0 12px}
.stats{display:flex;gap:26px;flex-wrap:wrap;margin-bottom:12px}.stats div{font-size:12.5px;color:var(--muted);letter-spacing:.04em;text-transform:uppercase;max-width:15em}.stats b{display:block;font-size:22px;font-weight:500;color:var(--ink);letter-spacing:0;text-transform:none;font-variant-numeric:tabular-nums}
.wh{font-size:13.5px;margin:0 0 12px;padding:9px 12px;border-radius:10px;background:#fbf9f5;border:1px solid var(--line)}.wh.bad{background:#fbefed;border-color:#efd3cf;color:var(--bad)}
.url{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.url input{flex:1;min-width:240px;border:1px solid var(--line);border-radius:999px;padding:9px 14px;font:13.5px ui-monospace,Menlo,monospace;background:#fbf9f5;color:var(--ink)}
.flt{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 12px}.flt input,.flt select{border:1px solid var(--line);border-radius:999px;padding:10px 16px;font:inherit;background:#fff;color:var(--ink)}.flt input{flex:1;min-width:220px}.flt select{max-width:100%}
.flt input:focus,.flt select:focus,.url input:focus{outline:2px solid var(--yel);border-color:transparent}
.cnt{font-size:12.5px;color:var(--muted);margin:0 0 8px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;overflow:auto}table{width:100%;border-collapse:collapse}th,td{padding:8px 12px;border-top:1px solid var(--line);text-align:left;font-size:14px;vertical-align:middle}th{color:var(--muted);font-weight:500;font-size:12.5px;letter-spacing:.04em;text-transform:uppercase;border-top:0;background:#fbf9f5;white-space:nowrap}
td.i{width:64px}td.i img{width:52px;height:52px;object-fit:cover;border-radius:8px;display:block;background:#f1ece3}td.a{white-space:nowrap;font:13px ui-monospace,Menlo,monospace}td.n a{color:inherit;text-decoration:none}td.n a:hover{text-decoration:underline}td.n small{display:block;color:var(--muted);font-size:12.5px}td.p{white-space:nowrap}td.p s{color:var(--muted);margin-left:6px;font-size:13px}td.c{white-space:nowrap;color:var(--muted)}
th.q,td.q{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}td.q b{font-weight:500;font-size:15px}td.q .z{color:var(--muted)}td.q .no{color:var(--muted);font-size:12.5px}td.q .mis{display:block;color:var(--warn);font-size:12px}
.st{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12.5px;white-space:nowrap}.st.y{background:#e6f3ea;color:var(--ok)}.st.n{background:#f6e7e5;color:var(--bad)}
.msg{font-size:13.5px;margin:8px 0 0;min-height:18px}.msg.ok{color:var(--ok)}.msg.bad{color:var(--bad)}
@media(max-width:700px){main{padding:16px 12px 40px}.stats{gap:16px 22px}.seg{display:flex}.seg button{flex:1;padding:8px 10px}}
</style></head><body><main>
<div class="hd"><h1>Товари й набори — XML</h1><span class="hid" id="at"></span><span class="sp"></span><button class="ghost" id="re">Оновити зараз</button><a class="ghost main" id="dl" href="/products.xml?download=1">Завантажити XML</a></div>
<div class="seg" role="group" aria-label="Який файл"><button id="sc-all" aria-pressed="true">Усі товари<span id="n-all"></span></button><button id="sc-sets" aria-pressed="false">Набори<span id="n-sets"></span></button></div>
<p class="how" id="how"></p>
<section class="panel">
 <div class="stats"><div><b id="s1">—</b><span id="s1l">товарів у файлі</span></div><div><b id="s2">—</b>в наявності на сайті</div><div><b id="s5">—</b><span id="s5l">позицій · штук на складі</span></div><div><b id="s3">—</b>оновлено (за Києвом)</div><div><b id="s4">—</b>наступне оновлення</div></div>
 <p class="wh" id="wh"></p>
 <div class="url"><input id="u" readonly aria-label="Постійне посилання на XML"><button class="ghost" id="cp">Скопіювати посилання</button><a class="ghost" id="op" href="/products.xml" target="_blank" rel="noopener">Відкрити</a></div>
 <p class="msg" id="msg"></p>
</section>
<div class="flt"><input type="search" id="q" placeholder="Пошук: назва або артикул" autocomplete="off" aria-label="Пошук"><select id="cat" aria-label="Категорія"></select><select id="stk" aria-label="Залишок на складі"></select></div>
<p class="cnt" id="cnt"></p>
<div class="card"><table id="t"></table></div>
<script>
const KEY=new URLSearchParams(location.search).get('key')||'';const wk=u=>u+(KEY?(u.includes('?')?'&':'?')+'key='+encodeURIComponent(KEY):'');const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[<>&"]/g,m=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[m]));
const money=(v,c)=>Number(v).toLocaleString('uk-UA',{maximumFractionDigits:2})+' '+(c==='UAH'?'грн':esc(c));
const num=v=>Number(v).toLocaleString('uk-UA');
const http=u=>/^https?:\/\//.test(u||'')?u:'';
let D={},ROWS=[],SCOPE=location.hash==='#sets'?'sets':'all';
const FILE={all:'/products.xml',sets:'/sets.xml'};
function say(t,cls){$('msg').textContent=t||'';$('msg').className='msg '+(cls||'');}
function scoped(){return SCOPE==='sets'?ROWS.filter(r=>r.set):ROWS;}
function uniq(rs){const seen=new Set();return rs.filter(r=>{if(r.stock==null)return false;const k=r.crm||r.article;if(seen.has(k))return false;seen.add(k);return true;});}
function setScope(s,push){SCOPE=s;$('sc-all').setAttribute('aria-pressed',s==='all');$('sc-sets').setAttribute('aria-pressed',s==='sets');
 if(push)history.replaceState(null,'',location.pathname+location.search+(s==='sets'?'#sets':''));
 const f=FILE[s];$('dl').href=wk(f+'?download=1');$('op').href=wk(f);$('u').value=location.origin+wk(f);
 $('how').textContent=s==='sets'?'Подарункові набори, які зараз показані на obiimy.world (розділ «Подарунки»): артикул, назва, ціна і стара ціна, наявність, залишок на складі, усі фото, опис і характеристики. Посилання на цей файл не змінилося.'
  :'Усі товари, які зараз показані на obiimy.world, разом із наборами, без подарункових сертифікатів: артикул, назва, ціна і стара ціна, наявність на сайті, залишок на складі, усі фото, опис і характеристики.';
 $('how').textContent+=' Дані беруться з каталогу сайту й KeyCRM, файл оновлюється сам щогодини. Формат — YML (yml_catalog), його читають маркетплейси й прайс-агрегатори.';
 cats();stats();render();}
function cats(){const cur=$('cat').value;const m=new Map();scoped().forEach(r=>m.set(r.category||'—',(m.get(r.category||'—')||0)+1));
 $('cat').innerHTML='<option value="">Усі категорії</option>'+[...m].sort((a,b)=>a[0].localeCompare(b[0],'uk')).map(([c,n])=>'<option value="'+esc(c)+'">'+esc(c)+' · '+n+'</option>').join('');
 if(m.has(cur))$('cat').value=cur;}
function stats(){const rs=scoped();const ok=!!D.ok;
 $('s1').textContent=ok?num(rs.length):'—';$('s1l').textContent=SCOPE==='sets'?'наборів у файлі':'товарів у файлі';
 $('s2').textContent=ok?num(rs.filter(r=>r.available).length):'—';
 const u=uniq(rs),pos=u.filter(r=>r.stock>0);const have=rs.some(r=>r.stock!=null);
 $('s5').textContent=ok&&have?num(pos.length)+' · '+num(pos.reduce((a,r)=>a+r.stock,0))+' шт.':'—';
 $('s5l').textContent='позицій · штук на складі «'+(D.wh||'1 Склад Світлана')+'»';
 const none=rs.filter(r=>r.stock==null).length;const wh=$('wh');
 if(!ok){wh.textContent='';wh.style.display='none';return;}wh.style.display='';
 if(!have){wh.className='wh bad';wh.textContent='Залишки складу не отримано'+(D.stock_error?' ('+D.stock_error+')':'')+' — у файлі зараз немає <stock_quantity>.';return;}
 wh.className='wh'+(D.stock_error?' bad':'');
 wh.innerHTML='Залишок у файлі — тег <code>&lt;stock_quantity&gt;</code>: кількість на складі KeyCRM <b>«'+esc(D.wh)+'»</b>, дані на '+esc(D.stock_at)+(D.stock_error?' — '+esc(D.stock_error):'')+'.'
  +(none?' '+none+' '+(none===1?'позиції':'позицій')+' немає в обліку складу — для них тегу немає.':'')
  +' Наявність на сайті (<code>available</code>) — як на obiimy.world, від складу не залежить.';}
function stockCell(r){if(r.stock==null)return '<span class="no">немає в обліку</span>';
 return (r.stock>0?'<b>'+num(r.stock)+'</b>':'<span class="z">0</span>')+(r.stock<=0&&r.available?'<span class="mis">на сайті «в наявності»</span>':'');}
function render(){const q=$('q').value.trim().toLowerCase(),c=$('cat').value,k=$('stk').value;
 const rows=scoped().filter(r=>(!q||(r.name+' '+r.article).toLowerCase().includes(q))&&(!c||(r.category||'—')===c)
  &&(!k||(k==='pos'&&r.stock>0)||(k==='zero'&&r.stock!=null&&r.stock<=0)||(k==='mis'&&r.stock!=null&&r.stock<=0&&r.available)||(k==='none'&&r.stock==null)));
 $('cnt').textContent=D.ok?'Показано '+num(rows.length)+' з '+num(scoped().length):'';
 $('t').innerHTML='<tr><th></th><th>Артикул</th><th>Назва</th><th>Ціна</th><th>На сайті</th><th class="q">Склад «'+esc(D.wh||'1 Склад Світлана')+'»</th><th>Фото</th><th>Опис</th></tr>'+rows.map(r=>{const im=http(r.thumb)||http(r.pic);
  return '<tr><td class="i">'+(im?'<img loading="lazy" alt="" src="'+esc(im)+'"'+(http(r.pic)&&im!==r.pic?' data-full="'+esc(r.pic)+'"':'')+'>':'')+'</td><td class="a">'+esc(r.article)+'</td><td class="n">'+(http(r.link)?'<a href="'+esc(r.link)+'" target="_blank" rel="noopener">'+esc(r.name)+'</a>':esc(r.name))+'<small>'+esc(r.category)+'</small></td><td class="p">'+money(r.price,r.currency)+(r.oldprice?'<s>'+money(r.oldprice,r.currency)+'</s>':'')+'</td><td><span class="st '+(r.available?'y':'n')+'">'+esc(r.presence||(r.available?'В наявності':'Немає'))+'</span></td><td class="q">'+stockCell(r)+'</td><td class="c">'+r.pictures+'</td><td class="c">'+(r.described?'є':'—')+'</td></tr>';}).join('');}
$('t').addEventListener('error',e=>{const i=e.target;if(i.tagName==='IMG'&&i.dataset.full){i.src=i.dataset.full;delete i.dataset.full;}},true);   // the site's 120 px thumbnail is missing → the original picture
function show(d){D=d;ROWS=d.rows||[];$('n-all').textContent=d.ok?num(ROWS.length):'';$('n-sets').textContent=d.ok?num(ROWS.filter(r=>r.set).length):'';
 $('s3').textContent=d.at||'—';$('s4').textContent=d.next||'—';$('at').textContent=d.ok?'із '+num(d.total)+' позицій каталогу':'';
 $('stk').innerHTML='<option value="">Залишок: будь-який</option><option value="pos">є на складі</option><option value="zero">0 на складі</option><option value="mis">0 на складі, а на сайті «в наявності»</option><option value="none">немає в обліку складу</option>';
 if(!d.ok)say('Файл ще не зібрано: '+(d.error||'каталог не відповів')+'.','bad');else if(d.error)say('Останнє оновлення не вдалося ('+d.error+') — у файлі дані на '+d.at+'.','bad');else say('');setScope(SCOPE,false);}
async function load(force){$('re').disabled=true;try{const r=await fetch(wk('/api/sets'+(force?'?refresh=1':'')),{cache:'no-store'});show(await r.json());if(force&&!$('msg').textContent)say('Оновлено.','ok');}catch(e){say('Не вдалося завантажити дані.','bad');}$('re').disabled=false;}
$('q').oninput=render;$('cat').onchange=render;$('stk').onchange=render;$('re').onclick=()=>load(true);
$('sc-all').onclick=()=>setScope('all',true);$('sc-sets').onclick=()=>setScope('sets',true);
$('cp').onclick=async()=>{try{await navigator.clipboard.writeText($('u').value);say('Посилання скопійовано.','ok');}catch(e){$('u').select();say('Скопіюйте посилання з поля.','bad');}};
setScope(SCOPE,false);load(false);
</script></body></html>"""


LOGIN = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Товари й набори — вхід · OBIIMY</title>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px;
background:#f7f3ec;color:#141110;font:15px/1.45 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
form{width:100%;max-width:360px;background:#fff;border:1px solid #e6e0d6;border-radius:16px;padding:26px 24px}
.b{font-size:12.5px;letter-spacing:.14em;color:#6b645c}h1{font-weight:500;font-size:24px;margin:4px 0 6px}
p{margin:0 0 16px;font-size:13.5px;color:#6b645c}label{display:block;font-size:13px;color:#6b645c;margin:0 0 12px}
input{display:block;width:100%;margin-top:4px;border:1px solid #e6e0d6;border-radius:10px;padding:11px 12px;font:inherit;background:#fbf9f5}
input:focus{outline:2px solid #f4c430;outline-offset:1px}
button{width:100%;appearance:none;border:0;border-radius:999px;background:#141110;color:#fff;font:inherit;padding:12px;cursor:pointer;margin-top:4px}
button:hover{background:#000}.err{color:#b3261e;font-size:13.5px;margin:0 0 12px}
</style></head><body>
<form method="post" action="/sets/login">
<div class="b">OBIIMY</div><h1>Товари й набори</h1>
<p>Файли з товарами й подарунковими наборами. Введіть логін і пароль цієї сторінки.</p>
<!--ERR-->
<label>Логін<input name="login" autocomplete="username" autocapitalize="none" spellcheck="false" required autofocus></label>
<label>Пароль<input name="password" type="password" autocomplete="current-password" required></label>
<button type="submit">Увійти</button>
</form></body></html>"""


def login_page(wrong=False):
    """The login form of the page (POST /sets/login); wrong → the note that the pair did not match."""
    return LOGIN.replace("<!--ERR-->", '<div class="err" role="alert">Логін або пароль не підходять.</div>' if wrong else "")
