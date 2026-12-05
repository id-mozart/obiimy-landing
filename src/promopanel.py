#!/usr/bin/env python3
"""«Промокоди» — promo codes of the Shopify store, managed from the marketing service (05.12.2026, «на шопіфай потрібно реалізувати
функціонал промокодів: 15 % на першу покупку, по одному на покупця; адмінку краще також винести в маркетинг»).

A promo code is a Shopify code discount (discountCodeBasicCreate, API 2026-07: the buyers it is for go into `context`, not into the
older `customerSelection`). The page lists the store's code discounts, makes a new one (a percentage off the whole order), and
switches one off or on again, edits its terms, moves it to an archive of our own and deletes it for good.

«По одному на покупця» is Shopify's own `appliesOncePerCustomer` (it knows the buyer by the e-mail of the order).
«Лише перша покупка» is stricter and optional: the code is limited to the customer segment «number_of_orders = 0». Shopify can only
check that for a buyer it already knows (a subscriber, an account) — a visitor who has never left an e-mail is not in any segment,
so with this box ticked a brand-new guest gets «код не діє». That is why the box is off by default and says so.

The app needs the scopes read_discounts + write_discounts (and read_customers + write_customers for the segment). Until the owner
adds them to the app version and approves «Update data access», every call here answers with a line that says exactly that.
Mounted by src/deck-editor.py: GET /promo, GET|POST /api/promo, GET /api/promo/usage, POST /api/promo/toggle | update | archive | delete."""
import json, pathlib, re, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); import horoshop as H
SHOP = "https://shop.obiimy.world"
STORE_HANDLE = "mfism0-21"   # the store's handle in admin.shopify.com/store/<handle>
SEGMENT_NAME = "Без замовлень (перша покупка)"; SEGMENT_QUERY = "number_of_orders = 0"
LOG = ROOT / "data" / "horoshop" / "promo-log.jsonl"
ARCHIVE = ROOT / "data" / "horoshop" / "promo-archive.json"   # ids of the codes moved to the page's archive (Shopify has no archive for discounts)

def archived():
    try: return [str(i) for i in json.loads(ARCHIVE.read_text(encoding="utf-8"))]
    except (OSError, ValueError): return []

def _why(e):
    """A Shopify error as a line for the manager."""
    t = str(e)
    if "ACCESS_DENIED" in t or "Access denied" in t:
        need = "read_orders, read_all_orders" if "orders" in t.lower() else ("read_customers, write_customers" if ("segment" in t.lower() or "customer" in t.lower()) and "discount" not in t.lower() else "read_discounts, write_discounts")
        return ("Застосунок Shopify ще не має прав " + need + ". Додайте їх у новій версії застосунку в Dev Dashboard, випустіть версію, "
                "пройдіть посилання «Test app» і підтвердьте «Update data access» у магазині — після цього сторінка запрацює без змін у коді.")
    m = re.search(r'"message":\s*"([^"]+)"', t)
    return "Shopify: " + (m.group(1) if m else t[:240])

def _row(n):
    d = n.get("codeDiscount") or {}
    if d.get("__typename") != "DiscountCodeBasic": return None
    v = (d.get("customerGets") or {}).get("value") or {}; ctx = d.get("context") or {}
    codes = [c["code"] for c in ((d.get("codes") or {}).get("nodes") or [])]
    pct = v.get("percentage"); amt = (v.get("amount") or {})
    return dict(id=n["id"], title=d.get("title") or "", code=(codes[0] if codes else ""), codes=len(codes), status=d.get("status"),
                percent=(round(pct * 100, 2) if pct is not None else None), amount=(float(amt["amount"]) if amt.get("amount") else None), currency=amt.get("currencyCode"),
                once=bool(d.get("appliesOncePerCustomer")), limit=d.get("usageLimit"), used=d.get("asyncUsageCount") or 0,
                starts=(d.get("startsAt") or "")[:10], ends=(d.get("endsAt") or "")[:10], segments=[s["name"] for s in ctx.get("segments") or []],
                first_only=any(s.get("query", "").replace(" ", "") == SEGMENT_QUERY.replace(" ", "") for s in ctx.get("segments") or []),
                url=(SHOP + "/discount/" + codes[0]) if codes else "")

def codes():
    """GET /api/promo → the store's code discounts, newest first."""
    try:
        d = H._shop().gql("""{ codeDiscountNodes(first: 100, reverse: true) { nodes { id codeDiscount { __typename ... on DiscountCodeBasic {
              title status startsAt endsAt appliesOncePerCustomer usageLimit asyncUsageCount codes(first: 3) { nodes { code } }
              customerGets { value { ... on DiscountPercentage { percentage } ... on DiscountAmount { amount { amount currencyCode } } } }
              context { __typename ... on DiscountCustomerSegments { segments { id name query } } } } } } } }""")
    except Exception as e: return dict(ok=False, error=_why(e))
    rows = [r for r in (_row(n) for n in d["codeDiscountNodes"]["nodes"]) if r]; arch = set(archived())
    for r in rows: r["archived"] = r["id"] in arch
    return dict(ok=True, at=time.strftime("%d.%m, %H:%M"), rows=rows, shop=SHOP)

def usage(code):
    """GET /api/promo/usage?code=… → every order that used the code, newest first: who, when, how much (05.12.2026, «виведи там же
    список усіх, хто застосував промокод»). Orders come from Shopify by `discount_code:`; without read_all_orders Shopify shows only
    the last 60 days. Customer names and e-mails are personal data: the page is behind the manager's key, nothing is stored here."""
    code = re.sub(r"\s+", "", str(code or "")).upper()
    if not re.fullmatch(r"[A-Z0-9_-]{3,30}", code): return dict(ok=False, error="Не вказано промокод.")
    rows, cur = [], None
    try:
        shop = H._shop()
        while len(rows) < 1000:
            d = shop.gql("""query($q: String!, $c: String) { orders(first: 100, after: $c, query: $q, sortKey: CREATED_AT, reverse: true) { pageInfo { hasNextPage endCursor }
                  nodes { id name createdAt cancelledAt displayFinancialStatus discountCodes email customer { displayName numberOfOrders }
                    currentTotalPriceSet { shopMoney { amount currencyCode } } totalDiscountsSet { shopMoney { amount } } } } }""", {"q": "discount_code:" + code, "c": cur})["orders"]
            for o in d["nodes"]:
                if code not in [str(x).upper() for x in o.get("discountCodes") or []]: continue   # the search may match a longer code that starts the same
                c = o.get("customer") or {}; m = (o.get("currentTotalPriceSet") or {}).get("shopMoney") or {}
                rows.append(dict(order=o["name"], at=(o.get("createdAt") or "")[:10], name=c.get("displayName") or "", email=o.get("email") or "", orders=int(c.get("numberOfOrders") or 0),
                                 total=float(m.get("amount") or 0), currency=m.get("currencyCode") or "", discount=float(((o.get("totalDiscountsSet") or {}).get("shopMoney") or {}).get("amount") or 0),
                                 cancelled=bool(o.get("cancelledAt")), paid=o.get("displayFinancialStatus") or "", url="https://admin.shopify.com/store/%s/orders/%s" % (STORE_HANDLE, o["id"].rsplit("/", 1)[-1])))
            if not d["pageInfo"]["hasNextPage"]: break
            cur = d["pageInfo"]["endCursor"]
    except Exception as e: return dict(ok=False, error=_why(e))
    live = [r for r in rows if not r["cancelled"]]
    return dict(ok=True, code=code, rows=rows, count=len(live), buyers=len({r["email"].lower() for r in live if r["email"]}), total=round(sum(r["total"] for r in live), 2),
                discount=round(sum(r["discount"] for r in live), 2), currency=(rows[0]["currency"] if rows else ""))

def _segment(shop):
    """The id of the «no orders yet» customer segment; made on first use."""
    for s in shop.gql("{ segments(first: 100) { nodes { id name query } } }")["segments"]["nodes"]:
        if (s.get("query") or "").replace(" ", "") == SEGMENT_QUERY.replace(" ", ""): return s["id"]
    r = shop.gql("mutation($n: String!, $q: String!) { segmentCreate(name: $n, query: $q) { segment { id } userErrors { field message } } }", {"n": SEGMENT_NAME, "q": SEGMENT_QUERY})["segmentCreate"]
    if r["userErrors"]: raise RuntimeError("; ".join(e["message"] for e in r["userErrors"]))
    return r["segment"]["id"]

def _log(entry):
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps(dict(entry, at=time.strftime("%Y-%m-%d %H:%M:%S")), ensure_ascii=False) + "\n")
    except OSError: pass

def _fields(body, shop_fn):
    """The fields of a code as the page sends them → (DiscountCodeBasicInput without the start date, what was understood) or an error line.
    Shared by «create» and «update», so a code is checked the same way when made and when edited."""
    code = re.sub(r"\s+", "", str(body.get("code") or "")).upper()
    if not re.fullmatch(r"[A-Z0-9_-]{3,30}", code): return None, "Код — від 3 до 30 латинських літер, цифр, «-» або «_», без пробілів."
    try: pct = float(str(body.get("percent") or 0).replace(",", "."))
    except ValueError: pct = 0
    if not 1 <= pct <= 90: return None, "Знижка — від 1 до 90 %."
    limit = None
    if str(body.get("limit") or "").strip():
        try: limit = int(body["limit"]); assert limit > 0
        except (ValueError, AssertionError): return None, "Загальний ліміт використань — ціле число більше нуля або порожньо."
    ends = str(body.get("ends") or "").strip(); starts = str(body.get("starts") or "").strip()
    for v, what in ((ends, "завершення"), (starts, "початку")):
        if v and not re.fullmatch(r"\d{4}-\d\d-\d\d", v): return None, "Дата %s — у форматі РРРР-ММ-ДД або порожньо." % what
    if ends and starts and ends < starts: return None, "Дата завершення раніша за дату початку."
    once = bool(body.get("once", True)); first = bool(body.get("first_only"))
    inp = {"title": "%s — −%g%%%s" % (code, pct, ", перша покупка" if first else ""), "code": code, "appliesOncePerCustomer": once,
           "customerGets": {"value": {"percentage": round(pct / 100, 4)}, "items": {"all": True}},
           "context": ({"customerSegments": {"add": [_segment(shop_fn())]}} if first else {"all": "ALL"}),
           "usageLimit": limit, "endsAt": (ends + "T23:59:59Z") if ends else None}
    return inp, dict(code=code, percent=pct, once=once, first_only=first, limit=limit, ends=ends or None, starts=starts or None)

def create(body, who=None):
    """POST /api/promo {code, percent, once, first_only, limit, ends, starts?} → a new percentage code on the whole order; active from now
    unless a later start date is given."""
    try:
        shop = H._shop(); inp, f = _fields(body, lambda: shop)
        if inp is None: return dict(ok=False, error=f)
        inp["startsAt"] = (f["starts"] + "T00:00:00Z") if f["starts"] and f["starts"] > time.strftime("%Y-%m-%d", time.gmtime()) else time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        inp = {k: v for k, v in inp.items() if v is not None}
        r = shop.gql("""mutation($d: DiscountCodeBasicInput!) { discountCodeBasicCreate(basicCodeDiscount: $d) {
              codeDiscountNode { id } userErrors { field code message } } }""", {"d": inp})["discountCodeBasicCreate"]
    except Exception as e: return dict(ok=False, error=_why(e))
    if r["userErrors"]: return dict(ok=False, error="Shopify: " + "; ".join(e["message"] for e in r["userErrors"]))
    _log(dict(f, kind="create", who=who or {}))
    return dict(ok=True, id=r["codeDiscountNode"]["id"], code=f["code"], url=SHOP + "/discount/" + f["code"])

def update(body, who=None):
    """POST /api/promo/update {id, code, percent, once, first_only, limit, ends, starts} → the same code with new parameters
    (05.12.2026, «редагувати параметри для існуючих промокодів»). An empty limit or end date removes it; the start date changes
    only when one is given. A code that is off stays off, a code that works keeps working with the new terms at once."""
    did = str(body.get("id") or "")
    if not did.startswith("gid://shopify/DiscountCodeNode/"): return dict(ok=False, error="Немає такого промокоду.")
    try:
        shop = H._shop(); inp, f = _fields(body, lambda: shop)
        if inp is None: return dict(ok=False, error=f)
        if f["starts"]: inp["startsAt"] = f["starts"] + "T00:00:00Z"
        r = shop.gql("""mutation($id: ID!, $d: DiscountCodeBasicInput!) { discountCodeBasicUpdate(id: $id, basicCodeDiscount: $d) {
              codeDiscountNode { id } userErrors { field code message } } }""", {"id": did, "d": inp})["discountCodeBasicUpdate"]
    except Exception as e: return dict(ok=False, error=_why(e))
    if r["userErrors"]: return dict(ok=False, error="Shopify: " + "; ".join(e["message"] for e in r["userErrors"]))
    _log(dict(f, kind="update", id=did, who=who or {}))
    return dict(ok=True, id=did, code=f["code"], url=SHOP + "/discount/" + f["code"])

def toggle(body, who=None):
    """POST /api/promo/toggle {id, on} → the code switched off (deactivated) or on again."""
    did = str(body.get("id") or ""); on = bool(body.get("on"))
    if not did.startswith("gid://shopify/DiscountCodeNode/"): return dict(ok=False, error="Немає такого промокоду.")
    m = "discountCodeActivate" if on else "discountCodeDeactivate"
    try: r = H._shop().gql("mutation($id: ID!) { %s(id: $id) { userErrors { field message } } }" % m, {"id": did})[m]
    except Exception as e: return dict(ok=False, error=_why(e))
    if r["userErrors"]: return dict(ok=False, error="Shopify: " + "; ".join(e["message"] for e in r["userErrors"]))
    _log(dict(kind="on" if on else "off", id=did, who=who or {}))
    return dict(ok=True)

def archive(body, who=None):
    """POST /api/promo/archive {id, on} → the code moved to the archive of the page (and switched off: an archived code must not work)
    or taken back out of it (it stays off until switched on). Shopify has no archive for discounts, so the list of archived ids is ours."""
    did = str(body.get("id") or ""); on = bool(body.get("on"))
    if not did.startswith("gid://shopify/DiscountCodeNode/"): return dict(ok=False, error="Немає такого промокоду.")
    if on:
        r = toggle(dict(id=did, on=False), who)
        if not r.get("ok"): return r
    ids = [i for i in archived() if i != did] + ([did] if on else [])
    try: ARCHIVE.parent.mkdir(parents=True, exist_ok=True); ARCHIVE.write_text(json.dumps(ids), encoding="utf-8")
    except OSError as e: return dict(ok=False, error="Не вдалося зберегти архів: %s" % e)
    _log(dict(kind="archive" if on else "unarchive", id=did, who=who or {}))
    return dict(ok=True)

def delete(body, who=None):
    """POST /api/promo/delete {id} → the code deleted from Shopify for good. Orders that used it keep the discount they got; the code
    itself and its usage count are gone and cannot be brought back."""
    did = str(body.get("id") or "")
    if not did.startswith("gid://shopify/DiscountCodeNode/"): return dict(ok=False, error="Немає такого промокоду.")
    try: r = H._shop().gql("mutation($id: ID!) { discountCodeDelete(id: $id) { deletedCodeDiscountId userErrors { field message } } }", {"id": did})["discountCodeDelete"]
    except Exception as e: return dict(ok=False, error=_why(e))
    if r["userErrors"]: return dict(ok=False, error="Shopify: " + "; ".join(e["message"] for e in r["userErrors"]))
    try: ARCHIVE.write_text(json.dumps([i for i in archived() if i != did]), encoding="utf-8")
    except OSError: pass
    _log(dict(kind="delete", id=did, code=str(body.get("code") or ""), who=who or {}))
    return dict(ok=True)

PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Промокоди Shopify</title>
<style>
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--yel:#f4c430;--ok:#1f7a3a;--bad:#b3261e}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1100px;margin:0 auto;padding:28px 20px 60px}h1{font-weight:500;font-size:26px;margin:0}h2{font-weight:500;font-size:18px;margin:0 0 12px}
.hd{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:6px}.hd .sp{flex:1}.sub{color:var(--muted);margin:0 0 18px;font-size:14px;max-width:760px}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:0 0 16px}
.form{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px 16px;align-items:end}label.f{display:block;font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--muted)}
label.f input{display:block;width:100%;margin-top:5px;min-height:44px;border:1px solid var(--line);border-radius:10px;padding:8px 12px;font:inherit;font-size:16px;color:var(--ink);background:#fff;text-transform:none;letter-spacing:0}
label.f input:focus{outline:2px solid var(--yel);border-color:transparent}label.c{grid-column:1/-1;display:flex;gap:10px;align-items:flex-start;font-size:14.5px;cursor:pointer}label.c input{width:20px;height:20px;margin:2px 0 0;accent-color:#141110;flex:none}label.c small{display:block;color:var(--muted);font-size:13px;margin-top:2px}
.acts{grid-column:1/-1;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
button{font:inherit;cursor:pointer}button.go{appearance:none;border:0;border-radius:999px;background:var(--yel);color:var(--ink);font-weight:500;padding:12px 24px;min-height:44px}button.go:disabled{background:#d9d3c8;color:#8a8378;cursor:default}
button.ghost{appearance:none;border:1px solid var(--line);border-radius:999px;background:#fff;color:var(--ink);padding:8px 14px;min-height:40px;font-size:14px}button.ghost.warn{color:var(--bad);border-color:#ecc9c5}button.ghost.on{background:var(--ink);border-color:var(--ink);color:#fff}
.msg{font-size:14px}.msg.ok{color:var(--ok)}.msg.bad{color:var(--bad)}
.row{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1.5fr) minmax(0,.8fr);gap:8px 18px;align-items:start;padding:16px 0;border-top:1px solid var(--line)}.row:first-of-type{border-top:0}
.code{font:600 17px/1.2 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.02em}.code small{display:block;font:400 12.5px/1.3 -apple-system,"Segoe UI",Roboto,sans-serif;color:var(--muted);letter-spacing:0;margin-top:3px;overflow-wrap:anywhere}
.what b{font-weight:500}.what span{display:block;color:var(--muted);font-size:13px}.what .st{display:inline-block;margin-left:6px}.st{display:inline-block;border-radius:999px;padding:3px 10px;font-size:12.5px;background:#eef6ef;color:var(--ok)}.st.off{background:#f1ece3;color:var(--muted)}.st.sch{background:#fff3c4;color:#6b5600}
.used{font-size:13.5px;color:var(--muted)}.used b{color:var(--ink);font-weight:500;font-size:15px}.btns{grid-column:1/-1;display:flex;gap:8px;flex-wrap:wrap}.btns .sp{flex:1}
.use,.edit{grid-column:1/-1;background:var(--paper);border-radius:12px;padding:14px}.use p{margin:0 0 8px}.use p:last-child{margin:0}.ut{overflow-x:auto}.use table{width:100%;border-collapse:collapse;font-size:13.5px;min-width:540px}.use th,.use td{text-align:left;padding:7px 8px;border-top:1px solid var(--line);white-space:nowrap}.use th{font-size:11.5px;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);font-weight:500;border-top:0}.use .num{text-align:right}.use tr.cx td{color:var(--muted);text-decoration:line-through}.use tr.cx td .st{text-decoration:none}.use a{color:inherit}
.edit .form{grid-template-columns:repeat(5,minmax(0,1fr))}.edit h3{margin:0 0 12px;font-size:15px;font-weight:500}
.empty{padding:22px 0;color:var(--muted)}.warn{border-color:#ecc9c5;background:#fdf6f5;color:var(--bad)}.warn p{margin:0}
details.arch{margin:0 0 16px}details.arch>summary,details.how summary{cursor:pointer;min-height:44px;display:flex;align-items:center;gap:8px}details.arch>summary{font-weight:500;font-size:16px;list-style:none}details.arch>summary::-webkit-details-marker{display:none}details.arch>summary::before{content:"▸";color:var(--muted)}details.arch[open]>summary::before{content:"▾"}details.arch .row{opacity:.85}
details.how{color:var(--muted);font-size:14px}details.how p{margin:0 0 10px;max-width:780px}
dialog{border:0;border-radius:16px;padding:0;max-width:520px;width:calc(100vw - 32px);box-shadow:0 24px 64px rgba(0,0,0,.25)}dialog::backdrop{background:rgba(20,17,16,.45)}.dh{padding:18px 22px 6px;font-size:18px;font-weight:500}.db{padding:0 22px;font-size:14.5px}.db p{margin:8px 0}.da{display:flex;gap:10px;justify-content:flex-end;padding:14px 22px 18px}dialog.danger #dlgok{background:var(--bad);color:#fff}
@media(max-width:820px){.form,.edit .form{grid-template-columns:repeat(2,minmax(0,1fr))}.row{grid-template-columns:minmax(0,1fr)}.btns .sp{display:none}button.ghost{min-height:44px}}
@media(max-width:480px){main{padding:16px 12px 48px}h1{font-size:22px}.card{padding:14px}.form,.edit .form{grid-template-columns:minmax(0,1fr)}.acts .go{flex:1}.hd #addbtn{flex:1}}
</style></head><body><main>
<div class="hd"><h1>Промокоди Shopify</h1><span class="sp"></span><button class="ghost" id="reload">Оновити</button><button class="go" id="addbtn" style="padding:10px 18px">+ Новий промокод</button></div>
<p class="sub">Промокоди магазину shop.obiimy.world: покупець вводить код на оформленні замовлення або переходить за посиланням, і знижка застосовується до всього кошика. На obiimy.world (Хорошоп) ці коди не діють.</p>
<div class="card warn" id="err" hidden><p></p></div>
<section class="card"><h2>Промокоди магазину <span class="used" id="at"></span></h2><div id="list"><div class="empty">Завантажую…</div></div></section>
<details class="card arch" id="archbox" hidden><summary>Архів <span class="used" id="archn"></span></summary><div id="arch"></div></details>
<section class="card" id="newbox" hidden><h2>Новий промокод</h2>
 <div class="form">
  <label class="f">Код<input id="code" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="30" placeholder="наприклад SPRING10"></label>
  <label class="f">Знижка, %<input id="pct" value="15" inputmode="decimal"></label>
  <label class="f">Загальний ліміт використань<input id="lim" placeholder="без ліміту" inputmode="numeric"></label>
  <label class="f">Діє до<input id="ends" type="date"></label>
  <label class="c"><input type="checkbox" id="once" checked><span>По одному на покупця<small>Один покупець (його впізнають за e-mail замовлення) може скористатися кодом один раз.</small></span></label>
  <label class="c"><input type="checkbox" id="first"><span>Лише для тих, хто ще нічого не купував<small>Суворіша умова: код діє тільки для покупців без жодного замовлення. Shopify може це перевірити лише для тих, кого вже знає (підписник розсилки, акаунт); новому гостю, який ще не залишав e-mail, код не подіє. Для вітального коду зазвичай вистачає «по одному на покупця».</small></span></label>
  <div class="acts"><button class="go" id="make">Створити промокод</button><button class="ghost" id="newx">Скасувати</button><span class="msg" id="msg"></span></div>
 </div>
</section>
<details class="how"><summary>Як це працює</summary>
 <p>Промокод — це знижка-код Shopify у відсотках на все замовлення. «+ Новий промокод» відкриває форму внизу сторінки; «Створити» одразу вмикає код у магазині. «Редагувати» міняє код, відсоток, умови й дати — код, що діє, одразу працює за новими умовами. «Вимкнути» зупиняє код (його можна ввімкнути знову). «В архів» вимикає код і прибирає його зі списку в розділ «Архів»; звідти його можна повернути або видалити. «Видалити» прибирає код із Shopify назавжди — замовлення, які ним скористалися, лишаються як були. Посилання виду shop.obiimy.world/discount/КОД застосовує код автоматично — його зручно ставити в розсилку чи рекламу.</p>
 <p>Знижки на окремі товари й промосторінки задаються на сторінці <a href="/discounts?store=shopify" id="lnk">Знижки</a>. Промокод діє поверх ціни товару; чи поєднується він з іншими знижками, задається в адмінці Shopify.</p>
</details>
</main>
<dialog id="dlg"><div class="dh" id="dlgh"></div><div class="db" id="dlgb"></div><div class="da"><button class="ghost" id="dlgx">Скасувати</button><button class="go" id="dlgok">Так</button></div></dialog>
<script>
const KEY=new URLSearchParams(location.search).get('key')||'';const api=(u,o={})=>fetch(u+(u.includes('?')?'&':'?')+'key='+encodeURIComponent(KEY),o);
const $=id=>document.getElementById(id),esc=s=>String(s).replace(/[<>&"]/g,m=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[m]));
const post=(u,b)=>api(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(r=>r.json()).catch(()=>({ok:false,error:'Сервіс не відповідає.'}));
const dm=s=>s?s.slice(8,10)+'.'+s.slice(5,7)+'.'+s.slice(0,4):'';
const ST={ACTIVE:['діє',''],EXPIRED:['вимкнено або завершився','off'],SCHEDULED:['заплановано','sch']};
let ROWS=[];
function ask(title,html,ok,fn,danger){$('dlgh').textContent=title;$('dlgb').innerHTML=html;$('dlgok').textContent=ok;$('dlg').classList.toggle('danger',!!danger);$('dlgok').onclick=()=>{$('dlg').close();fn()};$('dlgx').onclick=()=>$('dlg').close();$('dlg').showModal();}
function fail(t){$('err').hidden=!t;$('err').querySelector('p').textContent=t||'';if(t)$('err').scrollIntoView({block:'center',behavior:'smooth'});}
const condTxt=r=>[r.once?'по одному на покупця':'без обмеження на покупця',r.first_only?'лише перша покупка':(r.segments.length?'сегмент: '+r.segments.join(', '):''),r.limit?'ліміт '+r.limit:'',r.ends?'до '+dm(r.ends):'безстроково'].filter(Boolean).join(' · ');
function rowHTML(r){const st=ST[r.status]||[r.status,'off'];const val=r.percent!=null?'−'+r.percent+'%':(r.amount!=null?'−'+r.amount+' '+(r.currency||''):'');const id=esc(r.id);
 return '<div class="row" data-row="'+id+'"><div class="code">'+esc(r.code||r.title)+'<small>'+esc(r.url.replace('https://',''))+'</small></div><div class="what"><b>'+esc(val)+' на все замовлення</b> <span class="st '+st[1]+'">'+st[0]+'</span><span>'+esc(condTxt(r))+'</span></div><div class="used"><b>'+r.used+'</b> використань'+(r.starts?'<br>з '+dm(r.starts):'')+'</div>'
  +'<div class="btns">'+(r.url?'<button class="ghost" data-copy="'+esc(r.url)+'">Копіювати посилання</button>':'')+'<button class="ghost" data-use="'+esc(r.code)+'">Хто застосував</button>'+(r.percent!=null?'<button class="ghost" data-edit="'+id+'">Редагувати</button>':'')
  +(r.archived?'<button class="ghost" data-arch="'+id+'" data-on="0">Повернути з архіву</button>':'<button class="ghost" data-tg="'+id+'" data-on="'+(r.status==='EXPIRED'?1:0)+'">'+(r.status==='EXPIRED'?'Увімкнути':'Вимкнути')+'</button><button class="ghost" data-arch="'+id+'" data-on="1">В архів</button>')
  +'<span class="sp"></span><button class="ghost warn" data-del="'+id+'">Видалити</button></div><div class="edit" data-editbox="'+id+'" hidden></div><div class="use" data-usebox="'+esc(r.code)+'" hidden></div></div>'}
async function load(){ $('list').innerHTML='<div class="empty">Завантажую…</div>';let d;try{d=await (await api('/api/promo',{cache:'no-store'})).json()}catch(e){d={ok:false,error:'Сервіс не відповідає.'}}
 if(!d.ok){fail(d.error||'Помилка');$('list').innerHTML='<div class="empty">Список недоступний.</div>';$('make').disabled=/прав /.test(d.error||'');return}
 fail('');$('make').disabled=false;ROWS=d.rows;const live=ROWS.filter(r=>!r.archived),arch=ROWS.filter(r=>r.archived);$('at').textContent='· '+live.length+' · на '+d.at;
 $('list').innerHTML=live.map(rowHTML).join('')||'<div class="empty">Промокодів ще немає. Натисніть «+ Новий промокод».</div>';
 $('archbox').hidden=!arch.length;$('archn').textContent='· '+arch.length;$('arch').innerHTML=arch.map(rowHTML).join('');}
$('reload').onclick=load;
function openNew(on){$('newbox').hidden=!on;$('addbtn').classList.toggle('on',on);if(on){$('newbox').scrollIntoView({behavior:'smooth',block:'center'});setTimeout(()=>$('code').focus({preventScroll:true}),300)}}
$('addbtn').onclick=()=>openNew($('newbox').hidden);$('newx').onclick=()=>openNew(false);
const up=el=>{el.value=el.value.toUpperCase().replace(/\s+/g,'')};
$('code').oninput=()=>up($('code'));
const sumTxt=b=>'<p><b>−'+esc(b.percent)+'%</b> на все замовлення в shop.obiimy.world.</p><p>'+(b.once?'По одному на покупця.':'Без обмеження на покупця.')+(b.first_only?' Лише для покупців без замовлень.':'')+(b.limit?' Загальний ліміт: '+esc(b.limit)+'.':'')+(b.starts?' З '+dm(b.starts)+'.':'')+(b.ends?' Діє до '+dm(b.ends)+'.':' Безстроково.')+'</p>';
$('make').onclick=()=>{const b={code:$('code').value.trim(),percent:$('pct').value,once:$('once').checked,first_only:$('first').checked,limit:$('lim').value.trim(),ends:$('ends').value};
 if(!b.code){$('msg').textContent='Введіть код.';$('msg').className='msg bad';$('code').focus();return}
 if(ROWS.some(r=>r.code.toUpperCase()===b.code.toUpperCase())){$('msg').textContent='Такий код уже є в магазині.';$('msg').className='msg bad';return}
 ask('Створити промокод '+b.code+'?',sumTxt(b)+'<p>Код запрацює в магазині одразу.</p>','Створити',async()=>{
  $('make').disabled=true;$('msg').textContent='Створюю…';$('msg').className='msg';const d=await post('/api/promo',b);$('make').disabled=false;
  if(!d.ok){$('msg').textContent=d.error||'Помилка';$('msg').className='msg bad';return}
  $('msg').textContent='';$('code').value='';openNew(false);await load();const row=[...document.querySelectorAll('.row')].find(x=>x.querySelector('.code').firstChild.textContent===d.code);if(row)row.scrollIntoView({behavior:'smooth',block:'center'});});};
const mon=(v,c)=>(c==='USD'?'$':'')+Number(v).toLocaleString('uk-UA',{maximumFractionDigits:2})+(c&&c!=='USD'?' '+c:'');
async function showUse(code,btn){const box=btn.closest('.row').querySelector('[data-usebox]');if(!box)return;if(!box.hidden){box.hidden=true;btn.textContent='Хто застосував';return}
 box.hidden=false;box.innerHTML='<p class="used">Завантажую замовлення з кодом '+esc(code)+'…</p>';let d;try{d=await (await api('/api/promo/usage?code='+encodeURIComponent(code),{cache:'no-store'})).json()}catch(x){d={ok:false,error:'Сервіс не відповідає.'}}
 if(!d.ok){box.innerHTML='<p class="msg bad">'+esc(d.error||'Помилка')+'</p>';return}btn.textContent='Сховати список';
 if(!d.rows.length){box.innerHTML='<p class="used">Цей код ще ніхто не застосував.</p>';return}
 const mails=[...new Set(d.rows.filter(r=>!r.cancelled&&r.email).map(r=>r.email))];
 box.innerHTML='<p class="used"><b>'+d.count+'</b> замовлень · <b>'+d.buyers+'</b> покупців · на <b>'+mon(d.total,d.currency)+'</b> · знижок надано на <b>'+mon(d.discount,d.currency)+'</b>'+(mails.length?' <button class="ghost" data-copy="'+esc(mails.join(', '))+'">Копіювати e-mail ('+mails.length+')</button>':'')+'</p>'
  +'<div class="ut"><table><tr><th>Дата</th><th>Замовлення</th><th>Покупець</th><th>E-mail</th><th class="num">Сума</th><th class="num">Знижка</th></tr>'+d.rows.map(r=>'<tr'+(r.cancelled?' class="cx"':'')+'><td>'+dm(r.at)+'</td><td><a href="'+esc(r.url)+'" target="_blank" rel="noopener">'+esc(r.order)+'</a>'+(r.cancelled?' <span class="st off">скасовано</span>':'')+'</td><td>'+esc(r.name||'—')+(r.orders>1?' <span class="used">· замовлень: '+r.orders+'</span>':'')+'</td><td>'+esc(r.email||'—')+'</td><td class="num">'+mon(r.total,r.currency)+'</td><td class="num">−'+mon(r.discount,r.currency)+'</td></tr>').join('')+'</table></div>';}
function showEdit(id,btn){const r=ROWS.find(x=>x.id===id),box=btn.closest('.row').querySelector('[data-editbox]');if(!r||!box)return;if(!box.hidden){box.hidden=true;return}
 box.hidden=false;box.innerHTML='<h3>Редагувати '+esc(r.code)+'</h3><div class="form"><label class="f">Код<input data-f="code" value="'+esc(r.code)+'" autocomplete="off" spellcheck="false" maxlength="30"></label><label class="f">Знижка, %<input data-f="percent" value="'+esc(r.percent)+'" inputmode="decimal"></label><label class="f">Ліміт використань<input data-f="limit" value="'+esc(r.limit||'')+'" placeholder="без ліміту" inputmode="numeric"></label><label class="f">Діє з<input data-f="starts" type="date" value="'+esc(r.starts||'')+'"></label><label class="f">Діє до<input data-f="ends" type="date" value="'+esc(r.ends||'')+'"></label>'
  +'<label class="c"><input type="checkbox" data-f="once"'+(r.once?' checked':'')+'><span>По одному на покупця</span></label><label class="c"><input type="checkbox" data-f="first_only"'+(r.first_only?' checked':'')+'><span>Лише для тих, хто ще нічого не купував<small>Новому гостю, якого магазин ще не знає за e-mail, такий код не подіє.</small></span></label>'
  +'<div class="acts"><button class="go" data-save="'+esc(id)+'">Зберегти</button><button class="ghost" data-editx="1">Скасувати</button><span class="msg"></span></div></div>';
 box.querySelector('[data-f=code]').oninput=e=>up(e.target);box.scrollIntoView({behavior:'smooth',block:'center'});}
document.addEventListener('click',async e=>{const t=e.target;
 if(t.dataset.use){showUse(t.dataset.use,t);return}
 if(t.dataset.edit){showEdit(t.dataset.edit,t);return}
 if(t.dataset.editx){t.closest('.edit').hidden=true;return}
 if(t.dataset.save){const box=t.closest('.edit'),v=n=>box.querySelector('[data-f='+n+']'),r=ROWS.find(x=>x.id===t.dataset.save),msg=box.querySelector('.msg');
  const b={id:t.dataset.save,code:v('code').value.trim(),percent:v('percent').value,limit:v('limit').value.trim(),starts:v('starts').value,ends:v('ends').value,once:v('once').checked,first_only:v('first_only').checked};
  if(ROWS.some(x=>x.id!==b.id&&x.code.toUpperCase()===b.code.toUpperCase())){msg.textContent='Такий код уже є в магазині.';msg.className='msg bad';return}
  ask('Зберегти зміни в '+(r?r.code:'')+'?',(r&&b.code.toUpperCase()!==r.code.toUpperCase()?'<p>Код зміниться на <b>'+esc(b.code.toUpperCase())+'</b>: старе посилання й старий код перестануть діяти.</p>':'')+sumTxt(b)+(r&&r.status==='ACTIVE'?'<p>Код діє — нові умови запрацюють одразу.</p>':''),'Зберегти',async()=>{t.disabled=true;msg.textContent='Зберігаю…';msg.className='msg';const d=await post('/api/promo/update',b);t.disabled=false;if(!d.ok){msg.textContent=d.error||'Помилка';msg.className='msg bad';return}load();});return}
 if(t.dataset.copy){try{await navigator.clipboard.writeText(t.dataset.copy);const o=t.textContent;t.textContent='Скопійовано';setTimeout(()=>t.textContent=o,1500)}catch(x){prompt('Посилання',t.dataset.copy)}return}
 if(t.dataset.tg){const on=t.dataset.on==='1',r=ROWS.find(x=>x.id===t.dataset.tg);ask((on?'Увімкнути':'Вимкнути')+' промокод '+(r?r.code:'')+'?','<p>'+(on?'Код знову діятиме в магазині.':'Код перестане діяти одразу. Його можна ввімкнути знову.')+'</p>',on?'Увімкнути':'Вимкнути',async()=>{t.disabled=true;const d=await post('/api/promo/toggle',{id:t.dataset.tg,on});if(!d.ok){fail(d.error||'Помилка');t.disabled=false;return}load();});return}
 if(t.dataset.arch){const on=t.dataset.on==='1',r=ROWS.find(x=>x.id===t.dataset.arch);ask(on?'Перенести '+(r?r.code:'')+' в архів?':'Повернути '+(r?r.code:'')+' з архіву?','<p>'+(on?'Код буде вимкнено й прибрано зі списку в розділ «Архів». Звідти його можна повернути.':'Код повернеться в список вимкненим — увімкніть його, якщо він має діяти.')+'</p>',on?'В архів':'Повернути',async()=>{t.disabled=true;const d=await post('/api/promo/archive',{id:t.dataset.arch,on});if(!d.ok){fail(d.error||'Помилка');t.disabled=false;return}await load();if(on)$('archbox').open=true;});return}
 if(t.dataset.del){const r=ROWS.find(x=>x.id===t.dataset.del);ask('Видалити промокод '+(r?r.code:'')+' назавжди?','<p>Код зникне з Shopify, повернути його не можна.'+(r&&r.used?' Ним скористалися <b>'+r.used+'</b> разів — лічильник і зв’язок із цим кодом зникнуть, самі замовлення лишаться.':'')+'</p><p>Якщо код ще може знадобитися, краще «В архів».</p>','Видалити назавжди',async()=>{t.disabled=true;const d=await post('/api/promo/delete',{id:t.dataset.del,code:r?r.code:''});if(!d.ok){fail(d.error||'Помилка');t.disabled=false;return}load();},true);return}});
if(KEY){const l=$('lnk');if(l)l.href+='&key='+encodeURIComponent(KEY);}
load();
</script></body></html>"""
