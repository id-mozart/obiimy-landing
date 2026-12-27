#!/usr/bin/env python3
"""Sales data for «Підсумки року» (/year) and for the AI marketer (/ai), 27.12.2026 («анализ того что было за год — что продавалось,
какие товары и узоры, какие партнеры продавали какие нет»).

Every KeyCRM order created since START, with its lines, is pulled once into data/year/orders.json (on the volume, outside git) and then
refreshed once a day by `filter[updated_between]`, as «Клієнти» does. Nothing here holds a figure: the numbers are counted on the server
from that file on every request (cached until the file changes).

Rules of the count (also on the page, «Як рахуємо»):
- a sale is an order of a sales source that is not in the «Скасовані» group (6); its sum is `grand_total`, in гривні;
- «Etsy_!» (7) is the same Etsy orders entered a second time in гривні with the warehouse SKUs (checked 27.12.2026: 712 of 805
  pair with an ETSY_NEW order of the same quantity 0–7 days earlier, ids next to each other, the same count every month) — not
  counted, or Etsy would be counted twice; the money is ETSY_NEW (10), in dollars;
- dollar orders (a USD payment, or the sources ETSY_NEW and SHOPIFY) go at the NBU rate of the 15th of the month (budgetpanel.rate_of,
  the same rate as «Бюджет»);
- a line's revenue is its `price_sold × quantity` less its share of the order's discount;
- «ПАРТНЕРИ» (5) is goods handed to a partner for sale, not a sale: it is counted apart, at retail prices (products_total, before the
  partner's discount); «ПАРТНЕРИ продажі» (9) is what a partner sold from the shelf: its grand_total is our share (the order's discount is
  the partner's margin), so a sale counts in the revenue at our share and against the hand-overs at retail prices (products_total);
  «Розіграші (затрати)» (8) is goods given away, a marketing cost at retail prices;
- the product kind and the print come from the SKU: <size or kind>-<print number>[-D], the print's name from the «…» in line names.
Personal data: the cache keeps a retail buyer as a hash only (repeat purchases); names stay for the B2B sources and giveaways."""
import calendar, collections, datetime, hashlib, json, pathlib, re, statistics, sys, threading, time
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
DIR = ROOT / "data" / "year"
CACHE = DIR / "orders.json"
START = "2025-01-01"
VER = 4                                  # the cache's shape: 2 = with city, region, delivery service and the way of payment; 3 = the placeholder flag; 4 = the test flag (an older cache reloads in full)
# a buyer card that is not a person: a fair's cash desk, an event (names in capitals: БАРОМЕТР, КУРАЖ…), «Фізична особа», «Клієнт», the owner's family
PLACEHOLDER = re.compile(r"виставк|клієнт|фізична особа|фіз\.?\s*особ|^мк$|сніжко|поп-ап|покупець|без імені|гість|анонім|саміт|самміт|^(барометр|кураж|анатомія краси)$", re.I)
# a test order on the site: the buyer is «test»/«тест» or the e-mail is a test one (test.ua, Google Tag Assistant)
TEST_NAME = re.compile(r"test|тест", re.I)
KYIV_CITY = re.compile(r"^(київ|kyiv|kiev|киев|киів|кийв)$", re.I)
UA_COUNTRY = re.compile(r"^(|ukraine|україна|украина|ua)$", re.I)
ABROAD_CITY = {"вроцлав", "бухарест", "варшава", "краків", "берлін", "прага", "відень", "лондон", "париж"}
# KeyCRM payment methods → the way a buyer pays: on delivery (cash or card at Nova Poshta), online, in parts; the rest — transfers, cash, Etsy, certificates
PAY_KIND = {**{i: "cod" for i in (12, 14, 19, 23, 25, 26, 35, 38)}, **{i: "online" for i in (7, 9, 11, 13, 16, 18, 22, 24, 33, 34, 36, 37)}, **{i: "parts" for i in (17, 20, 30)}}
PAY_NAME = {"cod": "Оплата при отриманні", "online": "Онлайн-оплата", "parts": "Оплата частинами", "other": "Інше (переказ, готівка, сертифікат)", "none": "Без запису про оплату"}
DS_NAME = {3: "Таксі", 4: "Самовивіз", 6: "Міжнародна доставка", 8: "Укрпошта", 9: "DPD", 13: "Нова пошта", 14: "ePost Global", 16: "DHL"}
KYIV = ZoneInfo("Europe/Kyiv")
B2B_SOURCES = {5, 8, 9, 11}            # the buyer's name is kept: a partner, a company, the receiver of a giveaway
USD_SOURCES = {10, 17}                 # ETSY_NEW, SHOPIFY keep their sums in dollars (Shopify_new 8175 is in гривні)

CHANNELS = [   # key, name, KeyCRM sources, a sale?
    ("site", "Сайт obiimy.world", (6, 1), True),
    ("showroom", "Шоурум, події й виставки", (16, 12, 4), True),
    ("personal", "Особисті продажі: знайомі, FB, дзвінки", (3, 2, 19), True),
    ("landing", "Лендинг Трипілля", (20,), True),
    ("etsy", "Etsy", (10,), True),
    ("shopify", "Shopify (США)", (17, 18), True),
    ("partners", "Партнери: продажі з полиці", (9,), True),
    ("corporate", "Корпоративні замовлення", (11,), True),
    ("transfer", "Передано партнерам на реалізацію", (5,), False),
    ("giveaway", "Розіграші й подарунки (витрати)", (8,), False),
    ("etsy_copy", "Etsy_! — копії замовлень Etsy у гривнях для складу", (7,), False),
]
CH_OF = {s: k for k, _, ss, _ in CHANNELS for s in ss}
CH_NAME = {k: n for k, n, _, _ in CHANNELS}
SALE = [k for k, _, _, s in CHANNELS if s]
RETAIL_UA = ("site", "showroom", "personal", "landing")

CATS = [   # key, name — in the order of the page
    ("scarf65", "Хустки 65×65"), ("scarf88", "Хустки 88×88"), ("scarf100", "Хустки 100×100"), ("pashe44", "Паше й хустинки 44×44"),
    ("twilly", "Твіллі"), ("mask", "Маски для сну"), ("scrunchie", "Резинки"), ("set", "Набори"), ("ring", "Кілечка для хусток"),
    ("twillyjewel", "Прикраси для твіллі"), ("turban", "Тюрбани"), ("faux", "Хустки зі штучного шовку"), ("home", "Obiimy HOME"),
    ("pillow", "Наволочки"), ("bookmark", "Закладки"), ("cert", "Сертифікати"), ("scarf_other", "Інші хустки"), ("pack", "Пакування"),
    ("other", "Інше"), ("service", "Доставка й послуги"),
]
CAT_NAME = dict(CATS)


def cat_of(sku, name):
    """(kind, print number or None, double-sided?) from the SKU, the name when the SKU says nothing (Etsy lines have English titles)."""
    s = (sku or "").strip().upper(); n = (name or "").lower()
    if s in ("DELIVERY", "DESIGN-1", "KONSULT") or "доставк" in n or "послуг" in n or "розробка" in n: return "service", None, False
    d = bool(re.search(r"-D\b", s)) or "двосторон" in n
    m = re.match(r"^(?:P-)?44-(\d+)", s)
    if m: return "pashe44", int(m.group(1)), d
    m = re.match(r"^140[-/]15-(\d+)", s)
    if m: return "twilly", int(m.group(1)), False
    m = re.match(r"^(?:84|140)-(\d+)", s)
    if m: return "twilly", int(m.group(1)), False
    m = re.match(r"^(65|88|90|100)-(\d+)", s)
    if m: return ("scarf" + m.group(1)) if m.group(1) in ("65", "88", "100") else "scarf_other", int(m.group(2)), d
    if "pocket square" in n or "handkerchief" in n: return "pashe44", None, False
    m = re.match(r"^A-?\d+-(\d+)", s)
    if m or "штучн" in n or "satin" in n: return "faux", int(m.group(1)) if m else None, False
    if re.match(r"^NEW \d", s) or any(w in n for w in ("кілечк", "кільце", "scarf ring", "scarf holder")): return "ring", None, False
    m = re.match(r"^NM-0*(\d+)", s)
    if m: return "set", int(m.group(1)), False
    m = re.match(r"^RMN-(\d+)", s) or re.match(r"^NTD?-?[\d-]*?-(\d{1,2})$", s)
    if m: return "set", int(m.group(1)), False
    if re.match(r"^N[A-Z]", s) or "набір" in n or "набор" in n or "set of" in n: return "set", None, False
    m = re.match(r"^N-?(\d+)-?50|^N-(\d+)$", s)
    if m or "наволоч" in n or "pillowcase" in n: return "pillow", int(m.group(1) or m.group(2)) if m else None, False
    m = re.match(r"^R-(\d+)", s)
    if m: return "scrunchie", int(m.group(1)), False
    if s.startswith("R-") or "резинк" in n or "scrunchie" in n: return "scrunchie", 0 if s.startswith("R-") else None, False
    m = re.match(r"^M-(\d+)", s)
    if m: return "mask", int(m.group(1)), False
    if "маска" in n or "mask" in n: return "mask", None, False
    if re.match(r"^[1-5]{3}-[12]", s) or re.match(r"^NEW \d", s) or any(w in n for w in ("кілечк", "кільце", "scarf ring", "scarf holder")): return "ring", None, False
    if s.startswith("PRYKRASA") or "прикраса" in n: return "twillyjewel", None, False
    if s.startswith("BOOK") or "закладк" in n: return "bookmark", None, False
    if s.startswith("TURBAN") or "тюрбан" in n or "turban" in n: return "turban", None, False
    if re.match(r"^(C-\d|T-SHIRT|SKIRT|PJ)", s) or any(w in n for w in ("сорочк", "піжам", "футболк", "pajama")): return "home", None, False
    if re.match(r"^(K\d|KP|KM|P\d+\*|NEWYEAR|CHOHOL|PCKG)", s) or any(w in n for w in ("пакуван", "коробк", "конверт", "кульк", "чохол", "пакет")): return "pack", None, False
    if "сертифікат" in n or s.startswith("GIFT"): return "cert", None, False
    m = re.match(r"^(\d{1,2})(?:\D|$)", s)
    if "хустк" in n or "scarf" in n or "bandana" in n or "shawl" in n: return "scarf_other", int(m.group(1)) if m else None, d
    return "other", None, False


# ----- the cache ------------------------------------------------------------------------------------------------------------------

_state = {"loading": None, "error": None}
_lock = threading.Lock()


def _read():
    try: return json.loads(CACHE.read_text(encoding="utf-8"))
    except Exception: return {"at": None, "orders": {}, "sources": {}, "statuses": {}}


def _write(c):
    DIR.mkdir(parents=True, exist_ok=True); tmp = CACHE.with_suffix(".tmp")
    tmp.write_text(json.dumps(c, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); tmp.replace(CACHE)


def _kyiv(ts):
    t = datetime.datetime.fromisoformat((ts or "").replace("Z", "+00:00").replace(".000000", ""))
    if t.tzinfo is None: t = t.replace(tzinfo=datetime.timezone.utc)
    return t.astimezone(KYIV)


def _slim(o):
    b = o.get("buyer") or {}
    src = int(o.get("source_id") or 0)
    pays = [p for p in o.get("payments") or [] if not p.get("is_expense")]
    cur = "USD" if any(p.get("source_currency") == "USD" for p in pays) or (src in USD_SOURCES and not any(p.get("source_currency") == "UAH" for p in pays)) else "UAH"
    key = (b.get("email") or "").strip().lower() or re.sub(r"\D", "", b.get("phone") or "")[-9:] or ("b%s" % (b.get("id") or o["id"]))
    mk = o.get("marketing") or {}
    sh = o.get("shipping") or {}; ap = sh.get("address_payload") or {}
    city = re.sub(r"^(м\.|с\.|смт\.?|село|місто|г\.)\s*", "", (ap.get("city_desc") or sh.get("shipping_address_city") or "").strip(), flags=re.I).split(",")[0].split("(")[0].strip()
    rg = re.sub(r"\s+(область|обл\.?)$", "", (ap.get("region_desc") or sh.get("shipping_address_region") or "").strip(), flags=re.I)
    ks = [PAY_KIND.get(p.get("payment_method_id"), "other") for p in pays]
    pk = "cod" if "cod" in ks else "parts" if "parts" in ks else "online" if "online" in ks else "other" if ks else "none"
    bn = (b.get("full_name") or "").strip()
    em = (b.get("email") or "").lower()
    ts = 1 if TEST_NAME.search(bn) or "test." in em or "tagassistant" in em else 0
    ph = 1 if ts or PLACEHOLDER.search(bn) else 0
    return dict(ph=ph, ts=ts, city=city[:40], rg=rg[:40], cn=(sh.get("shipping_address_country") or "").strip()[:40], ds=sh.get("delivery_service_id"), pk=pk,id=o["id"], t=_kyiv(o.get("ordered_at") or o.get("created_at")).strftime("%Y-%m-%d %H:%M"), src=src, st=int(o.get("status_id") or 0),
                g=int(o.get("status_group_id") or 0), cur=cur, pt=float(o.get("products_total") or 0), td=float(o.get("total_discount") or 0),
                gt=float(o.get("grand_total") or 0), pay=o.get("payment_status") or "", promo=(o.get("promocode") or "").strip(),
                ck=hashlib.sha1(key.encode("utf-8")).hexdigest()[:12], buyer=(b.get("full_name") or "").strip() if src in B2B_SOURCES else "",
                utm=[mk.get("utm_source") or "", mk.get("utm_medium") or "", mk.get("utm_campaign") or ""],
                mc=re.sub(r"\s+", " ", o.get("manager_comment") or "")[:160] if (src in B2B_SOURCES or int(o.get("status_group_id") or 0) == 6) else "",
                L=[[(p.get("sku") or "").strip(), re.sub(r"\s+", " ", (p.get("name") or "").replace("\xa0", " ")).strip()[:120], float(p.get("quantity") or 0),
                    float(p.get("price_sold") or 0)] for p in o.get("products") or []])


def _refresh(full):
    import keycrm as K
    try:
        c = _read()
        if full or not c.get("orders") or c.get("v") != VER: c = {"at": None, "orders": {}, "sources": {}, "statuses": {}, "v": VER}
        try:
            c["sources"] = {str(s["id"]): s["name"] for s in (K.api("GET", "/order/source", params={"limit": 50}).get("data") or [])}
            c["statuses"] = {str(s["id"]): [s["name"], s.get("group_id")] for s in (K.api("GET", "/order/status", params={"limit": 50}).get("data") or [])}
        except Exception as e: sys.stderr.write(f"year refs: {e}\n")
        started = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
        end = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time() + 86400))
        if c.get("at"):   # whatever changed since the last pull (status changes included), with a day of overlap; KeyCRM filters in UTC
            since = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(calendar.timegm(time.strptime(c["at"], "%Y-%m-%d %H:%M:%S")) - 86400))
            params = {"filter[updated_between]": f"{since},{end}"}
        else:
            params = {"filter[created_between]": f"{START} 00:00:00,{end}"}
        params.update(limit=50, sort="id", include="buyer,products,payments,marketing,shipping")
        page = 1
        while True:
            _state["loading"] = dict(page=page, last=(_state["loading"] or {}).get("last"))
            for attempt in range(4):
                try: r = K.api("GET", "/order", params={**params, "page": page}); break
                except Exception:
                    if attempt == 3: raise
                    time.sleep(5 * (attempt + 1))
            data = r.get("data") or []
            for o in data:
                if (o.get("created_at") or "") >= START: c["orders"][str(o["id"])] = _slim(o)
            _state["loading"]["last"] = r.get("last_page")
            if page >= int(r.get("last_page") or 1) or not data: break
            page += 1; time.sleep(0.6)   # ≈ 90 requests a minute, under KeyCRM's 120
        c["at"] = started; _write(c); _state["error"] = None; _memo.clear()
    except Exception as e:
        _state["error"] = str(e)[:300]; sys.stderr.write(f"year orders: {type(e).__name__}: {e}\n")
    finally:
        _state["loading"] = None


def refresh(full=False):
    with _lock:
        if _state["loading"]: return dict(ok=True, loading=_state["loading"])
        _state["loading"] = dict(page=0, last=None)
        threading.Thread(target=_refresh, args=(bool(full),), daemon=True).start()
    return dict(ok=True, loading=_state["loading"])


def _age():
    at = _read().get("at") if CACHE.exists() else None
    try: return time.time() - calendar.timegm(time.strptime(at, "%Y-%m-%d %H:%M:%S")) if at else float("inf")
    except ValueError: return float("inf")


def _scheduler():
    while True:
        try:
            if _age() > 86400 and not _state["loading"]: refresh()
        except Exception as e: sys.stderr.write(f"year scheduler: {e}\n")
        time.sleep(900)


def start_scheduler():
    threading.Thread(target=_scheduler, daemon=True).start()


# ----- the normalised table -------------------------------------------------------------------------------------------------------

_memo = {}


def _usd(month):
    """The NBU dollar rate of the 15th of the month (the running month: today), as «Бюджет» counts; None when the NBU did not answer."""
    import budgetpanel as B
    day = min(month + "-15", datetime.datetime.now(KYIV).strftime("%Y-%m-%d"))
    try: return B.rate_of("USD", day)
    except Exception as e: sys.stderr.write(f"year usd {month}: {e}\n"); return None


def table():
    """(orders, lines, prints, meta) — orders as dicts with the гривня sums; prints: number → name. Cached until the cache file changes."""
    try: mt = CACHE.stat().st_mtime
    except OSError: mt = 0
    if _memo.get("mt") == mt and "t" in _memo: return _memo["t"]
    c = _read(); orders, lines = [], []
    months = sorted({o["t"][:7] for o in c.get("orders", {}).values() if o["cur"] == "USD"})
    rates, fallback = {}, []
    for m in months:
        r = _usd(m)
        if r: rates[m] = r
    for m in months:
        if m not in rates:
            near = [rates[k] for k in sorted(rates, key=lambda k: abs(int(k[:4]) * 12 + int(k[5:]) - int(m[:4]) * 12 - int(m[5:])))][:1]
            rates[m] = near[0] if near else 41.5; fallback.append(m)
    names = collections.defaultdict(collections.Counter)
    for o in c.get("orders", {}).values():
        k = rates.get(o["t"][:7], 1.0) if o["cur"] == "USD" else 1.0
        share = (o["pt"] - o["td"]) / o["pt"] if o["pt"] else 1.0
        r = dict(o, ch=CH_OF.get(o["src"], "other"), rate=k, total=o["gt"] * k, goods=o["pt"] * k, disc=o["td"] * k, y=int(o["t"][:4]), m=int(o["t"][5:7]), d=o["t"][:10])
        r["tk"] = _tkind(r)
        orders.append(r)
        for sku, name, q, price in o["L"]:
            kind, pr, dbl = cat_of(sku, name)
            if pr is not None:
                mm = re.search(r"[«\"“]([^»\"”]+)[»\"”]", name)
                if mm and re.search(r"[А-ЯІЇЄҐа-яіїєґ]", mm.group(1)) and not re.search(r"асортимент", mm.group(1), re.I): names[pr][mm.group(1).strip()] += 1
            lines.append(dict(o=r, sku=sku, name=name, q=q, cat=kind, pr=pr, dbl=dbl, rev=price * q * share * k, gross=price * q * k))
    # a tester's other cancelled site orders are tests too (same buyer card, name without «test»)
    tck = {r["ck"] for r in orders if r.get("ts")}
    for r in orders:
        if not r.get("ts") and r["ck"] in tck and r["ch"] == "site" and r["g"] == 6: r["ts"] = 1
    prints = {0: "В асортименті"}
    for n, cnt in names.items():
        best = cnt.most_common(1)[0][0]
        prints[n] = best[:1].upper() + best[1:]
    meta = dict(at=c.get("at"), sources=c.get("sources", {}), statuses=c.get("statuses", {}), rates=rates, rate_fallback=fallback, count=len(orders))
    _memo.update(mt=mt, t=(orders, lines, prints, meta))
    return _memo["t"]


def _tkind(r):
    """A «ПАРТНЕРИ» document: handed (goods went to the partner) · return · formal (a pair to re-price, no goods moved) · move (USA, fairs, the owner)."""
    if r["ch"] != "transfer": return None
    mc = r.get("mc") or ""
    if re.search(r"ETSY|ВИСТАВКА|Сніжко", r.get("buyer") or "", re.I): return "move"
    if FORMAL.search(mc): return "formal"
    if r["st"] in (11, 17) or RETURN.search(mc): return "return"
    if NOT_TRANSFER.search(mc): return "move"
    return "handed"


def print_name(prints, n):
    if n is None: return ""
    return prints.get(n) or ("№%d" % n)


# ----- the analysis of a year (the page) ------------------------------------------------------------------------------------------

def _pct(a, b): return (a / b - 1) if b else None


def _period(year=None):
    now = datetime.datetime.now(KYIV)
    y = int(year) if year else (now.year if (now.month, now.day) >= (1, 20) else now.year - 1)
    to = min(now.date(), datetime.date(y, 12, 31))
    return y, datetime.date(y, 1, 1), to, (to.month, to.day)


def _holidays(y):
    def nth(month, weekday, n):   # the n-th weekday (0 = Monday) of the month
        d = datetime.date(y, month, 1); d += datetime.timedelta(days=(weekday - d.weekday()) % 7); return d + datetime.timedelta(weeks=n - 1)
    mom = nth(5, 6, 2); bf = nth(11, 4, 4)
    return [("valentine", "14 лютого", datetime.date(y, 2, 1), datetime.date(y, 2, 14)),
            ("march8", "8 березня", datetime.date(y, 2, 20), datetime.date(y, 3, 8)),
            ("mother", "День матері", mom - datetime.timedelta(days=13), mom),
            ("bf", "Чорна п’ятниця", bf - datetime.timedelta(days=7), bf + datetime.timedelta(days=3)),
            ("newyear", "Новорічні свята", datetime.date(y, 12, 1), datetime.date(y, 12, 31))]


FAKE = re.compile(r"фейк|fake|тест|test|нічого не замовля", re.I)
NOT_TRANSFER = re.compile(r"розіграш|виставк|переміщ|США|USA|поїздк", re.I)   # giveaways, fairs, moves — not a hand-over
FORMAL = re.compile(r"фіктивн|формальн|умовн|переоформ|перепоставк|за новими цінами|по новим цінам|оновлення цін|за старими цінами|по старим цінам", re.I)   # a return and a re-delivery to change the prices: no goods moved
RETURN = re.compile(r"поверн|забрал|не були відправлені", re.I)   # goods came back from the partner


def _pstatus(p, quiet):
    """sell · weak · fresh (started lately, too early to judge) · none · ended (took the goods back) · gone (only last year)."""
    if not (p["handed"] or p["sold"] or p["returned"]): return "gone"
    if p["returned"] and p["returned"] >= p["handed"] and (not p["last_sale"] or p["last_sale"] < quiet): return "ended"
    old = p["handed"] - p["handed_recent"]   # the share sold is judged on goods handed over more than 60 days ago
    if not p["sold"]: return "fresh" if p["handed"] and old <= 0 else "none"
    if p["handed"] and old <= 0 and p["months"] < 4: return "fresh"
    base = old if p["handed"] else 0
    if (base <= 0 or p["sold"] / base >= 0.3) and (p["months"] >= 4 or p["sold"] >= 100000): return "sell"
    return "weak"


def analysis(year=None):
    orders, lines, prints, meta = table()
    y, d0, d1, cut = _period(year)
    key = ("a", y, d1.isoformat(), meta.get("at"))
    if _memo.get("akey") == key: return _memo["a"]
    py = y - 1
    def inn(r, yy): return r["y"] == yy and (r["m"], int(r["d"][8:10])) <= cut
    live = [r for r in orders if r["g"] != 6]
    cur = [r for r in live if inn(r, y)]; prev = [r for r in live if inn(r, py)]
    def agg(rs):
        return dict(orders=len(rs), revenue=round(sum(r["total"] for r in rs)))
    # channels
    chans = []
    for k, n, ss, sale in CHANNELS:
        a = [r for r in cur if r["ch"] == k and r.get("tk") in (None, "handed")]; b = [r for r in prev if r["ch"] == k and r.get("tk") in (None, "handed")]
        if not a and not b: continue
        val = (lambda rs: round(sum(r["goods"] for r in rs))) if k == "transfer" else (lambda rs: round(sum(r["total"] for r in rs)))
        chans.append(dict(key=k, name=n, sale=sale, sources=[meta["sources"].get(str(s), str(s)) for s in ss], orders=len(a), revenue=val(a), prev_orders=len(b), prev_revenue=val(b)))
    sales = [r for r in cur if r["ch"] in SALE]; psales = [r for r in prev if r["ch"] in SALE]
    srcs = []   # the same by KeyCRM source, inside the channels
    chof = {s: (k, sale) for k, n, ss, sale in CHANNELS for s in ss}
    for sid in sorted({r["src"] for r in cur + prev}):
        ch, sale = chof.get(sid, ("other", False))
        a = [r for r in cur if r["src"] == sid and r.get("tk") in (None, "handed")]; b = [r for r in prev if r["src"] == sid and r.get("tk") in (None, "handed")]
        val = (lambda rs: round(sum(r["goods"] for r in rs))) if ch == "transfer" else (lambda rs: round(sum(r["total"] for r in rs)))
        srcs.append(dict(id=sid, name=meta["sources"].get(str(sid), str(sid)), channel=ch, sale=sale, orders=len(a), revenue=val(a), prev_orders=len(b), prev_revenue=val(b)))
    # months: this year to date and the whole previous year
    months = []
    for m in range(1, 13):
        a = [r for r in live if r["y"] == y and r["m"] == m and r["ch"] in SALE and r["d"] <= d1.isoformat()]
        b = [r for r in live if r["y"] == py and r["m"] == m and r["ch"] in SALE]
        months.append(dict(m=m, revenue=round(sum(r["total"] for r in a)), orders=len(a), prev_revenue=round(sum(r["total"] for r in b)), prev_orders=len(b),
                           prev_cut=round(sum(r["total"] for r in b if (r["m"], int(r["d"][8:10])) <= cut)),
                           by=dict((k, round(sum(r["total"] for r in a if r["ch"] == k))) for k in SALE)))
    # lines of sales
    L = [l for l in lines if l["o"]["g"] != 6 and l["o"]["ch"] in SALE]
    Lc = [l for l in L if inn(l["o"], y)]; Lp = [l for l in L if inn(l["o"], py)]
    def by(ls, f):
        out = collections.defaultdict(lambda: [0.0, 0.0, set()])
        for l in ls:
            k = f(l)
            if k is None: continue
            x = out[k]; x[0] += l["rev"]; x[1] += l["q"]; x[2].add(l["o"]["id"])
        return out
    cc, cp = by(Lc, lambda l: l["cat"]), by(Lp, lambda l: l["cat"])
    cch = collections.defaultdict(collections.Counter)
    for l in Lc: cch[l["cat"]][l["o"]["ch"]] += l["rev"]
    cats = [dict(key=k, name=n, revenue=round(cc[k][0]), qty=cc[k][1], orders=len(cc[k][2]), prev_revenue=round(cp[k][0]), prev_qty=cp[k][1],
                 by={c: round(v) for c, v in cch[k].items()}) for k, n in CATS if (k in cc or k in cp) and k != "service"]
    cats.sort(key=lambda x: -x["revenue"])
    # prints, by name (one print can carry two numbers)
    pkey = lambda l: print_name(prints, l["pr"]).lower() if l["pr"] is not None else None
    first = {}
    for l in L:
        k = pkey(l)
        if k is not None and (k not in first or l["o"]["d"] < first[k]): first[k] = l["o"]["d"]
    pc, pp = by(Lc, pkey), by(Lp, pkey)
    pcat = collections.defaultdict(collections.Counter); pch = collections.defaultdict(collections.Counter); pnums = collections.defaultdict(set)
    for l in Lc:
        k = pkey(l)
        if k is None: continue
        pcat[k][l["cat"]] += l["rev"]; pch[k][l["o"]["ch"]] += l["rev"]; pnums[k].add(l["pr"])
    pname = {}
    for n, nm in prints.items(): pname.setdefault(nm.lower(), nm)
    prs = [dict(name=pname.get(k, k), nums=sorted(pnums[k]), revenue=round(pc[k][0]), qty=pc[k][1], orders=len(pc[k][2]), prev_revenue=round(pp[k][0]) if k in pp else 0,
                prev_qty=pp[k][1] if k in pp else 0, first=first.get(k), new=bool(first.get(k, "") >= f"{y}-01-01"),
                cats={c: round(v) for c, v in pcat[k].most_common()}, by={c: round(v) for c, v in pch[k].items()})
           for k in set(pc) | set(pp)]
    for x in prs:   # a print first sold during last year is compared over the same months (from its first month), not this year's 12 against last year's few
        f = x["first"] or ""
        if f"{py}-02-01" <= f <= f"{py}-12-31":
            m0 = int(f[5:7]); k = x["name"].lower()
            x["comp_from"] = m0
            x["comp_revenue"] = round(sum(l["rev"] for l in Lc if pkey(l) == k and l["o"]["m"] >= m0))
    prs.sort(key=lambda x: -x["revenue"])
    # products
    sc, sp = by(Lc, lambda l: l["sku"] or None), by(Lp, lambda l: l["sku"] or None)
    sname = {}
    for l in Lc: sname.setdefault(l["sku"], (l["name"], l["cat"], l["pr"], l["dbl"]))
    half = 7 if d1.month >= 9 else max(1, d1.month - 5)
    h2 = by([l for l in Lc if l["o"]["m"] >= half], lambda l: l["sku"] or None)
    skus = []
    for k, v in sorted(sc.items(), key=lambda kv: -kv[1][0])[:60]:
        nm, ca, pr, dbl = sname.get(k, ("", "other", None, False))
        skus.append(dict(sku=k, name=nm, cat=ca, print=print_name(prints, pr), dbl=dbl, revenue=round(v[0]), qty=v[1], prev_revenue=round(sp[k][0]) if k in sp else 0,
                         prev_qty=sp[k][1] if k in sp else 0, recent_qty=h2[k][1] if k in h2 else 0))
    # partners: handed over (5) against sold from the shelf (9)
    P = collections.defaultdict(lambda: dict(t=0.0, t_prev=0.0, t_recent=0.0, ret=0.0, ret_prev=0.0, s=0.0, s_prev=0.0, share=0.0, n_t=0, n_s=0, months=set(), last_s=None, last_t=None, last_r=None, formal=0, corp=0.0))
    recent = (d1 - datetime.timedelta(days=60)).isoformat()
    for r in orders:
        if r["ch"] not in ("transfer", "partners", "corporate") or not r["buyer"] or re.search(r"Сніжко", r["buyer"]): continue
        if not (inn(r, y) or inn(r, py)): continue
        p = P[r["buyer"]]; now_y = inn(r, y)
        if r["ch"] == "transfer":
            if r["g"] == 6 and r["st"] != 17: continue
            if r["tk"] == "move": continue
            if r["tk"] == "formal":
                if now_y: p["formal"] += 1
                continue
            if r["tk"] == "return":   # «Повертається», «Повернення» or said so in the comment
                if now_y: p["ret"] += r["goods"]; p["last_r"] = max(p["last_r"] or r["d"], r["d"])
                else: p["ret_prev"] += r["goods"]
                continue
            if now_y:
                p["t"] += r["goods"]; p["n_t"] += 1
                if r["d"][:10] > recent: p["t_recent"] += r["goods"]
            else: p["t_prev"] += r["goods"]
            p["last_t"] = max(p["last_t"] or r["d"], r["d"])
        elif r["g"] != 6 and r["ch"] == "partners":
            if now_y: p["s"] += r["goods"]; p["share"] += r["total"]; p["n_s"] += 1; p["months"].add(r["m"])
            else: p["s_prev"] += r["goods"]
            p["last_s"] = max(p["last_s"] or r["d"], r["d"])
        elif r["g"] != 6 and now_y: p["corp"] += r["total"]
    pitems = collections.defaultdict(collections.Counter)
    for l in Lc:
        if l["o"]["ch"] == "partners" and l["o"]["buyer"]: pitems[l["o"]["buyer"]][CAT_NAME.get(l["cat"], l["cat"])] += l["q"]
    partners = []
    for n, p in P.items():
        if not (p["t"] or p["s"] or p["t_prev"] or p["s_prev"] or p["ret"] or p["ret_prev"]): continue
        partners.append(dict(name=n, handed=round(p["t"]), handed_prev=round(p["t_prev"]), handed_recent=round(p["t_recent"]), returned=round(p["ret"]), returned_prev=round(p["ret_prev"]),
                             sold=round(p["s"]), share=round(p["share"]), sold_prev=round(p["s_prev"]), docs=p["n_t"], sales=p["n_s"], months=len(p["months"]),
                             last_sale=p["last_s"] and p["last_s"][:10], last_handed=p["last_t"] and p["last_t"][:10], last_return=p["last_r"] and p["last_r"][:10], formal=p["formal"], corporate=round(p["corp"]),
                             items=dict(pitems[n].most_common(4))))
    quiet = (d1 - datetime.timedelta(days=90)).isoformat()
    for x in partners: x["status"] = _pstatus(x, quiet)
    partners.sort(key=lambda x: -(x["sold"] + x["handed"] / 10))
    # retail customers of Ukraine: new, returning, repeat
    phk = {r["ck"] for r in orders if r.get("ph")}   # cash desks of fairs, events, the owner's family: not people who come back
    firsts = {}
    for r in sorted(live, key=lambda r: r["t"]):
        if r["ch"] in RETAIL_UA and r["ck"] not in phk: firsts.setdefault(r["ck"], r["d"])
    def cust(rs, yy):
        by_c = collections.defaultdict(list)
        for r in rs:
            if r["ch"] in RETAIL_UA and r["ck"] not in phk: by_c[r["ck"]].append(r)
        rev = sum(r["total"] for v in by_c.values() for r in v)
        old = [k for k in by_c if firsts[k] < f"{yy}-01-01"]
        return dict(buyers=len(by_c), new=len(by_c) - len(old), returning=len(old), revenue=round(rev),
                    returning_revenue=round(sum(r["total"] for k in old for r in by_c[k])), repeat=sum(1 for v in by_c.values() if len(v) > 1),
                    one=sum(1 for v in by_c.values() if len(v) == 1))
    cu, cpv = cust(cur, y), cust(prev, py)
    newprev = {r["ck"] for r in live if r["y"] == py and r["ch"] in RETAIL_UA and r["ck"] not in phk and firsts.get(r["ck"], "") >= f"{py}-01-01"}
    came_back = len(newprev & {r["ck"] for r in cur if r["ch"] in RETAIL_UA})
    customers = dict(cur=cu, prev=cpv, prev_new=len(newprev), prev_new_back=came_back, first_data=START)
    # the site's cancelled orders
    def canc(yy):
        a = [r for r in orders if r["ch"] == "site" and inn(r, yy)]
        x = [r for r in a if r["g"] == 6]
        st = collections.Counter(meta["statuses"].get(str(r["st"]), [str(r["st"])])[0] for r in x)
        fake = [r for r in x if FAKE.search(r["mc"] or "") or r.get("ts")]
        dup = [r for r in x if r["st"] == 20]
        real = [r for r in x if r not in fake and r not in dup]
        return dict(all=len(a), cancelled=len(x), statuses=dict(st.most_common()), fake=len(fake), duplicates=len(dup), real=len(real), real_value=round(sum(r["goods"] for r in real)),
                    by_month=[sum(1 for r in x if r["m"] == m) for m in range(1, 13)], fake_by_month=[sum(1 for r in fake if r["m"] == m) for m in range(1, 13)])
    cancels = dict(cur=canc(y), prev=canc(py))
    deep = _deep(orders, lines, prints, meta, y, py, inn, phk)
    # discounts and promo codes on the site
    def disc(rs):
        a = [r for r in rs if r["ch"] == "site"]
        return dict(orders=len(a), with_discount=sum(1 for r in a if r["disc"] > 0), discount=round(sum(r["disc"] for r in a)), goods=round(sum(r["goods"] for r in a)),
                    promo=collections.Counter(r["promo"].strip().upper() for r in a if r["promo"]).most_common(40))
    discounts = dict(cur=disc(cur), prev=disc(prev))
    # where the site's orders came from (UTM of the order)
    u = collections.defaultdict(lambda: [0, 0.0])
    for r in cur:
        if r["ch"] != "site": continue
        s, md = (r["utm"][0] or "").lower(), (r["utm"][1] or "").lower().replace("с", "c")
        k = ("Google Ads" if (s.startswith("google") and md in ("cpc", "search", "pmax", "paid")) or s == "google_paid" else
             "Google, органіка" if s.startswith("google") and md == "organic" else
             "Meta (Facebook / Instagram), реклама" if s in ("facebook", "fb", "ig", "instagram") and md in ("cpc", "cpm", "paid") else
             "Instagram і Facebook, без реклами" if s in ("facebook", "fb", "ig", "instagram", "facebook.com", "l.instagram.com", "instagram.com") else
             "E-mail і тригери" if "email" in s or "esputnik" in s or "email" in md else
             "Пряме відвідування" if s in ("(direct)",) else "Без міток" if not s else "Інші сайти")
        u[k][0] += 1; u[k][1] += r["total"]
    utm = [dict(name=k, orders=v[0], revenue=round(v[1])) for k, v in sorted(u.items(), key=lambda kv: -kv[1][1])]
    # occasions: retail of Ukraine in the window, this year and the last
    hol = []
    hp = {k: (a, b) for k, _, a, b in _holidays(py)}
    for k, n, a, b in _holidays(y):
        if a > d1: continue
        bb = min(b, d1); pa, pb = hp[k]; pb2 = pa + (bb - a)
        f = lambda rs, x0, x1: round(sum(r["total"] for r in rs if r["ch"] in RETAIL_UA and x0.isoformat() <= r["d"] <= x1.isoformat()))
        hol.append(dict(key=k, name=n, start=a.isoformat(), end=bb.isoformat(), revenue=f(live, a, bb), prev_start=pa.isoformat(), prev_end=pb2.isoformat(), prev_revenue=f(live, pa, pb2)))
    give = [r for r in cur if r["ch"] == "giveaway"]
    giveaways = dict(orders=len(give), value=round(sum(r["total"] for r in give)), prev_orders=sum(1 for r in prev if r["ch"] == "giveaway"),
                     prev_value=round(sum(r["total"] for r in prev if r["ch"] == "giveaway")), by_month=[round(sum(r["total"] for r in give if r["m"] == m)) for m in range(1, 13)])
    ic = collections.Counter(); ip = collections.Counter()
    for l in Lc:
        if l["o"]["ch"] in ("etsy", "shopify"):
            ic[CAT_NAME.get(l["cat"], l["cat"])] += l["rev"]
            if l["pr"]: ip[print_name(prints, l["pr"])] += l["rev"]
    intl = dict(cats=[[k, round(v)] for k, v in ic.most_common(8)], prints=[[k, round(v)] for k, v in ip.most_common(8)],
                no_print=round(sum(l["rev"] for l in Lc if l["o"]["ch"] in ("etsy", "shopify") and not l["pr"])))
    out = dict(ok=True, year=y, prev_year=py, start=d0.isoformat(), end=d1.isoformat(), cut="%02d.%02d" % (cut[1], cut[0]), at=meta.get("at"), count=meta.get("count"),
               loading=_state["loading"], error=_state["error"], rates=meta["rates"], rate_fallback=meta["rate_fallback"],
               total=dict(cur=agg(sales), prev=agg(psales)), channels=chans, sources=srcs, months=months, categories=cats, prints=prs, skus=skus, partners=partners,
               customers=customers, cancels=cancels, **deep, discounts=discounts, utm=utm, holidays=hol, giveaways=giveaways, intl=intl, recent_from=half,
               channel_names=CH_NAME, sale_channels=SALE, cat_names=CAT_NAME)
    _memo.update(akey=key, a=out)
    return out


def _real_site(orders, inn, yy):
    """The site's orders of the window less fakes and «Задвоєні дані» — the base of the «real cancellations»."""
    return [r for r in orders if r["ch"] == "site" and inn(r, yy) and not (FAKE.search(r["mc"] or "") or r.get("ts")) and r["st"] != 20]


def _band(r):
    h = int(r["t"][11:13])
    return "day" if 8 <= h < 18 else "evening" if 18 <= h < 22 else "night"


def _deep(orders, lines, prints, meta, y, py, inn, phk=frozenset()):
    by_o = collections.defaultdict(list)
    for l in lines: by_o[l["o"]["id"]].append(l)
    has = any(r.get("pk") for r in orders)
    # 1. the way of payment on the site: share, real cancellations, kept sums
    def pay(yy):
        rs = _real_site(orders, inn, yy); out = []
        for k in ("cod", "online", "parts", "other", "none"):
            a = [r for r in rs if (r.get("pk") or "none") == k]
            if not a: continue
            x = [r for r in a if r["g"] == 6]; kept = [r for r in a if r["g"] != 6]
            ret = sum(1 for r in x if "поверн" in (meta["statuses"].get(str(r["st"]), [""])[0] or "").lower())
            out.append(dict(key=k, name=PAY_NAME[k], orders=len(a), cancelled=len(x), cancelled_value=round(sum(r["goods"] for r in x)), returned=ret,
                            kept_revenue=round(sum(r["total"] for r in kept)), avg_check=round(sum(r["total"] for r in kept) / len(kept)) if kept else 0))
        q = []
        for i in range(4):
            a = [r for r in rs if (r["m"] - 1) // 3 == i]
            if not a: continue
            c = [r for r in a if r.get("pk") == "cod"]; o_ = [r for r in a if r.get("pk") == "online"]
            q.append(dict(q=i + 1, orders=len(a), cod_share=len(c) / len(a), cod_cancel=(sum(1 for r in c if r["g"] == 6) / len(c)) if c else None,
                          online_cancel=(sum(1 for r in o_ if r["g"] == 6) / len(o_)) if o_ else None))
        return dict(orders=len(rs), kinds=out, quarters=q)
    # 2. the hour of the order and the real cancellations, by the way of payment
    def hours(yy):
        rs = _real_site(orders, inn, yy); out = []
        for b, n in (("day", "08:00–17:59"), ("evening", "18:00–21:59"), ("night", "22:00–07:59")):
            a = [r for r in rs if _band(r) == b]
            out.append(dict(key=b, name=n, orders=len(a), cancelled=sum(1 for r in a if r["g"] == 6),
                            cod=sum(1 for r in a if r.get("pk") == "cod"), cod_cancelled=sum(1 for r in a if r.get("pk") == "cod" and r["g"] == 6),
                            online=sum(1 for r in a if r.get("pk") == "online"), online_cancelled=sum(1 for r in a if r.get("pk") == "online" and r["g"] == 6)))
        wd = [0.0] * 7
        for r in rs:
            if r["g"] != 6: wd[datetime.date.fromisoformat(r["d"]).weekday()] += r["total"]
        return dict(bands=out, weekdays=[round(v) for v in wd])
    # 3. where the site's buyers live (site and the landing; city of the delivery)
    def geo(yy):
        rs = [r for r in orders if r["ch"] in ("site", "landing") and inn(r, yy) and r["g"] != 6]
        cc = collections.defaultdict(lambda: [0, 0.0]); rr = collections.defaultdict(lambda: [0, 0.0]); unk = 0.0; ab = 0.0
        for r in rs:
            c = r.get("city") or ""
            if not c: unk += r["total"]; continue
            if KYIV_CITY.match(c): c = "Київ"
            if not UA_COUNTRY.match(r.get("cn") or "") or c.lower() in ABROAD_CITY or (not r.get("rg") and re.search(r"[A-Za-z]", c)):
                ab += r["total"]; continue
            cc[c][0] += 1; cc[c][1] += r["total"]
            k = "Київ (місто)" if c == "Київ" else (r.get("rg") or "—"); rr[k][0] += 1; rr[k][1] += r["total"]
        return dict(revenue=round(sum(r["total"] for r in rs)), unknown=round(unk), abroad=round(ab), cities=len(cc),
                    by_city={k: [v[0], round(v[1])] for k, v in cc.items()}, by_region={k: [v[0], round(v[1])] for k, v in rr.items()})
    g1, g0 = geo(y), geo(py)
    top = sorted(g1["by_city"], key=lambda k: -g1["by_city"][k][1])[:15]
    topr = sorted(g1["by_region"], key=lambda k: -g1["by_region"][k][1])[:14]
    geo_out = dict(cur=dict(revenue=g1["revenue"], unknown=g1["unknown"], abroad=g1["abroad"], cities=g1["cities"]), prev=dict(revenue=g0["revenue"], unknown=g0["unknown"], abroad=g0["abroad"], cities=g0["cities"]),
                   cities=[dict(name=k, orders=g1["by_city"][k][0], revenue=g1["by_city"][k][1], prev_orders=(g0["by_city"].get(k) or [0, 0])[0], prev_revenue=(g0["by_city"].get(k) or [0, 0])[1]) for k in top],
                   regions=[dict(name=k, orders=g1["by_region"][k][0], revenue=g1["by_region"][k][1], prev_revenue=(g0["by_region"].get(k) or [0, 0])[1]) for k in topr])
    # 4. the basket on the site: one thing or several, what goes together, rings
    def basket(yy):
        rs = [r for r in orders if r["ch"] == "site" and inn(r, yy) and r["g"] != 6]
        def q(r): return sum(l["q"] for l in by_o[r["id"]] if l["cat"] not in ("pack", "service"))
        noset = [r for r in rs if not any(l["cat"] == "set" for l in by_o[r["id"]])]
        one = [r for r in noset if q(r) <= 1]; many = [r for r in noset if q(r) > 1]
        pairs = collections.Counter()
        for r in rs:
            cs = sorted({l["cat"] for l in by_o[r["id"]] if l["cat"] not in ("pack", "service", "other", "cert")})
            for i in range(len(cs)):
                for j in range(i + 1, len(cs)): pairs[(cs[i], cs[j])] += 1
        rings = [l for r in rs for l in by_o[r["id"]] if l["cat"] == "ring"]
        return dict(orders=len(rs), avg_check=round(sum(r["total"] for r in rs) / len(rs)) if rs else 0, with_set=len(rs) - len(noset), noset=len(noset),
                    single=len(one), single_avg=round(sum(r["total"] for r in one) / len(one)) if one else 0, multi_avg=round(sum(r["total"] for r in rs if r not in one) / (len(rs) - len(one))) if len(rs) > len(one) else 0,
                    pairs=[], pair_map={f"{a}+{b}": n for (a, b), n in pairs.items()},
                    ring_orders=len({l["o"]["id"] for l in rings}), ring_units=round(sum(l["q"] for l in rings)))
    b1, b0 = basket(y), basket(py)
    pm1, pm0 = b1.pop("pair_map"), b0.pop("pair_map")
    b1["pairs"] = [[CAT_NAME.get(k.split("+")[0]), CAT_NAME.get(k.split("+")[1]), n, pm0.get(k, 0)] for k, n in sorted(pm1.items(), key=lambda kv: -kv[1])[:8]]
    b0.pop("pairs")
    # 5. the first purchase (retail of Ukraine, first order in the previous year): did they buy again, by what they bought first and where
    real = [r for r in orders if r["ch"] in RETAIL_UA and r["g"] != 6 and not FAKE.search(r["mc"] or "") and r["ck"] not in phk and (r["y"] < y or inn(r, y))]
    byc = collections.defaultdict(list)
    for r in sorted(real, key=lambda r: r["t"]): byc[r["ck"]].append(r)
    fc = collections.defaultdict(lambda: [0, 0]); fch = collections.defaultdict(lambda: [0, 0]); gaps = []
    for ck, rs in byc.items():
        f = rs[0]
        if f["y"] != py: continue
        cats = collections.Counter()
        for l in by_o[f["id"]]:
            if l["cat"] not in ("pack", "service", "other"): cats[l["cat"]] += l["gross"]
        c = cats.most_common(1)[0][0] if cats else "other"
        later = [r for r in rs[1:] if r["d"] > f["d"]]
        fc[c][0] += 1; fch[f["ch"]][0] += 1
        if later:
            fc[c][1] += 1; fch[f["ch"]][1] += 1
            gaps.append((datetime.date.fromisoformat(later[0]["d"]) - datetime.date.fromisoformat(f["d"])).days)
    qs = statistics.quantiles(gaps, n=4) if len(gaps) >= 4 else []
    entry = dict(year=py, buyers=sum(v[0] for v in fc.values()), back=sum(v[1] for v in fc.values()),
                 by_cat=[dict(name=CAT_NAME.get(k, k), buyers=v[0], back=v[1]) for k, v in sorted(fc.items(), key=lambda kv: -kv[1][0]) if v[0] >= 15],
                 by_channel=[dict(name=CH_NAME.get(k, k), buyers=v[0], back=v[1]) for k, v in sorted(fch.items(), key=lambda kv: -kv[1][0])],
                 days=dict(q1=round(qs[0]), median=round(qs[1]), q3=round(qs[2])) if qs else None)
    # 6. how much the best customers bring (retail of Ukraine, this year)
    rev = collections.Counter()
    for r in orders:
        if r["ch"] in RETAIL_UA and inn(r, y) and r["g"] != 6 and r["ck"] not in phk: rev[r["ck"]] += r["total"]
    v = sorted(rev.values(), reverse=True)
    T = sum(r["total"] for r in orders if r["ch"] in RETAIL_UA and inn(r, y) and r["g"] != 6) or 1   # the share of all retail of Ukraine, the cash desks included
    big = [x for x in v if x >= 10000]
    best = dict(buyers=len(v), top10_share=sum(v[:max(1, len(v) // 10)]) / T, from10k=len(big), from10k_share=sum(big) / T, from20k=sum(1 for x in v if x >= 20000))
    return dict(payments=dict(ready=has, cur=pay(y), prev=pay(py)), hours=dict(cur=hours(y), prev=hours(py)), geo=geo_out,
                basket=dict(cur=b1, prev=b0), entry=entry, best=best)


def stock():
    """Units and their value at the last retail price by warehouse group: our stock, the seamstresses, partners' shelves, advertising, the USA."""
    import discountpanel as D
    m = D.stock_map(); whs = D._stock_cache.get("warehouses") or []
    orders, lines, prints, meta = table()
    price = {}
    for l in sorted(lines, key=lambda l: l["o"]["t"]):
        if l["q"] and l["o"]["cur"] == "UAH" and l["o"]["ch"] in ("site", "showroom", "personal") and l["gross"]: price[l["sku"]] = l["gross"] / l["q"]
    def kind(n):
        u = (n or "").upper()
        return ("ads" if "РЕКЛАМ" in u else "usa" if "США" in u or "USA" in u else "own" if "СКЛАД" in u or u.startswith("1 СКЛАД") else "sewing" if "ШВЕЯ" in u else "partner")
    out = []
    for w in whs:
        wid = str(w["id"]); units = val = 0.0; noprice = 0
        for sku, st in m.items():
            q = (st.get("w") or {}).get(wid, [0, 0])[0]
            if q <= 0: continue
            p = price.get(sku) or price.get(re.sub(r"^P-44-", "44-", sku))
            units += q
            if p: val += q * p
            elif cat_of(sku, "")[0] not in ("pack", "service"): noprice += q
        out.append(dict(id=w["id"], name=w["name"], kind=kind(w["name"]), units=units, value=round(val), noprice=noprice))
    # by category: our stock and the seamstresses' against this year's pace (units sold in all sales channels)
    y, d0, d1, cut = _period()
    months = max(1.0, ((d1 - d0).days + 1) / 30.44)
    sold = collections.Counter()
    for l in lines:
        r = l["o"]
        if r["ch"] in SALE and r["ch"] != "corporate" and r["g"] != 6 and r["y"] == y and r["d"] <= d1.isoformat(): sold[l["cat"]] += l["q"]
    bc = collections.defaultdict(lambda: dict(own=0.0, sewing=0.0, other=0.0, own_value=0.0, sewing_value=0.0))
    wk = {str(w["id"]): _wkind(w["name"]) for w in whs}
    for sku, st in m.items():
        c = cat_of(sku, "")[0]
        if c in ("pack", "service", "other", "cert"): continue
        p = price.get(sku) or price.get(re.sub(r"^P-44-", "44-", sku)) or 0
        for wid, x in (st.get("w") or {}).items():
            q = (x or [0])[0]
            if q <= 0: continue
            k = wk.get(wid, "partner"); g = "own" if k == "own" else "sewing" if k == "sewing" else "other"
            bc[c][g] += q
            if g in ("own", "sewing"): bc[c][g + "_value"] += q * p
    cats = []
    for c, v in bc.items():
        pace = sold[c] / months
        cats.append(dict(key=c, name=CAT_NAME.get(c, c), own=round(v["own"]), sewing=round(v["sewing"]), other=round(v["other"]), own_value=round(v["own_value"]), sewing_value=round(v["sewing_value"]),
                         sold=round(sold[c]), months_own=round(v["own"] / pace, 1) if pace else None, months_all=round((v["own"] + v["sewing"]) / pace, 1) if pace else None))
    cats.sort(key=lambda x: -(x["own_value"] + x["sewing_value"]))
    return dict(ok=True, warehouses=out, by_cat=cats, months=round(months, 1), at=time.strftime("%Y-%m-%d %H:%M"))


def _wkind(n):
    u = (n or "").upper()
    return ("ads" if "РЕКЛАМ" in u else "usa" if "США" in u or "USA" in u else "own" if "СКЛАД" in u or u.startswith("1 СКЛАД") else "sewing" if "ШВЕЯ" in u else "partner")


def _nsku(s):
    """One spelling of an article for sales and stock: Etsy's «… (35 sale)» tail and the P- of pocket squares go."""
    return re.sub(r"^P-44-", "44-", re.sub(r"\s*\(.*?\)", "", s or "").strip().upper())


def reorder(args):
    """What runs out: units sold per article in the last N days (sale channels, no cancellations) next to the stock in KeyCRM by warehouse
    group, weeks the own stock lasts at that pace, and what the same article sold in the coming N days a year ago (the season ahead)."""
    import discountpanel as D
    orders, lines, prints, meta = table()
    days = max(14, min(int(args.get("days") or 90), 365))
    today = datetime.datetime.now(KYIV).date()
    a = (today - datetime.timedelta(days=days)).isoformat(); t = today.isoformat()
    ly_a = (today - datetime.timedelta(days=365)).isoformat(); ly_b = (today - datetime.timedelta(days=365 - days)).isoformat()
    cats = set(args.get("categories") or []); prf = (args.get("print") or "").strip().lower(); skf = _nsku(args.get("sku") or "")
    # Etsy: the warehouse copies (Etsy_!) carry the stock articles, ETSY_NEW its own listing codes; corporate orders are sewn to order
    chans = set(args.get("channels") or ["site", "showroom", "personal", "landing", "partners", "shopify", "etsy"])
    chans = {"etsy_copy" if c == "etsy" else c for c in chans}
    sold, ahead, chan, name, price = {}, {}, {}, {}, {}
    for l in lines:
        r = l["o"]
        if l["sku"] and l["q"] and r["cur"] == "UAH" and r["ch"] in ("site", "showroom", "personal") and l["gross"]: price[_nsku(l["sku"])] = l["gross"] / l["q"]   # the last retail price
        if r["g"] == 6 or r["ch"] not in chans or not l["sku"] or not l["q"]: continue
        k = _nsku(l["sku"])
        if a < r["d"] <= t:
            sold[k] = sold.get(k, 0) + l["q"]; c = chan.setdefault(k, {}); c[r["ch"]] = c.get(r["ch"], 0) + l["q"]
        elif ly_a < r["d"] <= ly_b: ahead[k] = ahead.get(k, 0) + l["q"]
        if k not in name: name[k] = (l["cat"], l["pr"])
    m = D.stock_map(); whs = {str(w["id"]): w["name"] for w in (D._stock_cache.get("warehouses") or [])}
    if not m: return dict(error="Залишки KeyCRM зараз недоступні — спробуйте пізніше.")
    stock = {}
    for sku, st in m.items():
        k = _nsku(sku); g = stock.setdefault(k, dict(own=0, sewing=0, partner=0, usa=0, ads=0))
        for wid, q in (st.get("w") or {}).items():
            if q[0] > 0: g[_wkind(whs.get(wid, ""))] += q[0]
    rows = []
    for k in set(sold) | set(ahead) | {x for x in stock if any(stock[x].values())}:
        cat, pr = name.get(k) or cat_of(k, "")[:2]
        if cats and cat not in cats: continue
        pn = print_name(prints, pr)
        if prf and prf not in pn.lower(): continue
        if skf and not k.startswith(skf): continue
        if cat in ("pack", "service", "cert", "other") or k.startswith("GC") or not pr and cat in ("scarf65", "scarf88", "scarf100", "pashe44", "twilly", "mask", "scrunchie", "set"): continue   # «В асортименті»: no article to sew
        st = stock.get(k) or dict(own=0, sewing=0, partner=0, usa=0, ads=0); n = sold.get(k, 0); pace = n / (days / 7)
        rows.append(dict(sku=k, kind=CAT_NAME.get(cat, cat), print=pn, sold=n, by_channel={("Etsy" if c == "etsy_copy" else CH_NAME.get(c, c)): q for c, q in sorted(chan.get(k, {}).items(), key=lambda x: -x[1])},
                         sold_same_window_last_year=ahead.get(k, 0), stock_own=st["own"], stock_sewing=st["sewing"], stock_partners=st["partner"], stock_usa=st["usa"],
                         weeks_own=round(st["own"] / pace, 1) if pace else None,
                         value_own_sewing=round((st["own"] + st["sewing"]) * price[k]) if k in price else None))
    mode = args.get("sort") or "risk"
    if mode == "risk":   # sells, and the own stock lasts the fewest weeks
        min_sold = int(args.get("min_sold") or 3)
        rows = [r for r in rows if r["sold"] >= min_sold or r["sold_same_window_last_year"] >= min_sold]
        rows.sort(key=lambda r: (r["weeks_own"] if r["weeks_own"] is not None else 999, -max(r["sold"], r["sold_same_window_last_year"])))
    elif mode == "sold": rows.sort(key=lambda r: -r["sold"])
    elif mode == "dead":   # stock without sales in the window
        rows = [r for r in rows if not r["sold"] and (r["stock_own"] + r["stock_sewing"]) > 0]
        rows.sort(key=lambda r: (-(r["value_own_sewing"] or 0), -(r["stock_own"] + r["stock_sewing"])))   # the most money first; no price — after
    lim = max(1, min(int(args.get("limit") or 40), 200))
    return dict(window=[a, t], days=days, same_window_last_year=[ly_a, ly_b], found=len(rows), rows=rows[:lim], data_at=meta.get("at"),
                note="sold — штуки без скасованих: сайт, шоурум, особисті, лендинг, партнери (продане з полиці), Shopify, Etsy (за складськими копіями Etsy_!); корпоративні не входять — їх шиють під замовлення; weeks_own — на скільки тижнів вистачить складів «1 Склад Світлана» і «Швея склад Сагайдачного» "
                     "за темпом цього вікна; stock_sewing — у швачок (готові вироби чи заготовки — у KeyCRM не видно); "
                     "sold_same_window_last_year — продано за ті самі дні вперед торік (сезон, що попереду); value_own_sewing — наш склад і швачки за останньою роздрібною ціною (None — ціни немає).")


# ----- the AI marketer's questions --------------------------------------------------------------------------------------------------

DIMS = ("month", "week", "day", "year", "channel", "source", "category", "print", "sku", "partner", "status_group", "utm", "transfer_kind", "city", "region", "payment", "delivery", "hour", "weekday")
WEEKDAY = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд")
TK_NAME = {"handed": "передача на реалізацію", "return": "повернення від партнера", "formal": "переоформлення цін (товар не рухався)", "move": "переміщення: США, виставки, власниця"}


def _who(r):
    """The buyer as the AI may see it: a partner or a company by name, a giveaway receiver (often a private person) by a number."""
    if not r["buyer"]: return "—"
    if r["ch"] == "giveaway": return "Отримувач №" + hashlib.sha1(r["buyer"].encode()).hexdigest()[:6]
    return r["buyer"]


def _why(r):
    """A cancelled retail order: the manager's reason as a class, not his free text (names, phones, addresses sit there)."""
    if r["g"] != 6: return None
    mc = r["mc"] or ""
    if FAKE.search(mc) or r.get("ts"): return "фейк або тест"
    if r["st"] == 20: return "дубль"
    return "інша причина" if mc.strip() else "без коментаря"
LINE_DIMS = {"category", "print", "sku"}


def _d(v, default):
    v = (v or "").strip()
    return v if re.match(r"^\d{4}-\d{2}-\d{2}$", v) else default


def query(args):
    """Sales grouped and filtered as the marketer asks: see the tool's description in aimarketer.TOOLS."""
    orders, lines, prints, meta = table()
    today = datetime.datetime.now(KYIV).strftime("%Y-%m-%d")
    a, b = _d(args.get("from"), f"{today[:4]}-01-01"), _d(args.get("to"), today)
    group = [g for g in (args.get("group_by") or []) if g in DIMS][:3]
    chans = set(args.get("channels") or []) or (set(SALE) if not args.get("include_not_sales") else set(CH_NAME))
    cats = set(args.get("categories") or [])
    prf = (args.get("print") or "").strip().lower(); skf = (args.get("sku") or "").strip().upper(); ptf = (args.get("partner") or "").strip().lower()
    canc = bool(args.get("include_cancelled"))
    line_level = bool(set(group) & LINE_DIMS or cats or prf or skf)
    kinds = "transfer_kind" in group
    def okr(r):
        if r["ch"] == "transfer" and r["tk"] != "handed" and not kinds: return False   # returns and re-pricing are not hand-overs
        return a <= r["d"] <= b and r["ch"] in chans and (canc or r["g"] != 6) and (not ptf or r["ch"] != "giveaway" and ptf in r["buyer"].lower())   # no guessing giveaway receivers by name
    def gk(r, l, g):
        if g == "month": return r["d"][:7]
        if g == "year": return r["d"][:4]
        if g == "day": return r["d"]
        if g == "week": dd = datetime.date.fromisoformat(r["d"]); return (dd - datetime.timedelta(days=dd.weekday())).isoformat()
        if g == "channel": return CH_NAME.get(r["ch"], r["ch"])
        if g == "source": return meta["sources"].get(str(r["src"]), str(r["src"]))
        if g == "partner": return _who(r)
        if g == "transfer_kind": return TK_NAME.get(r["tk"], "—") if r["ch"] == "transfer" else "не передача"
        if g == "status_group": return {1: "Нові", 2: "Погодження", 3: "Комплектація", 4: "Доставка", 5: "Виконані", 6: "Скасовані"}.get(r["g"], str(r["g"]))
        if g == "utm": return " / ".join(x for x in r["utm"][:2] if x) or "без міток"
        if g == "category": return CAT_NAME.get(l["cat"], l["cat"])
        if g == "print": return print_name(prints, l["pr"]) or "без узору"
        if g == "sku": return l["sku"] or "—"
        if g == "city": return r.get("city") or "—"
        if g == "region": return ("Київ (місто)" if r.get("city") == "Київ" else r.get("rg")) or "—"
        if g == "payment": return PAY_NAME.get(r.get("pk") or "none")
        if g == "delivery": return DS_NAME.get(r.get("ds"), "—")
        if g == "hour": return r["t"][11:13]
        if g == "weekday": return WEEKDAY[datetime.date.fromisoformat(r["d"]).weekday()]
    out = collections.defaultdict(lambda: [0.0, 0.0, set()])
    if line_level:
        for l in lines:
            r = l["o"]
            if not okr(r): continue
            if cats and l["cat"] not in cats and CAT_NAME.get(l["cat"]) not in cats: continue
            if prf and prf not in print_name(prints, l["pr"]).lower(): continue
            if skf and not l["sku"].upper().startswith(skf): continue
            k = tuple(gk(r, l, g) for g in group); x = out[k]; x[0] += l["rev"]; x[1] += l["q"]; x[2].add(r["id"])
    else:
        for r in orders:
            if not okr(r): continue
            k = tuple(gk(r, None, g) for g in group); x = out[k]
            x[0] += r["goods"] if r["ch"] == "transfer" else r["total"]; x[1] += sum(q for _, _, q, _ in r["L"]); x[2].add(r["id"])
    rows = [dict(zip(group, k), revenue_uah=round(v[0]), qty=v[1], orders=len(v[2])) for k, v in out.items()]
    sort = args.get("sort") or ("key" if group and group[0] in ("month", "week", "day", "year") else "revenue")
    if sort == "key": rows.sort(key=lambda x: tuple(str(x.get(g)) for g in group))
    else: rows.sort(key=lambda x: -x.get({"qty": "qty", "orders": "orders"}.get(sort, "revenue_uah"), 0))
    lim = max(1, min(int(args.get("limit") or 60), 400))
    tot = dict(revenue_uah=round(sum(v[0] for v in out.values())), qty=sum(v[1] for v in out.values()), orders=len(set().union(*[v[2] for v in out.values()])) if out else 0)
    return dict(period=[a, b], group_by=group, level="lines" if line_level else "orders", channels=sorted(chans), total=tot, rows=rows[:lim], rows_total=len(rows),
                data_at=meta.get("at"), note="Сума — у гривнях; доларові замовлення за курсом НБУ на 15-те число місяця. «Передано партнерам» — за цінами документів, не продаж; лише справжні передачі (повернення й переоформлення цін — через group_by transfer_kind).")


def order_list(args):
    """Orders one by one, without personal data of retail buyers."""
    orders, lines, prints, meta = table()
    today = datetime.datetime.now(KYIV).strftime("%Y-%m-%d")
    a, b = _d(args.get("from"), f"{today[:4]}-01-01"), _d(args.get("to"), today)
    chans = set(args.get("channels") or []) or set(CH_NAME)
    prf = (args.get("print") or "").strip().lower(); skf = (args.get("sku") or "").strip().upper(); ptf = (args.get("partner") or "").strip().lower()
    canc = args.get("cancelled")
    out = []
    for r in sorted(orders, key=lambda r: r["t"], reverse=args.get("order") != "oldest"):
        if not (a <= r["d"] <= b) or r["ch"] not in chans: continue
        if canc is True and r["g"] != 6: continue
        if canc is not True and not args.get("include_cancelled") and r["g"] == 6: continue
        if ptf and (r["ch"] == "giveaway" or ptf not in r["buyer"].lower()): continue
        b2b = r["src"] in B2B_SOURCES and r["ch"] != "giveaway"
        items = []
        for sku, name, q, price in r["L"]:
            kind, pr, dbl = cat_of(sku, name)
            items.append(dict(sku=sku, kind=CAT_NAME.get(kind, kind), print=print_name(prints, pr), qty=q, price=price))
        if prf and not any(prf in it["print"].lower() for it in items): continue
        if skf and not any(it["sku"].upper().startswith(skf) for it in items): continue
        out.append(dict(id=r["id"], date=r["t"], channel=CH_NAME.get(r["ch"], r["ch"]), source=meta["sources"].get(str(r["src"]), str(r["src"])),
                        status=meta["statuses"].get(str(r["st"]), [str(r["st"])])[0], total_uah=round(r["total"]), currency=r["cur"],
                        total_in_currency=r["gt"], payment=r["pay"], promo=r["promo"], utm=" / ".join(x for x in r["utm"] if x), buyer=_who(r) if r["buyer"] else None,
                        transfer_kind=TK_NAME.get(r["tk"]) if r["tk"] else None,
                        comment=(r["mc"] or None) if b2b else None, cancel_reason=None if b2b else _why(r), items=items))
        if len(out) >= max(1, min(int(args.get("limit") or 30), 100)): break
    return dict(period=[a, b], orders=out, data_at=meta.get("at"), note="Покупці-роздріб не показуються (персональні дані); для партнерів і компаній — назва, отримувачі розіграшів — під номером; коментар менеджера — лише в B2B.")


def status():
    c = _read() if CACHE.exists() else {}
    return dict(ok=True, at=c.get("at"), count=len(c.get("orders") or {}), loading=_state["loading"], error=_state["error"])
