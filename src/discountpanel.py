#!/usr/bin/env python3
"""«Знижки» — a page of the editor service (14.11.2026, «список по коллекциям всех товаров, к каждому процентная или цифровая скидка,
сворачивать по коллекциям, по кнопке применить, текущие скидки показывать»). The list comes live from the Horoshop catalogue
(catalog/export, the fields that matter), grouped by the site's categories; a change is sent with catalog/import, which updates only
the fields it is given. Two kinds of discount, as Horoshop keeps them: a percentage (`discount`) or a fixed amount in гривні
(`price` lowered, the full price kept in `price_old`). Mounted by src/deck-editor.py: GET /discounts, GET|POST /api/discounts.
Shopify has discounts and prices of its own (the same page with ?store=shopify, see «Shopify» below): a Horoshop discount no longer reaches it.
"""
import json, pathlib, re, sys, time, uuid
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); import horoshop as H
LOG = ROOT / "data" / "horoshop" / "discounts-log.jsonl"     # one line per apply or rollback: who (ip, browser), when, each article before → after

def _log_write(entry):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps(entry, ensure_ascii=False) + "\n")

def log_entries(limit=300, store=None):
    """Newest first; an entry rolled back later carries `rolled_back_by` so the page can grey it out. Shopify has a log of its own."""
    f = SHOP_LOG if store == "shopify" else LOG
    if not f.exists(): return []
    rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    undone = {e.get("rollback_of"): e["id"] for e in rows if e.get("rollback_of")}
    for e in rows: e["rolled_back_by"] = undone.get(e["id"])
    return list(reversed(rows))[:limit]

DRAFTS = ROOT / "data" / "horoshop" / "discount-drafts.json"   # named sets of changes (article, kind, value) to apply later (the client, 14.11.2026)

def drafts_list():
    try: return json.loads(DRAFTS.read_text(encoding="utf-8"))
    except Exception: return []

def _drafts_write(rows):
    DRAFTS.parent.mkdir(parents=True, exist_ok=True); DRAFTS.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

def draft_save(body):
    """{name, items, pages?: {page, page_title, add, remove}, id?} → a new draft, or the draft with that id (or the same name) overwritten.
    `pages` is the storefront section (добірка) the draft is for and which articles it puts on or takes off that page (the client, 15.11.2026:
    «важно, чтобы можно было сохранить черновик для конкретной добірки»)."""
    name = str(body.get("name") or "").strip()[:80]; items = [i for i in (body.get("items") or []) if i.get("article")]
    pg = body.get("pages") or {}
    try: page = int(pg.get("page") or 0)
    except (TypeError, ValueError): page = 0
    pages = dict(page=page, page_title=str(pg.get("page_title") or "")[:120], add=[str(a) for a in (pg.get("add") or [])], remove=[str(a) for a in (pg.get("remove") or [])]) if page else None
    if pages and not (pages["add"] or pages["remove"]): pages = None
    if not name: return dict(ok=False, error="Назвіть чернетку.")
    if not items and not pages: return dict(ok=False, error="Немає змін для збереження.")
    rows = drafts_list(); now = time.strftime("%Y-%m-%d %H:%M")
    clean = [dict(article=str(i["article"]), kind=(i.get("kind") or "none"), value=float(i.get("value") or 0)) for i in items]
    hit = next((d for d in rows if d["id"] == body.get("id")), None) or next((d for d in rows if d["name"].lower() == name.lower()), None)
    if hit: hit.update(name=name, items=clean, pages=pages, updated=now)
    else: rows.insert(0, dict(id=uuid.uuid4().hex[:8], name=name, items=clean, pages=pages, created=now, updated=now))
    _drafts_write(rows); return dict(ok=True, drafts=rows)

def draft_delete(body):
    rows = [d for d in drafts_list() if d["id"] != body.get("id")]; _drafts_write(rows); return dict(ok=True, drafts=rows)

def _state(p):
    st = {"price": float(p.get("price") or 0), "price_old": float(p.get("price_old") or 0), "discount": float(p.get("discount") or 0)}
    if "alt_parent" in p: st["alt_parent"] = _alt_ids(p)
    return st

def _alt_ids(p): return [int(a["id"]) for a in (p.get("alt_parent") or []) if isinstance(a, dict) and a.get("id")]
def _parent_id(p):
    a = p.get("parent"); return int(a["id"]) if isinstance(a, dict) and a.get("id") else None

CATALOG_ROOT = 97   # the «Каталог» section of obiimy.world; every storefront page («SALE», «Новинки», collections…) sits under it
def pages_list(h):
    """The catalogue sections from pages/export (id, path under «Каталог»): the pages a product can be added to. Horoshop has no API to
    create a section (pages/import → UNDEFINED_FUNCTION, 14.11.2026), so a new page such as «Чорна п’ятниця» is made once in the admin."""
    raw = h.call("pages/export", {}); pg = raw.get("pages", raw) if isinstance(raw, dict) else raw
    by = {int(x["id"]): x for x in pg}
    def path(i):
        out = []; cur = by.get(i)
        while cur and int(cur["id"]) != CATALOG_ROOT and cur.get("parent") is not None:
            out.append(H.L(cur.get("title"), "ua") or str(cur["id"])); cur = by.get(int(cur["parent"]))
        return " / ".join(reversed(out)) if cur and int(cur["id"]) == CATALOG_ROOT else None
    res = []
    for i, x in by.items():
        t = path(i)
        if t and i != CATALOG_ROOT: res.append(dict(id=i, title=t, image=x.get("image")))
    return sorted(res, key=lambda r: r["title"])

FIELDS = ["article", "parent_article", "title", "mod_title", "price", "price_old", "discount", "parent", "alt_parent", "display_in_showcase", "presence", "currency", "link", "images", "gallery_common"]

def thumb(p):
    """The site's own 120 px thumbnail of the first picture: …/images/<n>/<name>_+<hash>.jpg → …/images/<n>/120x120l80nn0/<name>.webp (falls back to the original in the page)."""
    pics = (p.get("images") or []) + (p.get("gallery_common") or [])
    if not pics: return "", ""
    import re
    m = re.match(r"(https://[^/]+/content/images/\d+/)(.+?)(?:_\+[0-9a-f]+)?\.(jpe?g|png|webp)$", pics[0])
    return (f"{m.group(1)}120x120l80nn0/{m.group(2)}.webp" if m else pics[0]), pics[0]

def full_uah(p):
    return max(float(p.get("price") or 0), float(p.get("price_old") or 0))

STOCK_WAREHOUSE = int(__import__("os").environ.get("STOCK_WAREHOUSE_ID") or 1)   # the warehouse the page opens with: KeyCRM «1 Склад Світлана» (the client, 14.11.2026); any other warehouse, or several, can be picked on the page (15.11.2026)
_stock_cache = {"at": 0, "map": {}, "warehouses": []}

def _crm_key(article, keys):
    """The site's article → the code the warehouse uses: 44-xx and 44-xx-D became P-44-xx there, a few spellings differ."""
    if article in keys: return article
    m = re.match(r"^44-(\d+)(-D)?$", article)
    if m and f"P-44-{m.group(1)}{m.group(2) or ''}" in keys: return f"P-44-{m.group(1)}{m.group(2) or ''}"
    alt = {"140-15-6": "140/15-6"}.get(article)
    return alt if alt in keys else None

def stock_map(force=False):
    """{sku in KeyCRM: {"w": {warehouse id: [quantity, reserve]}, "all": [quantity, reserve]}} from GET /offers/stocks?filter[details]=true
    (Bimp → KeyCRM every 15 min); the warehouses seen, with their names, land in _stock_cache["warehouses"]. Cached 10 minutes; an empty
    map when KeyCRM is not configured or fails — the page then shows no stock values."""
    import keycrm as K
    if not force and time.time() - _stock_cache["at"] < 600: return _stock_cache["map"]
    out, whs = {}, {}
    try:
        if K.KEY:
            page = 1
            while page <= 40:
                r = K.api("GET", "/offers/stocks", params={"limit": 50, "page": page, "filter[details]": "true"}); data = r.get("data") or []
                for x in data:
                    if not x.get("sku"): continue
                    w = {}
                    for it in x.get("warehouse") or []:
                        try: wid = int(it.get("id") or 0)
                        except (TypeError, ValueError): continue
                        if not wid: continue
                        whs.setdefault(wid, str(it.get("name") or wid).strip())
                        w[str(wid)] = [float(it.get("quantity") or 0), float(it.get("reserve") or 0)]
                    out[x["sku"]] = {"w": w, "all": [float(x.get("quantity") or 0), float(x.get("reserve") or 0)]}
                if len(data) < 50: break
                page += 1
        _stock_cache.update(at=time.time(), map=out, warehouses=[{"id": i, "name": n} for i, n in sorted(whs.items(), key=lambda kv: (kv[0] != STOCK_WAREHOUSE, kv[1].lower()))])
    except Exception as e:
        sys.stderr.write(f"keycrm stocks: {e}\n")
    return _stock_cache["map"] or out

CAT_FILE = ROOT / "data" / "horoshop" / "discounts-catalog.json"   # the last catalogue the page got: shown when Horoshop does not answer
_cat = {"at": 0, "data": None}
CAT_TTL = int(__import__("os").environ.get("DISCOUNTS_CACHE_TTL") or 300)   # seconds; a local design session sets hours, not to spend Horoshop's hourly request limit

def rows(force=False):
    """The catalogue for the page, asked from Horoshop at most once in five minutes (its API allows a limited number of requests an
    hour; 04.12.2026 the limit was hit and the page showed an error). «Оновити» and every write ask anew. When Horoshop refuses, the
    previous catalogue is returned with `stale` — a line for the page that says so and from when it is."""
    if not force and _cat["data"] and time.time() - _cat["at"] < CAT_TTL: return _cat["data"]
    if not force and not _cat["data"] and CAT_FILE.exists() and time.time() - CAT_FILE.stat().st_mtime < CAT_TTL:   # right after a restart: the file is fresh enough
        try: _cat.update(at=CAT_FILE.stat().st_mtime, data=json.loads(CAT_FILE.read_text(encoding="utf-8"))); return _cat["data"]
        except ValueError: pass
    try: d = _rows_live()
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt): raise
        old = _cat["data"]
        if not old and CAT_FILE.exists():
            try: old = json.loads(CAT_FILE.read_text(encoding="utf-8"))
            except ValueError: old = None
        if not old: raise RuntimeError(str(e)) if isinstance(e, SystemExit) else e
        m = re.search(r"Retry after (\d+) seconds", str(e))
        why = ("ліміт запитів до Хорошопу на годину вичерпано, спробуйте за %d хв" % (int(m.group(1)) // 60 + 1)) if m else str(e)[:160]
        return dict(old, stale="Хорошоп зараз не відповідає (%s). Показано попередню версію каталогу — на %s; ціни й знижки могли змінитися." % (why, old.get("at", "?")))
    _cat.update(at=time.time(), data=d)
    try: CAT_FILE.parent.mkdir(parents=True, exist_ok=True); CAT_FILE.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    except OSError: pass
    return d

def _rows_live():
    """The catalogue as the page needs it: one row per article, the category path (the product type), the full price, the current discount,
    the price the storefront charges, the stock on every KeyCRM warehouse and the storefront sections the product sits in."""
    h = H.Horoshop(); prods = h.products(includedParams=FIELDS); rate = h.rates().get("USD") or 35.5
    st = stock_map(); out = []; pages = pages_list(h); cnt = {}; wcnt = {}; sc = H.scope_items()
    for p in prods:
        if not p.get("article"): continue
        price = float(p.get("price") or 0); old = float(p.get("price_old") or 0); pct = float(p.get("discount") or 0)
        full = max(price, old); now = price * (1 - pct / 100)
        kind = "pct" if pct else ("amt" if old > price else "")
        k = _crm_key(p["article"], st); q = st.get(k) if k else None      # None → not in the warehouse system
        if q:
            for wid, qr in q["w"].items():
                if qr[0] > 0: wcnt[wid] = wcnt.get(wid, 0) + 1
        pid = _parent_id(p); pg_ids = sorted({*( [pid] if pid else [] ), *_alt_ids(p)})
        for i in pg_ids: cnt[i] = cnt.get(i, 0) + 1
        out.append(dict(scope=(sc.get(p["article"]) or {}).get("scope") or "both", pages=pg_ids, main_page=pid, stock=(q["w"] if q else None), stock_all=(q["all"] if q else None), crm_sku=k,
                        article=p["article"], parent=p.get("parent_article") or p["article"], name=(H.L(p.get("mod_title"), "ua") or H.L(p.get("title"), "ua")).strip(), name_en=H.name(p, "en"),
                        category=H.L(p.get("parent"), "ua") or "—", collections=[H.L(a, "ua") for a in p.get("alt_parent") or [] if H.L(a, "ua").startswith("Колекції/")],
                        full=full, now=round(now, 2), pct=pct, amt=round(full - now, 2), kind=kind, shown=int(p.get("display_in_showcase") or 0),
                        presence=H.presence(p), link=p.get("link") or "", thumb=thumb(p)[0], pic=thumb(p)[1]))
    out.sort(key=lambda r: (r["category"], r["parent"], r["article"]))
    bysku = {}
    for r in out:
        if r["crm_sku"]: bysku.setdefault(r["crm_sku"], []).append(r["article"])
    for r in out: r["same_sku"] = [a for a in bysku.get(r["crm_sku"] or "", []) if a != r["article"]]   # site articles that share one warehouse code (44-xx and P-44-xx): one physical stock, counted once in sums
    for pg in pages: pg["count"] = cnt.get(pg["id"], 0)
    whs = [dict(w, skus=wcnt.get(str(w["id"]), 0)) for w in _stock_cache["warehouses"]]
    return dict(ok=True, at=time.strftime("%Y-%m-%d %H:%M"), rate=rate, rows=out, pages=pages, warehouses=whs,
                stock_at=time.strftime("%H:%M", time.localtime(_stock_cache["at"])) if _stock_cache["at"] else None, warehouse=STOCK_WAREHOUSE)

def _import(h, prods, plan):
    res = h.call("catalog/import", {"products": prods}) if prods else {}
    log = {l.get("article"): l for l in (res.get("log") or [])}
    for pl in plan:
        l = log.get(pl["article"]); pl["result"] = "; ".join(m.get("message", "") for m in (l or {}).get("info", [])) if l else pl.get("error", "немає відповіді")

def apply(body, who=None):
    """Discounts, prices and pages of the tab the request came from, then the «де продається» changes; one answer for the page."""
    sc = scope_apply(body, who) if body.get("scope") else None
    rest = bool(body.get("items") or body.get("prices") or ((body.get("pages") or {}).get("add") or (body.get("pages") or {}).get("remove")))
    if sc is not None and (not sc.get("ok") or not rest): return sc
    r = shop_apply(body, who) if body.get("store") == "shopify" else _apply(body, who)
    if sc and r.get("ok"): r["applied"] = r.get("applied", 0) + sc["applied"]; r["plan"] = sc["plan"] + r.get("plan", [])
    return r

def _apply(body, who=None):
    """body = {items: [{article, kind: 'pct'|'amt'|'none', value}], pages: {page, add: [articles], remove: [articles]}} → one catalog/import.
    A percentage clears any amount discount and vice versa; page membership is written as the whole `alt_parent` list of the product
    (the section ids it already has, plus or minus the chosen page). Every call is logged with the previous and the new values, so it
    can be rolled back from the page."""
    items = body.get("items") or []; pg = body.get("pages") or {}
    try: page = int(pg.get("page") or 0)
    except (TypeError, ValueError): page = 0
    add = [str(a) for a in (pg.get("add") or [])] if page else []; remove = [str(a) for a in (pg.get("remove") or [])] if page else []
    if not items and not add and not remove: return dict(ok=False, error="Немає змін.")
    h = H.Horoshop(); cur = {p["article"]: p for p in h.products(includedParams=["article", "price", "price_old", "discount", "mod_title", "title", "parent", "alt_parent"]) if p.get("article")}
    page_title = next((x["title"] for x in pages_list(h) if x["id"] == page), str(page)) if page else ""
    prods, plan = [], []
    for a in sorted(set(add) | set(remove)):
        p = cur.get(a)
        if not p: plan.append(dict(article=a, error="не знайдено")); continue
        ids = _alt_ids(p); op = "add" if a in add else "remove"
        if op == "remove" and _parent_id(p) == page: plan.append(dict(article=a, error=f"«{page_title}» — основна категорія товару, прибрати можна лише в адмінці")); continue
        new = sorted(set(ids) | {page}) if op == "add" else [i for i in ids if i != page]
        if new == ids: continue
        prods.append({"article": a, "alt_parent": [{"id": i} for i in new]})
        plan.append(dict(article=a, name=(H.L(p.get("mod_title"), "ua") or H.L(p.get("title"), "ua")).strip(), before={"alt_parent": ids}, after={"alt_parent": new, "page": page, "page_title": page_title, "op": op}))
    for it in items:
        a = str(it.get("article") or "").strip(); p = cur.get(a)
        if not p: plan.append(dict(article=a, error="не знайдено")); continue
        full = full_uah(p); kind = it.get("kind") or "none"
        try: v = float(it.get("value") or 0)
        except ValueError: v = 0
        nm = (H.L(p.get("mod_title"), "ua") or H.L(p.get("title"), "ua")).strip()
        if kind == "pct":
            if not 0 < v < 100: plan.append(dict(article=a, name=nm, error=f"знижка у відсотках має бути від 1 до 99, а не {it.get('value')}")); continue
            upd = {"article": a, "price": full, "price_old": 0, "discount": round(v, 2)}
        elif kind == "amt":
            if not 0 < v < full: plan.append(dict(article=a, name=nm, error=f"знижка в гривнях має бути меншою за повну ціну {full:.0f}, а не {it.get('value')}")); continue
            upd = {"article": a, "price": round(full - v, 2), "price_old": full, "discount": 0}
        else: upd = {"article": a, "price": full, "price_old": 0, "discount": 0}
        st = _state(p); st.pop("alt_parent", None)
        prods.append(upd); plan.append(dict(article=a, name=(H.L(p.get("mod_title"), "ua") or H.L(p.get("title"), "ua")).strip(), before=st, after={k: v for k, v in upd.items() if k != "article"}))
    merged = {}
    for u in prods: merged.setdefault(u["article"], {"article": u["article"]}).update(u)   # price and page changes of one article in one import row
    prods = list(merged.values())
    _import(h, prods, plan); _cat["at"] = 0
    entry = dict(id=uuid.uuid4().hex[:10], at=time.strftime("%Y-%m-%d %H:%M:%S"), kind="apply", who=who or {}, items=plan, applied=len(prods), page=page_title or None)
    _log_write(entry)
    return dict(ok=True, applied=len(prods), plan=plan, entry_id=entry["id"])

def rollback(body, who=None):
    if body.get("store") == "shopify": return shop_rollback(body, who)
    return _rollback(body, who)

def _rollback(body, who=None):
    """body = {id} → every article of that log entry gets its `before` values back (price, price_old, discount); logged as its own entry."""
    eid = str(body.get("id") or ""); entries = {e["id"]: e for e in log_entries(100000)}
    e = entries.get(eid)
    if not e: return dict(ok=False, error="Запис журналу не знайдено.")
    if e.get("rolled_back_by"): return dict(ok=False, error="Цей запис уже відкочено.")
    h = H.Horoshop(); cur = {p["article"]: p for p in h.products(includedParams=["article", "price", "price_old", "discount", "mod_title", "title", "parent", "alt_parent"]) if p.get("article")}
    prods, plan = [], []
    for it in e["items"]:
        a = it["article"]; b = it.get("before"); p = cur.get(a)
        if not b or not p: plan.append(dict(article=a, error="не знайдено")); continue
        upd = {"article": a}; before = {}
        if "price" in b: upd.update({"price": b["price"], "price_old": b["price_old"], "discount": b["discount"]}); before.update({k: v for k, v in _state(p).items() if k != "alt_parent"})
        if "alt_parent" in b: upd["alt_parent"] = [{"id": i} for i in b["alt_parent"]]; before["alt_parent"] = _alt_ids(p)
        after = {k: v for k, v in upd.items() if k != "article"}
        if "alt_parent" in after: after["alt_parent"] = b["alt_parent"]; after["page_title"] = (it.get("after") or {}).get("page_title", ""); after["op"] = "undo"
        prods.append(upd); plan.append(dict(article=a, name=it.get("name", ""), before=before, after=after))
    merged = {}
    for u in prods: merged.setdefault(u["article"], {"article": u["article"]}).update(u)
    prods = list(merged.values())
    _import(h, prods, plan); _cat["at"] = 0
    entry = dict(id=uuid.uuid4().hex[:10], at=time.strftime("%Y-%m-%d %H:%M:%S"), kind="rollback", rollback_of=eid, who=who or {}, items=plan, applied=len(prods))
    _log_write(entry)
    return dict(ok=True, applied=len(prods), plan=plan, entry_id=entry["id"])

# ─── Shopify: its own discounts and prices (04.12.2026, «отдельно применять скидки для шопифай и для хорошопа, и цены тоже») ───
# The same page with ?store=shopify. Figures are whole dollars. The full price follows Horoshop (гривні ÷ the site's rate) until an own
# price is typed in; the discount is Shopify's own and never comes from Horoshop. Both live in data/horoshop/shopify-prices.json
# (horoshop.shop_overrides), which the sync reads, so a sync does not undo them. «Застосувати» writes the file and the Shopify variants at once.
SHOP_LOG = ROOT / "data" / "horoshop" / "discounts-log-shopify.jsonl"
SHOP_URL = "https://shop.obiimy.world/products/"
_shop_cache = {"at": 0, "rows": None, "pages": None}
SHOP_COL_URL = "https://shop.obiimy.world/collections/"

def _num(gid): return int(str(gid).rsplit("/", 1)[-1])

def shop_pages(force=False):
    """The promo pages of Shopify: its manual collections (the ones with no rules; every collection that mirrors the site is a smart
    one by tag, so the two kinds never mix). → [{id, gid, title, handle, url, count, products: [product gid]}], kept two minutes."""
    if not force and _shop_cache["pages"] is not None and time.time() - _shop_cache["at"] < 120: return _shop_cache["pages"]
    shop = H._shop(); out = []
    for c in shop.gql("{ collections(first: 250) { nodes { id handle title ruleSet { appliedDisjunctively } } } }")["collections"]["nodes"]:
        if c.get("ruleSet"): continue
        ids, cur = [], None
        while True:
            d = shop.gql("query($id: ID!, $c: String) { collection(id: $id) { products(first: 250, after: $c) { pageInfo { hasNextPage endCursor } nodes { id } } } }", {"id": c["id"], "c": cur})["collection"]["products"]
            ids += [n["id"] for n in d["nodes"]]
            if not d["pageInfo"]["hasNextPage"]: break
            cur = d["pageInfo"]["endCursor"]
        out.append(dict(id=_num(c["id"]), gid=c["id"], title=c["title"], handle=c["handle"], url=SHOP_COL_URL + c["handle"], count=len(ids), products=ids))
    _shop_cache["pages"] = sorted(out, key=lambda x: x["title"].lower())
    return _shop_cache["pages"]

def shop_page_create(body):
    """{title} → a new manual collection, published to every sales channel like the rest. It is reachable by its address at once and
    stands in no menu until someone puts it there — a hidden promo page."""
    title = str(body.get("title") or "").strip()[:120]
    if not title: return dict(ok=False, error="Назвіть сторінку.")
    if any(x["title"].lower() == title.lower() for x in shop_pages(True)): return dict(ok=False, error="Промосторінка з такою назвою вже є.")
    shop = H._shop()
    r = shop.gql("mutation($i: CollectionInput!) { collectionCreate(input: $i) { collection { id handle title } userErrors { field message } } }", {"i": {"title": title}})["collectionCreate"]
    if r["userErrors"]: return dict(ok=False, error="Shopify: " + "; ".join(e["message"] for e in r["userErrors"]))
    c = r["collection"]; pubs = [n["id"] for n in shop.gql("{ publications(first: 20) { nodes { id } } }")["publications"]["nodes"]]
    e = shop.gql("mutation($id: ID!, $in: [PublicationInput!]!) { publishablePublish(id: $id, input: $in) { userErrors { field message } } }", {"id": c["id"], "in": [{"publicationId": x} for x in pubs]})["publishablePublish"]["userErrors"]
    _shop_cache["pages"] = None
    page = dict(id=_num(c["id"]), gid=c["id"], title=c["title"], handle=c["handle"], url=SHOP_COL_URL + c["handle"], count=0)
    with open(SHOP_LOG, "a", encoding="utf-8") as f: f.write(json.dumps(dict(id=uuid.uuid4().hex[:10], at=time.strftime("%Y-%m-%d %H:%M:%S"), kind="apply", who={}, items=[], applied=0, store="shopify", page="створено «%s»" % title), ensure_ascii=False) + "\n")
    return dict(ok=True, page=page, warning=("не опубліковано: " + "; ".join(x["message"] for x in e)) if e else None)

def _shop_pages_write(pg, plan):
    """{page, add: [articles], remove: [articles]} → the products of those articles put on or taken off the promo page. A Shopify
    collection holds products, not sizes: every article of a product goes together. → number of articles written."""
    try: page = int(pg.get("page") or 0)
    except (TypeError, ValueError): page = 0
    add = [str(a) for a in (pg.get("add") or [])]; remove = [str(a) for a in (pg.get("remove") or [])]
    if not page or not (add or remove): return 0, None
    col = next((x for x in shop_pages(True) if x["id"] == page), None)
    if not col:
        for a in add + remove: plan.append(dict(article=a, error="промосторінки вже немає в Shopify"))
        return 0, None
    sv = _shop_variants(); shop = H._shop(); n = 0
    for op, arts in (("add", add), ("remove", remove)):
        ids, items = [], []
        for a in arts:
            hit = sv.get(a)
            if not hit: plan.append(dict(article=a, error="немає в Shopify")); continue
            inside = hit[0]["id"] in col["products"]
            if inside == (op == "add"): continue
            item = dict(article=a, name=hit[0]["title"], before={"page": page, "in": inside}, after={"page": page, "page_title": col["title"], "op": op}); plan.append(item); items.append(item)
            if hit[0]["id"] not in ids: ids.append(hit[0]["id"])
        if not ids: continue
        m = "collectionAddProducts" if op == "add" else "collectionRemoveProducts"
        try:
            r = shop.gql("mutation($id: ID!, $p: [ID!]!) { %s(id: $id, productIds: $p) { userErrors { field message } } }" % m, {"id": col["gid"], "p": ids})[m]
            err = "; ".join(e["message"] for e in r["userErrors"])
        except Exception as e: err = f"{type(e).__name__}: {e}"[:200]
        for item in items: item["result"] = ("Shopify: " + err) if err else "оновлено"
        if not err: n += len(items)
    _shop_cache["pages"] = None
    return n, col["title"]

def _shop_variants(force=False):
    """{article: (product, variant)} of the Shopify products that are not archived; the catalogue is kept for two minutes."""
    if force or not _shop_cache["rows"] or time.time() - _shop_cache["at"] > 120: _shop_cache.update(rows=H.shopify_products(), at=time.time())
    sv = {}
    for pr in _shop_cache["rows"]:
        if pr["status"] == "ARCHIVED": continue
        for v in pr["variants"]["nodes"]:
            if v.get("sku"): sv.setdefault(v["sku"].strip(), (pr, v))
    for sku in list(sv):
        if H.alias(sku) not in sv: sv[H.alias(sku)] = sv[sku]
    return sv

def _seed_rows(hrows):
    """The Horoshop rows of the page as catalogue rows, enough for horoshop.shop_overrides to write the first file."""
    return [dict(article=r["article"], price=(r["full"] if r["kind"] != "amt" else r["now"]), price_old=(r["full"] if r["kind"] == "amt" else 0), discount=r["pct"]) for r in hrows]

def shop_rows(force=False):
    d = rows(force); rate = d["rate"]; sv = _shop_variants(force); ovs = H.shop_overrides(_seed_rows(d["rows"]), rate) or {}; out = []
    pgs = shop_pages(force)
    for r in d["rows"]:
        hit = sv.get(r["article"])
        if not hit: continue
        pr, v = hit; ov = ovs.get(r["article"]) or {}; p = {"price": r["full"]}
        now, full = H.shop_price(p, rate, ov); kind = ov.get("kind") or ""
        if now >= full: kind = ""
        live = float(v["price"]); live_full = float(v.get("compareAtPrice") or 0) or live
        solo = r.get("scope") == "shopify"                          # sold only in Shopify: its price is the one Shopify has, not Horoshop's
        if solo:
            full, now = int(round(max(live, live_full))), int(round(live)); kind = (kind if kind == "pct" and now < full else ("amt" if now < full else ""))
            ov = dict(ov, price=full, value=(ov.get("value") if kind == "pct" else full - now))
        out.append(dict(r, pages=[x["id"] for x in pgs if pr["id"] in x["products"]], pid=pr["id"], main_page=None, link=SHOP_URL + pr["handle"], shown=int(pr["status"] == "ACTIVE"), hs=dict(full=r["full"], now=r["now"], kind=r["kind"], pct=r["pct"]),
                        base=H.shop_base(p, rate), own=(int(round(float(ov["price"]))) if ov.get("price") else None), full=full, now=now, kind=kind,
                        pct=(float(ov.get("value") or 0) if kind == "pct" else 0), amt=(full - now if kind else 0), live=[live, live_full], pending=bool(not solo and (abs(live - now) >= .5 or abs(live_full - full) >= .5))))
    return dict(d, rows=out, pages=[{k: x[k] for k in ("id", "title", "handle", "url", "count")} for x in pgs], store="shopify")

def _shop_fmt(now, full, ov):
    """An override in the shape the log of the page prints (the Horoshop one): price, price_old, discount — here in dollars."""
    if (ov.get("kind") == "pct") and now < full: return dict(price=full, price_old=0, discount=float(ov.get("value") or 0), ov=ov)
    return dict(price=now, price_old=(full if now < full else 0), discount=0, ov=ov)

def _shop_write(want, who, kind, extra=None, pages=None):
    """want = {article: the new override {price, kind, value}} → the Shopify variants and the file. One log entry, as on the Horoshop side."""
    d = rows(); rate = d["rate"]; hr = {r["article"]: r for r in d["rows"]}; sv = _shop_variants(True)   # the catalogue the page shows (even the previous one when Horoshop refuses): a Shopify write must not wait for Horoshop
    ovs = dict(H.shop_overrides(_seed_rows(d["rows"]), rate) or {})
    plan, byprod = [], {}
    for a, new in want.items():
        r = hr.get(a); hit = sv.get(a)
        if "error" in new: plan.append(dict(article=a, name=(r or {}).get("name", ""), error=new["error"])); continue
        if not r or not hit: plan.append(dict(article=a, error="немає в Хорошопі або в Shopify")); continue
        pr, v = hit; p = {"price": r["full"]}; old = ovs.get(a) or dict(price=None, kind="", value=0)
        if r.get("scope") == "shopify":                             # sold only in Shopify: the base is the price Shopify has now
            lf = int(round(max(float(v["price"]), float(v.get("compareAtPrice") or 0)))); ln = int(round(float(v["price"])))
            old = dict(price=lf, kind=("amt" if ln < lf else ""), value=(lf - ln if ln < lf else 0))
            if not new.get("price"): new = dict(new, price=lf)
        base = H.shop_base(p, rate); full = int(round(float(new["price"]))) if new.get("price") else base
        if new.get("kind") == "pct" and not 0 < float(new.get("value") or 0) < 100: plan.append(dict(article=a, name=r["name"], error="знижка у відсотках має бути від 1 до 99")); continue
        if new.get("kind") == "amt" and not 0 < float(new.get("value") or 0) < full: plan.append(dict(article=a, name=r["name"], error=f"знижка в доларах має бути меншою за повну ціну ${full}")); continue
        now, full = H.shop_price(p, rate, new); b_now, b_full = H.shop_price(p, rate, old)
        item = dict(article=a, name=r["name"], before=_shop_fmt(b_now, b_full, old), after=_shop_fmt(now, full, new))
        plan.append(item); byprod.setdefault(pr["id"], []).append((item, {"id": v["id"], "price": f"{now:.2f}", "compareAtPrice": (f"{full:.2f}" if full > now else None)}, new))
    shop = H._shop()
    applied = 0
    for pid, rows_ in byprod.items():
        try:
            res = shop.gql("""mutation($pid: ID!, $v: [ProductVariantsBulkInput!]!) { productVariantsBulkUpdate(productId: $pid, variants: $v) {
                  productVariants { id } userErrors { field message } } }""", {"pid": pid, "v": [x[1] for x in rows_]})["productVariantsBulkUpdate"]
            err = "; ".join(e["message"] for e in res["userErrors"])
        except Exception as e: err = f"{type(e).__name__}: {e}"[:200]
        for item, _, new in rows_:
            if err: item["result"] = "Shopify: " + err; continue
            item["result"] = "оновлено"; applied += 1; a = item["article"]
            if new.get("price") or new.get("kind"): ovs[a] = dict(price=new.get("price") or None, kind=new.get("kind") or "", value=float(new.get("value") or 0))
            else: ovs.pop(a, None)
        time.sleep(0.25)
    H.shop_overrides_save(ovs); _shop_cache["at"] = 0; ptitle = None
    for pg in pages or []:
        n, t = _shop_pages_write(pg, plan); applied += n; ptitle = ptitle or t
    entry = dict(id=uuid.uuid4().hex[:10], at=time.strftime("%Y-%m-%d %H:%M:%S"), kind=kind, who=who or {}, items=plan, applied=applied, store="shopify", page=ptitle, **(extra or {}))
    SHOP_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(SHOP_LOG, "a", encoding="utf-8") as f: f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return dict(ok=True, applied=applied, plan=plan, entry_id=entry["id"])

def shop_apply(body, who=None):
    """body = {items: [{article, kind: 'pct'|'amt'|'none', value}], prices: [{article, price: dollars or null}]} — a discount and/or an own
    full price for Shopify. `price: null` gives the price back to Horoshop (гривні ÷ rate)."""
    items = {str(i.get("article") or "").strip(): i for i in (body.get("items") or [])}; prices = {str(i.get("article") or "").strip(): i for i in (body.get("prices") or [])}
    pg = body.get("pages") or {}; haspg = bool(pg.get("page") and (pg.get("add") or pg.get("remove")))
    if not items and not prices and not haspg: return dict(ok=False, error="Немає змін.")
    ovs = H.shop_overrides() or {}; want = {}
    for a in list(dict.fromkeys(list(prices) + list(items))):
        new = dict(ovs.get(a) or dict(price=None, kind="", value=0))
        try:
            if a in prices:
                pv = prices[a].get("price"); pv = float(str(pv).replace(",", ".")) if pv not in (None, "", 0) else 0
                if pv and not 1 <= pv < 100000: raise ValueError
                new["price"] = int(round(pv)) if pv else None
            if a in items:
                k = items[a].get("kind") or "none"; v = float(str(items[a].get("value") or 0).replace(",", "."))
                new.update(kind=(k if k in ("pct", "amt") else ""), value=(v if k in ("pct", "amt") else 0))
        except (TypeError, ValueError): new = dict(error="значення не розібрати")
        want[a] = new
    return _shop_write(want, who, "apply", pages=[pg] if haspg else None)

def shop_rollback(body, who=None):
    eid = str(body.get("id") or ""); entries = {e["id"]: e for e in log_entries(100000, "shopify")}; e = entries.get(eid)
    if not e: return dict(ok=False, error="Запис журналу не знайдено.")
    if e.get("rolled_back_by"): return dict(ok=False, error="Цей запис уже відкочено.")
    done = [it for it in e["items"] if it.get("before") and it.get("result") == "оновлено"]
    want = {it["article"]: dict((it["before"].get("ov") or {})) for it in done if "ov" in it["before"]}
    back = {}                                                     # page id → what to undo: the articles put on go off, and the other way round
    for it in done:
        if "page" in it["before"]:
            b = back.setdefault(it["before"]["page"], dict(page=it["before"]["page"], add=[], remove=[])); b["add" if it["before"]["in"] else "remove"].append(it["article"])
    if not want and not back: return dict(ok=False, error="У цьому записі немає чого відкочувати.")
    return _shop_write(want, who, "rollback", dict(rollback_of=eid), pages=list(back.values()))

# ─── where a product is sold (04.12.2026) ───
SCOPES = {"both": "обидва магазини", "horoshop": "лише Хорошоп", "shopify": "лише Shopify"}

def scope_apply(body, who=None):
    """body.scope = [{article, scope: both | horoshop | shopify}] — where the product is sold. All sizes of one product go together.
    «лише Хорошоп» hides the product in Shopify (DRAFT); «лише Shopify» hides it on obiimy.world (display_in_showcase = 0); «обидва»
    puts back what was there before. A one-store product is skipped by every step of the sync (horoshop.one_store). Logged in the
    log of the tab it was changed on; not part of a rollback — it is switched back by hand."""
    want = {str(i.get("article") or "").strip(): i.get("scope") for i in (body.get("scope") or []) if i.get("scope") in SCOPES}
    if not want: return dict(ok=True, applied=0, plan=[])
    h = H.Horoshop(); cur = {p["article"]: p for p in h.products(includedParams=["article", "parent_article", "display_in_showcase", "title", "mod_title"]) if p.get("article")}
    fam = {}
    for a, p in cur.items(): fam.setdefault(p.get("parent_article") or a, []).append(a)
    for a, v in list(want.items()):
        if a in cur:
            for b in fam[cur[a].get("parent_article") or a]: want.setdefault(b, v)
    items = H.scope_items(); sv = _shop_variants(True); plan = []; hs_upd = {}; shop_upd = {}
    for a, new in want.items():
        p = cur.get(a)
        if not p: plan.append(dict(article=a, error="не знайдено")); continue
        rec = dict(items.get(a) or {}); old = rec.get("scope") or "both"
        if new == old: continue
        hit = sv.get(a); shown = int(p.get("display_in_showcase") or 0)
        if old == "shopify": hs_upd[a] = int(rec.get("hs_shown", 1))                       # back on the site as it was
        if old == "horoshop" and hit: shop_upd[hit[0]["id"]] = rec.get("shop_status") or "ACTIVE"
        if new == "shopify": rec["hs_shown"] = hs_upd.pop(a, shown); hs_upd[a] = 0
        if new == "horoshop" and hit: rec["shop_status"] = shop_upd.pop(hit[0]["id"], hit[0]["status"]); shop_upd[hit[0]["id"]] = "DRAFT"
        if new == "both": items.pop(a, None)
        else: items[a] = dict(rec, scope=new)
        plan.append(dict(article=a, name=(H.L(p.get("mod_title"), "ua") or H.L(p.get("title"), "ua")).strip(), after={"op": "scope", "page_title": SCOPES[new], "was": SCOPES[old]}, result="оновлено"))
    notes = []
    hs_upd = {a: v for a, v in hs_upd.items() if int(cur[a].get("display_in_showcase") or 0) != v}
    if hs_upd:
        try: h.call("catalog/import", {"products": [{"article": a, "display_in_showcase": v} for a, v in hs_upd.items()]})
        except Exception as e: notes.append(f"Хорошоп: {e}"[:200])
    if shop_upd:
        shop = H._shop()
        for pid, status in shop_upd.items():
            try:
                r = shop.gql("mutation($p: ProductUpdateInput!){ productUpdate(product: $p){ userErrors { field message } } }", {"p": {"id": pid, "status": status}})["productUpdate"]
                if r["userErrors"]: notes.append("Shopify: " + "; ".join(e["message"] for e in r["userErrors"]))
            except Exception as e: notes.append(f"Shopify: {e}"[:200])
            time.sleep(0.25)
    if notes:
        for it in plan: it["result"] = "; ".join(notes)
        return dict(ok=False, error="Не записано: " + "; ".join(notes), plan=plan)
    H.scope_save(items); _shop_cache["at"] = 0; _cat["at"] = 0
    entry = dict(id=uuid.uuid4().hex[:10], at=time.strftime("%Y-%m-%d %H:%M:%S"), kind="scope", who=who or {}, items=plan, applied=len(plan), store=body.get("store") or "horoshop")
    f = SHOP_LOG if body.get("store") == "shopify" else LOG
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "a", encoding="utf-8") as fh: fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return dict(ok=True, applied=len(plan), plan=plan, hidden_on_site=sum(1 for v in hs_upd.values() if v == 0), drafted_in_shopify=sum(1 for v in shop_upd.values() if v == "DRAFT"))

# ─── the rows on the screen as a PDF (04.12.2026 «вигрузка добірки у пдф», «ціни саме з юсд цін з хорошопу»; 05.12.2026 «не ті знижки —
# робити компактною таблицею і виводити поточну вибірку на екрані») ───
def selection_html(body):
    """body = {store, title, rows: [{article, full, now, pct}]} — what the page shows right now, in its order and with the prices and
    discounts as they stand in the table (a change not yet written counts too). → a compact A4 table: picture, article, English name,
    price, full price, discount. Dollars: for Horoshop the гривня figures ÷ the site's rate, whole dollars (what its storefront shows
    in USD); for Shopify the figures are dollars already. The discount is printed as it is set — a percentage stays that percentage
    (15 % is «−15%», not the 14 % that two rounded dollar prices would give); an amount discount is the difference in dollars.
    → (html, title, count) or raises ValueError with a message for the manager."""
    import html as E
    shopify = body.get("store") == "shopify"; d = shop_rows() if shopify else rows(); rate = d["rate"]
    by = {r["article"]: r for r in d["rows"]}; want = [x for x in (body.get("rows") or []) if isinstance(x, dict) and x.get("article") in by][:3000]
    if not want: raise ValueError("На екрані немає товарів для PDF.")
    def usd(v): return int(round(float(v))) if shopify else H.usd(float(v), rate)
    trs = []
    for i, x in enumerate(want, 1):
        r = by[x["article"]]
        try: full, now = usd(x.get("full", r["full"])), usd(x.get("now", r["now"])); pct = float(x.get("pct") or 0)
        except (TypeError, ValueError): full, now, pct = usd(r["full"]), usd(r["now"]), 0
        off = full > now
        disc = (f"−{pct:g}%" if 0 < pct < 100 else f"−${full - now}") if off else ""
        img = f'<img src="{E.escape(r["thumb"].replace("120x120l80nn0", "72x72l85nn0"))}" alt="">' if r.get("thumb") else ""   # a 72 px picture: Chromium embeds pictures losslessly, a bigger one makes a heavy file
        trs.append(f'<tr><td class="i">{i}</td><td class="t">{img}</td><td class="a">{E.escape(r["article"])}</td><td class="n">{E.escape(r.get("name_en") or r["name"])}</td>'
                   f'<td class="p"><b>${now}</b></td><td class="p o">{("$%d" % full) if off else ""}</td><td class="p d">{disc}</td></tr>')
    site = "shop.obiimy.world" if shopify else "obiimy.world"
    title = str(body.get("title") or "").strip()[:120] or "Price list"
    fonts = (ROOT / "brand" / "fonts").as_uri(); logo = (ROOT / "brand" / "logo-ink.svg").as_uri()
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{E.escape(title)}</title><style>
@font-face{{font-family:M;font-weight:400;src:url({fonts}/Montserrat-Regular.ttf)}}@font-face{{font-family:M;font-weight:500;src:url({fonts}/Montserrat-Medium.ttf)}}@font-face{{font-family:M;font-weight:600;src:url({fonts}/Montserrat-SemiBold.ttf)}}
@page{{size:A4;margin:12mm 11mm 12mm}}*{{box-sizing:border-box}}body{{margin:0;font:400 8.5pt/1.25 M,Helvetica,Arial,sans-serif;color:#141110}}
header{{display:flex;align-items:flex-end;gap:14px;border-bottom:1px solid #141110;padding-bottom:8px;margin-bottom:4px}}header img{{height:24px}}header h1{{font:500 15pt/1.1 M;margin:0;flex:1;text-align:right}}
.m{{color:#6b645c;font-size:8pt;margin:0 0 8px;text-align:right}}
table{{width:100%;border-collapse:collapse}}thead{{display:table-header-group}}tr{{break-inside:avoid}}
th{{text-align:left;font-weight:500;font-size:7pt;text-transform:uppercase;letter-spacing:.04em;color:#6b645c;padding:4px 6px;border-bottom:1px solid #141110}}
td{{padding:1.5px 6px;border-bottom:1px solid #e6e0d6;vertical-align:middle}}
.i{{width:7mm;color:#9a9288;font-size:7pt;text-align:right}}.t{{width:7.5mm;padding:1px 2px}}.t img{{width:6mm;height:6mm;object-fit:cover;border-radius:2px;display:block;background:#f1ece3}}
.a{{width:27mm;color:#6b645c;font-size:7.5pt;white-space:nowrap}}.p{{width:17mm;text-align:right;white-space:nowrap}}th.p{{text-align:right}}.p b{{font-weight:600;font-size:9pt}}.o{{color:#6b645c;text-decoration:line-through}}th.o{{text-decoration:none}}.d{{color:#b3261e;font-weight:500}}
footer{{margin-top:8px;color:#6b645c;font-size:8pt;display:flex;justify-content:space-between}}
</style></head><body><header><img src="{logo}" alt="OBIIMY"><h1>{E.escape(title)}</h1></header>
<p class="m">{len(trs)} items · prices in USD as of {time.strftime("%d.%m.%Y")}</p>
<table><thead><tr><th class="i">#</th><th class="t"></th><th>Article</th><th>Product</th><th class="p">Price</th><th class="p o">Full price</th><th class="p">Discount</th></tr></thead><tbody>{"".join(trs)}</tbody></table>
<footer><span>{site}</span><span>{time.strftime("%d.%m.%Y")}</span></footer></body></html>"""
    return doc, title, len(trs)

PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Знижки</title>
<style>
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--yel:#f4c430;--ok:#1f7a3a;--bad:#b3261e;--mark:#fff3c4}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1160px;margin:0 auto;padding:28px 20px 120px}h1{font-weight:500;font-size:26px;margin:0}.sub{color:var(--muted);margin:0 0 14px;font-size:14px}
.hd{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-bottom:14px}.hd .sp{flex:1}.hd .hid{font-size:13px}
details{background:#fff;border:1px solid var(--line);border-radius:12px;margin:0 0 10px;overflow:hidden}summary{cursor:pointer;list-style:none;padding:12px 16px;display:flex;gap:12px;align-items:center;font-weight:500}summary::-webkit-details-marker{display:none}
summary::before{content:"▸";color:var(--muted);transition:transform .15s}details[open] summary::before{transform:rotate(90deg)}summary .n{color:var(--muted);font-weight:400;font-size:13px}summary .d{margin-left:auto;font-weight:400;font-size:13px;color:var(--ok)}
.how{font-size:14px;color:var(--muted)}.how summary{font-size:14px;font-weight:400;padding:10px 16px}.how p{margin:0 16px 12px 36px}
.panel{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px;margin:0 0 12px;display:flex;flex-direction:column;gap:10px;z-index:5}@media(min-width:900px){.panel{position:sticky;top:58px;box-shadow:0 6px 18px rgba(0,0,0,.05)}}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.row .sp{flex:1}
.search{flex:1;min-width:240px;position:relative}.search input{width:100%;border:1px solid var(--line);border-radius:999px;padding:10px 38px 10px 38px;font:inherit;font-size:15px;background:#fbf9f5}.search input:focus{outline:2px solid var(--yel);border-color:transparent;background:#fff}
.search .ico{position:absolute;left:14px;top:50%;transform:translateY(-50%);color:var(--muted);pointer-events:none}.search .x{position:absolute;right:8px;top:50%;transform:translateY(-50%);border:0;background:#eee8dd;border-radius:999px;width:24px;height:24px;cursor:pointer;color:var(--muted);line-height:1;font-size:15px}.search .x:hover{color:var(--bad)}
.search kbd{position:absolute;right:10px;top:50%;transform:translateY(-50%);font:12px/1 inherit;color:var(--muted);border:1px solid var(--line);border-radius:5px;padding:2px 6px;background:#fff;pointer-events:none}
.pop{position:relative;margin:0;border:0;background:none;border-radius:0;overflow:visible}.pop summary{padding:6px 11px;border:1px solid var(--line);border-radius:999px;background:#fff;font-weight:400;font-size:13.5px;color:var(--muted);gap:5px;white-space:nowrap}.pop summary::before{content:none}.pop summary b{color:var(--ink);font-weight:500;max-width:220px;overflow:hidden;text-overflow:ellipsis}.pop summary::after{content:"▾";font-size:11px;opacity:.7}
.pop[open] summary{border-color:var(--ink)}.pop.on summary{background:var(--ink);border-color:var(--ink);color:#e9e3d9}.pop.on summary b{color:#fff}
.pop.g summary{border-color:transparent;background:none;padding:4px 6px;font-size:13px}#gpops{gap:2px;margin-left:auto;flex:none}.pop.g[open] summary{border-color:var(--line)}
.menu{position:absolute;top:calc(100% + 6px);left:0;z-index:20;background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 12px 32px rgba(0,0,0,.12);padding:8px;min-width:300px;max-width:min(92vw,520px);max-height:420px;overflow:auto}.pop.w .menu{min-width:420px}.pop.r .menu{left:auto;right:0}
.mi{display:flex;gap:8px;align-items:center;padding:6px 8px;border-radius:8px;cursor:pointer;font-size:14px;color:var(--ink);white-space:normal}.mi:hover{background:var(--paper)}.mi input{width:16px;height:16px;accent-color:#141110;flex:none;margin:0}.mi span:first-of-type{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ms{width:100%;border:1px solid var(--line);border-radius:8px;padding:7px 10px;font:inherit;font-size:14px;margin:0 0 6px;background:#fbf9f5}.ms:focus{outline:2px solid var(--yel);border-color:transparent}.mh{font-size:12px;color:var(--muted);padding:2px 8px 6px}.mi .n{flex:none;color:var(--muted);font-size:12px;white-space:nowrap;padding-left:10px}.menu hr{border:0;border-top:1px solid var(--line);margin:6px 0}.menu .mb{display:flex;gap:8px;align-items:center;padding:4px 8px 2px;font-size:13.5px;color:var(--muted);flex-wrap:wrap}.menu .mb input.v{width:64px}
.sum{color:var(--muted);font-size:13.5px}.sum b{color:var(--ink);font-weight:500}
@media(max-width:700px){.panel{padding:10px 12px;gap:8px;border-radius:12px}.hd{margin-bottom:10px}.pop summary{padding:5px 10px;font-size:13px}.pop summary b{max-width:120px}.menu{position:fixed;left:12px;right:12px;top:auto;min-width:0;max-width:none}
.bar{flex-wrap:wrap;gap:8px;padding:10px 12px}.bar .cnt{width:100%;text-align:center;font-size:13px}.bar button.go,.bar button.ghost{padding:9px 16px;font-size:14px}.bar .msg{width:100%;text-align:center}main{padding:18px 12px 150px}td.pic{display:none}}
mark{background:var(--mark);color:inherit;padding:0 1px;border-radius:2px}
input.v.err{outline:2px solid var(--bad);border-color:transparent}.np{color:var(--muted);font-size:12.5px;white-space:nowrap}.np b{color:var(--ok);font-weight:500}
td.stock{cursor:default;position:relative}td.stock .brk{display:none;position:absolute;right:6px;top:calc(100% - 4px);z-index:8;min-width:220px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px 12px;box-shadow:0 10px 28px rgba(0,0,0,.12);font-weight:400;font-size:12.5px;color:var(--ink);text-align:left;white-space:pre-line}td.stock.open .brk{display:block}.dup{color:var(--muted);font-size:11.5px}
dialog{border:0;border-radius:16px;padding:0;max-width:720px;width:calc(100vw - 32px);box-shadow:0 24px 64px rgba(0,0,0,.25)}dialog::backdrop{background:rgba(20,17,16,.45)}.dh{padding:18px 22px 6px;font-size:18px;font-weight:500}.db{padding:0 22px;max-height:60vh;overflow:auto;font-size:14px}.db table{margin:8px 0}.db td{padding:5px 8px;font-size:13.5px}.db .sec{font-weight:500;margin:12px 0 2px}.db td:nth-child(2){width:55%}.db td:not(:nth-child(2)){white-space:nowrap}dialog button:focus-visible{outline:2px solid var(--yel);outline-offset:2px}.da{display:flex;gap:10px;justify-content:flex-end;padding:14px 22px 18px;border-top:1px solid var(--line);margin-top:10px}
.pill{display:inline-flex;gap:6px;align-items:center;border-radius:999px;padding:5px 11px;font-size:13px;background:var(--yel);cursor:pointer;border:0;font:inherit}
.pop.mode.on summary{background:var(--yel);border-color:var(--yel);color:var(--ink)}.pop.mode.on summary b{color:var(--ink)}
@media(hover:none){#qk{display:none}}@media(max-width:700px){.pop.w .menu{min-width:0}.menu{max-height:60vh}details[data-g]{overflow:visible}details[data-g] table{display:block;overflow-x:auto;white-space:nowrap}.gfill{padding-left:16px}.gfill .clear{display:none}details[data-g] th:first-child,col.c-pic{display:none}td.name{white-space:normal;min-width:180px}td.stock .brk{right:auto;left:0}}
.empty{margin-bottom:10px}
#pdfbtn{max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#pdfbtn:disabled{opacity:.5;cursor:default}.stores{display:inline-flex;border:1px solid var(--line);border-radius:999px;padding:2px;background:#fff}.stores a{padding:7px 16px;border-radius:999px;font-size:14px;color:var(--ink);text-decoration:none}.stores a.on{background:var(--ink);color:#fff}
body.shopify .noshop{display:none!important}td.own input.v{width:70px}td.own .hid{display:block}col.c-own{width:110px}.uh{display:block}.pend{color:var(--bad);font-size:12px;display:block}
.gfill{display:flex;gap:8px;align-items:center;padding:0 16px 10px 36px;font-size:13px;color:var(--muted);flex-wrap:wrap}.gfill input{width:70px}
table{width:100%;border-collapse:collapse}th,td{padding:7px 10px;border-top:1px solid var(--line);text-align:left;vertical-align:middle;font-size:14px}th{color:var(--muted);font-weight:500;font-size:12px;text-transform:uppercase;letter-spacing:.04em}
td.num,th.num{text-align:right;white-space:nowrap}td.art{color:var(--muted);font-size:12.5px;white-space:nowrap}td.pic{width:56px;padding:4px 6px}td.pic img{width:48px;height:48px;object-fit:cover;border-radius:8px;background:#f1ece3;display:block}td.pic span{display:block;width:48px;height:48px;border-radius:8px;background:#f1ece3}td.pgc{width:40px;text-align:center}td.pgc input{width:18px;height:18px;accent-color:#141110}td.name a{color:inherit;text-decoration:none}td.name a:hover{text-decoration:underline}td.name .cat{display:block;color:var(--muted);font-size:12px}
.cur{white-space:nowrap}td.stock{white-space:nowrap;font-weight:500}td.stock.zero{color:var(--bad)}.cur b{font-weight:500;color:var(--ok)}.cur s{color:var(--muted)}.hid{color:var(--muted);font-size:12px}
input.v{width:64px;border:1px solid var(--line);border-radius:8px;padding:6px 8px;font:inherit;text-align:right;background:#fff}input.v:focus{outline:2px solid var(--yel);border-color:transparent}
td.nd{white-space:nowrap}table{table-layout:fixed}col.c-pic{width:56px}col.c-pg{width:84px}col.c-art{width:96px}col.c-pr{width:100px}col.c-st{width:96px}col.c-cur{width:125px}col.c-nd{width:215px}col.c-sc{width:176px}td.sc select.k{width:100%;max-width:none;font-size:13px;padding:6px}
main{max-width:1560px}col.c-pic{width:64px}col.c-pg{width:76px}col.c-art{width:128px}col.c-pr{width:112px}col.c-own{width:104px}col.c-st{width:112px}col.c-cur{width:168px}col.c-nd{width:252px}
td.art{white-space:normal;overflow-wrap:anywhere}.tg{display:block;font-size:11.5px;line-height:1.3}td.name{overflow-wrap:anywhere}td.nd{white-space:nowrap}td.nd .np{display:block;margin-top:3px;min-height:0}td.nd .np:empty{display:none}td.nd .clear{padding:4px 6px}
td.own input.v{width:100%}td.own input::placeholder{color:#b9b2a6}td.num .uh,td.num .pend{white-space:nowrap}.cur{white-space:normal}.cur b,.cur s,.cur .hid{white-space:nowrap}td.stock .dup{white-space:normal;font-weight:400}
@media(min-width:701px){details[data-g]{overflow-x:auto}details[data-g]>table{min-width:1300px}body.shopify details[data-g]>table{min-width:1410px}}th{overflow:hidden;text-overflow:ellipsis}@media(max-width:700px){table{table-layout:auto}}tr.changed td{background:var(--mark)}select.k{border:1px solid var(--line);border-radius:999px;padding:6px 10px;font:inherit;font-size:13.5px;background:#fff;color:var(--ink);max-width:240px}td select.k{border-radius:8px;padding:6px}
.clear{border:0;background:none;color:var(--muted);cursor:pointer;font-size:13px;padding:4px 6px}.clear:hover{color:var(--bad)}
.bar{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid var(--line);padding:12px 20px;display:flex;gap:16px;align-items:center;justify-content:center;box-shadow:0 -6px 24px rgba(0,0,0,.06);z-index:6}
.bar .cnt{color:var(--muted);font-size:14px}button.go{appearance:none;border:0;border-radius:999px;background:var(--yel);color:var(--ink);font:inherit;font-weight:500;padding:12px 26px;cursor:pointer}button.go:disabled{background:#d9d3c8;color:#8a8378;cursor:default}
button.ghost{appearance:none;border:1px solid var(--line);border-radius:999px;background:#fff;color:var(--ink);font:inherit;padding:11px 18px;cursor:pointer}button.ghost.sm{padding:6px 12px;font-size:13px}
.msg{font-size:14px}.msg.ok{color:var(--ok)}.msg.bad{color:var(--bad)}#load{color:var(--muted);padding:6px 0 0}.sk{height:46px;background:#efe9df;border-radius:12px;margin:0 0 10px;animation:sk 1.2s ease-in-out infinite}@keyframes sk{50%{opacity:.55}}
#logbox,#draftbox{margin-top:28px}#logbox summary,#draftbox summary{font-weight:500}.bar .ghost:disabled{opacity:.5;cursor:default}.le{padding:10px 16px;border-top:1px solid var(--line);font-size:14px}.le.undone{opacity:.55}.le .h{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.le .h b{font-weight:500}.le .h .k{font-size:12px;border-radius:999px;padding:2px 8px;background:#f1ece3;color:var(--muted)}.le .h .k.rb{background:#fde7e4;color:var(--bad)}.le .h button{margin-left:auto}
.le ul{margin:6px 0 0;padding-left:18px;color:var(--muted);font-size:13px}.le li b{color:var(--ink);font-weight:500}
.empty{padding:28px;text-align:center;color:var(--muted);background:#fff;border:1px solid var(--line);border-radius:12px}

/* 05.12.2026, round 2 of the audit */
.gfill{color:var(--ink);gap:8px;padding:2px 16px 12px 36px}.gfill .gl{font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--muted)}.gl2,.will i{font-style:normal}#ctx .n{display:none}.gfill .gbr{flex-basis:100%;height:0}.gfill input{width:76px}
button.ghost.warn{color:var(--bad);border-color:#ecc9c5}button.ghost.warn:hover{background:#fdf1ef}.acts:not(:has(button:not([hidden]))){display:none}
td.cur{white-space:nowrap}.cur .was{color:var(--muted);text-decoration:line-through;font-size:12.5px}.cur .will{display:block;color:var(--ink)}.cur .will b{color:var(--ok)}
td.stock .q.low{display:inline-block;min-width:22px;padding:0 6px;border-radius:999px;background:#fde7e4;color:var(--bad);text-align:center}td.fp .uh{display:inline;white-space:nowrap}td.fp .pend{display:block}
td.pic img{cursor:zoom-in}#cnt{border:0;background:none;font:inherit;cursor:default}.bar:not(.idle) #cnt{cursor:pointer}#cnt u{color:var(--ink);text-underline-offset:3px;margin-left:6px}#cnt b{color:var(--ink);font-weight:500}
#ctx{display:none}col.c-pg{width:70px}body.shopify col.c-pg{width:98px}col.c-art{width:112px}col.c-st{width:100px}col.c-cur{width:150px}col.c-nd{width:246px}col.c-own{width:96px}
@media(min-width:701px){details[data-g]>table{min-width:1220px}body.shopify details[data-g]>table{min-width:1320px}}
/* a table header that stays under the filter panel while a long group scrolls (the page must be wide enough for the table not to scroll sideways) */
@media(min-width:1340px){body:not(.shopify) details[data-g]{overflow:visible}body:not(.shopify) details[data-g] th{position:sticky;top:calc(58px + var(--ph,150px));z-index:4;background:#fff;box-shadow:0 1px 0 var(--line)}}
@media(min-width:1440px){body.shopify details[data-g]{overflow:visible}body.shopify details[data-g] th{position:sticky;top:calc(58px + var(--ph,150px));z-index:4;background:#fff;box-shadow:0 1px 0 var(--line)}}
/* 05.12.2026, round 3 of the audit */
.bar.idle:has(.msg:empty){display:none}#at{flex-basis:100%;order:9;margin-top:-4px}.hd .sp{order:1}.hd #reload{order:2}.hd #tolog{order:3}.hd #pdfbtn{order:4}
.tot{gap:8px 10px}.tot .sum{margin-right:4px}td.stock .q.low{min-width:0;padding:0;background:none;font-weight:600}
td.nd .rm{color:var(--ink);text-decoration:underline;text-decoration-color:#cfc7b8;text-underline-offset:3px}.menu .mb .clear{color:var(--ink);text-decoration:underline;text-underline-offset:3px}.menu .mb.done{display:none}
body.shopify col.c-pg{width:116px}th{white-space:nowrap}
@media(min-width:1340px){body:not(.shopify) details[data-g] th{top:calc(57px + var(--ph,150px))}}@media(min-width:1440px){body.shopify details[data-g] th{top:calc(57px + var(--ph,150px))}}
details.gact{border:0;border-radius:0;margin:0;background:none;overflow:visible}details.gact>summary{display:none}
td.pic img,td.pic span{width:52px;height:52px}col.c-pic{width:68px}body.shopify col.c-own{width:112px}
/* a finger on the desktop table (a tablet lying on its side): bigger targets */
@media(pointer:coarse) and (min-width:1100px){td.nd input.v,td.own input.v,select.k{min-height:42px;font-size:15px}td.nd .rm{min-height:42px;padding:0 12px;border:1px solid var(--line);border-radius:999px;text-decoration:none;background:#fff}td.pgc input{width:26px;height:26px}.pop summary{min-height:42px}button.ghost.sm{min-height:42px}}
/* 05.12.2026 — the page on a tablet and a phone: a row is a card, nothing scrolls sideways */
#ftog{display:none;flex:none}#ftog b{display:inline-block;min-width:18px;padding:0 5px;margin-left:4px;border-radius:999px;background:var(--ink);color:#fff;font-weight:500;font-size:12px;line-height:18px;text-align:center}
#savedraft .n{display:none}.hd{row-gap:10px}
@media(max-width:1099px){
 main{padding:18px 14px 130px}details[data-g]{overflow:visible}details[data-g]>table,body.shopify details[data-g]>table{display:block;min-width:0;table-layout:auto;white-space:normal}
 details[data-g] colgroup,details[data-g] tr:not([data-a]){display:none}details[data-g] tbody{display:block}
 /* tablet: two rows — what the product is and costs, then what you do with it */
 tr[data-a]{display:grid;grid-template-columns:64px minmax(0,1.5fr) minmax(0,.9fr) minmax(0,.7fr) minmax(0,1.1fr) auto;gap:6px 14px;align-items:start;padding:12px 16px;border-top:1px solid var(--line)}tr.changed{background:var(--mark)}
 body.shopify tr[data-a]{grid-template-columns:64px minmax(0,1.4fr) minmax(0,.9fr) minmax(0,.7fr) minmax(0,.6fr) minmax(0,1fr) auto}
 tr[data-a] td{display:block;border:0;padding:0;width:auto;background:none!important;text-align:left;white-space:normal;min-width:0}
 td[data-l]::before{content:attr(data-l);display:block;font-size:11px;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);font-weight:400;margin-bottom:2px;white-space:nowrap}
 td.pic{grid-column:1;grid-row:1/3;width:64px;padding:0}td.pic img,td.pic span{width:64px;height:64px}td.name{grid-column:2;grid-row:1;font-weight:500}td.art{grid-column:2;grid-row:2;align-self:center}
 td.fp{grid-column:3;grid-row:1}td.stock{grid-column:4;grid-row:1}td.cur{grid-column:5;grid-row:1;white-space:normal}
 td.pgc{grid-column:6;grid-row:1;width:auto;text-align:center}td.pgc input{width:28px;height:28px;margin:2px 8px}
 td.nd{grid-column:3/5;grid-row:2;white-space:nowrap}td.sc{grid-column:5/7;grid-row:2}td.nd[data-l]::before,td.sc[data-l]::before{display:none}
 body.shopify td.own{grid-column:4;grid-row:1}body.shopify td.stock{grid-column:5}body.shopify td.cur{grid-column:6}body.shopify td.pgc{grid-column:7}body.shopify td.nd{grid-column:3/6}body.shopify td.sc{grid-column:6/8}
 td.nd input.v{width:76px;min-height:44px;font-size:16px}td.nd select.k,td.sc select.k{min-height:44px;font-size:15px}td.sc select.k{max-width:200px;width:100%}td.own input.v{width:100%;max-width:96px;min-height:36px;font-size:15px}
 td.nd .rm{min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:999px;background:#fff;text-decoration:none;margin-left:4px}td.nd .np{display:block;white-space:normal;font-size:12px}
 td.stock .brk{right:auto;left:0}.gfill{padding:0 16px 12px}.gfill input,.gfill select,.gfill button{min-height:44px}.gfill select.k{font-size:15px}
 #ttl .w{display:none}.menu{max-height:60vh}
 summary{padding:14px 16px;min-height:52px}.pop summary{min-height:44px;padding:9px 14px}.search input{min-height:44px;font-size:16px}button.ghost.sm{min-height:44px;padding:8px 14px}.stores a{padding:11px 16px}.mi{min-height:44px}.menu .clear{min-height:40px;padding:0 10px}.menu .mb.done{display:flex;justify-content:flex-end;position:sticky;bottom:-8px;background:#fff;padding:8px}
 #ctx:not([hidden]){display:flex;position:fixed;top:52px;left:0;right:0;z-index:40;width:100%;margin:0;gap:10px;align-items:center;justify-content:space-between;min-height:44px;padding:6px 16px;border:0;border-bottom:1px solid var(--line);border-radius:0;background:#fff;box-shadow:0 6px 14px -8px rgba(0,0,0,.25);font:inherit;font-size:13.5px;color:var(--muted);cursor:pointer;text-align:left}
 #ctx span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#ctx b{color:var(--ink);font-weight:500}#ctx em{font-style:normal;color:var(--ink);white-space:nowrap;flex:none}.panel{position:static}
}
@media(max-width:700px){
 main{padding:14px 10px 40px}h1{font-size:22px}.hd{gap:8px;align-items:center}.hd h1{flex:none}.hd .sp{display:block;flex:0 0 100%;height:0;margin:-4px 0}#ttl .w{display:none}#at{font-size:12px;margin-top:0}.hd .w{display:none}.hd button.ghost.sm{padding:8px 12px;flex:1 1 0;justify-content:center;text-align:center}.stores{margin-right:auto}
 #ftog{display:inline-flex;align-items:center}.panel .row:first-child{flex-wrap:nowrap}.search{min-width:0}.panel:not(.fopen) #pops{display:none}.panel{gap:8px}.sum{font-size:12.5px;flex-basis:100%}.sum .x{display:none}.tot .sp{display:none}
 #gpops{margin-left:0;width:100%;display:grid;grid-template-columns:1fr 1fr;gap:6px}#gpops .pop{min-width:0}#gpops .pop summary{display:flex;flex-wrap:nowrap;justify-content:space-between;align-items:center;border:1px solid var(--line);border-radius:10px;background:#fff;min-height:44px;padding:6px 10px}#gpops .pop summary b{max-width:none;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px}
 #ctx:not([hidden]){top:48px;padding:6px 12px;font-size:12.5px}#ctx .x,#ctx .w{display:none}#ctx .n{display:inline}
 .gl2{display:none}.panel:not(.fopen) #clrall{display:none}#cnt{border:1px solid var(--line);background:#fff}.cur .will i{display:none}.cur .will::before{content:'→ ';color:var(--muted)}.cur .was{font-size:13px}
 /* phone: picture and name, one line of figures, one line of controls */
 tr[data-a],body.shopify tr[data-a]{grid-template-columns:64px minmax(0,1fr) minmax(0,.55fr) minmax(0,1.25fr) auto;gap:6px 10px;padding:12px}
 td.pic{grid-column:1;grid-row:1/3}td.name{grid-column:2/5;grid-row:1}td.art{grid-column:2/5;grid-row:2;align-self:start}td.pgc,body.shopify td.pgc{grid-column:5;grid-row:1/3}td.pgc[data-l]::before{font-size:10px}
 td.fp,body.shopify td.fp{grid-column:1/3;grid-row:3}td.stock,body.shopify td.stock{grid-column:3;grid-row:3}td.cur,body.shopify td.cur{grid-column:4/6;grid-row:3;white-space:nowrap;text-align:right}
 td.fp[data-l]::before,td.stock[data-l]::before,td.cur[data-l]::before{display:none}td.fp::after{content:' повна';color:var(--muted);font-size:12px}td.fp .uh{display:none}td.fp .pend{display:none}.cur .will{display:inline}.cur .was{font-size:12px}
 td.nd,body.shopify td.nd{grid-column:1/4;grid-row:4}td.sc,body.shopify td.sc{grid-column:4/6;grid-row:4}body.shopify td.own{grid-column:1/3;grid-row:5}body.shopify td.own[data-l]::before{display:inline;margin-right:8px}body.shopify td.own input.v{width:96px;min-height:40px}body.shopify td.own{display:flex;align-items:center}
 td.nd input.v{width:64px}td.nd .rm{padding:0 10px;margin-left:2px}td.sc select.k{max-width:none;padding:6px 4px}
 summary{flex-wrap:wrap;gap:4px 10px}summary .d{margin-left:0}.gfill{padding:0 12px 12px;gap:6px}.gfill .gl{flex-basis:100%}.gfill .clear{display:inline-block}
 details.gact>summary{display:inline-flex;min-height:40px;margin:0 12px 10px;padding:6px 14px;border:1px solid var(--line);border-radius:999px;font-weight:400;font-size:13.5px;gap:6px}details.gact>summary::before{content:"▾";transform:none}details.gact[open]>summary{background:var(--paper)}
 main:has(~ .bar:not(.idle)){padding-bottom:110px}
 .bar{padding:10px 12px;gap:8px;justify-content:space-between;flex-wrap:nowrap}.bar .cnt{flex:none;width:auto;min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:999px;background:#fff;font-size:13.5px;white-space:nowrap;text-align:left}.bar button.go{flex:1 1 auto}.bar .cnt .x,.bar .cnt u{display:none}button.go{padding:12px 16px}.bar button.ghost{padding:11px 12px}#savedraft .w{display:none}#savedraft .n{display:inline}.bar:has(.msg:not(:empty)){flex-wrap:wrap}.bar .msg{flex-basis:100%;order:-1;font-size:13px}.bar .msg:empty{display:none}
 .menu{bottom:76px}dialog .da{flex-wrap:wrap}.db td:nth-child(2){width:auto}
}
</style></head><body><main>
<div class="hd"><h1 id="ttl">Знижки</h1><span class="stores" id="stores"><a data-store="horoshop">Хорошоп</a><a data-store="shopify">Shopify</a></span><span class="hid" id="at"></span><span class="sp"></span><button class="ghost sm" id="reload">Оновити з Хорошопу</button><button class="ghost sm" id="tolog" type="button" title="Журнал змін із відкатом — унизу сторінки">Журнал</button><button class="ghost sm" id="pdfbtn" data-act="pdf" title="PDF-таблиця товарів, показаних зараз на екрані (з урахуванням фільтрів і пошуку), ціни в доларах">PDF показаного</button></div>
<section class="panel">
 <div class="row"><div class="search"><span class="ico">⌕</span><input type="search" id="q" placeholder="Пошук: назва, артикул, категорія, колекція…" autocomplete="off"><kbd id="qk">/</kbd><button class="x" id="qx" hidden title="очистити (Esc)">×</button></div><button class="ghost sm" id="ftog" type="button" aria-expanded="false">Фільтри</button></div>
 <div class="row" id="pops"></div>
 <div class="row tot"><span class="sum" id="sum"></span><button class="ghost sm" id="reset" hidden>Скинути фільтри</button><button class="ghost sm warn" id="clrall" hidden title="Зняти знижку з усіх показаних товарів — запишеться лише після «Застосувати»"></button><span class="sp"></span><span class="row" id="gpops"></span></div>
</section>
<button type="button" id="ctx" hidden><span></span><em><span class="w">Пошук і фільтри</span><span class="n">Фільтри</span> ↑</em></button>
<div class="empty" id="stale" hidden style="color:var(--bad);text-align:left;padding:12px 16px"></div>
<div id="load"><div class="hid" style="margin:0 0 8px">Завантажую каталог із Хорошопу й залишки з KeyCRM…</div><div class="sk"></div><div class="sk"></div><div class="sk"></div><div class="sk"></div><div class="sk"></div></div>
<div id="groups"></div>
<details class="how"><summary>Як це працює</summary><p id="hows" hidden>Тут товари, які є і в Хорошопі, і в Shopify (shop.obiimy.world); ціни в доларах. Повна ціна йде з Хорошопу: гривні, поділені на курс сайту. Якщо вписати «Свою ціну», Shopify триматиме її, хоч би як змінювалися ціна в Хорошопі й курс; порожнє поле повертає ціну з Хорошопу. Промосторінка — окрема сторінка магазину Shopify (фільтр «Промосторінка» → «+ нова промосторінка»): створюється звідси, товари ставляться на неї галочками, адреса виду shop.obiimy.world/collections/назва; у меню магазину вона не з’являється сама. Колекції сайту (Solo, Awakening…) переносить синхронізація, тут їх немає. «Де продається»: за умовчанням товар в обох магазинах; «лише Хорошоп» ховає його в Shopify, «лише Shopify» — на obiimy.world, і синхронізація такий товар більше не чіпає; у товару «лише Shopify» ціна береться з самого Shopify, а не з Хорошопу. Знижка тут — лише для Shopify, у відсотках (1–99) або в доларах від повної ціни; знижки Хорошопу сюди не потрапляють, і навпаки. «Застосувати» одразу міняє ціни в Shopify; <a href="/sync" id="lnk">синхронізація</a> ці знижки й ціни не скидає. Позначка «у Shopify ще …» означає, що ціна в магазині відстає від розрахованої (змінився курс або ціна в Хорошопі) — її вирівняє синхронізація. Запис можна відкотити з журналу внизу.</p><p id="howh">Тут усі товари obiimy.world. Пошук шукає за назвою, артикулом, категорією й колекцією (кілька слів — усі мають збігтися). Фільтри: тип товару (категорія сайту), склад KeyCRM (один, кілька або всі разом; Bimp оновлює залишки кожні 15 хв), діапазон залишку, знижка, наявність на сайті, добірка. «Де продається»: за умовчанням товар в обох магазинах; «лише Хорошоп» ховає його в Shopify, «лише Shopify» — на obiimy.world, і синхронізація такий товар більше не чіпає (усі розміри товару перемикаються разом). Знижка задається у відсотках (1–99) або в гривнях від повної ціни; поруч одразу видно нову ціну, перед записом — список змін. Записується в Хорошоп кнопкою «Застосувати». Shopify цих знижок не отримує: у нього свої знижки й ціни — перемикач «Shopify» вгорі сторінки. Добірка — це сторінка-розділ Хорошопу (SALE, Новинки, Чорна п’ятниця…): галочка в рядку додає товар на сторінку, зняття — прибирає, записується тією ж кнопкою. Чернетка зберігає і знижки, і зміни добірки — можна підготувати Чорну п’ятницю заздалегідь і викласти одним «Застосувати». Нову сторінку створюють в адмінці Хорошопу (Каталог → Розділи → новий розділ під «Каталог»), API їх не створює; тут вона з’явиться після «Оновити з Хорошопу». Є також <a href="/portrait" id="lnk2">портрет клієнта</a> і <a href="/customers" id="lnk3">список клієнтів</a> для розсилок.</p></details>
<details id="draftbox" class="noshop"><summary>Чернетки знижок <span class="hid" id="draftn"></span></summary><div id="drafts"></div></details>
<details id="logbox"><summary>Журнал змін <span class="hid" id="logn"></span></summary><div id="log"></div></details>
</main>
<dialog id="dlg"><div class="dh" id="dlgh">Записати в Хорошоп</div><div class="db" id="dlgb"></div><div class="da"><button class="ghost" id="dlgx">Скасувати</button><button class="ghost" id="dlgalt" hidden></button><button class="go" id="dlgok">Записати</button></div></dialog>
<div class="bar"><button class="clear cnt" id="cnt" title="показати лише змінені рядки">Змін немає</button><button class="ghost noshop" id="savedraft" disabled><span class="w">Зберегти як чернетку</span><span class="n">Чернетка</span></button><button class="go" id="apply" disabled>Застосувати</button><span class="msg" id="msg"></span></div>
<script>
const QS=new URLSearchParams(location.search),KEY=QS.get('key')||'',STORE=QS.get('store')==='shopify'?'shopify':'horoshop',SH=STORE==='shopify';const api=(u,o={})=>fetch(u+(u.includes('?')?'&':'?')+'key='+encodeURIComponent(KEY)+'&store='+STORE,o);
document.body.classList.toggle('shopify',SH);const SNAME=SH?'Shopify':'Хорошоп',U=SH?'$':'грн';const PGW=SH?'Промосторінка':'Добірка';let OP={},SC={};const SCN={both:innerWidth<=700?'обидва':'обидва магазини',horoshop:innerWidth<=700?'Хорошоп':'лише Хорошоп',shopify:innerWidth<=700?'Shopify':'лише Shopify'};const scOf=r=>SC[r.article]||r.scope||'both';
const $=id=>document.getElementById(id);let ROWS=[],CH={},PG={},PAGES=[],WH=[],TYPES=[],DEFWH='1';
const LS='obiimy.discounts.filters'+(SH?'.shopify':'');const F={scope:'any',q:'',grp:'cat',sort:'cat',wh:null,types:[],disc:'any',avail:'any',qmin:'',qmax:'',pmin:'',pmax:'',pg:'',onlyp:false};let ONLYC=false;
try{Object.assign(F,JSON.parse(localStorage.getItem(LS)||'{}'))}catch(e){}
function saveF(){try{localStorage.setItem(LS,JSON.stringify(F))}catch(e){}}
const PAGE=()=>parseInt(F.pg||'0')||0;const inPage=r=>{const p=PAGE();if(!p)return false;const cur=r.pages.includes(p);return PG[r.article]===undefined?cur:PG[r.article];};
function setPage(a,on){const r=ROWS.find(x=>x.article===a);if(!r)return;const p=PAGE();if(!p)return;for(const x of (SH?ROWS.filter(y=>y.pid===r.pid):[r])){if(x.pages.includes(p)===!!on)delete PG[x.article];else PG[x.article]=!!on;}upd();}
const money=v=>SH?'$'+Number(v).toLocaleString('uk-UA',{maximumFractionDigits:0}):Number(v).toLocaleString('uk-UA',{maximumFractionDigits:0})+' грн';const uah=v=>Number(v).toLocaleString('uk-UA',{maximumFractionDigits:0})+' грн';const num=v=>Number(v).toLocaleString('uk-UA',{maximumFractionDigits:0});
const esc=s=>String(s).replace(/[<>&"]/g,m=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[m]));
const whName=id=>{const w=WH.find(w=>String(w.id)===String(id));return w?w.name:('склад '+id)};
const whIds=()=>F.wh==='all'?WH.map(w=>String(w.id)):(F.wh||[DEFWH]);
const ST=r=>{if(!r.stock)return null;if(F.wh==='all')return r.stock_all[0];let s=0;for(const id of whIds()){const x=r.stock[id];if(x)s+=x[0];}return s};
const RS=r=>{if(!r.stock)return 0;if(F.wh==='all')return r.stock_all[1];let s=0;for(const id of whIds()){const x=r.stock[id];if(x)s+=x[1];}return s};
const plural=(n,a,b,c)=>{const m=n%10,h=n%100;return n+' '+(m===1&&h!==11?a:(m>=2&&m<=4&&(h<12||h>14)?b:c))};
const saleIds=()=>WH.filter(w=>!/швея|реклама/i.test(w.name)).map(w=>String(w.id));
const whLabel=()=>F.wh==='all'?'усі склади':(F.wh!=='all'&&whIds().length>1&&whIds().join()===saleIds().join()?'склади продажу':(whIds().length===1?whName(whIds()[0]):(whIds().length<=2?whIds().map(whName).join(' + '):plural(whIds().length,'склад','склади','складів'))));
const GROUPS={
 none:r=>'Усі товари',
 cat:r=>r.category,
 col:r=>(r.collections&&r.collections.length)?r.collections[0].replace(/^Колекції\//,''):'Без колекції',
 stock:r=>{const q=ST(r);return q===null?'Немає в обліку':q<=0?'0 на складі':q<=5?'1–5 на складі':q<=20?'6–20 на складі':'понад 20 на складі'},
 disc:r=>!r.kind?'Без знижки':r.kind==='amt'?'Знижка сумою':r.pct>=40?'Знижка 40 % і більше':r.pct>=20?'Знижка 20–39 %':'Знижка до 20 %',
 price:r=>SH?(r.full<30?'до $30':r.full<70?'$30–69':r.full<140?'$70–139':'від $140'):(r.full<1000?'до 1 000 грн':r.full<2500?'1 000–2 499 грн':r.full<5000?'2 500–4 999 грн':'від 5 000 грн'),
 avail:r=>!r.shown?'Приховані на сайті':r.presence==='In stock'?'В наявності':'Немає в наявності'};
const ORDER={stock:['понад 20 на складі','6–20 на складі','1–5 на складі','0 на складі','Немає в обліку'],disc:['Знижка 40 % і більше','Знижка 20–39 %','Знижка до 20 %','Знижка сумою','Без знижки'],price:SH?['до $30','$30–69','$70–139','від $140']:['до 1 000 грн','1 000–2 499 грн','2 500–4 999 грн','від 5 000 грн'],avail:['В наявності','Немає в наявності','Приховані на сайті']};
const toks=q=>q.trim().toLowerCase().replace(/[<>&"]/g,' ').split(/\s+/).filter(Boolean);
const hl=(s,tk)=>{let h=esc(s);if(!tk.length)return h;const re=new RegExp('('+tk.map(t=>esc(t).replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|')+')','gi');return h.replace(re,'<mark>$1</mark>')};
const sub=(r,tk)=>[F.grp!=='cat'?hl(r.category,tk):'',...(r.collections||[]).map(c=>hl(c.replace(/^Колекції\//,''),tk))].filter(Boolean).join(' · ');
const dv=r=>r.kind==='pct'?r.pct:(r.kind==='amt'&&r.full?r.amt/r.full*100:0);
const SORTS={cat:(a,b)=>a.i-b.i,name:(a,b)=>a.name.localeCompare(b.name,'uk')||a.i-b.i,pricedn:(a,b)=>b.full-a.full||a.i-b.i,priceup:(a,b)=>a.full-b.full||a.i-b.i,
 stockdn:(a,b)=>((ST(b)===null?-1:ST(b))-(ST(a)===null?-1:ST(a)))||a.i-b.i,stockup:(a,b)=>((ST(a)===null?1e9:ST(a))-(ST(b)===null?1e9:ST(b)))||a.i-b.i,discdn:(a,b)=>dv(b)-dv(a)||a.i-b.i};
const filtersOn=()=>!!(F.scope!=='any'||toks(F.q).length||F.types.length||F.disc!=='any'||F.avail!=='any'||F.qmin!==''||F.qmax!==''||F.pmin!==''||F.pmax!==''||(F.onlyp&&PAGE())||ONLYC||F.wh==='all'||whIds().join()!==DEFWH);
const once=r=>!r.same_sku||!r.same_sku.length||r.same_sku.every(a=>a>r.article);   // one physical stock behind 44-xx and P-44-xx: count it on the first article only
const curCell=r=>{const a=r.article,now=r.kind?'<b>'+money(r.now)+'</b> <span class="hid">'+(r.kind==='pct'?'−'+r.pct+'%':'−'+money(r.amt))+'</span>':'<span class="hid">без знижки</span>';if(!CH[a]&&OP[a]===undefined)return now;const c=effc(r);if(c.kind!=='none'&&invalid(r,c.kind,c.value))return now;
 return '<span class="was">'+(r.kind?money(r.now):money(r.full))+'</span> <span class="will"><i>стане </i><b>'+money(c.kind==='none'?fullOf(r):newPrice(r,c.kind,c.value))+'</b></span>'};
const fullOf=r=>OP[r.article]===undefined?r.full:(OP[r.article]===null?r.base:OP[r.article]);
const rnd=v=>SH?Math.round(v):v;
const newPrice=(r,kind,v)=>rnd(kind==='pct'?fullOf(r)*(1-v/100):kind==='amt'?fullOf(r)-v:fullOf(r));
const invalid=(r,kind,v)=>kind==='pct'?!(v>0&&v<100):kind==='amt'?!(v>0&&v<fullOf(r)):false;
const effc=r=>CH[r.article]||(r.kind?{kind:r.kind,value:r.kind==='pct'?r.pct:r.amt}:{kind:'none',value:0});
const npTxt=r=>{const a=r.article;if(!CH[a]&&OP[a]===undefined)return'';const c=effc(r);if(c.kind!=='none'&&invalid(r,c.kind,c.value))return'<span style="color:var(--bad)">'+(c.kind==='pct'?'від 1 до 99 %':'менше за '+money(fullOf(r)))+'</span>';return''};   // the new price itself stands in «Ціна зараз» («стане …»)
const POPS=[
 {id:'typ',l:'Тип',text:()=>!F.types.length?'усі':F.types.length<=2?F.types.join(', '):plural(F.types.length,'тип','типи','типів'),on:()=>!!F.types.length,
  menu:()=>'<input class="ms" placeholder="знайти тип…"><div class="mb"><button class="clear" data-act="tall">усі типи</button></div><hr>'+TYPES.map(x=>'<label class="mi"><input type="checkbox" data-ty="'+esc(x.name)+'"'+(F.types.includes(x.name)?' checked':'')+'> <span>'+esc(x.name)+'</span><span class="n">'+x.count+' арт.</span></label>').join('')+'<div class="mb done"><button class="ghost sm" data-act="done" type="button">Готово</button></div>'},
 {id:'wh',l:'Склад',text:whLabel,on:()=>F.wh==='all'||whIds().join()!==DEFWH,
  menu:()=>{const all=F.wh==='all',ids=new Set(all?[]:whIds());return '<input class="ms" placeholder="знайти склад…"><label class="mi"><input type="checkbox" data-whall="1"'+(all?' checked':'')+'> <span>усі склади разом</span><span class="n">сума по всіх</span></label><div class="mb"><button class="clear" data-act="whsale">лише склади продажу</button><button class="clear" data-act="whdef">лише '+esc(whName(DEFWH))+'</button></div><hr><div class="mh">склад KeyCRM · артикулів у наявності</div>'+WH.map(w=>'<label class="mi"><input type="checkbox" data-wh="'+w.id+'"'+(ids.has(String(w.id))?' checked':'')+(all?' disabled':'')+'> <span>'+esc(w.name)+'</span><span class="n">'+w.skus+'</span></label>').join('')+(WH.length?'':'<div class="mb">Склади KeyCRM недоступні</div>')}},
 {id:'stock',l:'Залишок',text:()=>F.qmin===''&&F.qmax===''?'будь-який':(F.qmin!==''&&F.qmax!==''?F.qmin+'–'+F.qmax:F.qmin!==''?'від '+F.qmin:'до '+F.qmax)+' шт.',on:()=>F.qmin!==''||F.qmax!=='',
  menu:()=>{const P=[['','','будь-який'],['0','0','0 — немає'],['1','5','1–5'],['6','20','6–20'],['21','','понад 20']];return P.map(([a,b,l])=>'<label class="mi"><input type="radio" name="rst" data-rng="'+a+'|'+b+'"'+(F.qmin===a&&F.qmax===b?' checked':'')+'> <span>'+l+'</span></label>').join('')+'<hr><div class="mb">від <input class="v" data-r="qmin" value="'+esc(F.qmin)+'" placeholder="0" inputmode="numeric"> до <input class="v" data-r="qmax" value="'+esc(F.qmax)+'" placeholder="∞" inputmode="numeric"> шт. на вибраних складах</div>'}},
 {id:'price',l:'Ціна',text:()=>F.pmin===''&&F.pmax===''?'будь-яка':(F.pmin!==''&&F.pmax!==''?F.pmin+'–'+F.pmax:F.pmin!==''?'від '+F.pmin:'до '+F.pmax)+' '+U,on:()=>F.pmin!==''||F.pmax!=='',
  menu:()=>{const P=SH?[['','','будь-яка'],['','29','до $30'],['30','69','$30–69'],['70','139','$70–139'],['140','','від $140']]:[['','','будь-яка'],['','999','до 1 000 грн'],['1000','2499','1 000–2 499'],['2500','4999','2 500–4 999'],['5000','','від 5 000']];return P.map(([a,b,l])=>'<label class="mi"><input type="radio" name="rpr" data-prng="'+a+'|'+b+'"'+(F.pmin===a&&F.pmax===b?' checked':'')+'> <span>'+l+'</span></label>').join('')+'<hr><div class="mb">від <input class="v" data-r="pmin" value="'+esc(F.pmin)+'" placeholder="0" inputmode="numeric"> до <input class="v" data-r="pmax" value="'+esc(F.pmax)+'" placeholder="∞" inputmode="numeric"> '+U+' повної ціни</div>'}},
 {id:'disc',l:'Знижка',opts:[['any','усі'],['yes','зі знижкою'],['no','без знижки'],['pct','у відсотках'],['amt',SH?'у доларах':'у гривнях']],def:'any'},
 {id:'avail',l:'На сайті',opts:[['any','усі'],['in','в наявності'],['out','немає в наявності'],['hidden','приховані'],['ghost','в наявності на сайті, але 0 на вибраних складах']],def:'any'},
 {id:'scope',l:'Де продається',opts:[['any','усі'],['both','в обох магазинах'],['horoshop','лише Хорошоп'],['shopify','лише Shopify']],def:'any'},
 {id:'pg',l:SH?'Промосторінка':'Добірка',text:()=>PAGE()?((PAGES.find(p=>p.id===PAGE())||{}).title||'')+(F.onlyp?'':' · показано всі товари'):'усі',on:()=>!!PAGE(),mode:1,
  menu:()=>'<label class="mi"><input type="radio" name="rpg" data-pg=""'+(!PAGE()?' checked':'')+'> <span>'+(SH?'усі товари (без фільтра за промосторінкою)':'усі товари (без фільтра за добіркою)')+'</span></label>'+(PAGE()?'<div class="mh">Що показувати</div><label class="mi"><input type="radio" name="ronly" data-onlyp="1"'+(F.onlyp?' checked':'')+'> <span>лише товари '+(SH?'цієї сторінки':'цієї добірки')+'</span></label><label class="mi"><input type="radio" name="ronly" data-onlyp="0"'+(!F.onlyp?' checked':'')+'> <span>усі товари — щоб додавати нові галочками</span></label>':'')+'<hr><div class="mh">'+(SH?'Промосторінка':'Добірка')+'</div>'+PAGES.map(p=>'<label class="mi"><input type="radio" name="rpg" data-pg="'+p.id+'"'+(p.id===PAGE()?' checked':'')+'> <span>'+esc(p.title)+'</span><span class="n">'+p.count+' арт.</span></label>').join('')+(SH?'<hr><div class="mb"><button class="ghost sm" data-act="newpage">+ нова промосторінка</button>'+(PAGE()?'<a href="'+esc((PAGES.find(p=>p.id===PAGE())||{}).url||'#')+'" target="_blank" rel="noopener">відкрити в магазині ↗</a>':'')+'</div><div class="mb">Промосторінка — окрема сторінка магазину Shopify зі своєю адресою; у меню її немає, доки не додати. Галочка в рядку ставить товар на неї (усі розміри товару разом). Колекції сайту сюди не входять: їх переносить синхронізація.</div>':'<div class="mb">Добірка — сторінка-розділ сайту (SALE, Чорна п’ятниця…). Галочка в рядку додає товар на неї.</div>')},
 {id:'draft',l:'Чернетка',text:()=>DRAFT?DRAFT.name:'не обрано',on:()=>!!DRAFT,mode:1,
  menu:()=>{const d=window.__drafts||[];return '<label class="mi"><input type="radio" name="rdr" data-draft=""'+(!DRAFT?' checked':'')+'> <span>— без чернетки</span></label><hr>'+(d.length?d.map(x=>'<label class="mi"><input type="radio" name="rdr" data-draft="'+esc(x.id)+'"'+(DRAFT&&DRAFT.id===x.id?' checked':'')+'> <span>'+esc(x.name)+'</span><span class="n">'+(x.items.length?x.items.length+' зн.':'')+(x.pages?(x.items.length?' · ':'')+'«'+esc(x.pages.page_title||x.pages.page)+'» +'+x.pages.add.length+'/−'+x.pages.remove.length:'')+' · '+esc((x.updated||'').slice(5,16))+'</span></label>').join(''):'<div class="mb">Чернеток ще немає — внесіть зміни й натисніть «Зберегти як чернетку».</div>')+'<div class="mb">Вибір підставляє знижки й добірку чернетки в таблицю; записуються вони кнопкою «Застосувати».</div>'}},
 {id:'grp',l:'Групувати',g:1,opts:[['cat','за типом товару'],['col','за колекцією'],['stock','за залишком'],['disc','за знижкою'],['price','за ціною'],['avail','за наявністю на сайті'],['none','без груп']],def:'cat'},
 {id:'sort',l:'Сортувати',g:1,opts:[['cat','як у каталозі'],['name','за назвою'],['pricedn','ціна ↓'],['priceup','ціна ↑'],['stockdn','залишок ↓'],['stockup','залишок ↑'],['discdn','знижка ↓']],def:'cat'}];
if(SH){for(const id of ['draft']){const i=POPS.findIndex(p=>p.id===id);if(i>=0)POPS.splice(i,1)}}
for(const p of POPS)if(p.opts){p.text=()=>(p.opts.find(o=>o[0]===F[p.id])||p.opts[0])[1];p.on=()=>!p.g&&F[p.id]!==p.def;p.menu=()=>p.opts.map(([v,l])=>'<label class="mi"><input type="radio" name="r'+p.id+'" data-opt="'+p.id+'" value="'+v+'"'+(F[p.id]===v?' checked':'')+'> <span>'+esc(l)+'</span></label>').join('');}
const pill=p=>'<details class="pop'+(p.g?' g r':'')+(p.mode?' mode':'')+(p.id==='typ'||p.id==='wh'||p.id==='pg'||p.id==='draft'?' w':'')+'" data-pop="'+p.id+'"><summary>'+(p.g?'':p.l+': ')+'<b></b></summary><div class="menu"></div></details>';
$('pops').innerHTML=POPS.filter(p=>!p.g).map(pill).join('');$('gpops').innerHTML=POPS.filter(p=>p.g).map(pill).join('');
function bind(){$('q').value=F.q;$('qx').hidden=!F.q;$('qk').hidden=!!F.q;menus();}
function menus(){{const n=POPS.filter(p=>!p.g&&p.on()).length,b=$('ftog');if(b)b.innerHTML='Фільтри'+(n?' <b>'+n+'</b>':'');}for(const p of POPS){const d=document.querySelector('[data-pop="'+p.id+'"]');d.querySelector('b').innerHTML=(p.g?'<i class="gl2">'+p.l+': </i>':'')+esc(p.text());d.classList.toggle('on',!!p.on());d.querySelector('.menu').innerHTML=p.menu();}}
function set(k,v){F[k]=v;saveF();menus();render();}
async function load(keepMsg,fresh){ $('load').hidden=false;$('groups').innerHTML='';CH={};OP={};SC={};upd(keepMsg);
 const r=await api('/api/discounts'+(fresh?'?refresh=1':''),{cache:'no-store'});const d=await r.json();$('load').hidden=true;$('stale').hidden=!d.stale;$('stale').textContent=d.stale||'';
 if(!d.ok){$('groups').innerHTML='<div class="empty"><span class="msg bad">'+esc(d.error||'Помилка')+'</span> <button class="ghost sm" onclick="load()">Спробувати ще раз</button></div>';return}
 ROWS=d.rows;ROWS.forEach((r,i)=>{r.i=i;r.hay=[r.name,r.article,r.parent,r.category,...(r.collections||[]),r.crm_sku||''].join(' ').toLowerCase();});
 PAGES=d.pages||[];WH=d.warehouses||[];DEFWH=String(d.warehouse||1);
 if(F.wh!=='all'){const ok=new Set(WH.map(w=>String(w.id)));F.wh=(F.wh||[DEFWH]).map(String).filter(x=>ok.has(x));if(!F.wh.length)F.wh=[DEFWH];}
 const tc={};for(const r of ROWS)tc[r.category]=(tc[r.category]||0)+1;TYPES=Object.keys(tc).sort((a,b)=>a.localeCompare(b,'uk')).map(n=>({name:n,count:tc[n]}));F.types=F.types.filter(t=>tc[t]);
 if(!PAGES.find(p=>String(p.id)===String(F.pg)))F.pg='';PG={};
 $('at').textContent='каталог на '+String(d.at).replace(/^(\d{4})-(\d\d)-(\d\d) /,'$3.$2, ')+(d.stock_at?' · залишки KeyCRM на '+d.stock_at:' · залишки недоступні');$('at').title='курс USD '+d.rate;if(SH){const np=ROWS.filter(r=>r.pending).length;$('at').textContent+=(np?' · '+np+' арт. у Shopify ще з іншою ціною — вирівняє синхронізація':'')}bind();menus();saveF();render();}
function render(){
 const tk=toks(F.q),qmin=F.qmin===''?null:parseFloat(F.qmin),qmax=F.qmax===''?null:parseFloat(F.qmax),pmin=F.pmin===''?null:parseFloat(F.pmin),pmax=F.pmax===''?null:parseFloat(F.pmax),op=F.onlyp&&PAGE(),types=new Set(F.types);const groups={};let shown=0,nd=0,stq=0,stv=0,stn=0,anyst=false;
 for(const r of ROWS){ if(ONLYC){if(!CH[r.article]&&PG[r.article]===undefined&&OP[r.article]===undefined&&SC[r.article]===undefined)continue;}else{ if(tk.length&&!tk.every(t=>r.hay.includes(t)))continue; if(types.size&&!types.has(r.category))continue;
  if(F.disc==='yes'&&!r.kind&&!CH[r.article])continue; if(F.disc==='no'&&(r.kind||CH[r.article]))continue; if(F.disc==='pct'&&r.kind!=='pct')continue; if(F.disc==='amt'&&r.kind!=='amt')continue;
  if(F.avail==='in'&&!(r.shown&&r.presence==='In stock'))continue; if(F.avail==='out'&&!(r.shown&&r.presence!=='In stock'))continue; if(F.avail==='hidden'&&r.shown)continue; if(F.avail==='ghost'&&!(r.shown&&r.presence==='In stock'&&r.stock&&ST(r)<=0))continue;
  if(F.scope!=='any'&&scOf(r)!==F.scope)continue;
  if(pmin!==null&&r.full<pmin)continue; if(pmax!==null&&r.full>pmax)continue;
  if(qmin!==null||qmax!==null){const st=ST(r)===null?0:ST(r); if(qmin!==null&&st<qmin)continue; if(qmax!==null&&st>qmax)continue;}
  if(op&&!inPage(r)&&PG[r.article]===undefined)continue;}
  const gk=GROUPS[F.grp](r);(groups[gk]=groups[gk]||[]).push(r);shown++;if(r.kind)nd++;if(ST(r)!==null){anyst=true;if(once(r)){stq+=ST(r);stv+=Math.max(0,ST(r))*r.full;stn+=Math.max(0,ST(r))*r.now;}}}
 const open=new Set([...document.querySelectorAll('details[data-g][open]')].map(d=>d.dataset.g));const gopen=new Set([...document.querySelectorAll('details[data-g] .gact[open]')].map(d=>d.parentNode.dataset.g));const act=filtersOn();
 const ord=ORDER[F.grp];const keys=Object.keys(groups).sort((a,b)=>ord?(ord.indexOf(a)-ord.indexOf(b)):a.localeCompare(b,'uk'));const cmp=SORTS[F.sort]||SORTS.cat;
  $('sum').innerHTML=ROWS.length?('Показано <b>'+shown+'</b> із '+ROWS.length+' арт.<span class="x">'+(F.grp!=='none'?' · груп: '+keys.length:'')+'</span> · зі знижкою: <b>'+nd+'</b>'+(anyst?'<span class="x"> · на складі «'+esc(whLabel())+'»: <b>'+num(stq)+'</b> шт. на <b>'+money(stv)+'</b>'+(stn<stv?', зі знижками — <b>'+money(stn)+'</b>':'')+'</span>':'')+(ONLYC?' <button class="pill" id="onlyc">лише змінені ×</button>':'')):'';$('reset').hidden=!act;
 {const c=$('clrall');c.hidden=!nd;c.textContent=(act?'Зняти знижки: ':'Зняти всі знижки: ')+nd;CTX='<b>'+shown+'</b> із '+ROWS.length+'<span class="x"> · зі знижкою <b>'+nd+'</b></span>';ctxPaint();}
 const wtitle=esc(whLabel());
 $('groups').innerHTML=keys.map(g=>{const rs=groups[g].slice().sort(cmp);const gd=rs.filter(r=>r.kind).length;const gst=rs.some(r=>ST(r)!==null);
  const stg=rs.reduce((a,r)=>a+(once(r)?(ST(r)||0):0),0);const ndup=rs.filter(r=>!once(r)).length;return '<details data-g="'+esc(g)+'"'+(open.has(g)||act||keys.length===1?' open':'')+'><summary>'+esc(g)+' <span class="n">'+rs.length+' арт.'+(gst?' · на складі '+num(stg)+' шт. на '+money(rs.reduce((a,r)=>a+(once(r)?Math.max(0,ST(r)||0)*r.full:0),0))+(ndup?' <span title="парні артикули (44-xx і P-44-xx) лежать на одному складі; їхній залишок пораховано один раз, в іншій групі">· '+ndup+' арт. зі спільним складом пораховано раз</span>':''):'')+'</span>'+(gd?'<span class="d">зі знижкою: '+gd+'</span>':'')+'</summary>'
  +'<details class="gact"'+(innerWidth>700||gopen.has(g)?' open':'')+'><summary>Дії з групою</summary><div class="gfill"><span class="gl">Знижка всій групі</span><input class="v" data-gv="'+esc(g)+'" placeholder="0" inputmode="decimal"><select class="k" data-gk="'+esc(g)+'"><option value="pct">%</option><option value="amt">'+U+'</option></select><button class="ghost sm" data-gset="'+esc(g)+'">Поставити групі</button><button class="ghost sm" data-gclr="'+esc(g)+'">Зняти знижки групи</button>'+(PAGE()?'<span class="gbr"></span><span class="gl">'+PGW+'</span><button class="ghost sm" data-gpa="'+esc(g)+'">Додати всю групу</button><button class="ghost sm" data-gpr="'+esc(g)+'">Прибрати всю групу</button>':'')+'</div></details>'
  +'<table><colgroup><col class="c-pic">'+(PAGE()?'<col class="c-pg">':'')+'<col class="c-art"><col><col class="c-pr">'+(SH?'<col class="c-own">':'')+'<col class="c-st"><col class="c-cur"><col class="c-nd"><col class="c-sc"></colgroup><tr><th></th>'+(PAGE()?'<th title="'+esc((PAGES.find(p=>p.id===PAGE())||{}).title||'')+'">'+(SH?'На сторінці':'У добірці')+'</th>':'')+'<th>Артикул</th><th>Товар</th><th class="num">Повна ціна</th>'+(SH?'<th class="num" title="Порожньо — ціна йде з Хорошопу за курсом">Своя ціна, $</th>':'')+'<th class="num" title="За даними KeyCRM: '+wtitle+'">Залишок</th><th class="num">Ціна зараз</th><th>Знижка</th><th title="За умовчанням товар продається в обох магазинах. Товар лише одного магазину синхронізація не чіпає.">Де продається</th></tr>'
  +rs.map(r=>{const c=CH[r.article];const kind=c?c.kind:(r.kind||'pct');const val=c?c.value:(r.kind==='pct'?r.pct:(r.kind==='amt'?r.amt:''));const st=ST(r),rsv=RS(r);
   const pgc=PAGE()?('<td class="pgc" data-l="'+(SH?'На сторінці':'У добірці')+'">'+(r.main_page===PAGE()?'<input type="checkbox" checked disabled title="основна категорія товару">':'<input type="checkbox" data-p="'+esc(r.article)+'"'+(inPage(r)?' checked':'')+'>')+'</td>'):'';
   const br=r.stock?Object.entries(r.stock).filter(([id,x])=>x[0]||x[1]).map(([id,x])=>whName(id)+': '+num(x[0])+(x[1]?' (рез. '+num(x[1])+')':'')).join('\n'):'';const dup=r.same_sku&&r.same_sku.length?'<div class="dup">той самий склад, що '+esc(r.same_sku.join(', '))+'</div>':'';const bad=c&&c.kind!=='none'&&invalid(r,c.kind,c.value);const np=npTxt(r);const opv=OP[r.article]===undefined?(r.own||''):(OP[r.article]===null?'':OP[r.article]);
   return '<tr data-a="'+esc(r.article)+'"'+(c||PG[r.article]!==undefined||OP[r.article]!==undefined||SC[r.article]!==undefined?' class="changed"':'')+'><td class="pic">'+(r.thumb?'<img data-big="1" data-src="'+esc(r.thumb)+'" data-f="'+esc(r.pic)+'" alt="" onerror="if(!this.dataset.o){this.dataset.o=1;this.src=this.dataset.f}">':'<span></span>')+'</td>'+pgc+'<td class="art">'+hl(r.article,tk)+(r.shown?'':'<span class="hid tg">прихований</span>')+'</td><td class="name">'+(r.link?'<a href="'+esc(r.link)+'" target="_blank" rel="noopener">'+hl(r.name,tk)+'</a>':hl(r.name,tk))+(r.presence!=='In stock'?'<span class="hid tg">немає в наявності</span>':'')+(sub(r,tk)?'<span class="cat">'+sub(r,tk)+'</span>':'')+'</td>'
   +'<td class="num fp" data-l="Повна ціна">'+money(r.full)+(SH?' <span class="hid uh">'+uah(r.hs.full)+'</span>'+(r.pending?'<span class="pend" title="У Shopify зараз '+money(r.live[0])+(r.live[1]>r.live[0]?' (повна '+money(r.live[1])+')':'')+'">у Shopify ще '+money(r.live[0])+'</span>':''):'')+'</td>'+(SH?'<td class="num own" data-l="Своя ціна, $"><input class="v" data-op="'+esc(r.article)+'" value="'+esc(opv)+'" placeholder="авто" aria-label="Своя ціна, $" title="Порожньо — ціна йде з Хорошопу за курсом: $'+r.base+'" inputmode="numeric"></td>':'')+'<td class="num stock'+(st===null?' hid':(st<=0?' zero':''))+'" data-l="Залишок" title="'+esc(br||(st===null?'немає в обліку KeyCRM':'0 на всіх складах'))+'">'+(st===null?'—':('<span class="q'+(st>0&&st<=1?' low':'')+'">'+num(st)+'</span> <span class="hid">шт.'+(rsv?' (рез. '+num(rsv)+')':'')+'</span>'))+(br?'<div class="brk">'+esc(br)+'</div>':'')+dup+'</td><td class="num cur" data-l="Ціна зараз" data-cur="'+esc(r.article)+'">'+curCell(r)+'</td>'
   +'<td class="nd" data-l="Знижка"><input class="v'+(bad?' err':'')+'" inputmode="decimal" data-v="'+esc(r.article)+'" value="'+esc(val)+'" placeholder="0"> <select class="k" data-k="'+esc(r.article)+'"><option value="pct"'+(kind==='pct'?' selected':'')+'>%</option><option value="amt"'+(kind==='amt'?' selected':'')+'>'+U+'</option></select> '+(r.kind||c?'<button class="clear rm" data-clr="'+esc(r.article)+'" title="зняти знижку">зняти</button>':'')+'<span class="np" data-np="'+esc(r.article)+'">'+np+'</span></td><td class="sc" data-l="Де продається"><select class="k" data-sc="'+esc(r.article)+'">'+Object.keys(SCN).map(k=>'<option value="'+k+'"'+(scOf(r)===k?' selected':'')+'>'+SCN[k]+'</option>').join('')+'</select></td>'
   +'</tr>'}).join('')+'</table></details>'}).join('')||(ROWS.length?'<div class="empty">Нічого не знайдено'+(tk.length?' за «'+esc(F.q)+'»':'')+'. <button class="clear" id="reset2">Скинути фільтри</button></div>':'');
 document.querySelectorAll('details[data-g][open]').forEach(showPics);
}
function setChange(a,kind,value){const r=ROWS.find(x=>x.article===a);if(!r)return;const v=parseFloat(String(value).replace(',','.'))||0;
 const same=(v===0&&!r.kind)||(kind==='pct'&&r.kind==='pct'&&v===r.pct)||(kind==='amt'&&r.kind==='amt'&&v===r.amt);
 if(same)delete CH[a];else CH[a]={kind:v?kind:'none',value:v};upd();}
let DRAFT=null;
const nbad=()=>[...new Set([...Object.keys(CH),...Object.keys(OP)])].filter(a=>{const r=ROWS.find(x=>x.article===a);if(!r)return false;const c=effc(r);return c.kind!=='none'&&invalid(r,c.kind,c.value)}).length;
function upd(keep){const ns=Object.keys(SC).length,no=Object.keys(OP).length,n=Object.keys(CH).length,pa=Object.values(PG).filter(v=>v).length,pr=Object.values(PG).filter(v=>!v).length,nb=nbad();{const tot=nchg(),parts=[n?'знижки '+n:'',no?'ціни '+no:'',ns?'де продається '+ns:'',pa||pr?(SH?'сторінка':'добірка')+' +'+pa+'/−'+pr:''].filter(Boolean);document.querySelector('.bar').classList.toggle('idle',!tot);$('cnt').innerHTML=tot?'<b>Змін: '+tot+'</b> <span class="x">('+parts.join(', ')+')</span> <u>'+(ONLYC?'показати всі':'показати змінені')+'</u>':'Змін немає';}$('cnt').append(''+(nb?' · помилкових значень: '+nb:'')+(DRAFT?' · чернетка «'+DRAFT.name+'»':''));$('cnt').style.color=nb?'var(--bad)':'';$('apply').disabled=!(n||no||ns||pa||pr)||nb>0;$('savedraft').disabled=!(n||pa||pr)||nb>0;if(!keep)$('msg').textContent='';}
const fmtItem=i=>i.kind==='pct'?('−'+i.value+'%'):i.kind==='amt'?('−'+money(i.value)):'зняти';
async function loadDrafts(list){const d=list||(await (await api('/api/discounts/drafts',{cache:'no-store'})).json()).drafts||[];$('draftn').textContent=d.length?('· '+d.length):'';
 $('drafts').innerHTML=d.map(x=>'<div class="le"><div class="h"><b>'+esc(x.name)+'</b><span class="hid">'+(x.items.length?x.items.length+' арт. зі знижкою':'без змін знижок')+(x.pages?' · добірка «'+esc(x.pages.page_title||x.pages.page)+'»: +'+x.pages.add.length+' / −'+x.pages.remove.length:'')+' · '+esc(x.updated)+'</span><span style="margin-left:auto;display:flex;gap:6px"><button class="ghost sm" data-dl="'+esc(x.id)+'">Завантажити</button><button class="go" style="padding:6px 14px;font-size:13px" data-da="'+esc(x.id)+'">Застосувати…</button><button class="clear" data-dd="'+esc(x.id)+'">видалити</button></span></div><ul>'+x.items.slice(0,30).map(i=>{const r=ROWS.find(r=>r.article===i.article);return '<li><b>'+esc(i.article)+'</b> '+esc(r?r.name:'(немає в каталозі)')+': '+esc(fmtItem(i))+'</li>'}).join('')+(x.items.length>30?'<li>… ще '+(x.items.length-30)+'</li>':'')+(x.pages&&x.pages.add.length?'<li>на сторінку «'+esc(x.pages.page_title)+'»: '+esc(x.pages.add.slice(0,25).join(', '))+(x.pages.add.length>25?' … ще '+(x.pages.add.length-25):'')+'</li>':'')+(x.pages&&x.pages.remove.length?'<li>зі сторінки «'+esc(x.pages.page_title)+'»: '+esc(x.pages.remove.slice(0,25).join(', '))+(x.pages.remove.length>25?' … ще '+(x.pages.remove.length-25):'')+'</li>':'')+'</ul></div>').join('')||'<div class="le hid">Чернеток ще немає. Внесіть зміни й натисніть «Зберегти як чернетку».</div>';
 window.__drafts=d;menus();}
function loadDraft(x){CH={};PG={};let miss=0,done=0,nopage=false;ONLYC=false;for(const i of x.items){if(!ROWS.find(r=>r.article===i.article)){miss++;continue;}CH[i.article]={kind:i.kind,value:i.value};}
 if(x.pages&&x.pages.page){const pg=PAGES.find(p=>p.id===x.pages.page);if(!pg)nopage=true;else{F.pg=String(pg.id);for(const a of x.pages.add){const r=ROWS.find(r=>r.article===a);if(!r){miss++;continue;}if(r.pages.includes(pg.id))done++;else PG[a]=true;}for(const a of x.pages.remove){const r=ROWS.find(r=>r.article===a);if(!r){miss++;continue;}if(!r.pages.includes(pg.id))done++;else if(r.main_page!==pg.id)PG[a]=false;}}}
 DRAFT={id:x.id,name:x.name};saveF();menus();upd();render();const np=Object.keys(PG).length;$('msg').textContent='Завантажено чернетку «'+x.name+'»: '+Object.keys(CH).length+' змін знижок'+(x.pages?', добірка «'+esc(x.pages.page_title)+'»: '+np+' змін'+(done?' ('+done+' уже на місці)':''):'')+(miss?', '+miss+' артикулів немає в каталозі':'')+(nopage?'. Сторінки «'+esc(x.pages.page_title)+'» більше немає на сайті — зміни добірки пропущено':'')+'. Перевірте й натисніть «Застосувати».';$('msg').className='msg'+(nopage?' bad':'');}
$('savedraft').onclick=async()=>{const pt=(PAGES.find(p=>p.id===PAGE())||{}).title||'';const name=prompt('Назва чернетки',DRAFT?DRAFT.name:(pt&&Object.keys(PG).length?pt:''));if(!name)return;const items=Object.entries(CH).map(([article,c])=>({article,kind:c.kind,value:c.value}));
 const pages=PAGE()&&Object.keys(PG).length?{page:PAGE(),page_title:pt,add:Object.entries(PG).filter(([a,v])=>v).map(([a])=>a),remove:Object.entries(PG).filter(([a,v])=>!v).map(([a])=>a)}:null;
 const r=await api('/api/discounts/drafts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:DRAFT&&DRAFT.name===name?DRAFT.id:null,name,items,pages})});const d=await r.json();
 if(!d.ok){$('msg').textContent=d.error||'Помилка';$('msg').className='msg bad';return}DRAFT={id:(d.drafts.find(x=>x.name===name)||{}).id,name};upd(true);$('msg').textContent='Чернетку «'+name+'» збережено: '+items.length+' змін знижок'+(pages?', добірка «'+pt+'»: +'+pages.add.length+' / −'+pages.remove.length:'')+'.';$('msg').className='msg ok';$('draftbox').open=true;loadDrafts(d.drafts);};
document.addEventListener('click',async e=>{const t=e.target;const list=window.__drafts||[];
 if(t.dataset.dl!==undefined){const x=list.find(d=>d.id===t.dataset.dl);if(x)loadDraft(x);window.scrollTo({top:0,behavior:'smooth'});}
 if(t.dataset.da!==undefined){const x=list.find(d=>d.id===t.dataset.da);if(!x)return;loadDraft(x);if(Object.keys(CH).length||Object.keys(PG).length)$('apply').click();}
 if(t.dataset.dd!==undefined){const x=list.find(d=>d.id===t.dataset.dd);if(!x||!confirm('Видалити чернетку «'+x.name+'»?'))return;const r=await api('/api/discounts/drafts/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:x.id})});const d=await r.json();if(DRAFT&&DRAFT.id===x.id)DRAFT=null;upd(true);loadDrafts(d.drafts);menus();}
});
function paintRow(a){const tr=document.querySelector('tr[data-a="'+CSS.escape(a)+'"]');if(!tr)return;const r=ROWS.find(x=>x.article===a),c=CH[a];tr.classList.toggle('changed',!!c||PG[a]!==undefined||OP[a]!==undefined);const inp=tr.querySelector('[data-v]'),np=tr.querySelector('[data-np]');const e=effc(r),bad=e.kind!=='none'&&invalid(r,e.kind,e.value);inp.classList.toggle('err',!!bad);np.innerHTML=npTxt(r);const cc=tr.querySelector('[data-cur]');if(cc)cc.innerHTML=curCell(r);}
function setOwn(a,value){const r=ROWS.find(x=>x.article===a);if(!r)return;const v=Math.round(parseFloat(String(value).replace(',','.'))||0);if((v||null)===(r.own||null))delete OP[a];else OP[a]=v||null;upd();}
document.addEventListener('input',e=>{const t=e.target;if(t.dataset.op!==undefined){setOwn(t.dataset.op,t.value);paintRow(t.dataset.op);return;}if(t.dataset.v!==undefined){const a=t.dataset.v;setChange(a,document.querySelector('[data-k="'+CSS.escape(a)+'"]').value,t.value);paintRow(a);}});
document.addEventListener('change',e=>{const t=e.target;if(t.dataset.sc!==undefined){const r=ROWS.find(x=>x.article===t.dataset.sc);for(const x of ROWS.filter(y=>y.parent===r.parent)){if((x.scope||'both')===t.value)delete SC[x.article];else SC[x.article]=t.value;}upd();render();return;}if(t.dataset.p!==undefined){setPage(t.dataset.p,t.checked);t.closest('tr').classList.toggle('changed',PG[t.dataset.p]!==undefined||!!CH[t.dataset.p]);if(SH)render();return;}if(t.dataset.k!==undefined){const a=t.dataset.k;const v=document.querySelector('[data-v="'+CSS.escape(a)+'"]').value;if(v)setChange(a,t.value,v);paintRow(a);}
 if(t.dataset.ty!==undefined){const s=new Set(F.types);t.checked?s.add(t.dataset.ty):s.delete(t.dataset.ty);set('types',TYPES.map(x=>x.name).filter(n=>s.has(n)));}
 if(t.dataset.whall!==undefined)set('wh',t.checked?'all':[DEFWH]);
 if(t.dataset.wh!==undefined){const s=new Set(whIds());t.checked?s.add(t.dataset.wh):s.delete(t.dataset.wh);const v=WH.map(w=>String(w.id)).filter(id=>s.has(id));set('wh',v.length?v:'all');}
 if(t.dataset.opt!==undefined){const pop=t.closest('.pop');if(t.dataset.opt==='grp')document.querySelectorAll('details[data-g]').forEach(d=>d.open=false);set(t.dataset.opt,t.value);pop.open=false;}
 if(t.dataset.rng!==undefined){const [a,b]=t.dataset.rng.split('|');F.qmin=a;set('qmax',b);}
 if(t.dataset.prng!==undefined){const [a,b]=t.dataset.prng.split('|');F.pmin=a;set('pmax',b);}
 if(t.dataset.pg!==undefined){const pop=t.closest('.pop');F.pg=t.dataset.pg;PG={};F.onlyp=!!PAGE();set('pg',F.pg);upd();pop.open=false;}
 if(t.dataset.onlyp!==undefined)set('onlyp',t.dataset.onlyp==='1');
 if(t.dataset.draft!==undefined){const pop=t.closest('.pop');const x=(window.__drafts||[]).find(d=>d.id===t.dataset.draft);const n=nchg();
  if(n&&!(DRAFT&&x&&DRAFT.id===x.id)&&!confirm('Є '+n+' незбережених змін — замінити їх '+(x?'чернеткою «'+x.name+'»':'порожнім списком')+'?')){menus();return;}
  if(x)loadDraft(x);else{CH={};PG={};DRAFT=null;upd();menus();render();}pop.open=false;}});
document.addEventListener('input',e=>{const t=e.target;if(t.classList.contains('ms')){const q=t.value.trim().toLowerCase();t.parentElement.querySelectorAll('.mi').forEach(m=>{m.hidden=!!q&&!m.textContent.toLowerCase().includes(q);});return;}if(t.dataset.r!==undefined){F[t.dataset.r]=t.value;saveF();render();const d=t.closest('[data-pop]');const pp=POPS.find(p=>p.id===d.dataset.pop);d.querySelector('b').textContent=pp.text();d.classList.toggle('on',!!pp.on());}});
document.addEventListener('click',e=>{const t=e.target;
 if(t.dataset.big&&t.dataset.f){const r=ROWS.find(x=>x.article===t.closest('tr').dataset.a);$('dlgh').textContent=r?r.article+' · '+r.name:'';$('dlgb').innerHTML='<img src="'+esc(t.dataset.f)+'" alt="" style="width:100%;max-height:60vh;object-fit:contain;border-radius:10px;display:block;margin:6px 0">';$('dlgalt').hidden=true;$('dlgok').textContent='Закрити';$('dlgok').onclick=()=>$('dlg').close();$('dlgx').onclick=()=>$('dlg').close();$('dlg').showModal();return;}
 if(t.dataset.clr!==undefined){const a=t.dataset.clr;const r=ROWS.find(x=>x.article===a);if(r.kind)CH[a]={kind:'none',value:0};else delete CH[a];upd();render();}
 if(t.dataset.gset!==undefined){const g=t.dataset.gset;const kind=document.querySelector('[data-gk="'+CSS.escape(g)+'"]').value;const v=document.querySelector('[data-gv="'+CSS.escape(g)+'"]').value;if(!v)return;const gf=GROUPS[F.grp];const rows=ROWS.filter(r=>gf(r)===g&&visible(r));const has=rows.filter(r=>r.kind);const fill=skip=>{for(const r of rows)if(!(skip&&r.kind))setChange(r.article,kind,v);render();};
  if(!has.length)return fill(false);const mx=Math.max(...has.map(r=>r.kind==='pct'?r.pct:Math.round(r.amt/r.full*100)));
  ask('У '+plural(has.length,'товару','товарів','товарів')+' групи вже є знижка (до '+mx+' %)','<p>Нова знижка: '+esc(v)+(kind==='pct'?' %':' грн')+' для '+rows.length+' показаних товарів групи «'+esc(g)+'».</p>',[['Перезаписати на нову',()=>fill(false)],['Лишити їхні знижки, заповнити решту',()=>fill(true)]]);}
 if(t.dataset.gclr!==undefined){const g=t.dataset.gclr;const gf=GROUPS[F.grp];for(const r of ROWS)if(gf(r)===g&&visible(r)){if(r.kind)CH[r.article]={kind:'none',value:0};else delete CH[r.article];}upd();render();}
 if(t.dataset.gpa!==undefined||t.dataset.gpr!==undefined){const on=t.dataset.gpa!==undefined;const g=on?t.dataset.gpa:t.dataset.gpr;const gf=GROUPS[F.grp];for(const r of ROWS)if(gf(r)===g&&visible(r)&&r.main_page!==PAGE())setPage(r.article,on);render();}
 if(t.dataset.act==='newpage'){const title=(prompt('Назва нової промосторінки Shopify (англійською — її побачать покупці)')||'').trim();if(!title)return;$('msg').textContent='Створюю сторінку…';$('msg').className='msg';
  api('/api/discounts/pages',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title,store:STORE})}).then(r=>r.json()).then(d=>{if(!d.ok){$('msg').textContent=d.error||'Помилка';$('msg').className='msg bad';return}
   PAGES.push(d.page);PAGES.sort((a,b)=>a.title.localeCompare(b.title));PG={};F.pg=String(d.page.id);saveF();menus();upd(true);render();$('msg').innerHTML='Сторінку «'+esc(d.page.title)+'» створено: <a href="'+esc(d.page.url)+'" target="_blank" rel="noopener">'+esc(d.page.url)+'</a>. Позначте товари галочками й натисніть «Застосувати».'+(d.warning?' '+esc(d.warning):'');$('msg').className='msg ok';loadLog();});return;}
 if(t.dataset.act==='pdf'){const arts=[...document.querySelectorAll('tr[data-a]')].map(x=>x.dataset.a);if(!arts.length){$('msg').textContent='На екрані немає товарів для PDF.';$('msg').className='msg bad';return;}
  const rws=arts.map(a=>{const r=ROWS.find(x=>x.article===a),c=effc(r),full=fullOf(r),bad=c.kind!=='none'&&invalid(r,c.kind,c.value),now=c.kind==='none'||bad?full:newPrice(r,c.kind,c.value);return{article:a,full,now,pct:c.kind==='pct'&&!bad?c.value:0}});
  const pg=PAGES.find(p=>p.id===PAGE()),title=pg&&F.onlyp?pg.title.split(' / ').pop():(F.q.trim()||'');
  t.disabled=true;const old=t.textContent;t.textContent='Збираю PDF…';
  api('/discounts/pdf',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({store:STORE,title,rows:rws})}).then(async r=>{if(!r.ok){const d=await r.json().catch(()=>({}));throw new Error(d.error||('помилка '+r.status))}const b=await r.blob(),a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=(r.headers.get('X-File-Name')||'obiimy-price-list')+'.pdf';document.body.appendChild(a);a.click();a.remove();$('msg').textContent='PDF готовий: '+rws.length+' арт.'+(nchg()?' Незаписані зміни знижок і цін у ньому враховано.':'');$('msg').className='msg ok'}).catch(e=>{$('msg').textContent='PDF не зібрано: '+e.message;$('msg').className='msg bad'}).finally(()=>{t.disabled=false;t.textContent=old});return;}
 if(t.dataset.act==='done'){document.querySelectorAll('.pop[open]').forEach(d=>d.open=false);return;}
 if(t.dataset.act==='tall')set('types',[]);
 if(t.dataset.act==='whsale')set('wh',WH.filter(w=>!/швея|реклама/i.test(w.name)).map(w=>String(w.id)));
 if(t.dataset.act==='whdef')set('wh',[DEFWH]);
 if(t.id==='clrall'){const rows=ROWS.filter(r=>r.kind&&visible(r));if(!confirm('Зняти знижку з '+rows.length+' показаних товарів? Запишеться лише після «Застосувати».'))return;for(const r of rows)CH[r.article]={kind:'none',value:0};upd();render();}
 {const cb=t.closest&&t.closest('#cnt');if(cb||t.id==='onlyc'){if(cb&&!nchg())return;ONLYC=cb?!ONLYC:false;render();upd(true);}}
 const sc=t.closest&&t.closest('td.stock');if(sc&&sc.querySelector('.brk'))sc.classList.toggle('open');
 if(t.id==='reset'||t.id==='reset2'){F.q='';F.scope='any';F.types=[];F.disc='any';F.avail='any';F.qmin='';F.qmax='';F.pmin='';F.pmax='';F.onlyp=false;F.wh=[DEFWH];ONLYC=false;bind();saveF();render();}
 if(!e.target.closest('.pop'))document.querySelectorAll('.pop[open]').forEach(d=>d.open=false);else{const p=e.target.closest('.pop');document.querySelectorAll('.pop[open]').forEach(d=>{if(d!==p)d.open=false});}
});
const visible=r=>!!document.querySelector('tr[data-a="'+CSS.escape(typeof r==='string'?r:r.article)+'"]');   // group actions touch only the rows the current filters show
function showPics(d){d.querySelectorAll('td.pic img[data-src]').forEach(i=>{i.src=i.dataset.src;i.removeAttribute('data-src');});}
document.addEventListener('toggle',e=>{if(e.target.tagName==='DETAILS'&&e.target.open){showPics(e.target);const ms=e.target.classList.contains('pop')&&e.target.querySelector('.ms');if(ms&&matchMedia('(min-width:700px)').matches)setTimeout(()=>ms.focus(),0);}},true);
let CTX='',CTXG='';
function ctxPaint(){const x=$('ctx');if(!x)return;const f=POPS.filter(p=>!p.g&&p.on()).map(p=>p.text()).concat(F.q.trim()?['«'+F.q.trim()+'»']:[]).join(', ');const fl=POPS.filter(p=>!p.g&&p.on()).map(p=>p.text()).concat(F.q.trim()?['«'+F.q.trim()+'»']:[]).filter(t=>t!==CTXG).join(', ');x.querySelector('span').innerHTML=CTX+(CTXG?' · <b>'+esc(CTXG)+'</b>':'')+(fl?' · '+esc(fl):'');}
let ctxT;addEventListener('scroll',()=>{if(ctxT)return;ctxT=setTimeout(()=>{ctxT=0;let g='';for(const d of document.querySelectorAll('details[data-g][open]')){const r=d.getBoundingClientRect();if(r.top<140&&r.bottom>140){g=d.dataset.g;break}}if(g!==CTXG){CTXG=g;ctxPaint()}},150)},{passive:true});
$('ctx').onclick=()=>{window.scrollTo({top:0,behavior:'smooth'});document.querySelector('.panel').classList.add('fopen');$('ftog').setAttribute('aria-expanded',true);setTimeout(()=>$('q').focus({preventScroll:true}),350)};
if('IntersectionObserver' in window)new IntersectionObserver(e=>{$('ctx').hidden=e[0].isIntersecting},{rootMargin:'-60px 0px 0px 0px'}).observe(document.querySelector('.panel'));
{const pn=document.querySelector('.panel'),setH=()=>document.documentElement.style.setProperty('--ph',pn.offsetHeight+'px');setH();if('ResizeObserver' in window)new ResizeObserver(setH).observe(pn);}
$('ftog').onclick=()=>{const o=document.querySelector('.panel').classList.toggle('fopen');$('ftog').setAttribute('aria-expanded',o)};
let qt;$('q').oninput=()=>{F.q=$('q').value;$('qx').hidden=!F.q;$('qk').hidden=!!F.q;clearTimeout(qt);qt=setTimeout(()=>{saveF();render();},120);};
$('qx').onclick=()=>{F.q='';bind();saveF();render();$('q').focus();};
$('q').onkeydown=e=>{if(e.key==='Escape'){F.q='';bind();saveF();render();}};
document.addEventListener('keydown',e=>{if(e.key==='Escape')document.querySelectorAll('.pop[open]').forEach(d=>d.open=false);if(e.key==='/'&&!/^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName)){e.preventDefault();$('q').focus();$('q').select();}});
const nchg=()=>new Set([...Object.keys(CH),...Object.keys(PG),...Object.keys(OP),...Object.keys(SC)]).size;
$('reload').onclick=()=>{const n=nchg();if(n&&!confirm('Є '+n+' незбережених змін. Оновити каталог і скинути їх?'))return;load(false,true);};
window.addEventListener('beforeunload',e=>{if(nchg()){e.preventDefault();e.returnValue='';}});
const fmt=s=>s.alt_parent&&s.price===undefined?('розділи: '+(s.alt_parent.length?s.alt_parent.join(', '):'—')):(s.discount?('−'+s.discount+'% від '+money(s.price)):(s.price_old>s.price?(money(s.price)+' (повна '+money(s.price_old)+')'):money(s.price)));
const fmtPg=i=>i.after&&i.after.op?(i.after.op==='scope'?'де продається: '+esc(i.after.was||'')+' → '+esc(i.after.page_title):i.after.op==='add'?'додано на сторінку «'+esc(i.after.page_title)+'»':i.after.op==='remove'?'прибрано зі сторінки «'+esc(i.after.page_title)+'»':'повернуто розділи'+(i.after.page_title?' («'+esc(i.after.page_title)+'»)':'')):null;
async function loadLog(){const r=await api('/api/discounts/log',{cache:'no-store'});const d=await r.json();if(!d.ok)return;$('logn').textContent=d.entries.length?('· '+d.entries.length):'';
 $('log').innerHTML=d.entries.map(e=>{const who=(e.who&&e.who.ip)?' · '+e.who.ip:'';const items=e.items.slice(0,40).map(i=>'<li><b>'+esc(i.article)+'</b> '+esc(i.name||'')+(fmtPg(i)?': '+fmtPg(i):(i.before&&i.after?': '+esc(fmt(i.before))+' → '+esc(fmt(i.after)):''))+(i.result&&!/оновлен|обновлен/i.test(i.result)?' <span style="color:var(--bad)">'+esc(i.result)+'</span>':'')+'</li>').join('')+(e.items.length>40?'<li>… ще '+(e.items.length-40)+'</li>':'');
 return '<div class="le'+(e.rolled_back_by?' undone':'')+'"><div class="h"><b>'+esc(e.at)+'</b><span class="k'+(e.kind==='rollback'?' rb':'')+'">'+(e.kind==='rollback'?'відкат запису '+esc(e.rollback_of):e.kind==='scope'?'де продається':'зміна')+'</span><span class="hid">'+e.applied+' арт.'+(e.page?' · добірка «'+esc(e.page)+'»':'')+esc(who)+'</span>'+(e.rolled_back_by?'<span class="hid">відкочено</span>':e.kind==='scope'?'':(e.kind==='apply'?'<button class="ghost sm" data-rb="'+esc(e.id)+'">Відкотити</button>':'<button class="ghost sm" data-rb="'+esc(e.id)+'">Відкотити відкат</button>'))+'</div><ul>'+items+'</ul></div>'}).join('')||'<div class="le hid">Змін ще не було.</div>';}
document.addEventListener('click',async e=>{const t=e.target;if(t.dataset.rb===undefined)return;if(!confirm('Повернути значення, які були до цієї зміни? Ціни в '+(SH?'Shopify':'Хорошопі')+' зміняться одразу.'))return;t.disabled=true;
 const r=await api('/api/discounts/rollback',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:t.dataset.rb,store:STORE})});const d=await r.json();
 $('msg').textContent=d.ok?('Відкочено: '+d.applied+' арт.'):(d.error||'Помилка');$('msg').className='msg '+(d.ok?'ok':'bad');await loadLog();await load(true);});
loadLog();
const rowOf=a=>ROWS.find(x=>x.article===a)||{name:'',full:0};
const curTxt=r=>r.kind?money(r.now)+' ('+(r.kind==='pct'?'−'+r.pct+' %':'−'+money(r.amt))+')':money(r.full);
const newTxt=(r,c)=>c.kind==='none'?money(r.full)+' (без знижки)':money(newPrice(r,c.kind,c.value))+' ('+(c.kind==='pct'?'−'+c.value+' %':'−'+money(c.value))+')';
$('apply').onclick=()=>{const items=Object.entries(CH).map(([article,c])=>({article,kind:c.kind,value:c.value}));const prices=Object.entries(OP).map(([article,price])=>({article,price}));const scope=Object.entries(SC).map(([article,scope])=>({article,scope}));
 const pages={page:PAGE(),add:Object.entries(PG).filter(([a,v])=>v).map(([a])=>a),remove:Object.entries(PG).filter(([a,v])=>!v).map(([a])=>a)};const np=pages.add.length+pages.remove.length;const pt=(PAGES.find(p=>p.id===PAGE())||{}).title||'';
 const hid=[...new Set([...Object.keys(CH),...Object.keys(PG),...Object.keys(OP),...Object.keys(SC)])].filter(a=>!visible(a)).length;
 let h='';if(scope.length){const cnt={};for(const i of scope)cnt[i.scope]=(cnt[i.scope]||0)+1;h+='<div class="sec">Де продається: '+scope.length+' арт.</div><table>'+scope.slice(0,40).map(i=>{const r=rowOf(i.article);return '<tr><td class="art">'+esc(i.article)+'</td><td>'+esc(r.name)+'</td><td class="num"><s class="hid">'+SCN[r.scope||'both']+'</s></td><td class="num"><b>'+SCN[i.scope]+'</b></td></tr>'}).join('')+(scope.length>40?'<tr><td colspan="4" class="hid">… ще '+(scope.length-40)+'</td></tr>':'')+'</table><p class="hid">'+(cnt.horoshop?'«Лише Хорошоп» — товар одразу ховається в Shopify (чернетка). ':'')+(cnt.shopify?'«Лише Shopify» — товар одразу ховається на obiimy.world. ':'')+(cnt.both?'«Обидва» — повертається те, що було до обмеження. ':'')+'Товари одного магазину синхронізація не чіпає.</p>';}if(prices.length){h+='<div class="sec">Свої ціни Shopify: '+prices.length+'</div><table>'+prices.slice(0,40).map(i=>{const r=rowOf(i.article),c=effc(r);return '<tr><td class="art">'+esc(i.article)+'</td><td>'+esc(r.name)+'</td><td class="num"><s class="hid">'+money(r.full)+'</s></td><td class="num"><b>'+(i.price===null?money(r.base)+' (з Хорошопу)':money(i.price))+'</b>'+(c.kind!=='none'&&!CH[i.article]?' → '+money(newPrice(r,c.kind,c.value))+' зі знижкою':'')+'</td></tr>'}).join('')+(prices.length>40?'<tr><td colspan="4" class="hid">… ще '+(prices.length-40)+'</td></tr>':'')+'</table>';}if(items.length){h+='<div class="sec">Знижки: '+items.length+'</div><table>'+items.slice(0,40).map(i=>{const r=rowOf(i.article);return '<tr><td class="art">'+esc(i.article)+'</td><td>'+esc(r.name)+'</td><td class="num"><s class="hid">'+curTxt(r)+'</s></td><td class="num"><b>'+newTxt(r,CH[i.article])+'</b></td></tr>'}).join('')+(items.length>40?'<tr><td colspan="4" class="hid">… ще '+(items.length-40)+'</td></tr>':'')+'</table>';}
 if(pages.add.length)h+='<div class="sec">Додати на сторінку «'+esc(pt)+'»: '+pages.add.length+(SH?' арт.':'')+'</div><div class="hid">'+pages.add.slice(0,60).map(a=>esc(a)+' '+esc(rowOf(a).name)).join(' · ')+(pages.add.length>60?' · …':'')+'</div>';
 if(pages.remove.length)h+='<div class="sec">Прибрати зі сторінки «'+esc(pt)+'»: '+pages.remove.length+'</div><div class="hid">'+pages.remove.slice(0,60).map(a=>esc(a)+' '+esc(rowOf(a).name)).join(' · ')+(pages.remove.length>60?' · …':'')+'</div>';
 if(hid)h+='<p class="hid">'+hid+' із цих рядків зараз приховано фільтрами — вони теж запишуться.</p>';
 h+=SH?'<p class="hid">Магазин shop.obiimy.world зміниться одразу; Хорошоп не зачіпається. Запис можна відкотити з журналу.</p>':'<p class="hid">Сайт obiimy.world зміниться одразу; Shopify не зачіпається — у нього свої знижки. Запис можна відкотити з журналу.</p>';
 $('dlgh').textContent='Записати в '+SNAME+': '+items.length+' змін знижок'+(prices.length?', '+prices.length+' змін цін':'')+(scope.length?', де продається: '+scope.length:'')+(np?', '+np+' змін добірки':'');$('dlgb').innerHTML=h;$('dlg').showModal();
 $('dlgalt').hidden=true;$('dlgok').textContent='Записати';$('dlgok').onclick=()=>{$('dlg').close();doApply(items,pages,prices,scope);};$('dlgx').onclick=()=>$('dlg').close();};
function ask(title,html,btns){$('dlgh').textContent=title;$('dlgb').innerHTML=html;$('dlgok').textContent=btns[0][0];$('dlgok').onclick=()=>{$('dlg').close();btns[0][1]();};const alt=$('dlgalt');alt.hidden=!btns[1];if(btns[1]){alt.textContent=btns[1][0];alt.onclick=()=>{$('dlg').close();btns[1][1]();};}$('dlgx').onclick=()=>$('dlg').close();$('dlg').showModal();}
const visibleA=a=>!!document.querySelector('tr[data-a="'+CSS.escape(a)+'"]');
async function doApply(items,pages,prices,scope){
 $('apply').disabled=true;$('msg').textContent='Записую…';$('msg').className='msg';
 const r=await api('/api/discounts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({items,pages,prices:prices||[],scope:scope||[],store:STORE})});const d=await r.json();
 if(!d.ok){$('msg').textContent=d.error||'Помилка';$('msg').className='msg bad';$('apply').disabled=false;return}
 PG={};OP={};SC={};
 const bad=d.plan.filter(p=>p.error||!/оновлен|обновлен/i.test(p.result||''));$('msg').textContent=bad.length?('Записано '+(d.applied-bad.length)+', з помилками '+bad.length+': '+bad.map(p=>p.article+' — '+(p.error||p.result)).join('; ')):('Записано в '+SNAME+': '+d.applied+'.');$('msg').className='msg '+(bad.length?'bad':'ok');
 DRAFT=null;await load(true);await loadLog();if(!SH)await loadDrafts();menus();}
if(KEY){for(const id of ['lnk','lnk2','lnk3']){const l=document.getElementById(id);if(l)l.href+='?key='+encodeURIComponent(KEY);}}
{const u=s=>{const q=new URLSearchParams(location.search);if(s==='shopify')q.set('store','shopify');else q.delete('store');const t=q.toString();return location.pathname+(t?'?'+t:'')};document.querySelectorAll('#stores a').forEach(a=>{a.href=u(a.dataset.store);a.classList.toggle('on',a.dataset.store===STORE)});
 $('ttl').innerHTML=SH?'Знижки<span class="w"> й ціни Shopify</span>':'Знижки';document.title=SH?'Знижки й ціни Shopify':'Знижки';$('reload').innerHTML='Оновити<span class="w"> з '+(SH?'Shopify':'Хорошопу')+'</span>';$('pdfbtn').innerHTML='PDF<span class="w"> показаного</span>';$('tolog').onclick=()=>{const b=$('logbox');b.open=true;b.scrollIntoView({behavior:'smooth',block:'start'})};$('q').placeholder='Пошук: назва, артикул, категорія, колекція…';
 if(SH){document.querySelector('#load .hid').textContent='Завантажую каталог Хорошопу, ціни Shopify й залишки з KeyCRM…';$('howh').hidden=true;$('hows').hidden=false;}}
bind();load().then(()=>{if(!SH)loadDrafts()});
</script></body></html>"""
