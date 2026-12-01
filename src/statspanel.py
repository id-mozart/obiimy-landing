#!/usr/bin/env python3
"""«Статистика» — the GA4 report of the marketing service for a chosen period (01.12.2026, the client: «прочесть инструкции и выводить
автоматически вот такой отчет за указанный период, где-то на marketing.obiimy.world/stats»). The instructions are the ТЗ «Отчетность GA4 |
Агент» v1.5 (14.11.2026) from the client's Drive, the sample is the Google Doc «Отчет | OBIIMY».

What it does: reads Google Analytics 4 (Data API v1beta runReport, v1alpha runFunnelReport, Admin API keyEvents) and the orders of KeyCRM,
computes every number in Python and returns one JSON; the page draws the tables and the rule-based observations (ТЗ §7). Nothing is
written to GA4, the site or KeyCRM. Numbers are never invented: a block that failed carries `error` and the page says so.

Access to GA4: OAuth of a Google account that can read the property (scope analytics.readonly). GET /stats/connect sends the manager to
Google, GET /stats/oauth takes the code back and keeps the refresh token in data/ga4/token.json on the volume (or GA4_REFRESH_TOKEN).
Settings — environment: GA4_PROPERTY_ID (the numeric id, not G-…), GA4_CLIENT_ID, GA4_CLIENT_SECRET, optional GA4_REFRESH_TOKEN.
Mounted by src/deck-editor.py behind the manager's key: GET /stats, GET /api/stats?from=&to=[&refresh=1], GET /stats/connect, GET /stats/oauth.

Not in this version (ТЗ §9, §3.2, §3.7): the Google Sheet export, the run on the 2nd of each month, the rendered check of the site's
pages, BigQuery paths and time-to-purchase, ad accounts. The report says «не определено» where those would be needed.
"""
import datetime as dt, hashlib, hmac, json, os, pathlib, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
DIR = ROOT / "data" / "ga4"
TOKEN = DIR / "token.json"
CACHE = DIR / "reports"
PROP = (os.environ.get("GA4_PROPERTY_ID") or "").strip()
CID = (os.environ.get("GA4_CLIENT_ID") or "").strip()
CSEC = (os.environ.get("GA4_CLIENT_SECRET") or "").strip()
SCOPE = "https://www.googleapis.com/auth/analytics.readonly"
SCHEMA = "1.0"                                   # the version of the JSON below; bump when a field changes its meaning
SITE_SOURCE = 6                                  # KeyCRM source «САЙТ»: the only one whose orders carry the visit's UTM
SKIP_STATUSES = {19, 20}                         # KeyCRM: canceled, «Задвоєні дані» — the same rule as src/customerspanel.py
COMMERCE = ["view_item", "add_to_cart", "begin_checkout", "purchase"]
CONTACT = ["Click_number", "Click_Telegram", "Quick_order_form_sent", "Form_Call_you_back_sent"]
GROUPS = {"view_item": "Интерес", "view_item_list": "Интерес", "select_item": "Интерес", "add_to_cart": "Действия перед покупкой",
          "begin_checkout": "Действия перед покупкой", "add_shipping_info": "Действия перед покупкой", "add_payment_info": "Действия перед покупкой",
          "Click_number": "Обращения", "Click_Telegram": "Обращения", "Quick_order_form_sent": "Обращения", "Form_Call_you_back_sent": "Обращения", "purchase": "Покупки"}
MEANING = {"view_item": "Просмотр товара", "view_item_list": "Просмотр списка товаров", "select_item": "Выбор товара в списке", "add_to_cart": "Добавление в корзину",
           "begin_checkout": "Начало оформления", "add_shipping_info": "Выбор доставки", "add_payment_info": "Выбор оплаты", "purchase": "Зарегистрированная покупка",
           "Click_number": "Судя по названию, клик по телефону", "Click_Telegram": "Судя по названию, переход в Telegram", "Quick_order_form_sent": "Отправка быстрого заказа", "Form_Call_you_back_sent": "Судя по названию, отправка формы «перезвоните мне»",
           "page_view": "Просмотр страницы", "session_start": "Начало сеанса", "first_visit": "Первое посещение", "user_engagement": "Взаимодействие", "scroll": "Прокрутка страницы",
           "form_start": "Начало заполнения формы", "form_submit": "Отправка формы", "click": "Клик по внешней ссылке", "view_cart": "Просмотр корзины", "remove_from_cart": "Удаление из корзины", "video_start": "Начало видео", "video_progress": "Просмотр видео", "video_complete": "Видео досмотрено", "view_search_results": "Поиск по сайту"}

TZ = os.environ.get("GA4_TZ") or "Europe/Kyiv"         # the property's time zone: «today», the default period and the stamps follow it, not the server's UTC
def _now():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo(TZ))
    except Exception: return dt.datetime.now(dt.timezone(dt.timedelta(hours=2)))      # no tz database on the machine: Kyiv winter time
def _today(): return _now().date()
def _stamp(fmt="%Y-%m-%d %H:%M"): return _now().strftime(fmt)

class StatsError(Exception):
    def __init__(self, msg, status=400): super().__init__(msg); self.status = status

# ── Google OAuth ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def configured(): return bool(PROP and CID and CSEC)

def _saved():
    try: return json.loads(TOKEN.read_text(encoding="utf-8"))
    except Exception: return {}

def _refresh_token(): return (os.environ.get("GA4_REFRESH_TOKEN") or "").strip() or _saved().get("refresh_token") or ""
def connected(): return bool(configured() and _refresh_token())

def state(secret):
    """The `state` of the OAuth round trip: a time stamp signed with the manager's key, so /stats/oauth (which Google opens without the key)
    only accepts a code that this service asked for within the last 15 minutes."""
    t = str(int(time.time())); return t + "." + hmac.new((secret or CSEC).encode(), ("ga4:" + t).encode(), hashlib.sha256).hexdigest()[:32]

def state_ok(value, secret):
    t, _, sig = (value or "").partition(".")
    if not t.isdigit() or abs(time.time() - int(t)) > 900: return False
    return hmac.compare_digest(sig, hmac.new((secret or CSEC).encode(), ("ga4:" + t).encode(), hashlib.sha256).hexdigest()[:32])

def auth_url(redirect, st):
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(dict(client_id=CID, redirect_uri=redirect, response_type="code", scope=SCOPE,
                                                                                      access_type="offline", prompt="consent", state=st))

def _form(url, fields):
    req = urllib.request.Request(url, urllib.parse.urlencode(fields).encode(), {"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise StatsError("Google OAuth: HTTP %s %s" % (e.code, e.read()[:300].decode("utf-8", "replace")), 502)

def exchange(code, redirect):
    """The code Google sent back → the refresh token on the volume. Google gives a refresh token only with prompt=consent, which auth_url asks for."""
    d = _form("https://oauth2.googleapis.com/token", dict(code=code, client_id=CID, client_secret=CSEC, redirect_uri=redirect, grant_type="authorization_code"))
    if not d.get("refresh_token"): raise StatsError("Google не вернул refresh token — повторите подключение.", 502)
    DIR.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(json.dumps(dict(refresh_token=d["refresh_token"], saved_at=time.strftime("%Y-%m-%d %H:%M")), ensure_ascii=False), encoding="utf-8")
    try: os.chmod(TOKEN, 0o600)
    except OSError: pass
    _ACCESS.update(token="", until=0)

_ACCESS = dict(token="", until=0); _LOCK = threading.Lock()
def _access():
    with _LOCK:
        if _ACCESS["token"] and time.time() < _ACCESS["until"]: return _ACCESS["token"]
        rt = _refresh_token()
        if not rt: raise StatsError("GA4 не подключён: откройте «Подключить Google Analytics».", 409)
        try: d = _form("https://oauth2.googleapis.com/token", dict(refresh_token=rt, client_id=CID, client_secret=CSEC, grant_type="refresh_token"))
        except StatsError as e:
            if "invalid_grant" in str(e): raise StatsError("Доступ Google отозван или истёк — подключите Google Analytics заново.", 409)
            raise
        _ACCESS.update(token=d["access_token"], until=time.time() + int(d.get("expires_in", 3600)) - 120)
        return _ACCESS["token"]

def _call(url, body=None):
    """One Google API call with a few retries on quota and server errors (ТЗ §8: limited retries with a growing pause)."""
    last = None
    for attempt in range(4):
        req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None,
                                     {"Authorization": "Bearer " + _access(), "Content-Type": "application/json"}, method="POST" if body is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raw = e.read()[:600].decode("utf-8", "replace")
            try: msg = json.loads(raw)["error"]["message"]
            except Exception: msg = raw
            last = StatsError("GA4 HTTP %s: %s" % (e.code, msg), 502)
            if e.code in (429, 500, 502, 503, 504): time.sleep(2 * (attempt + 1)); continue
            raise last
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = StatsError("GA4: %s" % e, 502); time.sleep(2 * (attempt + 1))
    raise last

def run(dims, mets, ranges, filt=None, order=None):
    """runReport, every page of it (ТЗ §8): → (rows, meta). A row is {dimension: text, metric: number, "range": name of its date range}."""
    rows, meta, offset, total = [], {}, 0, None
    while True:
        body = dict(dateRanges=ranges, dimensions=[dict(name=d) for d in dims], metrics=[dict(name=m) for m in mets], limit=100000, offset=offset, keepEmptyRows=False)
        if filt: body["dimensionFilter"] = filt
        if order: body["orderBys"] = order
        d = _call("https://analyticsdata.googleapis.com/v1beta/properties/%s:runReport" % PROP, body)
        dh = [h["name"] for h in d.get("dimensionHeaders", [])]; mh = [h["name"] for h in d.get("metricHeaders", [])]
        for r in d.get("rows", []):
            row = {n: v.get("value", "") for n, v in zip(dh, r.get("dimensionValues", []))}
            row["range"] = row.pop("dateRange", ranges[0].get("name", "cur"))
            for n, v in zip(mh, r.get("metricValues", [])):
                try: row[n] = float(v.get("value") or 0)
                except ValueError: row[n] = 0.0
            rows.append(row)
        md = d.get("metadata") or {}
        meta = dict(currency=md.get("currencyCode"), tz=md.get("timeZone"), thresholding=bool(md.get("subjectToThresholding")), other_row=bool(md.get("dataLossFromOtherRow")),
                    sampled=bool(md.get("samplingMetadatas")), row_count=d.get("rowCount", 0))
        total = d.get("rowCount", 0); offset += len(d.get("rows", []))
        if len(d.get("rows", [])) < 100000: break                      # rowCount counts one date range, the rows come for both: stop on a short page, not on the count
    meta["complete"] = len(rows) >= (total or 0) * len(ranges) or len(rows) >= (total or 0)
    return rows, meta

def _in(dim, values): return dict(filter=dict(fieldName=dim, inListFilter=dict(values=list(values))))

# ── periods ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def default_period(today=None):
    """ТЗ §2: the three last completed calendar months before the current one (02.12.2026 → 01.09–30.11.2026)."""
    t = today or _today(); end = t.replace(day=1) - dt.timedelta(days=1)
    y, m = end.year, end.month - 2
    if m < 1: y, m = y - 1, m + 12
    return dt.date(y, m, 1), end

def previous(start, end):
    """What the period is compared with: whole calendar months → the same number of months right before; otherwise the same number of days."""
    whole = start.day == 1 and (end + dt.timedelta(days=1)).day == 1
    if whole:
        n = (end.year - start.year) * 12 + end.month - start.month + 1
        y, m = start.year, start.month - n
        while m < 1: y, m = y - 1, m + 12
        return dt.date(y, m, 1), start - dt.timedelta(days=1)
    n = (end - start).days + 1
    return start - dt.timedelta(days=n), start - dt.timedelta(days=1)

def _d(v, pv):
    """current, previous → the change (ТЗ §5: «ранее 0» instead of an infinite growth; a missing value stays None)."""
    if v is None or pv is None: return dict(v=v, p=pv, d=None, pct=None)
    return dict(v=v, p=pv, d=v - pv, pct=((v - pv) / pv * 100) if pv else None)

def _ratio(a, b): return (a / b) if b else None

# ── the blocks ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
SUM_A = ["activeUsers", "totalUsers", "sessions", "engagedSessions", "userEngagementDuration", "screenPageViews", "eventCount", "keyEvents", "ecommercePurchases", "purchaseRevenue"]
SUM_B = ["totalPurchasers"]

def _derive(t):
    """The raw totals of a segment → the figures of ТЗ §5, every share recomputed from its numerator and denominator."""
    au = t.get("activeUsers") or 0
    return dict(t, avg_engagement=_ratio(t.get("userEngagementDuration", 0), au), events_per_user=_ratio(t.get("eventCount", 0), au), key_per_user=_ratio(t.get("keyEvents", 0), au),
                key_share=_ratio(t.get("keyEvents", 0), t.get("eventCount", 0)), views_per_user=_ratio(t.get("screenPageViews", 0), au),
                engagement_rate=_ratio(t.get("engagedSessions", 0), t.get("sessions", 0)))

def b_summary(R):
    a, ma = run([], SUM_A, R); b, _ = run([], SUM_B, R); ev, _ = run(["eventName"], ["eventCount"], R, _in("eventName", COMMERCE + CONTACT))
    out = {}
    for name in ("cur", "prev"):
        t = {}
        for r in a + b:
            if r["range"] == name: t.update({k: v for k, v in r.items() if k != "range"})
        for e in COMMERCE + CONTACT: t["ev_" + e] = sum(r["eventCount"] for r in ev if r["range"] == name and r["eventName"] == e)
        out[name] = _derive(t)
    return dict(cur=out["cur"], prev=out["prev"], meta=ma)

def b_months(R):
    rows, _ = run(["yearMonth"], SUM_A, [R[0]]); ev, _ = run(["yearMonth", "eventName"], ["eventCount"], [R[0]], _in("eventName", COMMERCE))
    out = []
    for r in sorted(rows, key=lambda r: r["yearMonth"]):
        t = {k: v for k, v in r.items() if k not in ("range", "yearMonth")}
        for e in COMMERCE: t["ev_" + e] = sum(x["eventCount"] for x in ev if x["yearMonth"] == r["yearMonth"] and x["eventName"] == e)
        out.append(dict(_derive(t), month=r["yearMonth"][:4] + "-" + r["yearMonth"][4:]))
    return out

def b_channels(R):
    dim = "sessionDefaultChannelGroup"
    rows, meta = run([dim], ["sessions", "activeUsers", "engagedSessions", "userEngagementDuration", "eventCount", "keyEvents", "ecommercePurchases", "purchaseRevenue", "totalPurchasers"], R)
    ev, _ = run([dim, "eventName"], ["eventCount"], [R[0]], _in("eventName", COMMERCE + CONTACT))
    prev = {r[dim]: r for r in rows if r["range"] == "prev"}; cur = {r[dim]: r for r in rows if r["range"] == "cur"}
    mets = [k for k in (rows[0] if rows else {}) if k not in ("range", dim)]
    out = []
    for name in list(cur) + [n for n in prev if n not in cur]:            # a channel that had sessions only in the comparison period stays in the table, with zeros
        r = cur.get(name) or dict.fromkeys(mets, 0.0)
        t = _derive({k: v for k, v in r.items() if k not in ("range", dim)})
        for e in COMMERCE + CONTACT: t["ev_" + e] = sum(x["eventCount"] for x in ev if x[dim] == name and x["eventName"] == e)
        t["purchase_session_rate"] = _ratio(t.get("ecommercePurchases", 0), t.get("sessions", 0))     # purchases per session, not the share of sessions with a purchase
        p = prev.get(name) or {}
        out.append(dict(t, channel=name or "(not set)", prev_sessions=p.get("sessions") or 0, prev_purchases=p.get("ecommercePurchases") or 0, prev_revenue=p.get("purchaseRevenue") or 0))
    out.sort(key=lambda t: -t.get("sessions", 0))
    return dict(rows=out, meta=meta)

def _norm(path):
    """The analytical key of a page: the path without the query (ТЗ §4.4: UTM and ad ids are not part of the key)."""
    return (path or "/").split("?")[0].split("#")[0] or "/"

def _ptype(path, ev):
    """A rough page type (ТЗ §2 asks for URL rules; none are agreed yet, so: by the events the page has and a few obvious paths)."""
    p = path.lower()
    if p in ("/", "/ru/", "/en/", "/ua/", "/uk/"): return "главная"
    if re.search(r"/checkout|/cart(/|$)|korzin|koshik", p): return "корзина / оформление"
    if ev.get("view_item", 0) > 0: return "товар"
    if re.search(r"/blog|/news|/article", p): return "контент"
    return "категория / прочее"

def b_pages(R):
    keys = ["hostName", "pagePath"]
    rows, meta = run(keys, ["activeUsers", "screenPageViews", "userEngagementDuration", "eventCount", "keyEvents"], R)
    titles, _ = run(keys + ["pageTitle"], ["screenPageViews"], [R[0]])
    ev, _ = run(keys + ["eventName"], ["eventCount"], [R[0]], _in("eventName", COMMERCE + CONTACT))
    best = {}
    for t in titles:                                                    # one page — one title: the one most views were recorded with
        k = (t["hostName"], t["pagePath"])
        if k not in best or t["screenPageViews"] > best[k][0]: best[k] = (t["screenPageViews"], t["pageTitle"])
    evs = {}
    for e in ev: evs.setdefault((e["hostName"], e["pagePath"]), {})[e["eventName"]] = e["eventCount"]
    prev = {(r["hostName"], r["pagePath"]): r for r in rows if r["range"] == "prev"}
    out = []
    for r in rows:
        if r["range"] != "cur": continue
        k = (r["hostName"], r["pagePath"]); e = evs.get(k, {}); p = prev.get(k) or {}        # no row in the comparison period = a real zero there
        t = _derive({m: r[m] for m in ("activeUsers", "screenPageViews", "userEngagementDuration", "eventCount", "keyEvents")})
        out.append(dict(t, host=k[0], path=k[1], title=(best.get(k) or (0, ""))[1], type=_ptype(k[1], e), events=e, prev_users=p.get("activeUsers") or 0, prev_key=p.get("keyEvents") or 0,
                        cart_per_view=_ratio(e.get("add_to_cart", 0), e.get("view_item", 0))))
    out.sort(key=lambda t: -t.get("activeUsers", 0))
    # the rankings are cut from the whole list here, not in the browser from the top by users (a page with few users can lead by carts)
    by_cart = sorted((t for t in out if t["events"].get("add_to_cart")), key=lambda t: -t["events"]["add_to_cart"])[:30]
    product = sorted((t for t in out if t["events"].get("view_item", 0) >= 100), key=lambda t: (t["cart_per_view"] or 0, -t["events"]["view_item"]))
    return dict(rows=out[:300], by_cart=by_cart, with_carts=sum(1 for t in out if t["events"].get("add_to_cart")), product=product, total_rows=len(out), totals=dict(eventCount=sum(t["eventCount"] for t in out), keyEvents=sum(t["keyEvents"] for t in out)), meta=meta)

def b_events(R, key_cfg):
    rows, meta = run(["eventName"], ["eventCount", "totalUsers", "keyEvents"], R)
    prev = {r["eventName"]: r for r in rows if r["range"] == "prev"}
    cur = {r["eventName"]: r for r in rows if r["range"] == "cur"}; total_key = sum(r["keyEvents"] for r in cur.values())
    cfg = {k["eventName"]: k for k in (key_cfg or [])}
    names = list(cur) + [n for n in list(prev) + CONTACT + list(cfg) if n not in cur]      # also what stopped firing, what is expected and what is marked as key: a zero there is news
    out = []
    for name in dict.fromkeys(names):
        r = cur.get(name) or {}; p = prev.get(name) or {}
        out.append(dict(event=name, meaning=MEANING.get(name, ""), group=GROUPS.get(name, "Прочее"), count=r.get("eventCount", 0), users=r.get("totalUsers", 0), key=r.get("keyEvents", 0),
                        key_share=_ratio(r.get("keyEvents", 0), total_key), is_key=(name in cfg) if key_cfg is not None else None, counting=(cfg.get(name) or {}).get("countingMethod"),
                        prev_count=p.get("eventCount", 0), prev_key=p.get("keyEvents", 0)))
    out.sort(key=lambda o: (-o["key"], -o["count"], -o["prev_count"]))
    return dict(rows=out, total_key=total_key, prev_total_key=sum(r["keyEvents"] for r in prev.values()), meta=meta)

def b_key_config():
    d = _call("https://analyticsadmin.googleapis.com/v1beta/properties/%s/keyEvents?pageSize=200" % PROP)
    return [dict(eventName=k.get("eventName"), countingMethod=k.get("countingMethod"), createTime=k.get("createTime")) for k in d.get("keyEvents", [])]

def _item_key(r):
    """One product — one row. The site sends add_to_cart with the bare name and view_item / purchase with «… (артикул: X)», so the pair
    (itemId, itemName) splits every product in two; the key is the itemId, and for items without one — the name with that suffix cut off."""
    name = re.sub(r"\s*\(артикул:.*\)\s*$", "", r.get("itemName") or "", flags=re.I).strip()
    i = (r.get("itemId") or "").strip()
    return ("id", i) if i and i != "(not set)" else ("name", name.lower())

def b_items(R):
    rows, meta = run(["itemId", "itemName"], ["itemsViewed", "itemsAddedToCart", "itemsPurchased", "itemRevenue"], R)
    agg = {}
    for r in rows:
        a = agg.setdefault(_item_key(r), dict(id="", name="", top=-1, viewed=0, added=0, purchased=0, revenue=0, prev_viewed=0, prev_purchased=0, prev_revenue=0))
        if r["range"] == "cur":
            a["viewed"] += r["itemsViewed"]; a["added"] += r["itemsAddedToCart"]; a["purchased"] += r["itemsPurchased"]; a["revenue"] += r["itemRevenue"]
        else:
            a["prev_viewed"] += r["itemsViewed"]; a["prev_purchased"] += r["itemsPurchased"]; a["prev_revenue"] += r["itemRevenue"]
        if r["itemsViewed"] + (1 if r["range"] == "cur" else 0) > a["top"]:     # the name the product is viewed under, the current period first
            a["top"] = r["itemsViewed"] + (1 if r["range"] == "cur" else 0); a["name"] = r["itemName"]
        if r["itemId"] and r["itemId"] != "(not set)": a["id"] = r["itemId"]
    out = []
    for a in agg.values():
        if not (a["viewed"] or a["added"] or a["purchased"]): continue      # seen in the comparison period only
        a.pop("top"); out.append(dict(a, add_per_view=_ratio(a["added"], a["viewed"]), buy_per_add=_ratio(a["purchased"], a["added"])))
    tot = dict(viewed=sum(o["viewed"] for o in out), added=sum(o["added"] for o in out), purchased=sum(o["purchased"] for o in out), revenue=sum(o["revenue"] for o in out))
    out.sort(key=lambda o: -o["viewed"])
    return dict(rows=out, total_rows=len(out), totals=tot, no_id=sum(1 for o in out if not o["id"]), meta=meta)

RETENTION = {"TWO_MONTHS": 2, "FOURTEEN_MONTHS": 14, "TWENTY_SIX_MONTHS": 26, "THIRTY_EIGHT_MONTHS": 38, "FIFTY_MONTHS": 50}

def _funnel_call(a, b):
    body = dict(dateRanges=[dict(startDate=str(a), endDate=str(b))],
                funnel=dict(isOpenFunnel=False, steps=[dict(name=MEANING[e], filterExpression=dict(funnelEventFilter=dict(eventName=e))) for e in COMMERCE]))
    d = _call("https://analyticsdata.googleapis.com/v1alpha/properties/%s:runFunnelReport" % PROP, body)
    t = d.get("funnelTable") or {}
    dh = [h["name"] for h in t.get("dimensionHeaders", [])]; mh = [h["name"] for h in t.get("metricHeaders", [])]
    steps = []
    for r in t.get("rows", []):
        row = {n: v.get("value", "") for n, v in zip(dh, r.get("dimensionValues", []))}
        row.update({n: float(v.get("value") or 0) for n, v in zip(mh, r.get("metricValues", []))})
        steps.append(row)
    return steps

def b_funnel(start, end):
    """ТЗ §4.7: the closed funnel view_item → add_to_cart → begin_checkout → purchase, users who did the steps in this order within the window
    (other events may come between; no time limit between the steps). v1alpha — if Google changes or refuses it the block reports the error.
    The funnel reads event-level data, which GA4 keeps only for the property's retention term (here two months): a period that starts earlier
    would silently come back cut, so the window is cut here, openly, and the page prints its real dates. Step 1 is also checked against
    the users of view_item from runReport over the same window."""
    months = None; note = []
    try: months = RETENTION.get(_call("https://analyticsadmin.googleapis.com/v1beta/properties/%s/dataRetentionSettings" % PROP).get("eventDataRetention"))
    except Exception as e: note.append("срок хранения событий в GA4 узнать не удалось (%s): воронка может охватывать не весь период" % str(e)[:120])
    if months is None and not note: note.append("срок хранения событий в GA4 не распознан: воронка может охватывать не весь период")
    a = start
    if months:
        t = _today(); y, m = t.year, t.month - months
        while m < 1: y, m = y - 1, m + 12
        import calendar
        floor = dt.date(y, m, min(t.day, calendar.monthrange(y, m)[1])) + dt.timedelta(days=1)
        if a < floor: a = floor
    if a > end: return dict(steps=[], limited=True, window=None, retention_months=months,
                            note=["период целиком старше срока хранения событий в GA4 (%d мес.): последовательная воронка за него недоступна" % months])
    steps = _funnel_call(a, end)
    out = []; first = None
    for e in COMMERCE:
        row = next((s for s in steps if s.get("funnelStepName", "").endswith(MEANING[e])), None)
        users = row.get("activeUsers") if row else (0.0 if out and out[-1]["users"] == 0 else None)     # GA4 leaves out the steps after an empty one; anything else missing is «нет данных»
        if first is None: first = users
        pu = out[-1]["users"] if out else None; ok = users is not None and pu is not None
        out.append(dict(event=e, step=MEANING[e], users=users, from_prev=_ratio(users, pu) if ok else None, lost=(pu - users) if ok else None,
                        lost_rate=_ratio(pu - users, pu) if ok else None, overall=_ratio(users, first) if users is not None and first else None))
    if any(s["users"] is None for s in out): note.append("GA4 не вернул часть шагов: они показаны как «нет данных»")
    limited = a > start
    if limited: note.append("события в GA4 хранятся %d мес., поэтому воронка построена за %s – %s, а не за весь период" % (months, a.strftime("%d.%m.%Y"), end.strftime("%d.%m.%Y")))
    try:
        vu, _ = run(["eventName"], ["totalUsers"], [dict(startDate=str(a), endDate=str(end), name="cur")], _in("eventName", ["view_item"]))
        vu = vu[0]["totalUsers"] if vu else 0.0
        if out[0]["users"] is not None and vu and abs(out[0]["users"] - vu) / vu > .05:
            note.append("первый шаг воронки (%s) расходится с числом пользователей события view_item за то же окно (%s) больше чем на 5%%" % (_nn(out[0]["users"]), _nn(vu)))
    except Exception: vu = None
    return dict(steps=out, limited=limited, window=dict(start=str(a), end=str(end)), retention_months=months, view_item_users=vu, note=note,
                unit="пользователь; шаги по порядку в пределах окна, между шагами возможны другие события, лимит времени между шагами не задан")

def b_landing(R):
    dims = ["sessionDefaultChannelGroup", "landingPagePlusQueryString", "deviceCategory"]
    rows, meta = run(dims, ["sessions", "addToCarts", "ecommercePurchases", "purchaseRevenue"], [R[0]])
    agg = {}
    for r in rows:                                                       # the query string is dropped before the report sees it (ТЗ §8: no query parameters in the output)
        k = (r[dims[0]] or "(not set)", _norm(r[dims[1]]) if r[dims[1]] not in ("", "(not set)") else "(not set)", r[dims[2]])
        a = agg.setdefault(k, dict(sessions=0, carts=0, purchases=0, revenue=0))
        a["sessions"] += r["sessions"]; a["carts"] += r["addToCarts"]; a["purchases"] += r["ecommercePurchases"]; a["revenue"] += r["purchaseRevenue"]
    out = [dict(channel=k[0], landing=k[1], device=k[2], purchase_per_session=_ratio(a["purchases"], a["sessions"]), **a) for k, a in agg.items()]
    out.sort(key=lambda o: -o["sessions"])
    buy = sorted((o for o in out if o["purchases"] > 0), key=lambda o: -o["revenue"])      # from the whole list: a landing with few sessions can lead by revenue
    return dict(rows=out[:200], by_revenue=buy[:50], total_rows=len(out), with_purchases=len(buy), totals=dict(sessions=sum(o["sessions"] for o in out), purchases=sum(o["purchases"] for o in out), revenue=sum(o["revenue"] for o in out)), meta=meta)

SEARCH = ("google", "bing", "yahoo", "duckduckgo", "ecosia", "yandex", "baidu", "brave", "startpage", "seznam", "naver", "qwant", "aol", "ask")

def b_organic(start, end, tzname):
    """ТЗ §3.8, §4.12: orders of organic search by the admin, not by GA4. The admin that keeps the order's source is KeyCRM: the site's orders
    (source «САЙТ») arrive with the visit's utm_source / utm_medium. Organic Search = utm_medium «organic» and a search engine in utm_source
    (an «organic» visit from elsewhere, a social network say, is counted apart and is not search). One order — once, by its id; the month is
    the month the order was created in, in the property's time zone; canceled and duplicate statuses are left out. The sum is the order's
    grand_total (after discounts), гривні. Orders of the site with no saved source are counted apart and never put into organic."""
    import keycrm
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(tzname or "Europe/Kyiv"); utc = dt.timezone.utc
    a = dt.datetime.combine(start, dt.time.min, tz).astimezone(utc); b = dt.datetime.combine(end, dt.time.max, tz).astimezone(utc)
    months = {}; seen = set(); page = 1; unknown = 0; site = 0; other = dict(count=0, amount=0.0, sources={})
    while True:
        d = keycrm.api("GET", "/order", params={"limit": 50, "page": page, "include": "marketing", "sort": "id", "filter[source_id]": SITE_SOURCE,
                                                "filter[created_between]": a.strftime("%Y-%m-%d %H:%M:%S") + "," + b.strftime("%Y-%m-%d %H:%M:%S")})
        for o in d.get("data", []):
            if o["id"] in seen or o.get("source_id") != SITE_SOURCE or o.get("status_id") in SKIP_STATUSES: continue
            seen.add(o["id"])
            created = dt.datetime.fromisoformat(str(o.get("created_at")).replace("Z", "+00:00"))
            if created.tzinfo is None: created = created.replace(tzinfo=utc)
            created = created.astimezone(tz)
            if not (start <= created.date() <= end): continue
            site += 1; m = o.get("marketing") or {}
            medium = (m.get("utm_medium") or "").strip().lower(); src = (m.get("utm_source") or "").strip().lower()
            if not (src or medium): unknown += 1; continue
            if medium != "organic": continue
            if not (set(re.split(r"[^a-z0-9]+", src)) & set(SEARCH) or any(x in src for x in ("ukr.net", "meta.ua"))):
                other["count"] += 1; other["amount"] += float(o.get("grand_total") or 0); other["sources"][src or "(пусто)"] = other["sources"].get(src or "(пусто)", 0) + 1; continue
            mm = months.setdefault(created.strftime("%Y-%m"), dict(count=0, amount=0.0))
            mm["count"] += 1; mm["amount"] += float(o.get("grand_total") or 0)
        if page >= int(d.get("last_page") or 1) or not d.get("data"): break
        page += 1; time.sleep(0.6)
    out = []; cur = start.replace(day=1)
    while cur <= end:
        k = cur.strftime("%Y-%m"); mm = months.get(k) or dict(count=0, amount=0.0)
        out.append(dict(month=k, count=mm["count"], amount=mm["amount"])); cur = (cur.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return dict(rows=out, total=dict(count=sum(o["count"] for o in out), amount=sum(o["amount"] for o in out)), currency="UAH", source="KeyCRM, источник заказа «САЙТ»",
                rule="у заказа сайта utm_medium = organic и в utm_source — поисковая система; статусы «скасовано» и «задвоєні дані» (названия из KeyCRM) исключены; сумма — итог заказа после скидок (grand_total)",
                site_orders=site, unknown_source=unknown, other_organic=other, updated=_stamp() + " (Киев)")

# ── the rule-based observations (ТЗ §7) ─────────────────────────────────────────────────────────────────────────────────────────────────
def _n(v): return ("%d" % round(v)).replace(",", " ") if v is not None else "—"
def _nn(v):
    s = "%d" % round(v or 0); out = ""
    while len(s) > 3: out = " " + s[-3:] + out; s = s[:-3]
    return s + out
def _p(v): return ("%.2f" % (v * 100)).replace(".", ",") + "%" if v is not None else "не рассчитывается"
def _sec(v):
    if v is None: return "—"
    v = int(round(v)); return ("%d мин. %d сек." % (v // 60, v % 60)) if v >= 60 else "%d сек." % v

def observations(rep):
    """Each item: priority (1 — first), segment, the observation with its numbers (and, where it covers several pages, their list), the table it
    comes from, a status («наблюдение по данным» or «гипотеза» — nothing here is «подтверждено», that needs a separate check), a possible
    explanation and what to check."""
    out = []
    def add(prio, seg, obs, table, hyp, check, status="наблюдение по данным", who="", items=None):
        out.append(dict(priority=prio, segment=seg, observation=obs, items=items or [], table=table, hypothesis=hyp, check=check, status=status, who=who))
    E = rep.get("events") or {}; ev = E.get("rows") or []; tk = E.get("total_key") or 0
    vi = next((e for e in ev if e["event"] == "view_item"), None)
    if vi and tk >= 100 and vi["key"] / tk > .8:
        add(1, "Все ключевые события", "view_item даёт %s из %s ключевых событий (%s)." % (_nn(vi["key"]), _nn(tk), _p(vi["key"] / tk)), "События",
            "Общая метрика ключевых событий преимущественно отражает интерес к товарам, а не корзины, оформления и покупки.",
            "Оценивать каналы и страницы по корзинам, оформлениям и покупкам отдельно; общую сумму ключевых не использовать как показатель результата.", who="аналитик")
    P = rep.get("pages") or {}; pg = P.get("rows") or []; pk = (P.get("totals") or {}).get("keyEvents") or 0
    top2 = sorted(pg, key=lambda p: -p["keyEvents"])[:2]
    if pk >= 100 and len(top2) == 2 and sum(p["keyEvents"] for p in top2) / pk > .8:
        add(1, "Страницы: " + " и ".join(p["path"] for p in top2), "Две страницы дают %s из %s ключевых событий всех страниц (%s)." % (_nn(sum(p["keyEvents"] for p in top2)), _nn(pk), _p(sum(p["keyEvents"] for p in top2) / pk)),
            "Страницы", "Сильная концентрация: показатель может складываться из просмотров товара или повторных срабатываний.", "Раскрыть состав ключевых событий этих страниц до оценки их эффективности.", who="аналитик")
    prod = {(p["host"], p["path"]): p for p in (P.get("product") or []) + [p for p in pg if p["type"] == "товар"]}.values()      # every product page, not only the top by users
    short = sorted((p for p in prod if p["type"] == "товар" and p["activeUsers"] >= 100 and (p.get("avg_engagement") or 0) < 10), key=lambda p: -p["activeUsers"])
    if short:
        add(2, "Товарные страницы с взаимодействием короче 10 секунд: %d" % len(short), "Среднее взаимодействие на активного пользователя меньше 10 секунд при 100 и более активных пользователях.", "Страницы",
            "Возможны быстрые уходы из-за несоответствия ожиданиям, цены или загрузки страницы; возможна и неполная фиксация времени взаимодействия.",
            "Источник и кампанию трафика этих страниц, устройство, скорость загрузки на мобильном, соответствие объявления карточке.", "гипотеза", "маркетолог",
            ["%s — %s, активных пользователей %s, view_item %s, add_to_cart %s" % (p["path"], _sec(p.get("avg_engagement")), _nn(p["activeUsers"]), _nn(p["events"].get("view_item", 0)), _nn(p["events"].get("add_to_cart", 0))) for p in short[:8]]
            + (["и ещё %d" % (len(short) - 8)] if len(short) > 8 else []))
    nocart = sorted((p for p in prod if p["events"].get("view_item", 0) >= 100 and not p["events"].get("add_to_cart")), key=lambda p: -p["events"]["view_item"])
    if nocart:
        add(2, "Товарные страницы с просмотрами без корзин: %d" % len(nocart), "От 100 событий view_item и ни одного add_to_cart на странице.", "Страницы",
            "В выбранном разрезе нет зарегистрированных корзин: цена, наличие, варианты или кнопка покупки могут быть неочевидны — либо корзина не отслеживается на этих страницах, либо товар добавляли из списка товаров и событие засчитано странице категории.",
            "Таблицу «Товары» по тем же товарам; наличие и цену товаров, видимость кнопки покупки на мобильном, срабатывание add_to_cart в отладке GA4.", "гипотеза", "маркетолог",
            ["%s — view_item %s, add_to_cart 0" % (p["path"], _nn(p["events"]["view_item"])) for p in nocart[:8]] + (["и ещё %d" % (len(nocart) - 8)] if len(nocart) > 8 else []))
    changed = [e for e in ev if e.get("is_key") is False and e["key"] > 0]
    if changed:
        add(1 if any(e["key"] >= max(20, .01 * tk) for e in changed) else 3,   # a handful of key hits is a tail of an earlier change, not news of this period
            "Настройка ключевых событий: " + ", ".join(e["event"] for e in changed), "Сейчас эти события не отмечены ключевыми, но за период по ним засчитаны ключевые события.", "События",
            "Настройка ключевых событий, вероятно, менялась внутри периода или после него: общая метрика ключевых событий, а с ней вовлечённые сеансы и вовлечённость (сеанс с ключевым событием GA4 считает вовлечённым) могут быть несопоставимы между началом и концом периода и с периодом сравнения.",
            "Дату изменения в истории изменений ресурса GA4; сравнивать периоды по отдельным событиям, а не по общей сумме ключевых; вовлечённость через дату изменения не сравнивать.", "гипотеза", "аналитик",
            ["%s — ключевых событий за период: %s из %s срабатываний" % (e["event"], _nn(e["key"]), _nn(e["count"])) for e in changed])
    zero = [e for e in ev if e["count"] == 0 and (e.get("is_key") or e["event"] in CONTACT or e.get("prev_key"))]
    never = [e for e in zero if not (e.get("prev_count") or 0)]
    if never:
        add(3, "События без срабатываний в обоих периодах: %d" % len(never), "Эти события отмечены ключевыми или ожидаются по словарю, но не зарегистрированы ни в периоде, ни в периоде сравнения.", "События",
            "Элементом не пользуются, его нет на сайте, событие переименовано или отслеживание не срабатывает. Неисправность этим не подтверждается.",
            "Нужны ли эти события в списке ключевых; есть ли соответствующие элементы на сайте и срабатывает ли тег.", who="аналитик", items=[e["event"] for e in never])
    gone = sorted((e for e in zero if e.get("prev_count")), key=lambda e: -e["prev_count"])
    if gone:
        keyed = sum(e.get("prev_key") or 0 for e in gone)
        add(2 if gone[0]["prev_count"] >= 20 else 3, "События, которые перестали срабатывать: %d" % len(gone), "В периоде сравнения эти события регистрировались, за период — ни разу.", "События",
            "Элементом перестали пользоваться, его убрали с сайта, событие переименовали или отслеживание не срабатывает. Неисправность этим не подтверждается."
            + (" В периоде сравнения на эти события приходилось %s ключевых событий — их исчезновение меняет и общую сумму ключевых." % _nn(keyed) if keyed else ""),
            "Есть ли элемент на сайте сейчас; тестовое действие и проверку тега (вне этого отчёта: отчёт форм не отправляет).", who="аналитик",
            items=["%s — в периоде сравнения %s%s" % (e["event"], _nn(e["prev_count"]), (", из них ключевых %s" % _nn(e["prev_key"])) if e.get("prev_key") else "") for e in gone])
    s = rep.get("summary") or {}
    if s.get("cur") and s.get("prev"):
        for key, label in (("ecommercePurchases", "Ecommerce-покупки"), ("purchaseRevenue", "Доход от покупок")):
            v, pv = s["cur"].get(key) or 0, s["prev"].get(key) or 0
            if (s["prev"].get("ecommercePurchases") or 0) >= 20 and pv and (v - pv) / pv <= -.2:
                add(1, label, "%s: %s против %s в периоде сравнения (%s)." % (label, _nn(v), _nn(pv), _p((v - pv) / pv)), "Сводка",
                    "Снижение может объясняться изменением трафика, отдельных каналов или измерения покупок.", "Каналы и посадочные страницы с наибольшим падением; непрерывность события purchase по дням.", who="маркетолог")
    F = rep.get("funnel") or {}; f = F.get("steps") or []
    worst = max((x for x in f[1:] if x.get("lost_rate") is not None), key=lambda x: x["lost_rate"], default=None)
    if worst and f and (f[0]["users"] or 0) >= 100:
        i = f.index(worst); w = F.get("window") or {}
        add(2, "Воронка: %s → %s" % (f[i - 1]["step"], worst["step"]), "До шага «%s» дошли %s из %s пользователей предыдущего шага (%s); не дошли %s.%s" % (worst["step"], _nn(worst["users"]), _nn(f[i - 1]["users"]), _p(worst["from_prev"]), _nn(worst["lost"]),
            (" Воронка построена за %s – %s, не за весь период." % (".".join(reversed(w["start"].split("-"))), ".".join(reversed(w["end"].split("-")))) if F.get("limited") and w else "")),
            "Воронка", {"add_to_cart": "Самые большие потери — между просмотром товара и корзиной: цена, наличие, варианты, описание, фото или условия доставки могут мешать выбору.",
                        "begin_checkout": "Самые большие потери — между корзиной и началом оформления: итоговая стоимость, стоимость доставки или неочевидный следующий шаг.",
                        "purchase": "Самые большие потери — между началом оформления и покупкой: поля формы, способы оплаты и доставки, ошибки; возможна и потеря события purchase при уходе на платёжный домен."}[worst["event"]],
            "Сегменты по устройству и каналу для этого шага; для последнего шага — сверку числа purchase с заказами в KeyCRM.", "гипотеза", "маркетолог")
    it = (rep.get("items") or {}).get("rows") or []
    lost = sorted((o for o in it if o["viewed"] >= 100 and o["added"] >= 3 and not o["purchased"]), key=lambda o: -o["added"])
    if lost:
        add(3, "Товары, которые добавляли в корзину, но не купили: %d" % len(lost), "От 100 просмотренных и от 3 добавленных единиц, купленных единиц того же товара — 0.", "Товары",
            "Товар добавляют, но покупка этого же товара в периоде не зарегистрирована.", "Наличие, итоговую цену с доставкой, корзину на мобильном; покупки после окончания периода отчёт не видит.", "гипотеза", "маркетолог",
            ["«%s» — просмотрено %s, добавлено %s" % (o["name"] or o["id"], _nn(o["viewed"]), _nn(o["added"])) for o in lost[:8]] + (["и ещё %d" % (len(lost) - 8)] if len(lost) > 8 else []))
    out.sort(key=lambda o: o["priority"])
    return out[:40]

# ── the report ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _parse(s):
    try: return dt.date.fromisoformat(str(s))
    except ValueError: raise StatsError("Дата должна быть в виде ГГГГ-ММ-ДД.")

def report(q):
    """GET /api/stats?from=YYYY-MM-DD&to=YYYY-MM-DD[&refresh=1] → the whole report. Cached on the volume for an hour per period."""
    if not configured(): raise StatsError("GA4 не настроен: нет GA4_PROPERTY_ID / GA4_CLIENT_ID / GA4_CLIENT_SECRET.", 409)
    if not connected(): raise StatsError("GA4 не подключён: откройте «Подключить Google Analytics».", 409)
    ds, de = default_period()
    start = _parse(q["from"]) if q.get("from") else ds; end = _parse(q["to"]) if q.get("to") else de
    today = _today()
    if start > end: raise StatsError("Начало периода позже конца.")
    if end > today: end = today
    if (end - start).days > 400: raise StatsError("Период длиннее 400 дней — сузьте его.")
    f = CACHE / ("%s_%s.json" % (start, end))
    if not q.get("refresh") and f.exists() and time.time() - f.stat().st_mtime < 3600:
        try: return dict(json.loads(f.read_text(encoding="utf-8")), cached=True)
        except Exception: pass
    ps, pe = previous(start, end)
    R = [dict(startDate=str(start), endDate=str(end), name="cur"), dict(startDate=str(ps), endDate=str(pe), name="prev")]
    rep = dict(ok=True, schema=SCHEMA, run_id=_stamp("%Y%m%d-%H%M%S"), property=PROP, period=dict(start=str(start), end=str(end), days=(end - start).days + 1),
               compare=dict(start=str(ps), end=str(pe), days=(pe - ps).days + 1), generated=_stamp() + " (Киев)",
               preliminary=(today - end).days < 3, errors={})
    def block(name, fn, *a):
        try: rep[name] = fn(*a)
        except Exception as e:
            rep[name] = None; rep["errors"][name] = str(e)[:400]; sys.stderr.write("stats %s: %s: %s\n" % (name, type(e).__name__, e))
    block("summary", b_summary, R)
    meta = (rep.get("summary") or {}).get("meta") or {}
    rep["currency"], rep["tz"] = meta.get("currency"), meta.get("tz")
    block("months", b_months, R); block("channels", b_channels, R); block("pages", b_pages, R)
    block("key_config", b_key_config); block("events", b_events, R, rep.get("key_config"))
    block("items", b_items, R); block("funnel", b_funnel, start, end); block("landing", b_landing, R)
    block("organic", b_organic, start, end, rep.get("tz"))
    if rep["summary"] is None: raise StatsError("GA4 не ответил: " + rep["errors"].get("summary", ""), 502)   # no summary — nothing worth caching or showing
    rep["partial"] = bool(rep["errors"])
    rep["observations"] = observations(rep)
    if not rep["partial"]:                                                # a partial report is shown but never kept: the next request tries the failed blocks again
        try:
            CACHE.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(rep, ensure_ascii=False), encoding="utf-8")
        except OSError: pass
    return rep

def status():
    ds, de = default_period()
    return dict(ok=True, configured=configured(), connected=connected(), property=PROP, default=dict(start=str(ds), end=str(de)), today=str(_today()))

PAGE = (ROOT / "src" / "statspanel.html").read_text(encoding="utf-8") if (ROOT / "src" / "statspanel.html").exists() else "<!doctype html><html><head><style></style></head><body>statspanel.html is missing</body></html>"

if __name__ == "__main__":
    print(json.dumps(report(dict(zip(("from", "to"), sys.argv[1:3]))), ensure_ascii=False, indent=1)[:6000])
