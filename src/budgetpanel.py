#!/usr/bin/env python3
"""«Бюджет і стратегія» — a page of the editor service (24.12.2026, the client: «нужно сделать отдельный раздел на marketing.obiimy.world
для планирования маркетингового бюджета и стратегии на ближайшие полгода. нужны механизмы обязательные для учета цифр и бюджета»).

The half-year January–June 2027: a limit and a reserve, a plan by budget line (стаття) grouped by marketing direction (SMM, corporate, B2B…) and month with a result measure and a monthly
target for every line, the expense journal, results, the strategy (goals, focus, occasions as campaigns, tests) and the monthly close.
The rules are enforced here, on the server, not only in the page — a request that breaks one is refused with the reason:
  1. the half-year limit cannot be passed: an expense that would go over it is not taken; the limit changes first;
  2. the reserve (a share of the limit) stays out of the plan; a line's month plan cannot go below what is already spent there;
  3. a plan is approved only when every line with money has an owner, a result measure and a target in every month it spends,
     a goal has a target and the main task of the half-year is written down; the approved plan is kept as a numbered baseline;
  4. the owner's actions — approving, returning to draft, the limit and the rules, the margin and variable costs, reopening a
     closed month, confirming a refund, lowering a paid expense or moving it to another line or month, deleting a goal of an
     approved plan — need the owner's PIN (the team key is shared, a typed name proves nothing); until she sets her own, the
     temporary TEMP_PIN works (the client's choice, 24.12.2026) and the page reminds of it; 4–12 digits, stored as a hash, never
     kept by the page; failures are journalled and counted on disk;
  5. every expense has a date, a line, a contractor and a sum; a paid one — a document (invoice, act or a link) and a date that is
     not in the future; a currency is converted at the NBU rate of the date, taken here — another rate needs a reason;
  6. going over a line's month plan by more than the allowed share, spending where the plan is zero, a document already entered
     for the same contractor — only with a reason; a reason covers that expense only as it was: a bigger sum asks again;
  7. expenses are never deleted: a planned one is cancelled with a reason; a paid one is never cancelled nor turned back into a
     planned one — money that came back is a refund with its own document, counted only once the owner confirms it arrived;
     a paid expense changes only with a reason; marking a planned one paid with another sum past the tolerance — with a reason;
  8. a month is closed when it is over, the plan is approved, KeyCRM has data past the month's end, every expense in it is paid or
     cancelled, every own measure has its fact and the month's conclusion is written; the close freezes the plan, the spend and the
     KeyCRM figures of the month; a closed month does not change; reopening keeps the earlier close in the history;
  9. every change is appended to the journal (who, when, what, every field before → after, why) before the state is written;
     the journal is never rewritten and the state before each change is kept (gzip, never deleted); a broken state file stops
     the page instead of being replaced by an empty one.
Concurrent edits: every write names the version it was made on; a stale one is refused (409) and the page reloads.

The repo is public, so no figure lives in git: data/budget/ on the volume — budget.json (state), log.jsonl (journal), versions/
(states before changes), owner.json (the PIN hash), pin-fails.json (failed PIN attempts), rates.json (NBU rates). Sales come from the KeyCRM cache of «Клієнти»
(data/horoshop/keycrm-customers.json, refreshed daily by src/customerspanel.py): orders, revenue and new customers by sales
direction (groups of KeyCRM sources) and month, and revenue by day for the occasions; dollar sources at the NBU rate of the month.
Mounted by src/deck-editor.py behind the team key: GET /budget, GET /api/budget, GET /api/budget/rate, POST /api/budget."""
import calendar, datetime, gzip, hashlib, hmac, json, os, pathlib, re, secrets, sys, threading, time, urllib.request, uuid
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
DIR = pathlib.Path(os.environ.get("BUDGET_DIR") or ROOT / "data" / "budget")   # BUDGET_DIR: a local demo copy for screenshots
STATE, LOG, VERS, RATES, OWNER = DIR / "budget.json", DIR / "log.jsonl", DIR / "versions", DIR / "rates.json", DIR / "owner.json"
KYIV = ZoneInfo("Europe/Kyiv")
_lock = threading.RLock()

START, MONTHS = "2027-01", 6
MON = ["січень", "лютий", "березень", "квітень", "травень", "червень", "липень", "серпень", "вересень", "жовтень", "листопад", "грудень"]
MON_GEN = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]

# Sales directions: groups of KeyCRM sources (ids from GET /order/source, 22.12.2026)
DIRECTIONS = [
    ("site", "Сайт obiimy.world", (6, 1)),
    ("shopify", "Shopify (США)", (17, 18)),
    ("etsy", "Etsy", (10,)),
    ("social", "Instagram і Facebook (директ)", (2,)),
    ("offline", "Шоу-рум, події, виставки", (16, 12, 4)),
    ("partners", "Партнери: продажі з полиці", (9,)),
    ("corp", "Корпоративні", (11,)),
    ("friends", "Знайомі / клуб", (3,)),
    ("calls", "Вхідні дзвінки", (19,)),
    ("edem", "Лендинг Трипілля", (20,)),
]
DIR_IDS = {d for d, _, _ in DIRECTIONS}
DIR_NAME = {d: n for d, n, _ in DIRECTIONS}
SRC_DIR = {s: d for d, _, ss in DIRECTIONS for s in ss}
GIVEAWAY = 8
NOT_COUNTED = [("ПАРТНЕРИ", "передача товару на реалізацію, не продаж"), ("Etsy_!", "дублює замовлення ETSY_NEW у гривнях"),
               ("Розіграші (затрати)", "товар віддано, не продано — показано окремо як витрату товаром")]
NOT_SALE = {11, 13, 14, 15, 16, 17, 18, 19, 20}   # «Повертається» and every status of the cancelled group (incl. «Повернення», «Задвоєні дані»)
USD_SOURCES = {10, 17, 18}
AUTO = {"orders": ("Замовлення", "шт."), "revenue": ("Виручка", "грн"), "new": ("Нові клієнти", "осіб")}
GOAL_METRICS = {"revenue": ("Виручка", "грн", True), "orders": ("Замовлення", "шт.", True), "new": ("Нові клієнти", "осіб", True),
                "drr": ("Частка рекламних витрат (ДРР)", "%", False), "cac": ("Вартість нового клієнта", "грн", False), "manual": ("Свій показник", "", True)}

# Marketing directions the budget is planned by (the client, 24.12.2026: «план включал статьи расходов на разные направления — смм,
# корпоративные и б2б и т.д.»); every line belongs to one. A sales direction (above) is separate: it is what KeyCRM measures.
GROUPS = [("smm", "SMM і соцмережі"), ("ads", "Реклама сайту й лендингів"), ("us", "США: Shopify й Etsy"), ("corp", "Корпоративні клієнти"),
          ("b2b", "B2B: партнери й магазини"), ("pr", "PR, медіа й колаборації"), ("offline", "Офлайн: шоу-рум і події"),
          ("crm", "CRM: розсилки й повторні покупки"), ("brand", "Бренд і контент"), ("other", "Сервіси та інше")]
GROUP_IDS = [g for g, _ in GROUPS]
GROUP_NAME = dict(GROUPS)
# A starting list of budget lines — names only, no money; every line is renamed, re-linked, moved or deleted on the page
CHANNELS = [("smm", "Ведення соцмереж: SMM-менеджер, контент-план", "social", "smm"), ("smm-content", "Контент для соцмереж: Reels, фото, сторіс", "social", "smm"),
            ("smm-promo", "Просування в соцмережах: охоплення, підписники", "social", "smm"), ("influence", "Блогери й інфлюенсери", "", "smm"),
            ("giveaway", "Розіграші й подарунки", "", "smm"),
            ("meta-ua", "Meta Ads: Україна", "site", "ads"), ("google", "Google Ads", "site", "ads"), ("edem-ads", "Реклама лендингу Трипілля", "edem", "ads"),
            ("meta-us", "Meta Ads: США", "shopify", "us"), ("etsy-ads", "Etsy Ads", "etsy", "us"),
            ("corp-offer", "Корпоративні: каталог і комерційні пропозиції", "corp", "corp"), ("corp-samples", "Корпоративні: зразки й подарунки для клієнтів", "corp", "corp"),
            ("corp-leads", "Корпоративні: пошук нових клієнтів", "corp", "corp"),
            ("b2b", "B2B: зразки й каталоги для партнерів", "partners", "b2b"), ("b2b-pos", "B2B: матеріали для полиці партнера", "partners", "b2b"),
            ("b2b-leads", "B2B: пошук нових партнерів", "partners", "b2b"),
            ("pr", "PR і публікації в медіа", "", "pr"), ("collab", "Колаборації й спецпроєкти", "", "pr"),
            ("events", "Події й виставки", "offline", "offline"), ("showroom", "Шоу-рум: оформлення й заходи", "offline", "offline"),
            ("crm", "Розсилки: email, SMS", "site", "crm"),
            ("content", "Зйомки колекцій, відео, дизайн", "", "brand"),
            ("tools", "Сервіси й підписки", "", "other")]
CH_GROUP = {i: g for i, _, _, g in CHANNELS}
DIR_GROUP = {"social": "smm", "site": "ads", "edem": "ads", "shopify": "us", "etsy": "us", "corp": "corp", "partners": "b2b", "offline": "offline"}
# Occasions of January–June 2027 and the same occasion a year earlier — public dates (Easters: dateutil.easter; Mother's Day — 2nd
# Sunday of May, Vyshyvanka Day — 3rd Thursday of May, Father's Day — 3rd Sunday of June, in Ukraine and in the US)
CALENDAR = [("2027-02-14", "День закоханих", "Україна, США", "2026-02-14"), ("2027-03-08", "8 березня", "Україна", "2026-03-08"),
            ("2027-03-28", "Великдень (західний)", "США", "2026-04-05"), ("2027-05-02", "Великдень", "Україна", "2026-04-12"),
            ("2027-05-09", "День матері", "Україна, США", "2026-05-10"), ("2027-05-20", "День вишиванки", "Україна", "2026-05-21"),
            ("2027-06-20", "День батька", "Україна, США", "2026-06-21")]
GOALS = [("Виручка сайту obiimy.world", "revenue", "site"), ("Нові клієнти: усі напрями", "new", ""), ("Виручка Shopify (США)", "revenue", "shopify"),
         ("ДРР сайту", "drr", "site")]
STRATEGY = [("goal", "Головна задача півроку"), ("audience", "Кого залучаємо"), ("offer", "Що продаємо у фокусі"), ("grow", "Що посилюємо"),
            ("test", "Що тестуємо"), ("stop", "Що зупиняємо"), ("risks", "Ризики й обмеження")]
STRAT_NAME = dict(STRATEGY)
STATUS_NAME = {"plan": "заплановано", "paid": "оплачено", "cancelled": "скасовано", "pending": "чекає підтвердження"}
TEST_STATUS = {"plan": "заплановано", "run": "триває", "scale": "масштабуємо", "stop": "зупинено"}
OWNER_OPS = {"approve", "revoke", "settings", "reopen", "owner_pin", "refund_confirm"}
TEMP_PIN = "0000"   # the client, 24.12.2026: «пин пока 0000 должен быть» — the PIN until the owner sets her own on the page; then it stops working


class Problem(Exception):
    def __init__(self, msg, status=400, **extra): super().__init__(msg); self.status = status; self.extra = extra


def now():   # BUDGET_TODAY=YYYY-MM-DD only for the local demo with invented figures (screenshots for the reviewers)
    t = os.environ.get("BUDGET_TODAY")
    return datetime.datetime.fromisoformat(t + " 11:00").replace(tzinfo=KYIV) if t else datetime.datetime.now(KYIV)
def iso(): return now().strftime("%Y-%m-%d %H:%M")
def today(): return now().strftime("%Y-%m-%d")
def months(st=None):
    s = (st or {}).get("settings", {}).get("start", START); y, m = int(s[:4]), int(s[5:7])
    return ["%04d-%02d" % (y + (m - 1 + i) // 12, (m - 1 + i) % 12 + 1) for i in range((st or {}).get("settings", {}).get("months", MONTHS))]
def shift(m, k): y, mm = int(m[:4]), int(m[5:7]) - 1 + k; return "%04d-%02d" % (y + mm // 12, mm % 12 + 1)
def mname(m): return MON[int(m[5:7]) - 1]
def fmt(v): return "{:,.0f}".format(round(v or 0)).replace(",", " ")
def fv(v): return "порожньо" if v in (None, "", [], {}) else (fmt(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v))
def new_id(): return uuid.uuid4().hex[:10]


def _read(path, default):
    try: return json.loads(path.read_text(encoding="utf-8"))
    except Exception: return default


def _write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8"); tmp.replace(path)


def default_state():   # stable ids: until the first change the state is not on disk and is built anew on every request
    return dict(version=0, created=iso(), updated=None, approved=None, baseline=None, approvals=[], closed={}, closed_history=[],
                settings=dict(start=START, months=MONTHS, cap=0, reserve_pct=10, tolerance_pct=10, close_day=5, margin_pct=None, var_pct=None),
                channels=[dict(id=i, name=n, dir=d, group=g, owner="", kpi=dict(auto="", name="", unit=""), plan={}, target={}, fact={}, note="") for i, n, d, g in CHANNELS],
                expenses=[], goals=[dict(id=f"goal-{i + 1}", name=n, metric=k, dir=d, target=None, unit="", fact=None, owner="") for i, (n, k, d) in enumerate(GOALS)],
                tests=[], calendar=[dict(id=f"ev-{d}", date=d, name=n, market=mk, plan="", owner="", prep="", budget=None, ly_date=ly, outcome="") for d, n, mk, ly in CALENDAR],
                strategy={k: "" for k, _ in STRATEGY})


def load():
    if STATE.exists():
        try: st = json.loads(STATE.read_text(encoding="utf-8"))
        except Exception as e:
            sys.stderr.write(f"budget state unreadable: {e}\n")
            raise Problem("Файл бюджету на сервері не читається. Нічого не змінено; відновіть його з останньої копії в data/budget/versions (див. README).", 500)
    else: st = default_state()
    d = default_state()
    for k, v in d.items(): st.setdefault(k, v)
    for k, v in d["settings"].items(): st["settings"].setdefault(k, v)
    for ev in st["calendar"]:
        for k in ("budget", "ly_date", "outcome"): ev.setdefault(k, None if k == "budget" else "")
    for c in st["channels"]:   # a state from before the directions of the budget (24.12.2026)
        if c.get("group") not in GROUP_NAME: c["group"] = CH_GROUP.get(c["id"]) or DIR_GROUP.get(c.get("dir")) or "other"
    return st


# ----- numbers -----------------------------------------------------------------------------------------------------------------

def _num(v, lo=0.0, hi=1e10, name="Число", allow_none=False):
    if v is None or (isinstance(v, str) and not v.strip()):
        if allow_none: return None
        raise Problem(f"Поле «{name}» не заповнене.")
    try: x = float(str(v).replace("\u00a0", "").replace("\u202f", "").replace(" ", "").replace(",", "."))
    except ValueError: raise Problem(f"Поле «{name}»: потрібне число.")
    if not lo <= x <= hi: raise Problem(f"Поле «{name}»: значення поза межами ({fmt(lo)}–{fmt(hi)}).")
    return x


def _txt(v, n, name, need=False, min_len=0):
    s = re.sub(r"\s+", " ", str(v or "")).strip() if n <= 300 else str(v or "").strip()
    if need and len(s) < max(1, min_len): raise Problem(f"Поле «{name}» не заповнене." if not s else f"Поле «{name}»: замало тексту.")
    if len(s) > n: raise Problem(f"Поле «{name}»: задовге (до {n} знаків).")
    return s


def _date(v, name="Дата"):
    s = str(v or "").strip()
    try: datetime.date.fromisoformat(s)
    except ValueError: raise Problem(f"Поле «{name}»: потрібна дата.")
    return s


def need_reason(reason, msg):
    if len((reason or "").strip()) < 10: raise Problem(msg, 422, need="reason")


def ch_by(st, cid):
    for c in st["channels"]:
        if c["id"] == cid: return c
    raise Problem("Такої статті немає — оновіть сторінку.")


def plan_total(st): return sum(v for c in st["channels"] for v in c["plan"].values())
def free_cap(s): return s["cap"] * (1 - s["reserve_pct"] / 100)


def spent(st, ch=None, m=None, skip=None, statuses=("paid", "plan")):
    """Net spend: expenses minus refunds (a refund is a paid record with a negative sum)."""
    return sum(e["uah"] for e in st["expenses"] if e["status"] in statuses and e["id"] != skip and (ch is None or e["ch"] == ch) and (m is None or e["m"] == m))


def diff(old, new, fields):
    out = []
    for k, label in fields:
        a, b = (old or {}).get(k), new.get(k)
        if a != b and not (a in (None, "") and b in (None, "")): out.append(f"{label}: {fv(a)} → {fv(b)}")
    return out


# ----- the owner's PIN -------------------------------------------------------------------------------------------------------------

FAILS = DIR / "pin-fails.json"
_ctx = {"pin": "", "author": "", "version": 0}   # the request apply() is running (it holds _lock), for the operations that ask the PIN only sometimes
OP_WHAT = {"approve": "затвердити план", "revoke": "повернути план у чернетку", "settings": "змінити ліміт і правила", "reopen": "відкрити закритий місяць",
           "owner_pin": "змінити PIN", "refund_confirm": "підтвердити повернення", "expense_fix": "зменшити оплачену витрату або перенести її в іншу статтю чи місяць",
           "goal_delete": "видалити ціль затвердженого плану", "goal_measure": "змінити показник чи напрям цілі затвердженого плану",
           "channel_measure": "змінити показник чи напрям статті затвердженого плану"}
def pin_set(): return OWNER.exists()


def _hash(pin, salt): return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()


def check_pin(op, pin):
    """The owner's actions need her PIN. Until she sets her own, the temporary TEMP_PIN works and the page shows a reminder.
    Failed attempts go to the journal and to a file on the volume (5 in a row → 15 minutes' pause, also after a restart)."""
    what = OP_WHAT.get(op, "ця дія")
    if not pin: raise Problem(f"Дія власниці — {what}: потрібен її PIN." + (" Спершу поточний PIN." if op == "owner_pin" else ""), 422, need="pin")
    f = _read(FAILS, {"n": 0, "until": 0})
    if time.time() < f.get("until", 0): raise Problem(f"Забагато невдалих спроб PIN. Спробуйте за {int((f['until'] - time.time()) // 60) + 1} хв.", 429)
    o = _read(OWNER, {}); pin = str(pin)
    ok = hmac.compare_digest(_hash(pin, o.get("salt", "00")), o["hash"]) if o.get("hash") else hmac.compare_digest(pin.encode("utf-8"), TEMP_PIN.encode("utf-8"))
    if not ok:
        n = f.get("n", 0) + 1; _write(FAILS, dict(n=0, until=time.time() + 900) if n >= 5 else dict(n=n, until=0))
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(at=iso(), by=_ctx["author"], op="pin_fail", what=f"Невірний PIN власниці (спроба: {what})", changes=[], reason="", v=_ctx["version"]), ensure_ascii=False) + "\n")
        raise Problem("Невірний PIN власниці." + (" Наступні 15 хвилин PIN не приймається." if n >= 5 else ""), 422, need="pin", wrong=True)
    if f.get("n"): _write(FAILS, {"n": 0, "until": 0})


def op_owner_pin(st, d, reason, author):
    new = str(d.get("new") or "")
    if not re.fullmatch(r"\d{4,12}", new): raise Problem("PIN — від 4 до 12 цифр.")
    first = not pin_set()
    if first and new == TEMP_PIN: raise Problem("Це і є тимчасовий PIN — задайте свій.")
    salt = secrets.token_hex(16)
    _write(OWNER, dict(salt=salt, hash=_hash(new, salt), at=iso(), by=author))
    return "PIN власниці задано замість тимчасового" if first else "PIN власниці змінено"


# ----- the operations ------------------------------------------------------------------------------------------------------------

LBL = dict(cap="ліміт", reserve_pct="резерв, %", tolerance_pct="допустиме перевищення статті, %", close_day="закрити місяць до числа", margin_pct="валова маржа, %",
           var_pct="змінні витрати замовлення, % виручки")


def op_settings(st, d, reason, author):
    s = st["settings"]; new = dict(s)
    new["cap"] = round(_num(d.get("cap", s["cap"]), 0, 1e10, "Ліміт на півроку"))
    new["reserve_pct"] = round(_num(d.get("reserve_pct", s["reserve_pct"]), 0, 50, "Резерв"), 1)
    new["tolerance_pct"] = round(_num(d.get("tolerance_pct", s["tolerance_pct"]), 0, 50, "Допустиме перевищення"), 1)
    new["close_day"] = int(_num(d.get("close_day", s["close_day"]), 1, 20, "Закрити місяць до числа"))
    m = _num(d.get("margin_pct", s.get("margin_pct")), 1, 95, "Валова маржа", allow_none=True); new["margin_pct"] = None if m is None else round(m, 1)
    v = _num(d.get("var_pct", s.get("var_pct")), 0, 90, "Змінні витрати замовлення", allow_none=True); new["var_pct"] = None if v is None else round(v, 1)
    if v is not None and (m is None or v >= m): raise Problem("Змінні витрати замовлення (доставка, комісії, пакування, повернення) мають бути меншими за валову маржу — спершу задайте маржу.")
    ch = [k for k in LBL if new[k] != s.get(k)]
    if not ch: raise Problem("Нічого не змінилося.")
    if st["approved"]: need_reason(reason, "План затверджено: ліміт і правила змінюються з поясненням — воно піде в журнал.")
    pt = plan_total(st)
    if pt > free_cap(new) + 0.5:
        raise Problem(f"У плані вже {fmt(pt)} грн, а без резерву ліміт дає {fmt(free_cap(new))} грн. Спершу зменште план або резерв.")
    if spent(st) > new["cap"] + 0.5: raise Problem(f"Уже внесено витрат на {fmt(spent(st))} грн — ліміт не може бути меншим.")
    old = dict(s); s.update(new)
    return "Ліміт і правила", [f"{LBL[k]}: {fv(old.get(k))} → {fv(new[k])}" for k in ch]


def op_channel(st, d, reason, author):
    name = _txt(d.get("name"), 80, "Назва статті", need=True, min_len=2)
    dr = d.get("dir") or ""
    if dr and dr not in DIR_IDS: raise Problem("Невідомий напрям продажів.")
    owner = _txt(d.get("owner"), 60, "Відповідальний")
    auto = d.get("kpi_auto") or ""
    if auto and auto not in AUTO: raise Problem("Невідомий показник.")
    if auto and not dr: raise Problem("Показник із KeyCRM рахується за напрямом продажів — оберіть напрям або свій показник.")
    kname = AUTO[auto][0] if auto else _txt(d.get("kpi_name"), 60, "Показник результату")
    kunit = AUTO[auto][1] if auto else _txt(d.get("kpi_unit"), 20, "Одиниця")
    note = _txt(d.get("note"), 300, "Нотатка")
    grp = d.get("group") or ""
    if grp not in GROUP_NAME: raise Problem("Оберіть напрям бюджету, до якого належить стаття.")
    for c in st["channels"]:
        if c["name"].lower() == name.lower() and c["id"] != d.get("id"): raise Problem("Стаття з такою назвою вже є.")
    rec = dict(name=name, group=grp, dir=dr, owner=owner, note=note, kpi=dict(auto=auto, name=kname, unit=kunit))
    F = [("name", "назва"), ("group_name", "напрям бюджету"), ("dir_name", "напрям продажів"), ("owner", "відповідальний"), ("kpi_name", "показник"), ("note", "нотатка")]
    if d.get("id"):
        c = ch_by(st, d["id"]); was = (c["dir"], c["kpi"]["auto"], c["kpi"]["name"])
        if st["approved"] and c.get("group") != grp and sum(c["plan"].values()) > 0:
            need_reason(reason, "План затверджено: стаття з бюджетом переходить в інший напрям лише з поясненням — зміняться підсумки напрямів.")
        if st["approved"] and was != (dr, auto, kname) and sum(c["plan"].values()) > 0:
            check_pin("channel_measure", _ctx["pin"])   # e.g. a KeyCRM measure → an own one with hand-typed facts
            need_reason(reason, "План затверджено: напрям і показник статті з бюджетом змінюються з поясненням.")
        ch = diff(dict(c, kpi_name=c["kpi"]["name"], group_name=GROUP_NAME.get(c.get("group"), ""), dir_name=DIR_NAME.get(c["dir"], "")),
                  dict(rec, kpi_name=kname, group_name=GROUP_NAME[grp], dir_name=DIR_NAME.get(dr, "")), F)
        if was[1:] != (auto, kname):   # another measure: the old targets and facts mean nothing — except in closed months, which stay as closed
            for part in ("target", "fact"): c[part] = {m: v for m, v in c[part].items() if m in st["closed"]}
        c.update(rec)
        if not ch: raise Problem("Нічого не змінилося.")
        return f"Стаття «{name}»", ch
    st["channels"].append(dict(id=new_id(), plan={}, target={}, fact={}, **rec))
    return f"Нова стаття «{name}» ({GROUP_NAME[grp]})", []


def op_channel_delete(st, d, reason, author):
    c = ch_by(st, d.get("id"))
    if sum(c["plan"].values()) > 0 or any(e["ch"] == c["id"] for e in st["expenses"]) or any(c["id"] in (a.get("plan") or {}) for a in st["approvals"]):
        raise Problem("У статті є план, витрати або вона була в затвердженому плані — її не можна видалити. Обнуліть план; стаття лишиться в історії.")
    if any(t.get("ch") == c["id"] for t in st["tests"]): raise Problem("Стаття прив’язана до тесту — спершу змініть тест.")
    st["channels"].remove(c)
    return f"Видалено статтю «{c['name']}»", []


def op_plan(st, d, reason, author):
    ms = months(st); changes = []; closed = st["closed"]; edits = []
    for part, label in (("plan", "план"), ("target", "ціль")):
        for cid, row in (d.get(part) or {}).items():
            c = ch_by(st, cid)
            for m, v in (row or {}).items():
                if m not in ms: raise Problem("Місяць поза періодом.")
                v = _num(v, 0, 1e10, "План" if part == "plan" else "Ціль", allow_none=True)
                if part == "plan": v = round(v or 0)
                elif v is not None: v = round(v, 2) or None          # a zero target is no target
                old = c[part].get(m)
                if ((old or 0) == v) if part == "plan" else (old == v): continue
                if m in closed: raise Problem(f"{mname(m).capitalize()} закрито — план і цілі цього місяця не змінюються.")
                if part == "plan" and v < spent(st, cid, m) - 0.5:
                    raise Problem(f"«{c['name']}», {mname(m)}: уже внесено витрат на {fmt(spent(st, cid, m))} грн — план не може бути меншим.")
                edits.append((c, part, m, v)); changes.append(f"{c['name']}, {mname(m)}: {label} {fv(old)} → {fv(v)}")
    if not edits: raise Problem("Нічого не змінилося.")
    if st["approved"]: need_reason(reason, "План затверджено: зміни вносяться з поясненням — воно піде в журнал.")
    for c, part, m, v in edits:
        if v in (None, 0): c[part].pop(m, None)
        else: c[part][m] = v
    pt = plan_total(st)
    if pt > free_cap(st["settings"]) + 0.5:
        raise Problem(f"План ({fmt(pt)} грн) більший за ліміт без резерву ({fmt(free_cap(st['settings']))} грн) на {fmt(pt - free_cap(st['settings']))} грн.")
    return f"План: змін — {len(changes)}", changes


def approve_problems(st):
    p = []; s = st["settings"]; ms = months(st)
    if s["cap"] <= 0: p.append(dict(text="Задайте ліміт на півроку.", tab="plan"))
    if plan_total(st) <= 0: p.append(dict(text="Розподіліть бюджет за статтями й місяцями.", tab="plan"))
    for c in st["channels"]:
        if sum(c["plan"].values()) <= 0: continue
        if not c["owner"]: p.append(dict(text=f"«{c['name']}»: немає відповідального.", tab="plan", ch=c["id"]))
        if not (c["kpi"]["auto"] or c["kpi"]["name"]): p.append(dict(text=f"«{c['name']}»: немає показника результату.", tab="plan", ch=c["id"])); continue
        miss = [mname(m) for m in ms if c["plan"].get(m, 0) > 0 and not c["target"].get(m)]
        if miss: p.append(dict(text=f"«{c['name']}»: немає цілі за показником на {', '.join(miss)}.", tab="plan", ch=c["id"]))
    if not any(g.get("target") is not None for g in st["goals"]): p.append(dict(text="Задайте ціль хоча б для одного показника півроку.", tab="str"))
    if not st["strategy"].get("goal"): p.append(dict(text="Запишіть головну задачу півроку.", tab="str"))
    return p


def op_approve(st, d, reason, author):
    if st["approved"]: raise Problem("План уже затверджено.")
    p = approve_problems(st)
    if p: raise Problem("План ще не можна затвердити:", 422, checks=p)
    n = sum(1 for a in st["approvals"] if a["kind"] == "approve") + 1
    snap = dict(n=n, by=author, at=iso(), total=plan_total(st), cap=st["settings"]["cap"], plan={c["id"]: dict(c["plan"]) for c in st["channels"] if c["plan"]},
                target={c["id"]: dict(c["target"]) for c in st["channels"] if c["target"]}, goals={g["id"]: g["target"] for g in st["goals"]})
    st["approved"] = snap; st["baseline"] = snap; st["approvals"].append(dict(kind="approve", **snap))
    return f"План затверджено (№{n}): {fmt(snap['total'])} грн з ліміту {fmt(snap['cap'])} грн", []


def op_revoke(st, d, reason, author):
    if not st["approved"]: raise Problem("План і так чернетка.")
    need_reason(reason, "Повернути план у чернетку можна лише з поясненням.")
    st["approvals"].append(dict(kind="revoke", n=st["approved"]["n"], by=author, at=iso(), reason=reason.strip()))
    st["approved"] = None   # the baseline (the last approved plan) stays for comparison
    return f"План №{st['baseline']['n']} повернуто в чернетку", []


EXP_F = [("date", "дата"), ("ch_name", "стаття"), ("item", "що"), ("vendor", "кому"), ("amount", "сума"), ("cur", "валюта"), ("rate", "курс"),
         ("status_name", "статус"), ("doc", "документ"), ("ev_name", "привід"), ("note", "нотатка")]


def _exp_view(st, e):
    if not e: return None
    ev = next((x for x in st["calendar"] if x["id"] == e.get("ev")), None)
    return dict(e, ch_name=next((c["name"] for c in st["channels"] if c["id"] == e["ch"]), e["ch"]), status_name=STATUS_NAME.get(e["status"]), ev_name=ev["name"] if ev else "")


def op_expense(st, d, reason, author):
    old = None
    if d.get("id"):
        old = next((e for e in st["expenses"] if e["id"] == d["id"]), None)
        if not old: raise Problem("Такої витрати немає — оновіть сторінку.")
        if old.get("type") == "refund": raise Problem("Повернення не змінюють — це окремий документ.")
        if old["status"] == "cancelled": raise Problem("Скасовану витрату не змінюють — внесіть нову.")
        if old["m"] in st["closed"]: raise Problem(f"{mname(old['m']).capitalize()} закрито. Щоб змінити витрату, власниця відкриває місяць (з поясненням).")
        if any(x.get("of") == old["id"] and x["status"] != "cancelled" for x in st["expenses"]): raise Problem("За цією витратою вже є повернення — її не змінюють.")
    date = _date(d.get("date"), "Дата оплати"); m = date[:7]; s = st["settings"]; ms = months(st)
    if m not in ms: raise Problem(f"Дата поза періодом планування ({mname(ms[0])}–{mname(ms[-1])} {ms[-1][:4]}).")
    if m in st["closed"]: raise Problem(f"{mname(m).capitalize()} закрито. Щоб внести витрату, власниця відкриває місяць (з поясненням).")
    c = ch_by(st, d.get("ch"))
    item = _txt(d.get("item"), 160, "Що оплачуємо", need=True, min_len=3)
    vendor = _txt(d.get("vendor"), 120, "Кому платимо", need=True, min_len=2)
    amount = round(_num(d.get("amount"), 0.01, 1e10, "Сума"), 2)
    cur = d.get("cur") or "UAH"
    if cur not in ("UAH", "USD", "EUR"): raise Problem("Невідома валюта.")
    status = d.get("status")
    if status not in ("plan", "paid"): raise Problem("Оберіть статус: заплановано чи оплачено.")
    if status == "paid" and date > today(): raise Problem("Оплачена витрата не може мати дату в майбутньому. Якщо платіж ще попереду — статус «заплановано».")
    doc = _txt(d.get("doc"), 200, "Рахунок чи акт")
    if status == "paid" and len(re.findall(r"[0-9A-Za-zА-Яа-яІіЇїЄєҐґ]", doc)) < 2:
        raise Problem("Оплачена витрата потребує номера рахунку чи акта або посилання на документ.")
    ev = d.get("ev") or ""
    if ev and not any(x["id"] == ev for x in st["calendar"]): raise Problem("Такого приводу немає.")
    note = _txt(d.get("note"), 300, "Нотатка")
    flags = []; asks = []
    # the rate: the NBU rate of the date, taken here; another one only with a reason
    if cur == "UAH": rate, rsrc = 1.0, ""
    else:
        nbu = rate_of(cur, date); given = _num(d.get("rate"), 0.01, 1000, "Курс", allow_none=True)
        if nbu and (given is None or abs(given / nbu - 1) <= 0.005): rate, rsrc = nbu, "nbu"
        elif nbu:
            rate, rsrc = round(given, 4), "own"; flags.append("own_rate"); asks.append(f"курс {given:g} замість курсу НБУ {nbu:g} на {date[8:10]}.{date[5:7]}")
        else:
            if given is None: raise Problem("НБУ зараз не відповідає — внесіть курс вручну.")
            rate, rsrc = round(given, 4), "manual"; flags.append("own_rate"); asks.append(f"курс {given:g} внесено вручну — НБУ не відповів")
    uah = round(amount * rate, 2)
    if old and old["status"] == "paid":
        if status != "paid": raise Problem("Оплачену витрату не повертають у «заплановано». Якщо гроші повернули — внесіть повернення з документом.")
        if uah < old["uah"] - 0.5 or c["id"] != old["ch"] or m != old["m"]: check_pin("expense_fix", _ctx["pin"])
        need_reason(reason, "Оплачена витрата змінюється лише з поясненням.")
    cm_plan = c["plan"].get(m, 0); cm = spent(st, c["id"], m, skip=d.get("id")) + uah; lim = cm_plan * (1 + s["tolerance_pct"] / 100)
    if cm_plan <= 0: flags.append("unplanned"); asks.append(f"у статті «{c['name']}» на {mname(m)} немає плану")
    elif cm > lim + 0.5:
        flags.append("over"); asks.append(f"стаття «{c['name']}» виходить за план {MON_GEN[int(m[5:7]) - 1]}: план {fmt(cm_plan)} грн, з цією витратою {fmt(cm)} грн "
                                          f"(+{round((cm / cm_plan - 1) * 100)} %, допустимо {s['tolerance_pct']:g} %)")
    if status == "paid" and any(x["id"] != d.get("id") and x["status"] == "paid" and x.get("type") != "refund" and x["vendor"].lower() == vendor.lower() and x["doc"].lower() == doc.lower() for x in st["expenses"]):
        flags.append("dup_doc"); asks.append(f"документ «{doc}» від «{vendor}» уже внесено в іншій витраті")
    total = spent(st, skip=d.get("id")) + uah
    if total > s["cap"] + 0.5:
        raise Problem(f"Ліміт півроку {fmt(s['cap'])} грн буде перевищено на {fmt(total - s['cap'])} грн. Витрату не внесено: спершу власниця змінює ліміт на вкладці «План».")
    why = (reason or "").strip()
    if asks and not why:   # an earlier reason covers the expense only as it was: same line, month, no bigger sum, no new flag
        if old and old.get("reason") and old["ch"] == c["id"] and old["m"] == m and uah <= old["uah"] + 0.5 and set(flags) <= set(old.get("flags", [])): why = old["reason"]
    if asks: need_reason(why, "Потрібне пояснення: " + "; ".join(asks) + ".")
    rec = dict(id=old["id"] if old else new_id(), type="expense", date=date, m=m, ch=c["id"], item=item, vendor=vendor, amount=amount, cur=cur, rate=rate, rate_src=rsrc, uah=uah,
               status=status, doc=doc, ev=ev, note=note, flags=flags, reason=why if flags else "", by=old["by"] if old else author, at=old["at"] if old else iso(),
               upd=dict(by=author, at=iso()) if old else None, paid_at=(old or {}).get("paid_at") or (iso() if status == "paid" else None))
    if old: st["expenses"][st["expenses"].index(old)] = rec
    else: st["expenses"].append(rec)
    tag = {"unplanned": " — поза планом", "over": " — понад план"}
    t = "".join(tag.get(f, "") for f in flags)
    sm = f"{fmt(amount)} грн" if cur == "UAH" else f"{fmt(amount)} {cur} = {fmt(uah)} грн"
    if old: return f"Витрату змінено: «{item}», {c['name']}, {sm}{t}", diff(_exp_view(st, old), _exp_view(st, rec), EXP_F)
    return f"Нова витрата: «{item}», {c['name']}, {mname(m)}, {sm}, {STATUS_NAME[status]}{t}", []


def op_pay(st, d, reason, author):
    e = next((x for x in st["expenses"] if x["id"] == d.get("id")), None)
    if not e or e["status"] != "plan": raise Problem("Позначити оплату можна лише в запланованої витрати.")
    if e["m"] in st["closed"]: raise Problem(f"{mname(e['m']).capitalize()} закрито — спершу власниця відкриває місяць.")
    # paid on another day → the NBU rate of that day (the page sends it); the month follows the date of payment.
    # The bill often differs from the plan: a sum off by more than the line's tolerance needs a reason, given in the same dialog.
    amount = e["amount"] if d.get("amount") in (None, "") else _num(d.get("amount"), 0.01, 1e9, "Сума оплати")
    tol = st["settings"]["tolerance_pct"]
    if e["amount"] and abs(amount - e["amount"]) / e["amount"] * 100 > tol + 1e-9:
        need_reason(reason, f"Сума оплати {fmt(amount)} відрізняється від запланованої {fmt(e['amount'])} {'грн' if e['cur'] == 'UAH' else e['cur']} більше ніж на {fmt(tol)} % — поясніть.")
    return op_expense(st, dict(e, status="paid", amount=amount, date=d.get("date") or e["date"], doc=d.get("doc") or "", rate=d.get("rate")), reason, author)


def op_expense_cancel(st, d, reason, author):
    e = next((x for x in st["expenses"] if x["id"] == d.get("id")), None)
    if not e: raise Problem("Такої витрати немає — оновіть сторінку.")
    if e["status"] == "cancelled": raise Problem("Витрату вже скасовано.")
    if e["status"] == "paid" or e.get("paid_at"): raise Problem("Оплачену витрату не скасовують: якщо гроші повернули, внесіть повернення з документом.")
    if e["m"] in st["closed"]: raise Problem(f"{mname(e['m']).capitalize()} закрито — спершу власниця відкриває місяць.")
    ref = e.get("type") == "refund"
    need_reason(reason, "Поясніть, чому скасовуєте повернення." if ref else "Витрати не видаляються, а скасовуються. Поясніть, чому скасовуєте.")
    e["status"] = "cancelled"; e["cancel"] = dict(by=author, at=iso(), reason=reason.strip())
    return (f"Скасовано непідтверджене повернення «{e['item']}», {fmt(-e['uah'])} грн" if ref else f"Скасовано заплановану витрату «{e['item']}», {fmt(e['uah'])} грн"), []


def op_refund(st, d, reason, author):
    e = next((x for x in st["expenses"] if x["id"] == d.get("id")), None)
    if not e or e["status"] != "paid" or e.get("type") == "refund": raise Problem("Повернення вноситься лише за оплаченою витратою.")
    date = _date(d.get("date"), "Дата повернення")
    if date[:7] not in months(st): raise Problem("Дата поза періодом планування.")
    if date > today(): raise Problem("Дата повернення не може бути в майбутньому.")
    if date < e["date"]: raise Problem("Повернення не може бути раніше за оплату.")
    m = e["m"] if e["m"] not in st["closed"] else date[:7]   # back into the month of the payment while it is open, so a refund does not free another month's plan
    if m in st["closed"]: raise Problem(f"{mname(m).capitalize()} закрито — спершу власниця відкриває місяць.")
    back = sum(-x["uah"] for x in st["expenses"] if x.get("of") == e["id"] and x["status"] != "cancelled")
    amount = round(_num(d.get("amount"), 0.01, e["uah"] - back, "Сума повернення, грн"), 2)
    doc = _txt(d.get("doc"), 200, "Документ повернення")
    if len(re.findall(r"[0-9A-Za-zА-Яа-яІіЇїЄєҐґ]", doc)) < 2: raise Problem("Повернення вноситься з документом: виписка, акт, номер платежу.")
    need_reason(reason, "Поясніть, чому повернули гроші.")
    rid = new_id()
    st["expenses"].append(dict(id=rid, type="refund", of=e["id"], date=date, m=m, ch=e["ch"], item="Повернення: " + e["item"], vendor=e["vendor"], amount=-amount, cur="UAH",
                               rate=1.0, rate_src="", uah=-amount, status="pending", doc=doc, ev=e.get("ev") or "", note="", flags=[], reason=reason.strip(), by=author, at=iso(), upd=None, paid_at=None))
    e.setdefault("refunds", []).append(rid)
    return f"Повернення {fmt(amount)} грн за «{e['item']}» ({e['vendor']}) — чекає підтвердження власниці", []


def op_refund_confirm(st, d, reason, author):
    r = next((x for x in st["expenses"] if x["id"] == d.get("id")), None)
    if not r or r.get("type") != "refund" or r["status"] != "pending": raise Problem("Підтвердити можна лише повернення, що чекає підтвердження.")
    if r["m"] in st["closed"]: raise Problem(f"{mname(r['m']).capitalize()} закрито — спершу власниця відкриває місяць.")
    r["status"] = "paid"; r["paid_at"] = iso(); r["confirmed"] = dict(by=author, at=iso())
    return f"Підтверджено повернення {fmt(-r['uah'])} грн за «{r['item'][len('Повернення: '):]}» ({r['vendor']}) — гроші надійшли", []


def op_result(st, d, reason, author):
    c = ch_by(st, d.get("ch")); m = d.get("m")
    if m not in months(st): raise Problem("Місяць поза періодом.")
    if c["kpi"]["auto"]: raise Problem("Цей показник рахується з KeyCRM автоматично.")
    if not c["kpi"]["name"]: raise Problem("У статті немає показника — задайте його на вкладці «План».")
    if m > now().strftime("%Y-%m"): raise Problem("Факт за майбутній місяць не вноситься.")
    if m in st["closed"]: raise Problem(f"{mname(m).capitalize()} закрито — факт не змінюється.")
    v = _num(d.get("v"), 0, 1e12, c["kpi"]["name"], allow_none=True); old = c["fact"].get(m)
    if v is None: c["fact"].pop(m, None)
    else: c["fact"][m] = round(v, 2)
    if old == c["fact"].get(m): raise Problem("Нічого не змінилося.")
    return f"Результат «{c['name']}», {mname(m)}", [f"{c['kpi']['name'].lower()}: {fv(old)} → {fv(c['fact'].get(m))}"]


GOAL_F = [("name", "назва"), ("metric", "показник"), ("dir", "напрям"), ("target", "ціль"), ("unit", "одиниця"), ("fact", "факт"), ("owner", "відповідальний")]


def op_goal(st, d, reason, author):
    name = _txt(d.get("name"), 100, "Ціль", need=True, min_len=3); metric = d.get("metric")
    if metric not in GOAL_METRICS: raise Problem("Оберіть показник.")
    dr = d.get("dir") or ""
    if dr and dr not in DIR_IDS: raise Problem("Невідомий напрям продажів.")
    target = _num(d.get("target"), 0, 1e12, "Ціль на півроку", allow_none=True)
    unit = _txt(d.get("unit"), 20, "Одиниця") if metric == "manual" else ""
    fact = _num(d.get("fact"), 0, 1e12, "Факт", allow_none=True) if metric == "manual" else None
    owner = _txt(d.get("owner"), 60, "Відповідальний")
    g = next((x for x in st["goals"] if x["id"] == d.get("id")), None) if d.get("id") else None
    if st["approved"] and g and (g["metric"] != metric or g["dir"] != dr): check_pin("goal_measure", _ctx["pin"])   # e.g. KeyCRM revenue → a hand-typed fact
    if st["approved"] and g and (g["target"] != target or g["metric"] != metric or g["dir"] != dr):
        need_reason(reason, "План затверджено: ціль півроку змінюється з поясненням.")
    rec = dict(id=g["id"] if g else new_id(), name=name, metric=metric, dir=dr, target=target, unit=unit, fact=fact, owner=owner)
    if g:
        ch = diff(g, rec, GOAL_F)
        if not ch: raise Problem("Нічого не змінилося.")
        st["goals"][st["goals"].index(g)] = rec; return f"Ціль «{name}»", ch
    st["goals"].append(rec)
    return f"Нова ціль «{name}»" + (f", ціль {fmt(target)}" if target is not None else ""), []


def op_goal_delete(st, d, reason, author):
    g = next((x for x in st["goals"] if x["id"] == d.get("id")), None)
    if not g: raise Problem("Такої цілі немає.")
    if st["approved"]: check_pin("goal_delete", _ctx["pin"]); need_reason(reason, "План затверджено: ціль видаляється з поясненням.")
    st["goals"].remove(g); return f"Видалено ціль «{g['name']}»", []


TEST_F = [("name", "назва"), ("hyp", "гіпотеза"), ("budget", "бюджет"), ("metric", "метрика"), ("success", "критерій"), ("start", "старт"), ("decide", "рішення"), ("status", "статус"), ("result", "результат")]


def op_test(st, d, reason, author):
    name = _txt(d.get("name"), 100, "Тест", need=True, min_len=3)
    hyp = _txt(d.get("hyp"), 600, "Гіпотеза", need=True, min_len=10)
    cid = d.get("ch") or ""
    if cid: ch_by(st, cid)
    budget = round(_num(d.get("budget"), 0, 1e10, "Бюджет тесту"))
    metric = _txt(d.get("metric"), 120, "Що міряємо", need=True, min_len=3)
    success = _txt(d.get("success"), 200, "Критерій успіху", need=True, min_len=3)
    start = _date(d.get("start"), "Старт"); decide = _date(d.get("decide"), "Дата рішення")
    if decide < start: raise Problem("Дата рішення раніша за старт.")
    status = d.get("status") or "plan"
    if status not in TEST_STATUS: raise Problem("Невідомий статус.")
    result = _txt(d.get("result"), 600, "Результат")
    if status in ("scale", "stop") and len(result) < 10: raise Problem("Рішення «масштабуємо» чи «зупиняємо» записується з результатом: що вийшло в цифрах.")
    t = next((x for x in st["tests"] if x["id"] == d.get("id")), None) if d.get("id") else None
    rec = dict(id=t["id"] if t else new_id(), name=name, hyp=hyp, ch=cid, budget=budget, metric=metric, success=success, start=start, decide=decide,
               status=status, result=result, by=t["by"] if t else author)
    if t:
        ch = diff(dict(t, status=TEST_STATUS[t["status"]]), dict(rec, status=TEST_STATUS[status]), TEST_F)
        st["tests"][st["tests"].index(t)] = rec; return f"Тест «{name}» — {TEST_STATUS[status]}", ch
    st["tests"].append(rec)
    return f"Новий тест «{name}»", []


def op_test_delete(st, d, reason, author):
    t = next((x for x in st["tests"] if x["id"] == d.get("id")), None)
    if not t: raise Problem("Такого тесту немає.")
    if t["status"] != "plan": raise Problem("Тест уже почався — його не видаляють, а завершують рішенням із результатом.")
    st["tests"].remove(t); return f"Видалено тест «{t['name']}»", []


EV_F = [("date", "дата"), ("name", "привід"), ("market", "ринок"), ("plan", "що робимо"), ("owner", "відповідальний"), ("prep", "підготовка з"), ("budget", "бюджет"),
        ("ly_date", "торік"), ("outcome", "підсумок")]


def op_event(st, d, reason, author):
    date = _date(d.get("date")); name = _txt(d.get("name"), 100, "Привід", need=True, min_len=2)
    prep = _date(d.get("prep"), "Старт кампанії") if d.get("prep") else ""
    if prep and prep > date: raise Problem("Кампанія не може початися після приводу.")
    ly = _date(d.get("ly_date"), "Цей привід торік") if d.get("ly_date") else ""
    if ly and ly >= date: raise Problem("Дата торішнього приводу має бути раніше.")
    budget = _num(d.get("budget"), 0, 1e10, "Бюджет кампанії", allow_none=True)
    outcome = _txt(d.get("outcome"), 800, "Підсумок")
    if outcome and date > today(): raise Problem("Підсумок записується після приводу.")
    ev = next((x for x in st["calendar"] if x["id"] == d.get("id")), None) if d.get("id") else None
    rec = dict(id=ev["id"] if ev else new_id(), date=date, name=name, market=_txt(d.get("market"), 60, "Ринок"), plan=_txt(d.get("plan"), 600, "Що робимо"),
               owner=_txt(d.get("owner"), 60, "Відповідальний"), prep=prep, budget=None if budget is None else round(budget), ly_date=ly, outcome=outcome)
    ch = diff(ev, rec, EV_F) if ev else []
    if ev: st["calendar"][st["calendar"].index(ev)] = rec
    else: st["calendar"].append(rec)
    st["calendar"].sort(key=lambda x: x["date"])
    return f"{'Привід' if ev else 'Новий привід'} {date[8:10]}.{date[5:7]} «{name}»", ch


def op_event_delete(st, d, reason, author):
    ev = next((x for x in st["calendar"] if x["id"] == d.get("id")), None)
    if not ev: raise Problem("Такого приводу немає.")
    if any(e.get("ev") == ev["id"] for e in st["expenses"]): raise Problem("До приводу прив’язані витрати — його не видаляють.")
    st["calendar"].remove(ev); return f"Видалено привід «{ev['name']}»", []


def op_strategy(st, d, reason, author):
    ch = []
    for k, _ in STRATEGY:
        if k in d:
            v = _txt(d[k], 3000, STRAT_NAME[k])
            if v != st["strategy"].get(k, ""): ch.append(f"«{STRAT_NAME[k]}»: {fv(st['strategy'].get(k))} → {fv(v)}"); st["strategy"][k] = v
    if not ch: raise Problem("Нічого не змінилося.")
    if st["approved"] and not st["strategy"]["goal"]: raise Problem("Затверджений план має головну задачу — її не можна стерти.")
    return "Стратегія", ch


def close_problems(st, m, cr=None):
    p = []; t = now().strftime("%Y-%m")
    if m >= t: p.append(dict(text=f"{mname(m).capitalize()} ще не закінчився.", tab="close", m=m))
    if not st["approved"]: p.append(dict(text="План не затверджено — місяць закривається за затвердженим планом.", tab="plan"))
    at = (cr or {}).get("at") or ""
    if m < t and at[:10] < shift(m, 1) + "-01": p.append(dict(text=f"Дані KeyCRM оновлено {at[8:10]}.{at[5:7]} — ще не охоплюють кінець місяця. Дочекайтесь щоденного оновлення.", tab="res"))
    pend = [e for e in st["expenses"] if e["m"] == m and e["status"] == "plan"]
    if pend: p.append(dict(text=f"Не оплачено й не скасовано витрат: {len(pend)} ({', '.join(e['item'] for e in pend[:3])}{'…' if len(pend) > 3 else ''}).", tab="exp", m=m))
    ref = [e for e in st["expenses"] if e["m"] == m and e["status"] == "pending"]
    if ref: p.append(dict(text=f"Повернення чекають підтвердження власниці: {len(ref)} на {fmt(-sum(e['uah'] for e in ref))} грн — підтвердьте або скасуйте.", tab="exp", filter="refund"))
    for c in st["channels"]:
        used = c["plan"].get(m, 0) > 0 or spent(st, c["id"], m, statuses=("paid",)) > 0
        if not used: continue
        if not (c["kpi"]["auto"] or c["kpi"]["name"]): p.append(dict(text=f"«{c['name']}»: немає показника результату.", tab="plan", ch=c["id"]))
        elif not c["kpi"]["auto"] and c["fact"].get(m) is None: p.append(dict(text=f"«{c['name']}»: не внесено факт «{c['kpi']['name']}».", tab="res", m=m))
    return p


def op_close(st, d, reason, author):
    m = d.get("m")
    if m not in months(st): raise Problem("Місяць поза періодом.")
    if m in st["closed"]: raise Problem("Місяць уже закрито.")
    cr = crm(months(st))
    p = close_problems(st, m, cr)
    if p: raise Problem(f"{mname(m).capitalize()} ще не можна закрити:", 422, checks=p)
    summary = _txt(d.get("summary"), 3000, "Висновок місяця", need=True, min_len=20)
    lines = {c["id"]: dict(plan=c["plan"].get(m, 0), base=((st["approved"] or {}).get("plan") or {}).get(c["id"], {}).get(m, 0), paid=spent(st, c["id"], m, statuses=("paid",)),
                           target=c["target"].get(m), fact=c["fact"].get(m), auto=c["kpi"]["auto"], dir=c["dir"]) for c in st["channels"]}
    dsp = {}
    for c in st["channels"]:
        if c["dir"]: dsp[c["dir"]] = dsp.get(c["dir"], 0) + lines[c["id"]]["paid"]
    frozen = {k: v.get(m, dict(o=0, r=0, n=0)) for k, v in cr["dirs"].items()}
    st["closed"][m] = dict(by=author, at=iso(), summary=summary, plan=sum(x["plan"] for x in lines.values()), paid=sum(x["paid"] for x in lines.values()), lines=lines,
                           crm=frozen, crm_at=cr.get("at"), usd=cr.get("usd", {}).get(m), giveaway=cr.get("giveaway", {}).get(m), dir_spend=dsp, approved_n=st["approved"]["n"])
    return f"Закрито {mname(m)}: оплачено {fmt(st['closed'][m]['paid'])} грн із плану {fmt(st['closed'][m]['plan'])} грн", []


def op_reopen(st, d, reason, author):
    m = d.get("m")
    if m not in st["closed"]: raise Problem("Місяць не закрито.")
    need_reason(reason, f"Закритий {mname(m)} відкривається лише з поясненням.")
    st["closed_history"].append(dict(m=m, closed=st["closed"].pop(m), reopened_by=author, reopened_at=iso(), reason=reason.strip()))
    return f"Відкрито знову {mname(m)} (попереднє закриття збережено в історії)", []


OPS = dict(settings=op_settings, channel=op_channel, channel_delete=op_channel_delete, plan=op_plan, approve=op_approve, revoke=op_revoke,
           expense=op_expense, pay=op_pay, expense_cancel=op_expense_cancel, refund=op_refund, refund_confirm=op_refund_confirm, result=op_result, goal=op_goal, goal_delete=op_goal_delete,
           test=op_test, test_delete=op_test_delete, event=op_event, event_delete=op_event_delete, strategy=op_strategy, close=op_close, reopen=op_reopen,
           owner_pin=op_owner_pin)


def apply(body):
    if not isinstance(body, dict): raise Problem("Невірний запит.")
    op = body.get("op"); fn = OPS.get(op)
    if not fn: raise Problem("Невідома дія.")
    author = _txt(body.get("author"), 60, "Ваше ім’я", need=True, min_len=2)
    with _lock:
        st = load()
        try: ver = int(body.get("version"))
        except (TypeError, ValueError): ver = -1
        if ver != st["version"]: raise Problem("Поки ви редагували, дані змінив хтось інший. Сторінку оновлено — перевірте й повторіть.", 409)
        _ctx.update(pin=str(body.get("pin") or ""), author=author, version=st["version"])
        if op in OWNER_OPS: check_pin(op, _ctx["pin"])
        before = json.dumps(st, ensure_ascii=False)
        reason = _txt(body.get("reason"), 500, "Пояснення")
        r = fn(st, body.get("data") or {}, reason, author)
        what, changes = r if isinstance(r, tuple) else (r, [])
        st["version"] += 1; st["updated"] = dict(by=author, at=iso())
        VERS.mkdir(parents=True, exist_ok=True)
        with gzip.open(VERS / ("budget-%05d.json.gz" % (st["version"] - 1)), "wt", encoding="utf-8") as f: f.write(before)   # every state before a change, never deleted
        with LOG.open("a", encoding="utf-8") as f:   # the journal first: a change is never in the state without its line
            f.write(json.dumps(dict(at=iso(), by=author, op=op, what=what, changes=changes, reason=reason, v=st["version"]), ensure_ascii=False) + "\n"); f.flush(); os.fsync(f.fileno())
        _write(STATE, st)
    return payload(st)


# ----- rates and KeyCRM ------------------------------------------------------------------------------------------------------------

_rates = None
def rate_of(cur, date):
    """The NBU rate of `cur` on `date` (a future date → today), cached on the volume; None when the NBU does not answer."""
    global _rates
    if cur == "UAH": return 1.0
    if cur not in ("USD", "EUR"): raise Problem("Невідома валюта.")
    date = min(_date(date), today()); key = f"{cur}:{date}"
    with _lock:
        if _rates is None: _rates = _read(RATES, {})
        if key in _rates: return _rates[key]
    try:
        u = f"https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?valcode={cur}&date={date.replace('-', '')}&json"
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "obiimy-marketing"}), timeout=6) as r:
            v = float(json.loads(r.read().decode("utf-8"))[0]["rate"])
    except Exception as e:
        sys.stderr.write(f"nbu rate {key}: {e}\n"); return None
    with _lock: _rates[key] = v; _write(RATES, _rates)
    return v
rate = rate_of   # the name deck-editor's /api/budget/rate uses


_crm = {"key": None, "val": None}
def crm(ms):
    """Orders, revenue (₴) and new customers by sales direction and month (the period and the same months a year earlier), revenue by
    day for the occasions' windows, and the running month a year earlier up to the same day."""
    import customerspanel as C
    try: mt = C.CACHE.stat().st_mtime
    except OSError: mt = 0
    key = (mt, tuple(ms), today())
    if _crm["key"] == key: return _crm["val"]
    c = C._load(); want = set(ms) | {shift(m, -12) for m in ms}; tm = now().strftime("%Y-%m")
    usd = {m: (rate_of("USD", min(m + "-15", today())) if m <= tm else None) for m in sorted(want)}
    day_from = shift(ms[0], -13) + "-01"
    first = {}; rows = []
    for o in c.get("orders", {}).values():
        if o["st"] in NOT_SALE or not o.get("at"): continue
        if o["src"] == GIVEAWAY or o["src"] in SRC_DIR:
            rows.append(o)
            if o["src"] in SRC_DIR:
                ph = re.sub(r"\D", "", o.get("phone") or "")
                k = ("e:" + o["email"]) if o.get("email") else (("p:" + ph) if ph else "b:" + str(o.get("bid") or o["id"]))
                if k not in first or o["at"] < first[k][0]: first[k] = (o["at"], o["id"])
    firsts = {v[1] for v in first.values()}
    out = {d: {} for d in DIR_IDS}; give = {}; days = {}; fallback = False
    ly_cur = shift(tm, -12); cut = now().day
    if (c.get("at") or "")[:7] == tm: cut = min(cut, int(c["at"][8:10]))
    part = {d: dict(o=0, r=0, n=0) for d in DIR_IDS}
    for o in rows:
        m = o["at"][:7]; day = o["at"][:10]
        if m not in want and day < day_from: continue
        r = o["total"]
        if o["src"] in USD_SOURCES:
            k = usd.get(m) or (rate_of("USD", min(m + "-15", today())) if m <= tm else None)
            if not k: k = C.RATE; fallback = True
            r *= k
        if o["src"] == GIVEAWAY:
            if m in want: g = give.setdefault(m, dict(o=0, r=0)); g["o"] += 1; g["r"] += r
            continue
        if day >= day_from: days[day] = days.get(day, 0) + r
        if m not in want: continue
        dr = SRC_DIR[o["src"]]
        x = out[dr].setdefault(m, dict(o=0, r=0, n=0)); x["o"] += 1; x["r"] += r; x["n"] += o["id"] in firsts
        if m == ly_cur and int(day[8:10]) <= cut: y = part[dr]; y["o"] += 1; y["r"] += r; y["n"] += o["id"] in firsts
    for dd in out.values():
        for x in dd.values(): x["r"] = round(x["r"])
    for g in give.values(): g["r"] = round(g["r"])
    for y in part.values(): y["r"] = round(y["r"])
    val = dict(at=c.get("at"), dirs=out, giveaway=give, days={k: round(v) for k, v in days.items()}, ly_part=dict(m=ly_cur, day=cut, dirs=part),
               usd={m: v for m, v in usd.items() if v}, fallback=fallback, rate_fallback=C.RATE, loading=bool(C._state.get("loading")), error=C._state.get("error"))
    _crm.update(key=key, val=val)
    return val


# ----- what the page gets --------------------------------------------------------------------------------------------------------

def checks(st, cr):
    out = []; s = st["settings"]; ms = months(st); t = now(); tm = t.strftime("%Y-%m"); td = t.strftime("%Y-%m-%d")
    if s["cap"] <= 0: out.append(dict(level="stop", text="Не задано ліміт на півроку — з нього починається план.", tab="plan"))
    if not st["approved"]:
        out.append(dict(level="stop" if tm >= ms[0] else "warn", text=("План не затверджено" + (" — а період уже почався." if tm >= ms[0] else f" — період починається {ms[0][5:7]}.{ms[0][:4]}."))
                        + (f" Останнє затвердження №{st['baseline']['n']} повернуто в чернетку." if st.get("baseline") else ""), tab="plan"))
    for m in ms:
        if m in st["closed"] or m >= tm: continue
        due = shift(m, 1) + "-%02d" % s["close_day"]
        out.append(dict(level="stop" if td > due else "warn", text=f"Закрийте {mname(m)}" + (f": строк минув {due[8:10]}.{due[5:7]}." if td > due else f" до {due[8:10]}.{due[5:7]}."), tab="close", m=m))
    late = [e for e in st["expenses"] if e["status"] == "plan" and e["date"] < td]
    if late: out.append(dict(level="stop", text=f"Платежі, строк яких минув, а статус «заплановано»: {len(late)}. Позначте оплату з документом або скасуйте.", tab="exp", filter="late"))
    base = (st.get("baseline") or {}).get("plan") or {}
    for c in st["channels"]:
        for m in ms:
            p = c["plan"].get(m, 0); b = base.get(c["id"], {}).get(m, 0)
            if st.get("baseline") and p > b and m <= tm: out.append(dict(level="info", text=f"«{c['name']}», {mname(m)}: план підняли після затвердження з {fmt(b)} до {fmt(p)} грн (пояснення — у журналі).", tab="log"))
            if m > tm: continue
            f = spent(st, c["id"], m)
            if p > 0 and f > p * (1 + s["tolerance_pct"] / 100) + 0.5:
                out.append(dict(level="info", text=f"«{c['name']}», {mname(m)}: понад план на {fmt(f - p)} грн (пояснено у витратах).", tab="exp", ch=c["id"], m=m))
    if not pin_set(): out.append(dict(level="warn", text="Діє тимчасовий PIN власниці. Нехай власниця задасть свій: «План» → «Затвердження плану» → «Змінити PIN власниці».", tab="plan"))
    ref = [e for e in st["expenses"] if e.get("type") == "refund" and e["status"] == "pending"]
    if ref: out.append(dict(level="warn", text=f"Повернення чекають підтвердження власниці: {len(ref)} на {fmt(-sum(e['uah'] for e in ref))} грн. У витрати вони підуть, коли вона підтвердить, що гроші надійшли.", tab="exp", filter="refund"))
    if st.get("baseline"):   # targets lowered after the approval
        bt = st["baseline"].get("target") or {}
        for c in st["channels"]:
            for m in ms:
                b0, v = (bt.get(c["id"]) or {}).get(m), c["target"].get(m)
                if b0 and (v or 0) < b0: out.append(dict(level="info", text=f"«{c['name']}», {mname(m)}: ціль знизили після затвердження з {fv(b0)} до {fv(v)} (пояснення — у журналі).", tab="log"))
        bg = st["baseline"].get("goals") or {}
        for g in st["goals"]:
            b0, v = bg.get(g["id"]), g.get("target")
            if b0 is None or v == b0: continue
            worse = (v is None) or (v < b0 if GOAL_METRICS[g["metric"]][2] else v > b0)
            if worse: out.append(dict(level="info", text=f"Ціль півроку «{g['name']}» послабили після затвердження: {fv(b0)} → {fv(v)} (пояснення — у журналі).", tab="log"))
        gone = [k for k in bg if not any(g["id"] == k for g in st["goals"])]
        if gone: out.append(dict(level="info", text=f"Після затвердження видалено цілей півроку: {len(gone)} (пояснення — у журналі).", tab="log"))
    own = [e for e in st["expenses"] if "own_rate" in e.get("flags", []) and e["status"] != "cancelled"]
    if own: out.append(dict(level="info", text=f"Витрати зі своїм курсом замість НБУ: {len(own)} (пояснено у витратах).", tab="exp", filter="flag"))
    if st["approved"]:
        for c in st["channels"]:
            if c["kpi"]["auto"] or not c["kpi"]["name"]: continue
            miss = [mname(m) for m in ms if m < tm and m not in st["closed"] and (c["plan"].get(m, 0) > 0 or spent(st, c["id"], m, statuses=("paid",)) > 0) and c["fact"].get(m) is None]
            if miss: out.append(dict(level="warn", text=f"«{c['name']}»: не внесено факт «{c['kpi']['name']}» за {', '.join(miss)}.", tab="res"))
    soon = (t + datetime.timedelta(days=30)).strftime("%Y-%m-%d"); week = (t - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
    for ev in st["calendar"]:
        if td <= ev["date"] <= soon and not (ev["plan"] and ev["owner"]):
            out.append(dict(level="warn", text=f"{ev['date'][8:10]}.{ev['date'][5:7]} «{ev['name']}»: до приводу менше 30 днів, а план кампанії й відповідальний не записані.", tab="str", ev=ev["id"]))
        if ev["date"] < week and ev["date"] >= ms[0] + "-01" and not ev.get("outcome"):
            out.append(dict(level="warn", text=f"«{ev['name']}» ({ev['date'][8:10]}.{ev['date'][5:7]}) минув — запишіть підсумок кампанії.", tab="str", ev=ev["id"]))
    out += result_checks(st, cr, ms, t, tm)
    for x in st["tests"]:
        if x["status"] in ("plan", "run") and x["decide"] < td:
            out.append(dict(level="warn", text=f"Тест «{x['name']}»: дата рішення {x['decide'][8:10]}.{x['decide'][5:7]} минула — запишіть результат і рішення.", tab="str"))
    if cr.get("at"):
        try: age = (t.replace(tzinfo=None) - datetime.datetime.strptime(cr["at"], "%Y-%m-%d %H:%M:%S")).total_seconds()
        except ValueError: age = 0
        if age > 2 * 86400: out.append(dict(level="warn", text=f"Дані KeyCRM оновлено {cr['at'][8:10]}.{cr['at'][5:7]} — понад дві доби тому.", tab="res"))
    return out


def breakeven(st):
    """ДРР of breakeven: gross margin minus the order's variable costs (delivery, fees, packing, returns), both in % of revenue."""
    s = st["settings"]; m = s.get("margin_pct")
    return None if not m else round(m - (s.get("var_pct") or 0), 1)


def result_checks(st, cr, ms, t, tm):
    """Results, not only the process: a goal behind the pace expected by last year's season, the ad share above its target or the
    margin, a line that spent half its plan for a result under 85 %, a line whose only measure is shared with other lines."""
    out = []
    if not st["approved"]: return out
    done = [m for m in ms if m <= tm]; full = [m for m in ms if m < tm]
    if not done: return out
    frac = t.day / calendar.monthrange(t.year, t.month)[1]; mg = breakeven(st)
    def cm(d, m):
        z = st["closed"].get(m)
        return ((z.get("crm") or {}).get(d) if z and z.get("crm") else (cr.get("dirs", {}).get(d) or {}).get(m)) or {}
    def csum(dr, mm, k): return sum(cm(d, m).get(k, 0) for d in ([dr] if dr else DIR_IDS) for m in mm)
    def dspend(dr, mm): return sum(e["uah"] for e in st["expenses"] if e["status"] in ("paid", "plan") and e["m"] in mm and (not dr or next((c["dir"] for c in st["channels"] if c["id"] == e["ch"]), "") == dr))
    for g in st["goals"]:
        if g.get("target") in (None, 0): continue
        k = {"revenue": "r", "orders": "o", "new": "n"}.get(g["metric"])
        if k:
            ly = [csum(g["dir"], [shift(m, -12)], k) for m in ms]; tot = sum(ly)
            share = sum((ly[i] / tot if tot else 1 / len(ms)) * (1 if m < tm else frac if m == tm else 0) for i, m in enumerate(ms))
            got = csum(g["dir"], done, k) / g["target"]
            if share > 0.05 and got * 100 < share * 100 - 15:
                out.append(dict(level="warn", text=f"Ціль «{g['name']}»: {round(got * 100)} % цілі, а на сьогодні мало бути близько {round(share * 100)} % (за сезонністю торік).", tab="str"))
        elif g["metric"] == "drr":
            r = csum(g["dir"], done, "r"); f = dspend(g["dir"], done) / r * 100 if r else None
            if f is not None and mg and f > mg: out.append(dict(level="stop", text=f"«{g['name']}»: ДРР {f:.1f} % — вище за ДРР беззбитковості {mg:g} %, реклама напряму збиткова.".replace(".", ",", 1), tab="res"))
            elif f is not None and f > g["target"]: out.append(dict(level="warn", text=f"«{g['name']}»: ДРР {f:.1f} % при цілі {g['target']:g} %.".replace(".", ",", 1), tab="res"))
    shared = {}
    for c in st["channels"]:
        if c["kpi"]["auto"] and sum(c["plan"].get(m, 0) for m in ms) > 0: shared.setdefault(c["dir"], []).append(c)
    shared = {k: v for k, v in shared.items() if len(v) > 1}
    for k, v in shared.items():
        out.append(dict(level="info", text=f"{DIR_NAME.get(k, k)}: у статей {', '.join('«' + c['name'] + '»' for c in v)} спільний показник KeyCRM, тож окремо вони не оцінюються. Для реклами краще свій показник, напр. покупки за кабінетом.", tab="plan", ch=v[0]["id"]))
    for c in st["channels"]:
        pl = sum(c["plan"].get(m, 0) for m in ms)
        if pl <= 0 or c in shared.get(c["dir"], []): continue
        tg = sum(c["target"].get(m) or 0 for m in full); sp = sum(spent(st, c["id"], m) for m in full); pf = sum(c["plan"].get(m, 0) for m in full)
        if c["kpi"]["auto"]: fs = [cm(c["dir"], m).get({"orders": "o", "revenue": "r", "new": "n"}[c["kpi"]["auto"]], 0) for m in full]
        else: fs = [c["fact"].get(m) for m in full if c["target"].get(m)]
        if tg and fs and None not in fs and pf and sp >= 0.5 * pf and sum(fs) < 0.85 * tg:
            out.append(dict(level="warn", text=f"«{c['name']}»: за минулі місяці результат {round(sum(fs) / tg * 100)} % цілі при витратах {round(sp / pf * 100)} % плану.", tab="res"))
    return out


def payload(st=None):
    st = st or load(); ms = months(st)
    try: cr = crm(ms)
    except Exception as e:
        sys.stderr.write(f"budget crm: {type(e).__name__}: {e}\n"); cr = dict(at=None, dirs={d: {} for d in DIR_IDS}, giveaway={}, days={}, usd={}, error=str(e)[:200])
    cs = {m: dict(problems=close_problems(st, m, cr)) for m in ms if m not in st["closed"]}
    try: log = [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines()[-2000:]][::-1]
    except Exception: log = []
    return dict(ok=True, state=st, months=ms, labels={m: mname(m) for m in ms}, today=today(), now=iso(), owner_pin=pin_set(), owner_pin_temp=not pin_set(), owner_pin_info={k: v for k, v in _read(OWNER, {}).items() if k in ('by', 'at')},
                directions=[dict(id=d, name=n, sources=list(ss)) for d, n, ss in DIRECTIONS], groups=[dict(id=g, name=n) for g, n in GROUPS], not_counted=NOT_COUNTED, auto=AUTO,
                goal_metrics={k: dict(name=v[0], unit=v[1], up=v[2]) for k, v in GOAL_METRICS.items()}, strategy_fields=STRATEGY,
                crm=cr, checks=checks(st, cr), approve_problems=approve_problems(st), close=cs, log=log)


_HTML = pathlib.Path(__file__).resolve().parent / "budgetpanel.html"
PAGE = _HTML.read_text(encoding="utf-8") if _HTML.exists() else ""
