#!/usr/bin/env python3
"""«ІІ-маркетолог» — a chat with an AI model that knows the shop's numbers (27.12.2026, the owner: «добавим онлайн-маркетолога, чтобы можно
было прямо там в чате общаться с ИИ, который в теме всех цифр и имеет коннекшн ко всему»).

The loop runs here, on the deck-editor server (Venice API, OpenAI-compatible chat completions, the manual tool loop; 28.12.2026, the
owner: «для ИИ используем venice.ai»): the data and every key stay on our server, the model
gets read-only tools that answer from the same sources as the team's pages —
  sales_report / orders_list / year_summary  ← src/yeardata.py (KeyCRM orders since 01.01.2025, cached on the volume),
  stock                                     ← KeyCRM stocks by warehouse (discountpanel.stock_map),
  catalog                                   ← the Horoshop catalogue of obiimy.world: prices, discounts, presence (discountpanel.rows),
  marketing_budget                          ← «Бюджет і стратегія» (budgetpanel),
  b2b_report                                ← «B2B-фінанси» (b2bpanel),
  site_analytics                            ← GA4 of obiimy.world («Статистика», statspanel),
  web_search                                ← Venice's search API (POST /augment/search, $0.01 a search).
Nothing writes: the model can't change a price, a budget line or an ad. Retail buyers' names, phones and e-mails never reach the model.

Chats live on the volume (data/ai/chats/<id>.json, the API messages exactly as they went, the model's signed thinking included — Venice
returns it as reasoning_details and it goes back with the next step) and are shared by the team.
The answer streams to the page as server-sent events: meta → tool… → text… → done | error.
Settings (Railway variables of deck-editor): VENICE_API_KEY (required), AI_MODEL (claude-opus-5-6 — Claude Opus 5.6 served by Venice;
any Venice text model with function calling works), AI_EFFORT (medium), AI_BASE_URL (https://api.venice.ai/api/v1),
AI_MONTHLY_LIMIT_USD (100: past it the chat stops until the next month), AI_ANSWER_LIMIT_USD (3: one answer stops past it)."""
import datetime, json, os, pathlib, re, secrets, sys, threading, time
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
DIR = ROOT / "data" / "ai"
CHATS = DIR / "chats"
INDEX = DIR / "index.json"
USAGE = DIR / "usage.json"
KYIV = ZoneInfo("Europe/Kyiv")
MODEL = os.environ.get("AI_MODEL") or "claude-opus-5-6"
EFFORT = os.environ.get("AI_EFFORT") or "medium"
LIMIT_USD = float(os.environ.get("AI_MONTHLY_LIMIT_USD") or 100)
ANSWER_LIMIT_USD = float(os.environ.get("AI_ANSWER_LIMIT_USD") or 3)
MAX_TOKENS = 32000
MAX_STEPS = 24                     # model calls in one answer: tools and web searches included
BASE_URL = (os.environ.get("AI_BASE_URL") or "https://api.venice.ai/api/v1").rstrip("/")
PRICE = {"in": 4.0, "out": 20.0, "cr": 0.20, "cw": 5.0}   # $ per 1M tokens: Claude Opus 5.6 at Venice; the live prices come from GET /models
WEB_USD = 0.01                                              # one search of POST /augment/search
WEB_MAX = 5                                                 # searches in one answer
_locks = {}
_stop = {}                         # chat id → threading.Event: «Зупинити» on the page
_ilock = threading.Lock()


def configured(): return bool(os.environ.get("VENICE_API_KEY"))


def _auth(): return {"Authorization": f"Bearer {os.environ.get('VENICE_API_KEY', '')}"}


_pc = {"at": 0.0, "p": None}


def price():
    """$ per 1M tokens of AI_MODEL from Venice's model list, read twice a day; Claude Opus 5.6's prices while the list can't be read."""
    if _pc["p"] and time.time() - _pc["at"] < 43200: return _pc["p"]
    p, ok = dict(PRICE), False
    try:
        import httpx
        for m in httpx.get(BASE_URL + "/models", params={"type": "text"}, headers=_auth(), timeout=20).json().get("data", []):
            if m.get("id") == MODEL:
                pr = m["model_spec"]["pricing"]; usd = lambda k: (pr.get(k) or pr["input"])["usd"]
                p, ok = {"in": usd("input"), "out": pr["output"]["usd"], "cr": usd("cache_input"), "cw": usd("cache_write")}, True
    except Exception as e: sys.stderr.write(f"ai: Venice prices: {type(e).__name__}: {e}\n")
    _pc.update(at=time.time() if ok else time.time() - 43200 + 600, p=p)   # not read: again in 10 minutes
    return p


def now(): return datetime.datetime.now(KYIV)


# ----- the tools -----------------------------------------------------------------------------------------------------------------

CHANNELS = ["site", "showroom", "personal", "landing", "etsy", "shopify", "partners", "corporate", "transfer", "giveaway", "etsy_copy"]
CATS = ["scarf65", "scarf88", "scarf100", "pashe44", "twilly", "mask", "scrunchie", "set", "ring", "twillyjewel", "turban", "faux", "home", "pillow",
        "bookmark", "cert", "scarf_other", "pack", "other", "service"]
DATE = {"type": "string", "description": "YYYY-MM-DD"}
SECTIONS = ["kpi", "channels", "months", "categories", "prints", "skus", "partners", "customers", "cancels", "discounts", "utm", "holidays", "giveaways", "intl", "payments", "hours", "geo", "basket", "entry", "best", "review", "review_full"]

TOOLS = [
    dict(name="sales_report", description=(
        "Sales from KeyCRM (every order since 2025-01-01), grouped and filtered. Sums are in UAH; dollar orders (Etsy, Shopify) are converted at the "
        "NBU rate of the 15th of the month. Order level by default (sum = order total incl. delivery); grouping or filtering by category, print or "
        "sku switches to line level (sum = line price × qty less its share of the order discount, no delivery). Channels: site (obiimy.world), "
        "showroom (showroom, events, fairs), personal (friends, FB, calls), landing (Трипілля landing), etsy, shopify (US store), partners "
        "(partner shelf sales: total = our share), corporate, transfer (goods handed to partners for sale — NOT a sale, at document prices; only real "
        "hand-overs count unless you group by transfer_kind: handed, return, formal (a re-pricing pair without goods moving), move (a fair, a trip, a raffle)), "
        "giveaway (gifts and raffles — a cost), etsy_copy (Etsy_!: the same Etsy orders entered again in UAH with warehouse SKUs — never add it to sales; use it only to see which SKUs and prints Etsy buyers took). Default channels = all sales channels. Categories: scarf65, scarf88, scarf100 (scarves by size), "
        "pashe44 (pocket squares 44×44), twilly, mask (sleep masks), scrunchie, set (gift sets), ring (scarf rings), twillyjewel, turban, faux "
        "(faux-silk scarves), home (Obiimy HOME clothing), pillow, bookmark, cert, scarf_other, pack (packaging), other, service (delivery)."),
        input_schema=dict(type="object", properties=dict(
            **{"from": DATE, "to": DATE},
            group_by=dict(type="array", items=dict(type="string", enum=["month", "week", "day", "year", "channel", "source", "category", "print", "sku", "partner", "status_group", "utm", "transfer_kind", "city", "region", "payment", "delivery", "hour", "weekday"]),
                          description="Up to 3 dimensions; empty = one total row. city / region — of the delivery (region: oblast, Kyiv city apart); payment — how the buyer pays "
                                      "(on delivery, online, in parts, other, no record); delivery — the delivery service; hour — the hour of the order (Kyiv); weekday."),
            channels=dict(type="array", items=dict(type="string", enum=CHANNELS)),
            categories=dict(type="array", items=dict(type="string", enum=CATS)),
            print=dict(type="string", description="Print (узор) name or part of it, e.g. «Піднесення»."),
            sku=dict(type="string", description="SKU prefix, e.g. 88-31 or M-"),
            partner=dict(type="string", description="Part of the partner's or company's name (B2B sources only)."),
            include_cancelled=dict(type="boolean"), include_not_sales=dict(type="boolean", description="Also transfer and giveaway when no channels are given."),
            sort=dict(type="string", enum=["revenue", "qty", "orders", "key"]), limit=dict(type="integer", description="Rows, default 60, max 400.")),
            required=["from", "to"])),
    dict(name="orders_list", description=(
        "Individual KeyCRM orders with their lines (sku, kind, print, qty, price), status, payment, promo code, UTM and — for B2B and giveaway "
        "orders only — the buyer's name and the manager's comment. Retail buyers are never shown. Use it to check a number that looks odd."),
        input_schema=dict(type="object", properties=dict(
            **{"from": DATE, "to": DATE}, channels=dict(type="array", items=dict(type="string", enum=CHANNELS)),
            print=dict(type="string"), sku=dict(type="string"), partner=dict(type="string"),
            cancelled=dict(type="boolean", description="true = only cancelled orders"), include_cancelled=dict(type="boolean"),
            order=dict(type="string", enum=["newest", "oldest"]), limit=dict(type="integer", description="Default 30, max 100.")),
            required=["from", "to"])),
    dict(name="year_summary", description=(
        "The ready analysis of a year from the «Підсумки року» page, compared with the same days of the previous year: kpi, channels, months, "
        "categories, prints (узори, with first-sale dates and the categories they sell in), skus (top 60), partners (handed over vs sold from the "
        "shelf, last sale), customers (new, returning, repeat), cancels (site cancellations, fakes), discounts and promo codes, utm (where site "
        "orders came from), holidays (14.02, 8.03, Mother's Day, Black Friday, New Year windows), giveaways, intl (what sells on Etsy/Shopify), "
        "payments (site: pay on delivery vs online — share, real cancellations, returned parcels, by quarter), hours (site orders and cancellations by time of day, by weekday), "
        "geo (site and landing buyers by city and oblast), basket (one item or several, categories bought together, rings), entry (buyers whose first purchase was last year: "
        "did they buy again, by first category and first channel, days to the second purchase), best (share of the best retail customers), "
        "review — the team's written conclusions: the key findings and the list of recommendations (numbered titles); the full text of chosen "
        "recommendations — recs: [numbers]; review_full — the whole text (about 12 000 tokens, take it only when the question needs all of it). "
        "Ask only for the sections you need."),
        input_schema=dict(type="object", properties=dict(year=dict(type="integer", description="Default: the current year (until 20 January: the previous one)."),
                                                        sections=dict(type="array", items=dict(type="string", enum=SECTIONS)),
                                                        recs=dict(type="array", items=dict(type="integer"), description="Numbers of recommendations to return in full.")), required=["sections"])),
    dict(name="stock", description=(
        "Current stock in KeyCRM by warehouse: our warehouse «1 Склад Світлана», the seamstresses' warehouses (production), partners' shelves, "
        "«РЕКЛАМА» (goods for shoots and bloggers), «США Фулфілмент». Without filters: totals by warehouse. With sku / print / category: "
        "units per SKU per warehouse (quantity, reserved)."),
        input_schema=dict(type="object", properties=dict(sku=dict(type="string", description="SKU prefix"), print=dict(type="string"),
                                                        category=dict(type="string", enum=CATS), only_in_stock=dict(type="boolean"),
                                                        limit=dict(type="integer", description="SKUs, default 60, max 300.")))),
    dict(name="reorder", description=(
        "What runs out and what to sew: per article, units sold in the last N days (site, showroom, personal, landing, partner shelves, Shopify, "
        "Etsy by its warehouse copies; corporate orders excluded — sewn to order), what the same article sold in the same N days AHEAD a year ago "
        "(the coming season), stock by group (own warehouse incl. the showroom, seamstresses, partners, USA) and weeks the own stock lasts at the "
        "current pace. sort: risk (sells and runs out first; default), sold, dead (stock without sales in the window). Stock at seamstresses may be "
        "finished goods or blanks — KeyCRM doesn't say."),
        input_schema=dict(type="object", properties=dict(days=dict(type="integer", description="Window, default 90 (14–365)."),
                                                        categories=dict(type="array", items=dict(type="string", enum=CATS)), print=dict(type="string"),
                                                        sku=dict(type="string", description="Article prefix"), channels=dict(type="array", items=dict(type="string", enum=CHANNELS)),
                                                        sort=dict(type="string", enum=["risk", "sold", "dead"]), min_sold=dict(type="integer", description="risk: at least this many sold now or a year ahead, default 3"),
                                                        limit=dict(type="integer", description="Default 40, max 200.")))),
    dict(name="catalog", description=(
        "The live catalogue of obiimy.world (Horoshop): article, name (UA and EN), category, collections, the full price, the discount and the "
        "price the site charges now, presence, whether it is shown, the product link and the stock. Prices for customers come only from here."),
        input_schema=dict(type="object", properties=dict(query=dict(type="string", description="Words of the name, an article prefix, a category or a collection."),
                                                        only_discounted=dict(type="boolean"), limit=dict(type="integer", description="Default 40, max 200.")))),
    dict(name="brand_facts", description=(
        "Checked facts about the brand from the site and from the client: contacts, the brand story, collections and their prints, gift sets, "
        "products and formats, facts for ads, corporate orders, the founder's profile, collaborations (KRAЇNA EDEM), the SOLO press release. "
        "Open it before writing any text for customers or naming facts about products, materials, collections or the founder. Prices in it may be "
        "out of date — the current ones come from catalog."),
        input_schema=dict(type="object", properties={})),
    dict(name="marketing_budget", description=(
        "The «Бюджет і стратегія» page: the marketing plan for January–June 2027 by direction and line (SMM, ads, US, corporate, B2B, PR, "
        "offline, CRM, brand, other), the limit and reserve, spending with documents, results from KeyCRM, goals, tests, the occasions "
        "calendar, the written strategy and the checks the page raises."), input_schema=dict(type="object", properties={})),
    dict(name="b2b_report", description=(
        "The «B2B-фінанси» snapshot: partner and corporate orders with shipments, payments, debts, sewing and material costs and margins "
        "(KeyCRM + the accounting export). Use for money owed by partners and B2B profitability."), input_schema=dict(type="object", properties={})),
    dict(name="site_analytics", description=(
        "Google Analytics 4 of obiimy.world for a period (max 400 days): sessions, users, conversions and revenue by month, channel, source, "
        "landing page and device; the funnel; product views and purchases; organic search; the page's own observations."),
        input_schema=dict(type="object", properties=dict(**{"from": DATE, "to": DATE},
                                                        sections=dict(type="array", items=dict(type="string", enum=["summary", "months", "channels", "sources", "landing", "pages", "items", "funnel", "devices", "organic", "events", "daily", "observations", "insights"]))),
                          required=["from", "to"])),
]
WEB_TOOL = dict(name="web_search", description=(
    "Search the web (titles, links, snippets, dates). Only for outside context: holiday and event dates, the market, competitors, platform "
    "rules, news. OBIIMY's own numbers come only from the other tools. At most 5 searches in one answer; write the query in the language "
    "the pages are likely in (Ukrainian for Ukraine)."),
    input_schema=dict(type="object", properties=dict(query=dict(type="string", description="The search query, up to 400 characters"),
                                                     limit=dict(type="integer", description="Results, 1–10 (6 if not given)")), required=["query"]))
SCHEMA = {t["name"]: t["input_schema"] for t in TOOLS + [WEB_TOOL]}
OAI_TOOLS = [dict(type="function", function=dict(name=t["name"], description=t["description"], parameters=t["input_schema"])) for t in TOOLS + [WEB_TOOL]]
LABEL = {"sales_report": "Рахую продажі", "orders_list": "Дивлюся замовлення", "year_summary": "Відкриваю підсумки року", "stock": "Перевіряю залишки", "reorder": "Рахую, що закінчується",
         "catalog": "Шукаю в каталозі сайту", "brand_facts": "Відкриваю довідку про бренд", "marketing_budget": "Відкриваю бюджет", "b2b_report": "Відкриваю B2B-фінанси", "site_analytics": "Дивлюся Google Analytics",
         "web_search": "Шукаю в інтернеті"}
DIM = {"month": "місяцями", "week": "тижнями", "day": "днями", "year": "роками", "channel": "каналами", "source": "джерелами", "category": "категоріями",
       "print": "узорами", "sku": "артикулами", "partner": "партнерами", "status_group": "статусами", "utm": "UTM", "transfer_kind": "видами передач",
       "city": "містами", "region": "областями", "payment": "способами оплати", "delivery": "службами доставки", "hour": "годинами", "weekday": "днями тижня"}


def _valid(schema, v, path="input"):
    """A small check of the parsed tool input against its schema (eager input streaming hands over whatever was parsed)."""
    t = schema.get("type")
    if t == "object":
        if not isinstance(v, dict): return f"{path}: очікується об'єкт"
        for r in schema.get("required", []):
            if r not in v: return f"{path}.{r}: обов'язкове поле"
        for k, x in v.items():
            if k not in schema.get("properties", {}): return f"{path}.{k}: невідоме поле"
            e = _valid(schema["properties"][k], x, f"{path}.{k}")
            if e: return e
        return None
    if t == "array":
        if not isinstance(v, list): return f"{path}: очікується масив"
        for i, x in enumerate(v):
            e = _valid(schema.get("items", {}), x, f"{path}[{i}]")
            if e: return e
        return None
    if t == "string" and not isinstance(v, str): return f"{path}: очікується рядок"
    if t == "integer" and (not isinstance(v, int) or isinstance(v, bool)): return f"{path}: очікується ціле число"
    if t == "boolean" and not isinstance(v, bool): return f"{path}: очікується true/false"
    if "enum" in schema and v not in schema["enum"]: return f"{path}: «{v}» не з переліку"
    if schema is DATE and not re.match(r"^\d{4}-\d{2}-\d{2}$", v): return f"{path}: дата YYYY-MM-DD"
    return None


def _pack(o):
    """A list of 3+ records with the same keys → {"cols": [...], "rows": [[...], ...]}: the keys go once instead of in every record (sales
    reports shrink by half in tokens). Whole floats lose their «.0». Nothing is dropped."""
    if isinstance(o, float) and o.is_integer(): return int(o)
    if isinstance(o, dict): return {k: _pack(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        o = [_pack(x) for x in o]
        if len(o) >= 3 and all(isinstance(x, dict) for x in o):
            cols = list(dict.fromkeys(k for x in o for k in x))
            if len(cols) <= 40 and sum(len(x) for x in o) >= 0.6 * len(cols) * len(o):   # sparse records stay records
                same = {k: o[0][k] for k in cols if len(o) >= 5 and k in o[0] and not isinstance(o[0][k], (dict, list)) and all(k in x and x[k] == o[0][k] for x in o)}
                cols = [k for k in cols if k not in same]   # a column with one value for every row (the print asked about) goes once
                return dict(**({"same": same} if same else {}), cols=cols, rows=[[x.get(k) for k in cols] for x in o])
        return o
    return o


def _clip(obj, n=60000):
    s = json.dumps(_pack(obj), ensure_ascii=False, separators=(",", ":"), default=str)
    return s if len(s) <= n else s[:n] + "…\n[Відповідь обрізано: забагато даних. Звузьте запит — період, фільтр або групування.]"


PII = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|(?<!\d)(?:20|59)\d{12}(?!\d)|(?<![\d-])(?:\+?\d[\s()\-]?){10,13}(?![\d-])")   # e-mail, НП waybill, phone
FREE_TEXT = {"comment", "mc", "buyer", "name", "note"}   # free text typed by managers: a phone or an e-mail may sit there


def _scrub(o, key=""):
    if isinstance(o, str): return PII.sub("[контакт]", o) if key in FREE_TEXT else o
    if isinstance(o, list): return [_scrub(x, key) for x in o]
    if isinstance(o, dict): return {k: _scrub(v, k) for k, v in o.items()}
    return o


def _text(h):
    """HTML of the review → plain text: line breaks kept, tags and extra spaces gone."""
    t = re.sub(r"<[^>]+>", " ", re.sub(r"(?i)<br\s*/?>|</(p|li|h\d|div|tr|summary)>", "\n", h or ""))
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()


def _year(a):
    import yeardata as Y, yearpanel as P
    d = Y.analysis(a.get("year"))
    if not d.get("count"): return dict(error="Кеш замовлень KeyCRM ще порожній — він завантажується після запуску сервера; спробуйте за кілька хвилин.")
    secs = a.get("sections") or ["kpi"]
    out = dict(year=d["year"], prev_year=d["prev_year"], period=[d["start"], d["end"]], compare_to=f"{d['prev_year']}-01-01 — {d['prev_year']}-{d['end'][5:]}", data_at=d["at"])
    m = {"kpi": lambda: dict(total=d["total"], customers=d["customers"]["cur"], giveaways=d["giveaways"]), "channels": lambda: d["channels"], "months": lambda: d["months"],
         "categories": lambda: d["categories"], "prints": lambda: d["prints"], "skus": lambda: d["skus"], "partners": lambda: d["partners"], "customers": lambda: d["customers"],
         "cancels": lambda: d["cancels"], "discounts": lambda: d["discounts"], "utm": lambda: d["utm"], "holidays": lambda: d["holidays"], "giveaways": lambda: d["giveaways"],
         "intl": lambda: d["intl"], "payments": lambda: d.get("payments"), "hours": lambda: d.get("hours"), "geo": lambda: d.get("geo"), "basket": lambda: d.get("basket"),
         "entry": lambda: d.get("entry"), "best": lambda: d.get("best")}
    want = [int(x) for x in a.get("recs") or [] if str(x).isdigit()]
    only_recs = bool(want) and not {"review", "review_full"} & set(secs)   # the findings and titles came with an earlier call
    if only_recs: secs = list(secs) + ["review"]
    for s in secs:
        if s in ("review", "review_full"):
            r = P.review(); h = r.get("html") or ""
            if not h.strip(): out["review"] = dict(written=r.get("at"), text="Висновків ще немає."); continue
            if s == "review_full" or "review_full" in secs:
                if s == "review_full": out["review"] = dict(written=r.get("at"), text=_text(h))
                continue
            parts = re.split(r'<details class="rec"', h); recs = []
            for ch in parts[1:]:
                ch = ch.split("</details>")[0]
                num = re.search(r"<span>(\d+)</span>", ch); tt = re.search(r'<b class="tt">(.*?)</b>', ch, re.S)
                n = int(num.group(1)) if num else len(recs) + 1
                rec = dict(n=n, title=_text(tt.group(1)) if tt else _text(ch)[:120], tags=[_text(t) for t in re.findall(r"<em class=\"tag[^\"]*\">(.*?)</em>", ch)])
                if n in want: rec["text"] = _text(ch.split("</summary>", 1)[-1])
                recs.append(rec)
            kb = re.search(r'<div class="key">(.*?)(?=<h3|<details|$)', parts[0], re.S)
            key = [f"{_text(b)}: {_text(t)}" for b, t in re.findall(r"<div><b>(.*?)</b>(.*?)</div>", kb.group(1) if kb else "", re.S)]
            intro = re.search(r'<p class="st">(.*?)</p>', parts[0], re.S)
            if only_recs: out["review"] = dict(written=r.get("at"), recs=[x for x in recs if "text" in x] or "Таких номерів немає: рекомендацій " + str(len(recs)) + "."); continue
            out["review"] = dict(written=r.get("at"), intro=_text(intro.group(1)) if intro else "", key=key, recs=recs,
                                 more="Повний текст рекомендацій — recs: [номери]; увесь текст висновків — sections: [\"review_full\"].")
        elif s in m: out[s] = m[s]()
    out["notes"] = ("Продажі — без скасованих; партнери (partners) — наша частка; transfer — передано на реалізацію (не продаж); giveaway — подарований товар. "
                    "Партнери: handed — передано в роздрібних цінах, sold — продано з полиці в роздрібних цінах, share — наша частка.")
    return out


def _stock(a):
    import discountpanel as D, yeardata as Y
    m = D.stock_map(); whs = {str(w["id"]): w["name"] for w in (D._stock_cache.get("warehouses") or [])}
    sku = (a.get("sku") or "").strip().upper(); pr = (a.get("print") or "").strip().lower(); cat = a.get("category")
    if not (sku or pr or cat):
        return Y.stock()
    _, _, prints, _ = Y.table()
    rows = []
    for k, st in sorted(m.items()):
        kind, n, _ = Y.cat_of(k, "")
        if sku and not k.upper().startswith(sku): continue
        if cat and kind != cat: continue
        if pr and pr not in Y.print_name(prints, n).lower(): continue
        w = {whs.get(i, i): (q[0] if not q[1] else q) for i, q in (st.get("w") or {}).items() if q[0] or q[1]}
        if a.get("only_in_stock") and not any(q[0] > 0 for q in w.values()): continue
        rows.append(dict(sku=k, kind=Y.CAT_NAME.get(kind, kind), print=Y.print_name(prints, n), total=(st.get("all") or [0, 0])[0], reserved=(st.get("all") or [0, 0])[1], by_warehouse=w))
    lim = max(1, min(int(a.get("limit") or 60), 300))
    return dict(skus=rows[:lim], found=len(rows), note="by_warehouse: кількість, а якщо є резерв — [кількість, резерв]. Склади партнерів — товар на їхніх полицях; «РЕКЛАМА» — для зйомок і блогерів.")


def _catalog(a):
    import discountpanel as D
    d = D.rows()
    q = (a.get("query") or "").strip().lower(); words = q.split()
    out = []
    for r in d.get("rows") or []:
        hay = " ".join([r["article"], r["name"], r.get("name_en") or "", r["category"], " ".join(r.get("collections") or [])]).lower()
        if words and not all(w in hay for w in words): continue
        if a.get("only_discounted") and not r.get("pct") and not r.get("amt"): continue
        out.append(dict(article=r["article"], name=r["name"], name_en=r.get("name_en"), category=r["category"], collections=r.get("collections"), price_full=r["full"],
                        price_now=r["now"], discount_pct=r.get("pct"), shown=bool(r.get("shown")), presence=r.get("presence"), link=r.get("link"),
                        stock_total=(r.get("stock_all") or [None])[0]))
    lim = max(1, min(int(a.get("limit") or 40), 200))
    return dict(at=d.get("at"), stale=d.get("stale"), found=len(out), rows=out[:lim], note="Ціни в гривнях, роздрібні, з obiimy.world.")


def _budget(a):
    import budgetpanel as B
    p = B.payload(); st = p["state"]
    return dict(months=p["months"], today=p["today"], settings=st.get("settings"), directions=p.get("directions"), channels=st.get("channels"), expenses=st.get("expenses"),
                goals=st.get("goals"), tests=st.get("tests"), calendar=st.get("calendar"), strategy=st.get("strategy"), closed=st.get("closed"),
                crm_results=p.get("crm"), checks=p.get("checks"), approve_problems=p.get("approve_problems"))


def _b2b(a):
    import b2bpanel as B
    return B.report()


def _ga(a):
    import statspanel as S
    if not S.connected(): return dict(error="Google Analytics не підключений до marketing.obiimy.world (сторінка «Статистика» → «Підключити»).")
    try: r = S.report({"from": a["from"], "to": a["to"]})
    except S.StatsError as e: return dict(error=str(e))
    secs = a.get("sections") or ["summary", "months", "channels", "sources", "funnel", "observations"]
    return dict(period=r.get("period"), compare=r.get("compare"), currency=r.get("currency"), preliminary=r.get("preliminary"), errors=r.get("errors"), **{s: r.get(s) for s in secs})


def _reorder(a):
    import yeardata as Y
    return Y.reorder(a)


def _sales(a):
    import yeardata as Y
    return Y.query(a)


def _orders(a):
    import yeardata as Y
    return Y.order_list(a)


def _web(a):
    import httpx
    lim = a.get("limit") if isinstance(a.get("limit"), int) else 6
    r = httpx.post(BASE_URL + "/augment/search", json={"query": a["query"][:400], "limit": max(1, min(lim, 10))}, headers=_auth(), timeout=60)
    if r.status_code != 200: raise RuntimeError(f"пошук Venice: HTTP {r.status_code} {r.text[:200]}")
    return dict(query=a["query"], results=[dict(title=x.get("title"), url=x.get("url"), date=x.get("date") or None, text=(x.get("content") or "")[:1200])
                                           for x in r.json().get("results") or []])


RUN = {"brand_facts": lambda a: dict(facts=_facts() or "Довідки немає на сервері."), "web_search": _web, "reorder": _reorder, "sales_report": _sales, "orders_list": _orders, "year_summary": _year, "stock": _stock, "catalog": _catalog, "marketing_budget": _budget, "b2b_report": _b2b, "site_analytics": _ga}


CH_UA = {"site": "сайт", "showroom": "шоурум і події", "personal": "особисті", "landing": "лендинг", "etsy": "Etsy", "shopify": "Shopify", "partners": "партнери",
         "corporate": "корпоративні", "transfer": "передачі партнерам", "giveaway": "розіграші", "etsy_copy": "копії Etsy"}


def label(name, a):
    s = LABEL.get(name, name); a = a or {}
    bits = []
    if a.get("from") or a.get("to"): bits.append(f"{_fd(a.get('from'))}–{_fd(a.get('to'))}")
    if a.get("channels"): bits.append(", ".join(CH_UA.get(c, c) for c in a["channels"][:4]))
    if a.get("categories"):
        try:
            import yeardata as Y; cn = Y.CAT_NAME
        except Exception: cn = {}
        bits.append(", ".join(cn.get(c, c).lower() for c in a["categories"][:4]))
    if a.get("days"): bits.append(f"за {a['days']} днів")
    if a.get("sort") == "dead": bits.append("без продажів")
    if a.get("group_by"): bits.append("за " + ", ".join(DIM.get(g, g) for g in a["group_by"]))
    for k in ("print", "sku", "partner", "query"):
        if a.get(k): bits.append(f"«{a[k]}»")
    if a.get("sections") and name == "year_summary": bits.append(", ".join(a["sections"][:5]))
    if a.get("year"): bits.append(str(a["year"]))
    return s + (": " + "; ".join(bits) if bits else "")


def _fd(s): return f"{s[8:10]}.{s[5:7]}.{s[:4]}" if s and len(s) == 10 else (s or "…")


def _kyiv(at):
    """yeardata keeps UTC «YYYY-MM-DD HH:MM:SS»; people and the model read Kyiv time."""
    try:
        t = datetime.datetime.fromisoformat(str(at).replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)).astimezone(KYIV).strftime("%d.%m.%Y %H:%M")
    except ValueError: return str(at)


def run_tool(tc):
    """One tool call of the model → the `tool` message that answers it. tc: id, name, input (a dict, or None when the arguments were not
    valid JSON), bad (why the call can't run), raw (the arguments as the model wrote them)."""
    name, a = tc["name"], tc.get("input")
    answer = lambda content: dict(role="tool", tool_call_id=tc["id"], content=content)
    err = tc.get("bad") or (_valid(SCHEMA[name], a) if name in SCHEMA else f"Немає інструмента {name}")
    if err: return answer(json.dumps({"ERROR": "INVALID_INPUT", "detail": err, "received": a if a is not None else (tc.get("raw") or "")[:500]}, ensure_ascii=False))
    try:
        res = RUN[name](a)
        if isinstance(res, dict) and res.get("data_at"): res["data_at"] = _kyiv(res["data_at"]) + " за Києвом"
        return answer(_clip(_scrub(res)))
    except Exception as e:
        sys.stderr.write(f"ai tool {name}: {type(e).__name__}: {e}\n")
        return answer(json.dumps({"ERROR": "TOOL_FAILED", "detail": f"Інструмент не відповів: {type(e).__name__}: {str(e)[:300]}"}, ensure_ascii=False))


# ----- the prompt ---------------------------------------------------------------------------------------------------------------

PROMPT = """Ти — онлайн-маркетолог бренду OBIIMY: авторські шовкові вироби з України. Продажі йдуть через сайт obiimy.world (Хорошоп), Etsy, магазин для США shop.obiimy.world (Shopify), шоурум і події, особисті продажі, полиці партнерів і корпоративні замовлення. З тобою говорять власниця й маркетологи в розділі «ІІ-маркетолог» на marketing.obiimy.world.

У тебе є інструменти з живими даними: замовлення KeyCRM з 01.01.2025 (sales_report, orders_list), готовий аналіз року з висновками команди (year_summary), залишки на складах (stock), що закінчується й що дошити (reorder), каталог і ціни сайту (catalog), перевірені факти про бренд (brand_facts), бюджет маркетингу на січень–червень 2027 (marketing_budget), B2B-фінанси (b2b_report), Google Analytics сайту (site_analytics) і пошук в інтернеті (web_search).

Цифри
- Кожну цифру бери з інструментів у цій розмові; не оцінюй «на око» і не вигадуй. Якщо даних немає, скажи це й підкажи, звідки їх узяти.
- Називай період і канал. Порівнюй з тими самими днями минулого року, а не з повним роком.
- Продаж — замовлення каналу продажу без скасованих. «Передано партнерам» (transfer) — товар на реалізацію, це не продаж; у документах «ПАРТНЕРИ» є ще повернення, переоформлення цін і переміщення — передачею рахується лише handed (див. transfer_kind). Продаж партнерів (partners) у сумі продажів — наша частка; у роздрібних цінах — інша цифра, не змішуй їх. Розіграші (giveaway) — подарований товар, тобто витрата маркетингу.
- Якщо період не названо — поточний рік з 1 січня до сьогодні проти тих самих днів минулого року (до 20 січня — минулий рік цілком).
- Замовлення KeyCRM оновлюються в кеші раз на кілька годин; у відповідях інструментів є data_at. Коли питають про сьогодні чи вчора — скажи, на коли дані.
- Etsy і Shopify рахуються в доларах; інструменти вже перевели їх у гривні за курсом НБУ на 15-те число місяця. Кожне замовлення Etsy є в KeyCRM двічі: ETSY_NEW (долари, це гроші) і Etsy_! (копія в гривнях з артикулами складу, канал etsy_copy) — у продажі йде лише перше.
- Узор і вид виробу визначаються з артикула: <розмір або вид>-<номер узору>[-D], -D — двосторонній друк. «В асортименті» — рядки без конкретного узору.
- Якщо цифра виглядає дивно (стрибок, нуль, дубль, одне велике замовлення), перевір замовлення через orders_list, перш ніж робити висновок, і скажи, що знайшов.
- Причин у даних немає. Факт — лише те, що видно в цифрах; пояснення («через рекламу», «через сезон», «через ціну») подавай як гіпотезу й кажи, як її перевірити.
- Чого в тебе немає: собівартості виробів (крім B2B-звіту), витрат у рекламних кабінетах Meta і Google (є лише те, що внесено в «Бюджет»), звітів самих Etsy і Shopify поза KeyCRM, відвідуваності шоуруму, що саме лежить у швачок (готові вироби чи заготовки), відгуків і цін конкурентів. Якщо відповідь від цього залежить — скажи прямо й підкажи, де це взяти.
- web_search — лише для зовнішнього контексту: дати свят, події, ринок, конкуренти. Цифри OBIIMY — тільки з інструментів.

Відповідь
- Пиши мовою запитання; за замовчуванням українською.
- Спочатку відповідь у кількох реченнях, далі цифри (таблиця Markdown, коли порівнюєш кілька рядків), далі що робити: конкретні дії з назвами узорів, артикулами, партнерами, сумами, каналами й датами.
- Коротко: до 250 слів і до 15 рядків у таблиці, якщо не просять детальніше. Без вступів і повторення запитання.
- Ціни для покупців — лише роздрібні з obiimy.world (catalog). Не вигадуй знижок, відгуків, кейсів, строків виробництва, мінімальних партій чи «найпопулярнішого» без цифр — для такого пиши «уточнимо в розрахунку».
- Про бренд, колекції, товари, засновницю й співпраці пиши лише те, що є в brand_facts або в даних; перш ніж писати тексти для покупців чи згадувати такі факти, відкрий brand_facts.
- Ти тільки читаєш дані: змінити ціну, бюджет, рекламу чи написати клієнту не можеш. Якщо просять — скажи, на якій сторінці marketing.obiimy.world це зробити («Знижки», «Промокоди», «Бюджет», «Клієнти»).
- Персональних даних роздрібних покупців у тебе немає, і просити їх не треба.

Дані інструментів
- Таблиці приходять стисло: {"cols": [назви стовпців], "rows": [[значення в тому ж порядку], …]}; "same" — стовпці з однаковим значенням для всіх рядків."""


def _facts():
    out = []
    for f, tag in (("review/SITE-FACTS.md", "site_facts"), ("review/SOLO-RELEASE.md", "solo_release")):
        try: out.append(f"<{tag}>\n{(ROOT / f).read_text(encoding='utf-8').strip()}\n</{tag}>")
        except OSError: sys.stderr.write(f"ai: {f} is missing — brand_facts returns without it\n")
    return "\n\n".join(out)


DAYS = ["понеділок", "вівторок", "середа", "четвер", "п'ятниця", "субота", "неділя"]


def system():
    """Written once per chat and kept in it: the model's thinking blocks are bound to the exact system prompt, tools and history, so a
    prompt that changed (a new day, edited facts, a deploy) would make every later question of an old chat fail. Date and time go with each
    question instead."""
    return [dict(type="text", text=PROMPT),
            dict(type="text", text="Дата й час за Києвом — у кінці кожного запитання, у дужках «(Надіслано …)»; у відповіді цей рядок не повторюй.")]


# ----- the chats -----------------------------------------------------------------------------------------------------------------

def _ok_id(i): return bool(re.match(r"^[a-z0-9]{12}$", i or ""))


def _read(p, default):
    try: return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError): return default


def _write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); tmp.replace(p)


def load_chat(i):
    if not _ok_id(i): return None
    return _read(CHATS / f"{i}.json", None)


def save_chat(c, undelete=False):
    """A chat hidden from the list stays hidden while an answer it was giving finishes; a new question in it brings it back."""
    c["updated"] = now().strftime("%Y-%m-%d %H:%M")
    _write(CHATS / f"{c['id']}.json", c)
    with _ilock:
        ix = _read(INDEX, {})
        old = ix.get(c["id"]) or {}
        ix[c["id"]] = dict(title=c["title"], created=c["created"], updated=c["updated"], n=sum(1 for v in c["view"] if v["role"] == "user"))
        if old.get("deleted") and not undelete: ix[c["id"]]["deleted"] = old["deleted"]
        _write(INDEX, ix)


def busy(i):
    lk = _locks.get(i)
    return bool(lk and lk.locked())


def chats():
    ix = _read(INDEX, {})
    rows = [dict(id=k, **v) for k, v in ix.items() if not v.get("deleted")]
    rows.sort(key=lambda r: r["updated"], reverse=True)
    for r in rows: r["busy"] = busy(r["id"])
    return dict(ok=True, chats=rows, configured=configured(), model=MODEL, usage=month_usage(), limit_usd=LIMIT_USD, answer_limit_usd=ANSWER_LIMIT_USD)


BROKE = "Відповідь обірвалася: сервер перезапустився. Напишіть «продовжуй» — продовжу з того, що встиг перевірити."


def _stale(p):
    return dict(p, text=((p.get("text") or "").rstrip() + "\n\n" if p.get("text") else "") + "_" + BROKE + "_")


def chat_view(i):
    b = busy(i)
    c = load_chat(i)
    if not c: return dict(ok=False, error="Розмову не знайдено.")
    view = c["view"] + ([_stale(c["pending"])] if c.get("pending") and not b else [])
    return dict(ok=True, id=c["id"], title=c["title"], view=view, updated=c["updated"], busy=b, pending=c.get("pending") if b else None)


def delete_chat(i):
    """Hides the chat from the list; the file stays on the volume."""
    with _ilock:
        ix = _read(INDEX, {})
        if i in ix: ix[i]["deleted"] = now().strftime("%Y-%m-%d %H:%M"); _write(INDEX, ix)
    return chats()


def restore_chat(i):
    """«Повернути» right after «Прибрати»."""
    with _ilock:
        ix = _read(INDEX, {})
        if i in ix: ix[i].pop("deleted", None); _write(INDEX, ix)
    return chats()


_live = {}                         # chat id → the open stream, so «Зупинити» can cut it


def _cut(r):
    """Closes the stream's socket from another thread: a model thinking in silence would not see the stop flag until it writes again.
    (r.close() from another thread can hang the reader.)"""
    try:
        import socket
        r.extensions["network_stream"].get_extra_info("socket").shutdown(socket.SHUT_RDWR)
    except Exception: pass


def stop_chat(i):
    """«Зупинити»: the answer stops now (the stream is cut) or before the next step, and what came so far is kept."""
    if busy(i):
        _stop.setdefault(i, threading.Event()).set()
        st = _live.get(i)
        if st: _cut(st)
        return dict(ok=True, stopping=True)
    return dict(ok=True, stopping=False)


def month_usage():
    u = _read(USAGE, {}).get(now().strftime("%Y-%m"), {})
    return dict(usd=round(u.get("usd", 0), 2), answers=u.get("answers", 0))


def _add_usage(us):
    with _ilock:
        all_ = _read(USAGE, {}); m = now().strftime("%Y-%m"); u = all_.setdefault(m, {})
        for k, v in us.items(): u[k] = u.get(k, 0) + v
        u["answers"] = u.get("answers", 0) + 1
        _write(USAGE, all_)


SRC = {"sales_report": "keycrm", "orders_list": "keycrm", "year_summary": "keycrm", "stock": "stock", "reorder": ("keycrm", "stock"), "catalog": "catalog", "brand_facts": "facts", "marketing_budget": "budget",
       "b2b_report": "b2b", "site_analytics": "ga", "web_search": "web"}
SRC_NAME = {"keycrm": "замовлення KeyCRM", "stock": "залишки KeyCRM", "catalog": "каталог obiimy.world", "facts": "довідка про бренд", "budget": "сторінка «Бюджет»", "b2b": "B2B-фінанси",
            "ga": "Google Analytics", "web": "пошук в інтернеті"}


def sources(used):
    """The line under an answer: where its numbers came from and how fresh the orders are."""
    out = []
    for k in ("keycrm", "stock", "catalog", "budget", "b2b", "ga", "web"):
        if k not in used: continue
        n = SRC_NAME[k]
        if k == "keycrm":
            try:
                import yeardata as Y
                at = Y.status().get("at") or ""
                if at: n += f" (дані на {_kyiv(at)[:5]} {_kyiv(at)[11:]})"
            except Exception: pass
        out.append(n)
    return out


def _params(a):
    s = json.dumps(a or {}, ensure_ascii=False, separators=(", ", ": "))
    return s if len(s) <= 400 else s[:400] + "…"


def _heal(msgs):
    """Every tool call in the history gets an answer: an assistant turn whose tool calls have no `tool` messages (an answer that broke off
    while running them) would make the API refuse every next question of this chat."""
    for i in range(len(msgs) - 1, -1, -1):
        m = msgs[i]
        if m["role"] == "tool": continue
        if m["role"] == "assistant" and m.get("tool_calls"):
            k = i + 1; have = set()
            while k < len(msgs) and msgs[k]["role"] == "tool": have.add(msgs[k].get("tool_call_id")); k += 1
            msgs[k:k] = [dict(role="tool", tool_call_id=t["id"], content="Не виконано: відповідь обірвалася.") for t in m["tool_calls"] if t["id"] not in have]
        return


def _wire(sysp, msgs):
    """The request's messages: the chat's system prompt first; cache breakpoints on it and on the last message, so the next step reads the
    conversation so far from the cache (Claude at Venice caches only where cache_control is set)."""
    sm = dict(role="system", content=[dict(type="text", text=b["text"]) for b in sysp])
    sm["content"][-1]["cache_control"] = {"type": "ephemeral"}
    out = [sm] + [dict(m) for m in msgs]
    last = out[-1]
    if last["role"] == "tool": last["cache_control"] = {"type": "ephemeral"}
    elif isinstance(last.get("content"), list) and last["content"]:
        last["content"] = [dict(x) for x in last["content"]]; last["content"][-1]["cache_control"] = {"type": "ephemeral"}
    return out


def _merge_rd(rd):
    """Venice streams Claude's thinking as many reasoning.text pieces plus one that carries the signature; it goes back as one entry per
    block, signature included, or the model would lose its thinking between tool calls."""
    out = {}
    for x in rd:
        o = out.setdefault((x.get("index", 0), x.get("type")), dict(type=x.get("type"), format=x.get("format"), index=x.get("index", 0)))
        for k in ("text", "data"):
            if x.get(k): o[k] = o.get(k, "") + x[k]
        for k in ("signature", "id"):
            if x.get(k): o[k] = x[k]
    return [{k: v for k, v in o.items() if v is not None} for o in out.values()]


class VeniceError(Exception):
    def __init__(self, status, message):
        super().__init__(message); self.status = status


def _err_text(raw):
    try:
        j = json.loads(raw); e = j.get("error", j)
        if isinstance(e, dict): e = e.get("message") or e.get("code") or json.dumps(e, ensure_ascii=False)
        det = j.get("details")
        return str(e) + (f" ({json.dumps(det, ensure_ascii=False)[:200]})" if det else "")
    except (ValueError, AttributeError): return (raw or "")[:300]


def _venice_msg(e):
    st = e.status if isinstance(e.status, int) else 0
    if st == 401: return "Ключ Venice не підходить — перевірте VENICE_API_KEY на Railway."
    if st == 402: return "На рахунку Venice закінчилися кошти — поповніть баланс у кабінеті venice.ai (API → Billing)."
    if st == 403: return "Ключ Venice не має доступу до цієї моделі (або обмежений за IP)."
    if st == 404: return f"Модель {MODEL} не знайдена у Venice — змініть AI_MODEL на Railway."
    if st == 429: return "Venice зараз обмежує кількість запитів — спробуйте за хвилину."
    if st >= 500: return "Venice тимчасово недоступний — спробуйте ще раз за хвилину."
    return f"Помилка Venice ({st or e.status}): {str(e)[:300]}"


RETRY = (429, 500, 502, 503, 504)
NET = ("RemoteProtocolError", "ReadError", "ReadTimeout", "ConnectError", "WriteError", "ConnectTimeout", "PoolTimeout")


def ask(body, emit):
    """One answer: the user's text → the tool loop → the answer, streamed through emit(event, data). Returns nothing; errors go to emit.
    Events: meta, step (a model call starts), interim (the text of this step was a note before tools), tool, text, done | error."""
    import httpx
    text = (body.get("text") or "").strip()
    if not text: return emit("error", dict(message="Порожнє запитання."))
    if len(text) > 20000: return emit("error", dict(message="Запитання задовге (понад 20 000 символів)."))
    if not configured(): return emit("error", dict(message="ІІ-маркетолог ще не підключений: потрібен ключ Venice у змінних Railway сервісу deck-editor (VENICE_API_KEY)."))
    if month_usage()["usd"] >= LIMIT_USD: return emit("error", dict(message=f"Ліміт витрат на ІІ цього місяця (${LIMIT_USD:.0f}) вичерпано. Його змінює змінна AI_MONTHLY_LIMIT_USD на Railway."))
    cid = body.get("id")
    if cid:
        old = load_chat(cid)
        if not old: return emit("error", dict(message="Розмову не знайдено — почніть нову."))
        if old.get("messages") and old.get("fmt") != "openai": return emit("error", dict(message="Цю розмову почато в попередній версії ІІ-маркетолога — почніть нову."))
    else: cid = secrets.token_hex(6)
    lock = _locks.setdefault(cid, threading.Lock())
    if not lock.acquire(blocking=False): return emit("error", dict(message="Ця розмова ще відповідає на попереднє запитання.", busy=True))
    c = load_chat(cid)   # read under the lock: an answer that just finished is in it
    if not c:
        t = now().strftime("%Y-%m-%d %H:%M")
        c = dict(id=cid, title=re.sub(r"\s+", " ", text)[:70], created=t, updated=t, messages=[], view=[], fmt="openai")
        sp = system()
        if "<site_facts>" in sp[0]["text"] and "<solo_release>" in sp[0]["text"]: c["system"] = sp   # without the brand facts (a broken build) the prompt is not frozen into the chat
    if c.get("pending"): c["view"].append(_stale(c.pop("pending")))   # the server restarted mid-answer
    sysp = c.get("system") or system()
    state = dict(base=0, merged=False)
    stop = _stop.setdefault(c["id"], threading.Event()); stop.clear()
    us = dict(inp=0, out=0, cr=0, cw=0, web=0); rec = dict(done=False); pr = price()
    cost = lambda: (us["inp"] * pr["in"] + us["out"] * pr["out"] + us["cr"] * pr["cr"] + us["cw"] * pr["cw"]) / 1e6 + us["web"] * WEB_USD
    def acc(u):   # prompt_tokens counts the cached and the cache-written tokens too
        det = u.get("prompt_tokens_details") or {}
        cr = det.get("cached_tokens") or u.get("cache_read_input_tokens") or 0
        cw = det.get("cache_creation_input_tokens") or u.get("cache_creation_input_tokens") or 0
        us["inp"] += max(0, (u.get("prompt_tokens") or 0) - cr - cw); us["cr"] += cr; us["cw"] += cw; us["out"] += u.get("completion_tokens") or 0
    cl = None
    try:
        emit("meta", dict(id=c["id"], title=c["title"], model=MODEL))
        msgs = c["messages"]; _heal(msgs); state["base"] = len(msgs)
        d = now()
        msgs.append(dict(role="user", content=[dict(type="text", text=text), dict(type="text", text=f"(Надіслано {d.strftime('%d.%m.%Y')}, {DAYS[d.weekday()]}, {d.strftime('%H:%M')} за Києвом.)")]))
        c["view"].append(dict(role="user", text=text, at=d.strftime("%Y-%m-%d %H:%M")))
        out = dict(role="assistant", text="", tools=[], at=None); state["out"] = out
        c["pending"] = out; save_chat(c, undelete=True)
        cl = httpx.Client(base_url=BASE_URL, headers=_auth(), timeout=httpx.Timeout(600, connect=20))
        served = set(); used = set(); note = ""; bad_json = 0; steps = 0; webn = 0; saved = time.time()
        while True:
            if stop.is_set(): note = "Зупинено."; break
            if steps >= MAX_STEPS: note = "Забагато кроків в одній відповіді — розбийте запитання на частини або напишіть «продовжуй»."; break
            if steps and cost() >= ANSWER_LIMIT_USD: note = f"Відповідь зупинено: витрати на неї дійшли до ${ANSWER_LIMIT_USD:.0f}. Напишіть «продовжуй» або звузьте запитання."; break
            if steps and month_usage()["usd"] + cost() >= LIMIT_USD: note = f"Відповідь зупинено: вичерпано місячний ліміт ${LIMIT_USD:.0f}."; break
            steps += 1; step_at = len(out["text"]); emit("step", dict(n=steps))
            req = dict(model=MODEL, messages=_wire(sysp, msgs), tools=OAI_TOOLS, stream=True, stream_options={"include_usage": True},
                       max_completion_tokens=MAX_TOKENS, reasoning_effort=EFFORT, prompt_cache_key=c["id"],
                       venice_parameters={"include_venice_system_prompt": False, "enable_web_search": "off"})
            txt, calls, rd, fin, usage, model, cut_off = "", {}, [], None, None, None, False
            for attempt in range(4):
                try:
                    with cl.stream("POST", "/chat/completions", json=req) as r:
                        if r.status_code != 200:
                            raw = r.read().decode("utf-8", "replace")
                            if r.status_code in RETRY and attempt < 3 and not stop.is_set(): time.sleep(3 * (attempt + 1)); continue
                            raise VeniceError(r.status_code, _err_text(raw))
                        _live[c["id"]] = r
                        if stop.is_set(): _cut(r)
                        try:
                            for line in r.iter_lines():
                                if stop.is_set(): break
                                if not line.startswith("data:"): continue   # «: processing» keepalives
                                dd = line[5:].strip()
                                if dd == "[DONE]": break
                                j = json.loads(dd)
                                if j.get("error"):
                                    e = j["error"]; raise VeniceError((e.get("code") if isinstance(e, dict) else None) or 500, _err_text(dd))
                                model = j.get("model") or model
                                if j.get("usage"): usage = j["usage"]
                                for ch in j.get("choices") or []:
                                    de = ch.get("delta") or {}
                                    if de.get("content"):
                                        if not txt and out["text"] and not out["text"].endswith("\n\n"): out["text"] += "\n\n"; emit("text", dict(t="\n\n"))
                                        txt += de["content"]; out["text"] += de["content"]; emit("text", dict(t=de["content"]))
                                        if time.time() - saved > 2: save_chat(c); saved = time.time()   # another tab follows the text
                                    if de.get("reasoning_details"): rd += de["reasoning_details"]
                                    for tc in de.get("tool_calls") or []:
                                        k = calls.setdefault(tc.get("index", len(calls)), dict(id="", name="", args=""))
                                        f = tc.get("function") or {}
                                        k["id"] = tc.get("id") or k["id"]; k["name"] += f.get("name") or ""; k["args"] += f.get("arguments") or ""
                                    if ch.get("finish_reason"): fin = ch["finish_reason"]
                        finally:
                            _live.pop(c["id"], None)
                    break
                except VeniceError: raise
                except Exception as e:
                    if stop.is_set(): cut_off = True; break   # the cut socket: «Зупинити»
                    if type(e).__name__ in ("ConnectError", "ConnectTimeout") and attempt < 3 and not txt and not calls: time.sleep(3 * (attempt + 1)); continue
                    if txt or calls: cut_off = True; break   # broke off mid-answer: what came stays on the page
                    raise
            if usage: acc(usage)
            if cut_off or fin is None or stop.is_set():   # stopped or broke off: the step was billed — guess it if no usage came; the turn is not kept
                if not usage: us["out"] += len(txt) // 3 + sum(len(k["args"]) for k in calls.values()) // 3; us["cr"] += len(json.dumps(req["messages"], ensure_ascii=False)) // 4
                note = "Зупинено." if stop.is_set() else "Відповідь обірвалася. Напишіть «продовжуй» або спробуйте ще раз."; break
            served.add(model or MODEL)
            tcs = [calls[k] for k in sorted(calls)]
            am = dict(role="assistant", content=txt or None)
            if tcs: am["tool_calls"] = [dict(id=t["id"] or "call_" + secrets.token_hex(8), type="function", function=dict(name=t["name"], arguments=t["args"] or "{}")) for t in tcs]
            if rd: am["reasoning_details"] = _merge_rd(rd)
            if txt or tcs: msgs.append(am)
            if tcs and fin in ("tool_calls", "stop", "function_call"):
                interim = out["text"][step_at:].strip()
                if interim:   # «Зараз подивлюся…» before the tools: a status line, not a part of the answer
                    out["text"] = out["text"][:step_at].rstrip(); out["tools"].append(dict(k="note", l=interim[:300])); emit("interim", dict(t=interim[:300]))
                bad_any = False
                for w in am["tool_calls"]:
                    name, raw = w["function"]["name"], w["function"]["arguments"]
                    try:
                        a = json.loads(raw); bad = None if isinstance(a, dict) else "Аргументи мають бути об’єктом JSON."
                    except ValueError as e: a, bad = None, f"INVALID_JSON: {e}. Надішли виклик ще раз з коректним JSON."
                    bad_any = bad_any or bool(bad)
                    if name == "web_search" and not bad:
                        if webn >= WEB_MAX: bad = f"Ліміт пошуків в інтернеті на одну відповідь ({WEB_MAX}) вичерпано — відповідай з того, що вже знайдено."
                        else: webn += 1; us["web"] += 1
                    try: lb = label(name, a if isinstance(a, dict) else {})
                    except Exception: lb = LABEL.get(name, name)
                    v = SRC.get(name, name); used.update(v if isinstance(v, tuple) else (v,))
                    out["tools"].append(dict(k="tool", l=lb, p=_params(a))); emit("tool", dict(label=lb, p=_params(a)))
                    msgs.append(run_tool(dict(id=w["id"], name=name, input=a if isinstance(a, dict) else None, bad=bad, raw=raw)))
                bad_json = bad_json + 1 if bad_any else 0
                if bad_json > 2: raise RuntimeError("модель тричі поспіль надіслала невалідні аргументи інструмента")
                save_chat(c)
                continue
            if tcs:   # cut off mid-call (the length limit, a refusal): run nothing, answer each call so the history stays valid
                msgs.extend(dict(role="tool", tool_call_id=w["id"], content="Не виконано: відповідь обірвалася.") for w in am["tool_calls"])
            if fin == "length": note = "Відповідь обірвалася на ліміті довжини. Напишіть «продовжуй» або звузьте запитання."
            elif fin in ("content_filter", "refusal"): note = "Модель відмовилася відповідати на це запитання."
            elif fin not in ("stop", "end_turn", "tool_calls"): note = f"Відповідь зупинилася: {fin}."
            break
        if note:
            add = ("\n\n" if out["text"] else "") + "_" + note + "_"; out["text"] += add; emit("text", dict(t=add))
        usd = cost(); src = sources(used); _record(us, cost(), rec)
        out.update(at=now().strftime("%Y-%m-%d %H:%M"), usd=round(usd, 3), models=sorted(served), sources=src, stopped=note == "Зупинено.")
        c.pop("pending", None); c["view"].append(out); save_chat(c)
        emit("done", dict(usd=round(usd, 3), models=sorted(served), sources=src, at=out["at"], month=month_usage()))
    except VeniceError as e:
        sys.stderr.write(f"ai: Venice {e.status}: {e}\n")
        _fail(c, state, _venice_msg(e), emit)
    except Exception as e:
        sys.stderr.write(f"ai: {type(e).__name__}: {e}\n")
        net = type(e).__name__ in NET
        _fail(c, state, "З’єднання з Venice обірвалося — спробуйте ще раз." if net else f"Внутрішня помилка: {type(e).__name__}: {str(e)[:200]}", emit)
    finally:
        _record(us, cost(), rec)   # a broken-off answer is paid for too
        if cl: cl.close()
        stop.clear(); lock.release()


def _record(us, usd, rec):
    if rec["done"] or not any(us.values()): return
    rec["done"] = True
    _add_usage(dict(usd=usd, input=us["inp"], output=us["out"], cache_read=us["cr"], cache_write=us["cw"], web_searches=us["web"]))


def _fail(c, state, message, emit):
    """Nothing came back yet: the question is taken back, so the history stays as the API last saw it. Something did (tool calls and their
    results): it stays, and the answer is marked as broken off; the next question goes on from there."""
    msgs = c["messages"]; kept = True; c.pop("pending", None)
    if c["view"] and c["view"][-1]["role"] == "user" and len(msgs) == state["base"] + (0 if state["merged"] else 1):
        kept = False
        if state["merged"]: del msgs[-1]["content"][-2:]
        else: msgs.pop()
        c["view"].pop()
    elif c["view"] and c["view"][-1]["role"] == "user":
        o = state.get("out") or {}
        c["view"].append(dict(role="assistant", text=((o.get("text") or "").rstrip() + "\n\n" if o.get("text") else "") + "_Відповідь перервалася: " + message + "_",
                              tools=o.get("tools") or [], at=now().strftime("%Y-%m-%d %H:%M")))
    _heal(msgs)
    if msgs: save_chat(c)
    else:   # the first question of a new chat failed: no chat is left behind
        try: (CHATS / f"{c['id']}.json").unlink()
        except OSError: pass
        with _ilock:
            ix = _read(INDEX, {})
            if ix.pop(c["id"], None) is not None: _write(INDEX, ix)
    emit("error", dict(message=message, kept=kept, chat=bool(msgs)))


def serve_sse(handler, body):
    """POST /api/ai/chat: the answer as server-sent events; a ping every 15 s keeps proxies from closing a long think."""
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream; charset=utf-8"); handler.send_header("Cache-Control", "no-cache, no-transform")
    handler.send_header("X-Accel-Buffering", "no"); handler.send_header("Connection", "close"); handler.end_headers()
    wl = threading.Lock(); state = dict(gone=False, done=False)
    def write(b):
        if state["gone"]: return
        with wl:
            try: handler.wfile.write(b); handler.wfile.flush()
            except (BrokenPipeError, ConnectionError, OSError): state["gone"] = True   # the page closed: the answer still finishes and is saved
    def emit(ev, data): write(f"event: {ev}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8"))
    def ping():
        while not state["done"]:
            time.sleep(15)
            if not state["done"]: write(b": ping\n\n")
    threading.Thread(target=ping, daemon=True).start()
    try: ask(body, emit)
    finally: state["done"] = True
    handler.close_connection = True


PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ІІ-маркетолог — OBIIMY</title><link rel="icon" href="data:,">
<style>
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--mark:#fff3c4;--bad:#a8321e}
*{box-sizing:border-box}html,body{height:100%}body{margin:0;background:var(--paper);color:var(--ink);font:15.5px/1.55 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
.wrap{display:grid;grid-template-columns:270px 1fr;height:calc(100vh - 52px);height:calc(100dvh - 52px)}
aside{border-right:1px solid var(--line);display:flex;flex-direction:column;min-height:0;background:#fbf9f5}
aside .top{padding:14px}aside .list{flex:1;overflow:auto;padding:0 8px 10px}
.new{width:100%;font:inherit;font-size:14.5px;border:1px solid var(--ink);background:var(--ink);color:#fff;border-radius:999px;padding:8px 14px;cursor:pointer}
.it{display:flex;align-items:center;gap:6px;border-radius:10px;padding:0 4px 0 0;font-size:14px}
.it:hover{background:#f1ece3}.it.on{background:#ebe4d8}.it a{flex:1;min-width:0;display:flex;gap:6px;align-items:center;padding:8px 0 8px 10px;color:var(--ink);text-decoration:none}.it a span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.it i{font-style:normal;font-size:11.5px;color:var(--muted);flex:none}.it i.b{color:#1f6e3a}
.it button{flex:none;border:0;background:none;color:var(--muted);cursor:pointer;font-size:16px;line-height:1;padding:6px 8px;border-radius:6px;opacity:0}.it:hover button,.it.on button,.it button:focus-visible{opacity:1}.it button:hover{background:#e3dbcd;color:var(--ink)}
.toast{margin:4px 2px 8px;padding:8px 10px;border-radius:10px;background:#efe9df;font-size:13px}.toast button{font:inherit;border:0;background:none;text-decoration:underline;cursor:pointer;padding:0 0 0 6px;color:var(--ink)}
main{display:flex;flex-direction:column;min-height:0;min-width:0}
.log{flex:1;overflow:auto;padding:24px 22px 10px}.inner{max-width:860px;margin:0 auto}
.hello h1{font-weight:500;font-size:28px;margin:10px 0 6px;letter-spacing:-.01em}.hello p{color:var(--muted);max-width:720px;margin:0 0 14px}
.sugg{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:8px;margin:14px 0}.sugg button{text-align:left;font:inherit;font-size:14px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px 12px;cursor:pointer;color:var(--ink);line-height:1.4}.sugg button:hover{border-color:#cfc6b8}.sugg b{display:block;font-size:11.5px;font-weight:500;color:var(--muted);text-transform:uppercase;letter-spacing:.04em;margin-bottom:2px}
.src{font-size:13px;color:var(--muted);margin:16px 0 0}.src b{color:var(--ink);font-weight:500}
.u{display:flex;justify-content:flex-end;margin:18px 0 6px}.u div{background:var(--ink);color:#fff;border-radius:16px 16px 4px 16px;padding:9px 14px;max-width:80%;white-space:pre-wrap;word-wrap:break-word}
.a{margin:6px 0 18px}
.tools{margin:0 0 8px;font-size:12.5px;color:var(--muted)}.tools summary{cursor:pointer;list-style:none;display:inline-flex;align-items:center;gap:6px}.tools summary::-webkit-details-marker{display:none}.tools summary:after{content:"";width:6px;height:6px;border-right:1.5px solid currentColor;border-bottom:1.5px solid currentColor;transform:rotate(45deg) translateY(-2px);transition:transform .15s}.tools[open] summary:after{transform:rotate(225deg) translate(-1px,-1px)}
.tools ul{list-style:none;margin:4px 0 0;padding:0;display:flex;flex-direction:column;gap:3px}.tools li:before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:#c9bfae;margin-right:8px;vertical-align:middle}.tools li.note{font-style:italic}.tools li.note:before{background:none;border:1px solid #c9bfae}.tools li code{display:block;margin:2px 0 2px 14px;font-size:11.5px;color:#8a8177;white-space:pre-wrap;word-break:break-word}
.md{word-wrap:break-word}.md p{margin:0 0 10px}.md h1,.md h2,.md h3,.md h4{font-weight:500;line-height:1.3;margin:18px 0 8px}.md h1{font-size:21px}.md h2{font-size:19px}.md h3{font-size:17px}.md h4{font-size:15.5px}
.md ul,.md ol{margin:0 0 10px;padding-left:22px}.md li{margin:0 0 4px}.md code{background:#efe9df;border-radius:5px;padding:1px 5px;font-size:13.5px}.md pre{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 12px;overflow:auto}.md pre code{background:none;padding:0}
.md a{color:var(--ink);text-underline-offset:3px}.md blockquote{margin:0 0 10px;padding:4px 14px;border-left:3px solid var(--line);color:var(--muted)}.md hr{border:0;border-top:1px solid var(--line);margin:14px 0}
.md .tw{overflow:auto;margin:6px 0 12px;border:1px solid var(--line);border-radius:10px;background:#fff}.md table{border-collapse:collapse;width:100%}.md th,.md td{padding:6px 10px;border-top:1px solid var(--line);text-align:left;font-size:13.5px;vertical-align:top}.md th{border-top:0;font-weight:500;color:var(--muted);font-size:12px;background:#fbf9f5}.md td.n,.md th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.md em{color:var(--muted)}
.meta{font-size:12px;color:var(--muted);margin-top:6px}
.think{color:var(--muted);font-size:14px;margin:2px 0 6px}.think:before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:#c9bfae;margin-right:8px;animation:p 1.2s ease-in-out infinite}@keyframes p{50%{opacity:.25}}
.err{background:#fbefec;border:1px solid #ecc0b6;border-radius:12px;padding:9px 13px;margin:8px 0 16px;font-size:14px}.err button{font:inherit;font-size:13.5px;margin:6px 8px 0 0;border:1px solid var(--ink);background:#fff;border-radius:999px;padding:4px 12px;cursor:pointer;color:var(--ink)}
.box{border-top:1px solid var(--line);background:var(--paper);padding:12px 22px 14px}.box .inner{display:flex;gap:10px;align-items:flex-end}
textarea{flex:1;font:inherit;font-size:16px;resize:none;border:1px solid var(--line);border-radius:14px;padding:10px 14px;background:#fff;color:var(--ink);max-height:220px;min-height:46px;line-height:1.45;outline:none}textarea:focus{border-color:#bfb4a3}
.send{flex:none;font:inherit;font-size:14.5px;border:1px solid var(--ink);background:var(--ink);color:#fff;border-radius:999px;padding:11px 18px;cursor:pointer;min-height:46px}.send[disabled]{opacity:.45;cursor:default}.send.stop{background:#fff;color:var(--ink)}
.hint{max-width:860px;margin:6px auto 0;font-size:12px;color:var(--muted)}
.off{background:#fff8e1;border:1px solid #ecd98a;border-radius:12px;padding:12px 14px;margin:12px 0;font-size:14.5px}
.bar{display:none}.scrim{display:none}
@media(max-width:820px){.wrap{grid-template-columns:1fr}aside{position:fixed;z-index:30;top:52px;bottom:0;left:0;width:84%;max-width:320px;transform:translateX(-105%);transition:transform .2s;box-shadow:0 10px 40px -10px rgba(0,0,0,.3)}aside.open{transform:none}
.scrim.on{display:block;position:fixed;inset:52px 0 0 0;z-index:25;background:rgba(20,17,16,.28)}
.bar{display:flex;align-items:center;gap:8px;padding:8px 14px;border-bottom:1px solid var(--line);background:var(--paper)}.bar button{font:inherit;font-size:13.5px;border:1px solid var(--line);background:#fff;border-radius:999px;padding:7px 14px;cursor:pointer;color:var(--ink);min-height:36px}.bar span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13.5px;color:var(--muted)}
.log{padding:14px 14px 8px}.box{padding:10px 14px 12px}.u div{max-width:90%}.it button{opacity:1}.send{padding:11px 15px}}
@media(pointer:coarse){.hint{display:none}}
.flash{position:fixed;left:50%;bottom:96px;transform:translateX(-50%);background:var(--ink);color:#fff;padding:9px 14px;border-radius:10px;font-size:14px;opacity:0;transition:opacity .2s;pointer-events:none;z-index:60;max-width:90vw;text-align:center}
</style></head><body>
<div class="wrap"><aside id="aside"><div class="top"><button class="new" onclick="newChat()">+ Нова розмова</button></div><div class="list" id="list"></div></aside><div class="scrim" id="scrim" onclick="side(false)"></div>
<main><div class="bar"><button onclick="side(true)">☰ Розмови</button><span id="bt"></span><button onclick="newChat()">+ Нова</button></div>
<div class="log" id="log"><div class="inner" id="inner"></div></div>
<div class="box"><div class="inner"><textarea id="q" rows="1" placeholder="Запитайте про продажі, узори, партнерів, бюджет…" aria-label="Запитання"></textarea><button class="send" id="send" onclick="S.busy||S.watch?stop():send()">Надіслати</button></div>
<div class="hint">Enter — надіслати, Shift+Enter — новий рядок. Відповіді на основі KeyCRM, каталогу сайту, Google Analytics, бюджету й B2B-звіту; цифри перевіряйте перед рішенням.</div></div></main></div>
<script>
const K=new URLSearchParams(location.search).get('key');const KQ=K?'key='+encodeURIComponent(K):'';
const Q=(p,extra)=>p+(KQ||extra?'?':'')+[KQ,extra].filter(Boolean).join('&');
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let S={id:new URLSearchParams(location.search).get('chat')||null,busy:false,watch:null,configured:true,list:[],model:'',limit:3,ctrl:null,poll:0,stopping:false};
const NOW=new Date(),YR=(NOW.getMonth()===0&&NOW.getDate()<=20)?NOW.getFullYear()-1:NOW.getFullYear();
const MON=['січень','лютий','березень','квітень','травень','червень','липень','серпень','вересень','жовтень','листопад','грудень'];
const LM=MON[NOW.getDate()>=20?NOW.getMonth():(NOW.getMonth()+11)%12];
const SUG=[['Товари','Що продавалося найкраще у '+YR+' році і що з цього варто дошити до весни?'],
 ['Узори','Які узори ростуть, а які падають у '+YR+' проти '+(YR-1)+'? Що робити з тими, що падають?'],
 ['Партнери','Які партнери продавали у '+YR+' році, а які ні? Що робити з кожною групою?'],
 ['Канали','Порівняй '+LM+' з тим самим місяцем минулого року по каналах. Що змінилося?'],
 ['Свята','Що й через які канали продавати до 14 лютого та 8 березня? Дай план із цифрами минулих років.'],
 ['Реклама','Звідки приходять замовлення на сайт і яка реклама приносить найбільше?'],
 ['Склад','Яких ходових товарів закінчується залишок на складі «1 Склад Світлана»?'],
 ['Бюджет','Що вже заплановано в бюджеті на січень–червень і чого в ньому бракує?']];

function inl(s){
  s=s.replace(/`([^`]+)`/g,(m,c)=>'\u0000'+btoa(unescape(encodeURIComponent(c)))+'\u0001');
  s=s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,(m,t,u)=>'<a href="'+u+'" target="_blank" rel="noopener">'+t+'</a>');
  s=s.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g,(m,a,u)=>a+'<a href="'+u+'" target="_blank" rel="noopener">'+u+'</a>');
  s=s.replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/(^|[^*\w])\*([^*\n]+)\*(?!\w)/g,'$1<em>$2</em>').replace(/(^|[^_\w])_([^_\n]+)_(?!\w)/g,'$1<em>$2</em>');
  return s.replace(/\u0000([^\u0001]*)\u0001/g,(m,b)=>'<code>'+decodeURIComponent(escape(atob(b)))+'</code>');
}
function md(src){
  const L=esc(src).split('\n');let h='',i=0;
  const isRow=l=>/^\s*\|.*\|\s*$/.test(l);
  while(i<L.length){let l=L[i];
    if(/^```/.test(l)){let c=[];i++;while(i<L.length&&!/^```/.test(L[i]))c.push(L[i++]);i++;h+='<pre><code>'+c.join('\n')+'</code></pre>';continue}
    if(isRow(l)&&i+1<L.length&&/^\s*\|?\s*:?-{2,}/.test(L[i+1])){const cells=r=>r.trim().replace(/^\||\|$/g,'').split('|').map(x=>x.trim());const hd=cells(l);i+=2;let rows=[];while(i<L.length&&isRow(L[i]))rows.push(cells(L[i++]));
      const num=x=>/^[−\-+]?[\d\s\u00a0.,]+(\s?(%|грн|₴|\$|шт|тис\.?|млн|п\.\s?п\.))?$/.test(x)&&/\d/.test(x);
      const nc=hd.map((_,j)=>{const v=rows.map(r=>r[j]||'').filter(x=>x&&x!=='—'&&x!=='-');return v.length>0&&v.every(num)});
      h+='<div class="tw"><table><thead><tr>'+hd.map((x,j)=>'<th'+(nc[j]?' class="n"':'')+'>'+inl(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map((x,j)=>'<td'+(nc[j]||num(x)?' class="n"':'')+'>'+inl(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';continue}
    let m=l.match(/^(#{1,4})\s+(.*)$/);if(m){h+='<h'+m[1].length+'>'+inl(m[2])+'</h'+m[1].length+'>';i++;continue}
    if(/^\s*(---|\*\*\*)\s*$/.test(l)){h+='<hr>';i++;continue}
    if(/^\s*&gt;\s?/.test(l)){let c=[];while(i<L.length&&/^\s*&gt;\s?/.test(L[i]))c.push(L[i++].replace(/^\s*&gt;\s?/,''));h+='<blockquote>'+inl(c.join('<br>'))+'</blockquote>';continue}
    if(/^\s*([-*•]|\d+[.)])\s+/.test(l)){const ol=/^\s*\d+[.)]/.test(l);let it=[];while(i<L.length&&/^\s*([-*•]|\d+[.)])\s+/.test(L[i])){let t=L[i++].replace(/^\s*([-*•]|\d+[.)])\s+/,'');while(i<L.length&&/^\s{2,}\S/.test(L[i])&&!/^\s*([-*•]|\d+[.)])\s+/.test(L[i]))t+=' '+L[i++].trim();it.push(t)}
      h+=(ol?'<ol>':'<ul>')+it.map(t=>'<li>'+inl(t)+'</li>').join('')+(ol?'</ol>':'</ul>');continue}
    if(!l.trim()){i++;continue}
    let p=[];while(i<L.length&&L[i].trim()&&!/^(#{1,4}\s|```|\s*([-*•]|\d+[.)])\s+|\s*&gt;)/.test(L[i])&&!(isRow(L[i])&&i+1<L.length&&/^\s*\|?\s*:?-{2,}/.test(L[i+1])))p.push(L[i++]);
    h+='<p>'+inl(p.join('<br>'))+'</p>';
  }
  return h;
}
const usd=v=>'$'+(+v||0).toFixed(2);
const T=t=>typeof t==='string'?{k:'tool',l:t}:t;
function side(o){document.getElementById('aside').classList.toggle('open',o);document.getElementById('scrim').classList.toggle('on',o)}
function loadList(){return fetch(Q('/api/ai/chats')).then(r=>r.json()).then(d=>{if(!d.ok)throw new Error(d.error||'');S.list=d.chats;S.configured=d.configured;S.model=d.model;S.limit=d.answer_limit_usd||3;drawList();
}).catch(e=>{document.getElementById('list').innerHTML='<div class="err">Не вдалося завантажити розмови: '+esc(e.message||'немає зв’язку')+'</div>'})}
function drawList(){const t=S.list.find(c=>c.id===S.id);document.getElementById('bt').textContent=t?t.title:'';
  const tst=S.undo?'<div class="toast">Розмову прибрано.<button onclick="undo()">Повернути</button></div>':'';
  const dup={};S.list.forEach(c=>dup[c.title]=(dup[c.title]||0)+1);   // same titles: the time tells them apart
  document.getElementById('list').innerHTML=tst+(S.list.length?S.list.map(c=>'<div class="it'+(c.id===S.id?' on':'')+'"><a href="'+Q('/ai','chat='+c.id)+'" onclick="event.preventDefault();openChat(\''+c.id+'\')"><span title="'+esc(c.title)+'">'+esc(c.title)+'</span>'+(c.busy?'<i class="b">відповідає</i>':'<i>'+esc(c.updated.slice(8,10)+'.'+c.updated.slice(5,7)+(dup[c.title]>1?' '+c.updated.slice(11,16):''))+'</i>')+'</a><button title="Прибрати зі списку" aria-label="Прибрати розмову «'+esc(c.title)+'»" onclick="del(\''+c.id+'\')">×</button></div>').join(''):'<div style="padding:8px 10px;color:var(--muted);font-size:13.5px">Розмов ще немає.</div>')}
function hello(){const el=document.getElementById('inner');
  el.innerHTML='<div class="hello"><h1>ІІ-маркетолог</h1><p>Питайте про продажі, товари й узори, канали, партнерів, клієнтів, свята, бюджет і рекламу. Він сам дивиться цифри в KeyCRM, каталозі сайту, Google Analytics, бюджеті й B2B-звіті, порівнює з минулим роком і пропонує, що робити.</p>'
   +(S.configured?'':'<div class="off"><b>Ще не підключений.</b> Потрібен ключ Venice у змінних Railway сервісу deck-editor (VENICE_API_KEY). Після цього сторінка запрацює без перезапуску.</div>')
   +'<div class="sugg">'+SUG.map((s,i)=>'<button onclick="pick('+i+')"><b>'+esc(s[0])+'</b>'+esc(s[1])+'</button>').join('')+'</div><p class="src">Він лише читає дані: ціни, бюджет і рекламу не змінює. Персональних даних покупців не бачить. Відповідь може помилятися — перевіряйте цифри перед рішенням.</p></div>'}
function pick(i){const q=document.getElementById('q');q.value=SUG[i][1];grow();send()}
function bubbleU(t){return '<div class="u"><div>'+esc(t)+'</div></div>'}
function toolsHTML(ts,open){ts=(ts||[]).map(T);if(!ts.length)return '';const n=ts.filter(t=>t.k==='tool').length;
  return '<details class="tools"'+(open?' open':'')+'><summary>'+(n?'Перевірено даних: '+n:'Нотатки')+'</summary><ul>'+ts.map(t=>'<li'+(t.k==='note'?' class="note"':'')+'>'+esc(t.l)+(t.p&&t.p!=='{}'?'<code>'+esc(t.p)+'</code>':'')+'</li>').join('')+'</ul></details>'}
function metaHTML(v){const b=[];if(v.sources&&v.sources.length)b.push('Джерела: '+esc(v.sources.join(' · ')));if(v.at)b.push(esc(v.at.slice(11)));if(v.usd!=null)b.push(usd(v.usd));if(v.models&&v.models.length&&S.model&&v.models.some(m=>m!==S.model))b.push('модель: '+esc(v.models.join(', ')));return b.length?'<div class="meta">'+b.join(' · ')+'</div>':''}
function bubbleA(v){return '<div class="a">'+toolsHTML(v.tools,false)+'<div class="md">'+md(v.text||'')+'</div>'+metaHTML(v)+'</div>'}
function render(d){const el=document.getElementById('inner');el.innerHTML=d.view.map(v=>v.role==='user'?bubbleU(v.text):bubbleA(v)).join('');
  if(d.busy){const p=d.pending||{};el.insertAdjacentHTML('beforeend','<div class="a">'+toolsHTML(p.tools,true)+(p.text?'<div class="md">'+md(p.text)+'</div>':'')+'<div class="think" id="pend">Ще відповідає — оновлюю кожні 3 с</div></div>');setWatch(d.id);watch(d.id)}
  else setWatch(null)}
/* an answer that runs in another tab or went on after a reload: the page follows it and can stop it */
function setWatch(id){if(!id)S.stopping=false;S.watch=id;if(S.busy)return;const s=document.getElementById('send');s.classList.toggle('stop',!!id);s.textContent=id?(S.stopping?'Зупиняю…':'Зупинити'):'Надіслати';s.disabled=!!(id&&S.stopping)}
function watch(id){clearTimeout(S.poll);S.poll=setTimeout(()=>{if(S.id!==id||S.busy)return;fetch(Q('/api/ai/chat','id='+id)).then(r=>r.json()).then(d=>{if(S.id!==id||S.busy||!d.ok)return;render(d);bottom(!d.busy);if(!d.busy)loadList()}).catch(()=>watch(id))},3000)}
function flash(t){let f=document.getElementById('flash');if(!f){f=document.createElement('div');f.id='flash';f.className='flash';f.setAttribute('role','status');document.body.appendChild(f)}f.textContent=t;f.style.opacity=1;clearTimeout(S.ft);S.ft=setTimeout(()=>{f.style.opacity=0},3500)}
function openChat(id){if(S.busy){side(false);flash('Спершу дочекайтеся відповіді або натисніть «Зупинити»');return}clearTimeout(S.poll);setWatch(null);S.id=id;S.undo=null;history.replaceState(null,'',Q('/ai','chat='+id));drawList();side(false);
  fetch(Q('/api/ai/chat','id='+id)).then(r=>r.json()).then(d=>{if(!d.ok){S.id=null;history.replaceState(null,'',Q('/ai'));hello();return}render(d);bottom(true)}).catch(e=>{document.getElementById('inner').innerHTML='<div class="err">Не вдалося відкрити розмову: '+esc(e.message)+'</div>'})}
function newChat(){if(S.busy){side(false);flash('Спершу дочекайтеся відповіді або натисніть «Зупинити»');return}clearTimeout(S.poll);setWatch(null);S.id=null;history.replaceState(null,'',Q('/ai'));drawList();hello();side(false);document.getElementById('q').focus()}
function del(id){S.undo=id;fetch(Q('/api/ai/delete'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id})}).then(r=>r.json()).then(()=>{if(id===S.id&&!S.busy){S.id=null;history.replaceState(null,'',Q('/ai'));hello()}loadList();clearTimeout(S.ut);S.ut=setTimeout(()=>{S.undo=null;drawList()},12000)})}
function undo(){const id=S.undo;S.undo=null;fetch(Q('/api/ai/restore'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id})}).then(r=>r.json()).then(()=>loadList())}
function bottom(force){const l=document.getElementById('log');if(force||l.scrollHeight-l.scrollTop-l.clientHeight<160)l.scrollTop=l.scrollHeight}
function grow(){const q=document.getElementById('q');q.style.height='auto';q.style.height=Math.min(220,q.scrollHeight+2)+'px'}
function setBusy(b){S.busy=b;const s=document.getElementById('send');s.classList.toggle('stop',b);s.textContent=b?'Зупинити':'Надіслати';s.disabled=false}
function stop(){if(!(S.busy||S.watch)||S.stopping)return;S.stopping=true;const s=document.getElementById('send');s.textContent='Зупиняю…';s.disabled=true;
  if(S.watch&&!S.busy){fetch(Q('/api/ai/stop'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:S.watch})}).catch(()=>{});return}
  if(S.id)fetch(Q('/api/ai/stop'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:S.id})}).catch(()=>{});else if(S.ctrl)S.ctrl.abort()}
function retry(btn,text,kept){const q=document.getElementById('q');q.value=text;grow();const a=btn.closest('.a');if(kept)btn.closest('.err').remove();else{const u=a.previousElementSibling;if(u&&u.classList.contains('u'))u.remove();a.remove()}send()}
async function send(){
  const q=document.getElementById('q');const text=q.value.trim();if(!text||S.busy)return;
  if(S.watch){const p=document.getElementById('pend');if(p)p.textContent='Спершу дочекайтеся цієї відповіді або натисніть «Зупинити»';return}
  clearTimeout(S.poll);
  const inner=document.getElementById('inner');const wasNew=!S.id;if(wasNew)inner.innerHTML='';
  inner.insertAdjacentHTML('beforeend',bubbleU(text));q.value='';grow();
  const box=document.createElement('div');box.className='a';box.innerHTML='<div class="tw0"></div><div class="md"></div><div class="think">Думаю</div>';inner.appendChild(box);bottom(true);
  const tw=box.querySelector('.tw0'),mdv=box.querySelector('.md'),th=box.querySelector('.think');let txt='',raf=0,tools=[],stepAt=0,toolsAt=0,phase='Думаю',t0=Date.now(),fin=false,taken=false;
  const tick=()=>{th.textContent=phase+' · '+Math.round((Date.now()-t0)/1000)+' с'};const timer=setInterval(tick,1000);tick();
  const drawTools=()=>{tw.innerHTML=toolsHTML(tools,true)};
  const draw=()=>{raf=0;mdv.innerHTML=md(txt);bottom()};
  const showTh=p=>{phase=p;th.style.display='';tick();bottom()};
  S.stopping=false;S.ctrl=new AbortController();setBusy(true);
  const fail=(msg,kept)=>{th.remove();const again=kept?'Продовжуй з того місця, де зупинився.':text;
    if(!kept&&!q.value.trim()){q.value=text;grow()}
    box.insertAdjacentHTML('beforeend','<div class="err">'+esc(msg)+'<br><button>'+(kept?'Продовжити':'Спробувати ще раз')+'</button></div>');
    box.querySelector('.err button').onclick=function(){retry(this,again,kept)};bottom()};
  try{
    const res=await fetch(Q('/api/ai/chat'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:S.id,text}),signal:S.ctrl.signal});
    if(res.status===401||res.status===403)throw new Error('Потрібен ключ команди — відкрийте сторінку за посиланням із ключем.');
    if(!res.ok||!res.body)throw new Error('Сервер відповів '+res.status);
    const rd=res.body.getReader(),dec=new TextDecoder();let buf='';
    for(;;){const {value,done}=await rd.read();if(done)break;buf+=dec.decode(value,{stream:true});let k;
      while((k=buf.indexOf('\n\n'))>=0){const chunk=buf.slice(0,k);buf=buf.slice(k+2);let ev='message',data='';
        chunk.split('\n').forEach(l=>{if(l.startsWith('event: '))ev=l.slice(7);else if(l.startsWith('data: '))data+=l.slice(6)});if(!data)continue;const d=JSON.parse(data);
        if(ev==='meta'){if(!S.id){S.id=d.id;history.replaceState(null,'',Q('/ai','chat='+d.id));loadList()}}
        else if(ev==='step'){stepAt=txt.length;toolsAt=tools.length;if(d.n>1)showTh('Думаю')}
        else if(ev==='note'){tools.push({k:'note',l:d.t});drawTools();showTh('Думаю')}
        else if(ev==='reset'){txt=txt.slice(0,stepAt);tools=tools.slice(0,toolsAt);drawTools();draw();showTh('Думаю')}
        else if(ev==='interim'){txt=txt.slice(0,stepAt).replace(/\s+$/,'');tools.push({k:'note',l:d.t});drawTools();draw();showTh('Думаю')}
        else if(ev==='tool'){tools.push({k:'tool',l:d.label,p:d.p});drawTools();showTh(d.label)}
        else if(ev==='text'){txt+=d.t;th.style.display='none';if(!raf)raf=requestAnimationFrame(draw)}
        else if(ev==='done'){fin=true;th.remove();draw();tw.innerHTML=toolsHTML(tools,false);box.insertAdjacentHTML('beforeend',metaHTML({sources:d.sources,at:d.at,usd:d.usd,models:d.models}))}
        else if(ev==='error'&&d.busy){fin=true;taken=true;const u=box.previousElementSibling;if(u&&u.classList.contains('u'))u.remove();box.remove();q.value=text;grow()}
        else if(ev==='error'){fin=true;if(wasNew&&!d.chat){S.id=null;history.replaceState(null,'',Q('/ai'))}fail(d.message,d.kept)}
      }}
    if(!fin)throw new Error('відповідь обірвалася');
  }catch(e){
    if(e.name==='AbortError'){th.remove();box.insertAdjacentHTML('beforeend','<div class="meta">Зупинено.</div>');q.value=text;grow()}
    else if(S.id&&!/ключ/.test(e.message)){th.textContent='Зв’язок перервався — перевіряю, чи відповідь іде на сервері…';const id=S.id;clearInterval(timer);S.ctrl=null;S.stopping=false;setBusy(false);loadList();
      setTimeout(()=>{if(S.id===id&&!S.busy)openChat(id)},2000);return}
    else fail('Зв’язок перервався: '+e.message,false)}
  clearInterval(timer);S.ctrl=null;S.stopping=false;setBusy(false);loadList();
  if(taken&&S.id)openChat(S.id);   // the chat is answering elsewhere: follow that answer, the question waits in the box
}
const q=document.getElementById('q');q.addEventListener('input',grow);q.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send()}});
document.addEventListener('keydown',e=>{if(e.key==='Escape')side(false)});if(matchMedia('(max-width:820px)').matches)q.placeholder='Ваше запитання…';
loadList().then(()=>{if(S.id)openChat(S.id);else hello()});
</script></body></html>"""
