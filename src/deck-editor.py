#!/usr/bin/env python3
"""WYSIWYG editor for the print deck: the same HTML and CSS that headless Chrome prints to PDF, opened in a browser for editing.

    python3 src/deck-editor.py        →  http://127.0.0.1:8770/

Reads   review/deck-editor-pages.json and review/deck-editor.css (written by every build of the deck).
Writes  src/deck-edits.json (applied by the build, see apply_edits in src/build-team-pdf.py), img/edit/ (pictures re-framed in the editor),
        photo/user/ (uploaded pictures), review/lb/thumbs/ (thumbnail cache). On «save» it runs the builder and reports the layout check.
Env     DECK_EDITS — the edits file; DECK_EDITOR_BUILDER — the command to run on save; DECK_EDITOR_PAGES — the pages file (tests);
        DECK_EDITOR_PUBLISH — the command «Опубликовать» runs instead of site build + git + railway (tests); DECK_EDITOR_PUBLISH_URL — the
        live PDF to check after publishing; DECK_EDITOR_PORT — the port (8770).
The page itself (HTML, CSS, JS) is src/deck-editor.html."""
import hashlib, io, json, os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, threading, time, urllib.parse, urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image, ImageChops, ImageOps, ImageStat
import portraitpage                                                      # src/portraitpage.py: the «Портрет клієнта» page (GET /portrait)
import partnerspage                                                      # src/partnerspage.py: the «Партнери» directory (GET /partners, GET /api/partners)
import setsfeed                                                          # src/setsfeed.py: the «Набори» page and the hourly XML feed of the gift sets (GET /sets, GET /api/sets, GET /sets.xml)
import weddingpage                                                       # src/weddingpage.py: «Весільні салони» — the proposal as a page and a PDF to download (GET /wedding, GET /wedding/<file>.pdf — weddingpage.PDFS)
import shoptaskspage                                                     # src/shoptaskspage.py: «Задачі Shopify» — the advertisers' task list with statuses (GET /shopify-tasks)
import brandpage                                                         # src/brandpage.py: the «Бренд» kit (GET /brand, GET /brand/obiimy-brand.zip)
import statspanel                                                        # src/statspanel.py: the «Статистика» GA4 report (GET /stats, GET /api/stats, GET /stats/connect, GET /stats/oauth)
import discountpanel                                                     # src/discountpanel.py: the «Знижки» page (GET /discounts, GET|POST /api/discounts)
import marketingnav                                                      # src/marketingnav.py: the sticky «Маркетинг» header with the menu of the manager pages
import customerspanel                                                    # src/customerspanel.py: the «Клієнти» page (GET /customers, GET /api/customers, POST /api/customers/refresh)
import b2bpanel                                                         # src/b2bpanel.py: the «B2B: продажі й склади» page (GET /b2b, GET /api/b2b, POST /api/b2b/costs, POST /api/b2b/snapshot)
import b2bplan                                                          # src/b2bplan.py: «B2B: рекомендації» — reads /api/b2b in the browser (GET /b2b-plan)
import budgetpanel                                                      # src/budgetpanel.py: «Бюджет і стратегія» — the half-year marketing budget with its rules (GET /budget, GET|POST /api/budget, GET /api/budget/rate)
import b2breview                                                        # src/b2breview.py: «B2B: коментар до звіту» — the text is on the volume (GET /b2b-report, POST /api/b2b/report-review)
import yeardata                                                         # src/yeardata.py: the KeyCRM orders since 2025 on the volume, counted for «Підсумки року» and the ІІ-маркетолог
import yearpanel                                                        # src/yearpanel.py: «Підсумки року» (GET /year, GET /api/year, /api/year/stock, /api/year/status, POST /api/year/refresh, GET|POST /api/year/review)
import aimarketer                                                       # src/aimarketer.py: «ІІ-маркетолог» — the chat with Claude over the shop's data (GET /ai, /api/ai/chats, /api/ai/chat, POST /api/ai/chat (SSE), POST /api/ai/delete|restore|stop)
import promopanel                                                        # src/promopanel.py: the «Промокоди» page (GET /promo, GET|POST /api/promo, POST /api/promo/toggle)
import popuppanel                                                        # src/popuppanel.py: the «Попап підписки» page (GET /popup, GET|POST /api/popup, POST /api/popup/install)
import syncpanel                                                         # src/syncpanel.py: the «Синхронізація з Shopify» page (GET /sync, GET|POST /api/sync)
import keycrm                                                            # src/keycrm.py: the landing's orders and payments → KeyCRM (KEYCRM_* variables; unset → nothing is sent)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = int(os.environ.get("DECK_EDITOR_PORT") or 8770)
BIND = os.environ.get("DECK_EDITOR_BIND") or "127.0.0.1"                 # 0.0.0.0 on Railway, with a password
PASSWORD = os.environ.get("DECK_EDITOR_PASSWORD") or ""                 # set → HTTP Basic auth on every request but /pub/*
PUBLIC = os.environ.get("DECK_EDITOR_PUBLIC") == "1"                   # Railway without a password (the owner's call, 09.10): any host, writes only from the editor's own origin
PUBLISHED = ROOT / "data" / "published"
CORP_DIR = ROOT / "data" / "corp"                                          # content edits of the corporate landing (cms.js on the site): corp.json + uploads + history
GUEST_PASSWORD = os.environ.get("GUEST_PASSWORD") or ""                    # the simple password of the advertisers (the client, 16.11.2026): opens /portrait and /contacts only
SETS_LOGIN = os.environ.get("SETS_LOGIN") or ""                            # the separate login and password of the «Набори» page and its XML feed (the client, 24.11.2026:
BRAND_LOGIN = os.environ.get("BRAND_LOGIN") or ""                          # the «Бренд» page has a login and password of its own too (the client, 30.11.2026: «нужен отдельный
BRAND_PASSWORD = os.environ.get("BRAND_PASSWORD") or ""                    # доступ именно к этой странице, логин-пароль»): opens /brand and its ZIP only; unset → the manager's key only
SETS_PASSWORD = os.environ.get("SETS_PASSWORD") or ""                      # «нужен отдельный логин-пасс»): opens /sets, /api/sets and /sets.xml only; unset → the manager's key only
CORP_PASSWORD = os.environ.get("CORP_EDIT_PASSWORD") or ""                 # set → «Опублікувати» on the landing needs this key (X-Corp-Key); empty → open, as the deck editor
CORP_ORIGINS = ("https://corporate.obiimy.world", "https://edem.obiimy.world", "https://obiimy-landing-production.up.railway.app", "http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:8765", "http://127.0.0.1:8765")                                 # the PDF «Опубликовать» copies here on Railway (src/deck-publish-prod.py)
# WayForPay for the KRAЇNA EDEM × OBIIMY sale page (the client's merchant account obiimy_world, access given 06.11.2026): the
# landing's order becomes a signed Purchase form that the browser posts to secure.wayforpay.com; the result comes back to
# /api/wfp (serviceUrl) and the visitor returns to the page through the site's /pay/return. Nothing in the merchant cabinet is
# touched — the shop on obiimy.world keeps using the same account; the key lives only in the environment
# (locally ~/.config/obiimy/wayforpay.env, on Railway the variables of the deck-editor service). Unset → orders are stored
# as before and the manager sends a payment link by hand.
WFP_ACCOUNT = os.environ.get("WFP_MERCHANT_ACCOUNT") or ""
WFP_SECRET = os.environ.get("WFP_SECRET_KEY") or ""
WFP_DOMAIN = os.environ.get("WFP_DOMAIN") or "obiimy.world"
WFP_PAY_URL = "https://secure.wayforpay.com/pay"
EDEM_PRICE = int(os.environ.get("EDEM_PRICE") or 8500)                     # the retail price of the scarf, грн (review/SITE-FACTS.md, the client 04.11.2026); the server prices the order, never the browser
EDEM_PRODUCT = "Хустка KRAЇNA EDEM × OBIIMY «Trypillia — The Art of Origins», 88 × 88 см"
FB_PIXEL_ID = os.environ.get("FB_PIXEL_ID") or ""                        # Meta pixel of the Edem landing + a Conversions API token (the advertisers, 16.11.2026):
FB_CAPI_TOKEN = os.environ.get("FB_CAPI_TOKEN") or ""                    # set → every Approved WayForPay payment is also sent as a server-side Purchase (event_id = the order reference, so the browser pixel's event is deduplicated)

def fb_capi_purchase(pay, order):
    """POST https://graph.facebook.com/v21.0/<pixel>/events — one Purchase for an approved payment: event_id = order reference (the same id
    the thank-you page gives the browser pixel), hashed e-mail and phone from the order, value and the scarf's article. Failures are logged
    to data/edem/fb-capi.jsonl and never reach the payment flow."""
    if not (FB_PIXEL_ID and FB_CAPI_TOKEN): return
    def sha(v): return hashlib.sha256(v.encode("utf-8")).hexdigest()
    email = (order.get("email") or pay.get("email") or "").strip().lower(); phone = re.sub(r"\D", "", order.get("phone") or pay.get("phone") or "")
    if phone.startswith("0") and len(phone) == 10: phone = "38" + phone
    user = {k: [sha(v)] for k, v in (("em", email), ("ph", phone)) if v}
    if order.get("ip"): user["client_ip_address"] = order["ip"]
    try: amount = float(pay.get("amount") or order.get("amount") or 0)
    except ValueError: amount = 0.0
    try: qty = int(order.get("qty") or 1)
    except ValueError: qty = 1
    ev = {"event_name": "Purchase", "event_time": int(time.time()), "event_id": pay["ref"], "action_source": "website", "event_source_url": "https://edem.obiimy.world/thank-you-edem/",
          "user_data": user, "custom_data": {"currency": "UAH", "value": amount, "content_ids": [keycrm.SKU or "88-91-D"], "content_type": "product", "num_items": qty, "order_id": pay["ref"]}}
    body = json.dumps({"data": [ev], "access_token": FB_CAPI_TOKEN}).encode("utf-8")
    log = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "ref": pay["ref"], "value": amount}
    try:
        req = urllib.request.Request(f"https://graph.facebook.com/v21.0/{FB_PIXEL_ID}/events", data=body, headers={"Content-Type": "application/json", "User-Agent": "obiimy-edem/1.0"}, method="POST")
        with urllib.request.urlopen(req, timeout=20) as r: log["result"] = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e: log["error"] = f"HTTP {e.code}: {e.read()[:300].decode('utf-8', 'replace')}"
    except Exception as e: log["error"] = str(e)[:300]
    EDEM_DIR.mkdir(parents=True, exist_ok=True)
    with open(EDEM_DIR / "fb-capi.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps(log, ensure_ascii=False) + "\n")
    sys.stderr.write(f"{time.strftime('%H:%M:%S')}  fb capi {pay['ref']} {'ok' if 'result' in log else log.get('error', '')[:80]}\n")

def edem_order(ref):
    """The order record behind a reference (orders.jsonl; the early ones sit in registrations.jsonl), or {}."""
    for name in ("orders.jsonl", "registrations.jsonl"):
        for r in _jsonl(name):
            if r.get("ref") == ref: return r
    return {}
EDITS = pathlib.Path(os.environ.get("DECK_EDITS") or ROOT / "src" / "deck-edits.json")
PAGES = pathlib.Path(os.environ.get("DECK_EDITOR_PAGES") or ROOT / "review" / "deck-editor-pages.json")
CSS = ROOT / "review" / "deck-editor.css"
UI = pathlib.Path(__file__).resolve().with_name("deck-editor.html")
PDF = "obiimy-podarunky-dlia-komandy.pdf"
EDIT_DIR, USER_DIR, THUMBS = ROOT / "img" / "edit", ROOT / "photo" / "user", ROOT / "review" / "lb" / "thumbs"
CROPS = EDIT_DIR / "crops.json"          # which original and which part of it every re-framed picture shows — to continue framing later
LIBRARY = [("photo/user", "Мои"), ("photo/solo", "SOLO"), ("photo/site", "Сайт"), ("photo/ways", "Как носить"),
           ("img/cut", "Вырезанные"), ("img/p3", "Готовые кадры"), ("img/edit", "Кадры редактора")]
PICS = {".jpg", ".jpeg", ".png", ".webp"}
PPI = 200
BUILD_TIMEOUT = 15 * 60
BUILD = {"lock": threading.Lock(), "running": False, "started": 0.0, "lines": []}      # the lock covers a build and a publication alike
LIVE_PDF = os.environ.get("DECK_EDITOR_PUBLISH_URL") or "https://obiimy-landing-production.up.railway.app/" + PDF
PUBLISH = {"running": False, "started": 0.0, "steps": [], "result": None}
PID_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,60}$")
NAMES = {"cover-Z1": "Обложка · мозаика", "ways-acc": "Аксессуары", "sets": "Подарочные наборы", "p3-D": "Другие наборы", "men": "Для мужчин", "who": "Кто мы", "p3-now": "Стр. 3 · таблица (сейчас)", "gift-twilly": "Подарок 01 · Твилли", "gift-ring": "Подарок 02 · Платок и кольцо",
         "gift-mask": "Подарок 03 · Маска и резинка", "gift-set": "Подарок 04 · Платок и твилли", "logo": "Ваш логотип", "ways-twilly": "Как носить твилли",
         "ways-scarf": "Как носить платок", "range": "Ассортимент", "solo": "SOLO", "prints": "Семь принтов", "terms": "Условия", "contacts": "Контакты"}

def page_name(pid):
    """A readable name for the rail and the dialogs; a copy made in the editor is «… (копия)», an unknown pid stays as it is."""
    m = re.match(r"^(.*?)-copy(\d*)$", pid)
    if m: return page_name(m.group(1)) + " (копия" + (" " + m.group(2) if m.group(2) else "") + ")"
    if pid in NAMES: return NAMES[pid]
    m = re.match(r"^cover-([A-Z])$", pid)
    if m: return "Обложка " + m.group(1)
    m = re.match(r"^p3-([A-Z])$", pid)
    if m: return "Стр. 3 · вариант " + m.group(1)
    return pid
FILES = threading.Lock()                 # the edits file and the crops index are rewritten under it


class Problem(Exception):
    """An error to show to the person in the editor (the text is Russian, like the rest of its interface)."""
    def __init__(self, text, status=400):
        super().__init__(text); self.status = status


# ---------- files ----------

def safe_path(rel):
    """A project file for a URL path or a request parameter, or None: inside the root, no dot-files, no links leading out of it."""
    parts = [p for p in urllib.parse.unquote(str(rel)).replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts or any(p == ".." or p.startswith(".") or "\x00" in p for p in parts): return None
    p = ROOT.joinpath(*parts).resolve()
    try: p.relative_to(ROOT)
    except ValueError: return None
    return p

def rel(p): return p.relative_to(ROOT).as_posix()

def picture(name):
    p = safe_path(name or "")
    if not p or not p.is_file() or p.suffix.lower() not in PICS: raise Problem(f"Картинка не найдена: {name}", 404)
    return p

def write_atomic(path, data):
    """The file appears whole or not at all: a build running at the same moment must never read half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8")); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp): os.unlink(tmp)
        raise

def read_json(path, default):
    if not path.exists(): return default
    return json.loads(path.read_text(encoding="utf-8"))


# ---------- the deck ----------

def load_pages():
    if not PAGES.exists(): raise Problem("Нет файла со страницами (review/deck-editor-pages.json). Сначала соберите PDF: python3 src/build-deck-variants.py", 500)
    for attempt in range(8):                 # a build may be rewriting the file at this very moment
        try: return read_json(PAGES, {})
        except ValueError: time.sleep(0.4)
    raise Problem("Файл со страницами сейчас переписывается сборкой — попробуйте через несколько секунд.", 503)

def load_edits():
    try: ed = read_json(EDITS, {})
    except ValueError: raise Problem(f"Файл правок {EDITS.name} повреждён (это не JSON). Ничего не записано — посмотрите файл.", 500)
    if not isinstance(ed, dict): raise Problem(f"Файл правок {EDITS.name} имеет неожиданный вид. Ничего не записано.", 500)
    return ed

def pdf_info():
    p = ROOT / PDF
    return dict(pdf="/" + PDF, pdf_mb=round(p.stat().st_size / 1048576, 1), pdf_time=int(p.stat().st_mtime)) if p.exists() else dict(pdf=None, pdf_mb=None, pdf_time=None)

def api_pages():
    d = load_pages(); ed = load_edits() if EDITS.exists() else {}
    with FILES: crops = read_json(CROPS, {}) if CROPS.exists() else {}
    return dict(d, css=CSS.read_text(encoding="utf-8") if CSS.exists() else "", has_order=bool(ed.get("order")), crops=crops,
                names={p["pid"]: page_name(p["pid"]) for p in d.get("pages", [])}, building=BUILD["running"], publishing=PUBLISH["running"],
                live_pdf=LIVE_PDF, **pdf_info())

def layout_report(lines):
    """What the builder said about the layout: ("clean" | "issues" | "unknown", [issue, …]).
    It prints either «layout: clean» or «LAYOUT ISSUES:» followed by one issue per line («p3 over folio: …»)."""
    state, issues = "unknown", []
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s == "layout: clean": state, issues = "clean", []
        elif s.startswith("LAYOUT ISSUES:"):
            state, issues = "issues", ([s[14:].strip()] if s[14:].strip() else [])
            rest = [x.strip() for x in lines[i + 1:]]
            numbered = bool(rest) and re.match(r"p\d+\b", rest[0]) is not None
            for t in rest:
                if not t or (numbered and not re.match(r"p\d+\b", t)) or re.match(r"(size|QR|pages|edits|layout)\b[^:]*:", t): break
                issues.append(t)
    return state, issues

def builder_command(pages):
    if os.environ.get("DECK_EDITOR_BUILDER"): return shlex.split(os.environ["DECK_EDITOR_BUILDER"])
    b = safe_path(pages.get("builder") or "")
    if not b or not b.is_file() or b.suffix != ".py": raise Problem("В файле страниц не указан сборщик (builder).", 500)
    return [sys.executable, str(b)]

def run_builder(cmd):
    """Runs the build in the project root; the output is collected line by line so the editor can show progress."""
    BUILD.update(running=True, started=time.time(), lines=[])
    try:
        p = subprocess.Popen(cmd, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                             env=dict(os.environ, PYTHONUNBUFFERED="1"))
        killed = []
        guard = threading.Timer(BUILD_TIMEOUT, lambda: (killed.append(1), p.kill())); guard.start()
        try:
            for line in p.stdout: BUILD["lines"].append(line.rstrip("\n"))
            code = p.wait()
        finally: guard.cancel()
        return (-9 if killed else code), list(BUILD["lines"])
    finally: BUILD["running"] = False

def api_save(body):
    pages, reset, hidden, order = body.get("pages") or {}, body.get("reset") or [], body.get("hidden"), body.get("order")
    seen = body.get("base") if isinstance(body.get("base"), dict) else {}     # the hashes the editor loaded the pages with
    copies = body.get("copies") if isinstance(body.get("copies"), dict) else {}   # pages made in the editor: new pid → the page it copies
    if not isinstance(pages, dict) or not isinstance(reset, list) or not all(isinstance(v, list) or v is None for v in (hidden, order)):
        raise Problem("Неверный запрос на сохранение.")
    if not BUILD["lock"].acquire(blocking=False): raise Problem("Сборка или публикация уже идёт — дождитесь её окончания.", 409)
    try:
        deck = load_pages(); base = {p["pid"]: p["base"] for p in deck.get("pages", [])}
        with FILES: ed = load_edits(); saved = ed.get("pages") if isinstance(ed.get("pages"), dict) else {}
        known = set(base) | {pid for pid, v in saved.items() if isinstance(v, dict) and v.get("copy_of")}
        for pid, html in pages.items():
            if pid not in known and not (pid in copies and PID_OK.match(pid)): raise Problem(f"Страницы «{pid}» нет в сборке — обновите редактор.")
            if not isinstance(html, str) or not re.match(r"<section\b[^>]*\bdata-pid=\"" + re.escape(pid) + r"\"", html) or not html.rstrip().endswith("</section>"):
                raise Problem(f"Страница «{pid}» пришла в неожиданном виде — не сохраняю.")
        with FILES:
            ed = load_edits(); saved = ed.get("pages") if isinstance(ed.get("pages"), dict) else {}
            for pid, html in pages.items():
                was = saved[pid] if isinstance(saved.get(pid), dict) else {}
                if pid not in base:                    # a duplicate made in the editor has no generated twin: no base, but the page it came from
                    saved[pid] = dict(html=html, base=None, copy_of=was.get("copy_of") or str(copies.get(pid))); continue
                # base = the generated page this edit was made from: the one the editor had open (if the deck was rebuilt meanwhile, the page
                # comes back marked stale); a page saved earlier and not told otherwise keeps its base; else the page as built now
                saved[pid] = dict(html=html, base=seen[pid] if re.fullmatch(r"[0-9a-f]{40}", str(seen.get(pid))) else was.get("base") or base[pid])
            for pid in reset: saved.pop(pid, None)
            ed["pages"] = saved
            known = set(base) | {pid for pid, v in saved.items() if isinstance(v, dict) and v.get("copy_of")}
            if hidden is not None: ed["hidden"] = [pid for pid in dict.fromkeys(hidden) if pid in known]
            if order is not None: ed["order"] = [pid for pid in dict.fromkeys(order) if pid in known]
            ed.setdefault("hidden", []); ed.setdefault("order", [])
            write_atomic(EDITS, json.dumps(ed, ensure_ascii=False, indent=1) + "\n")
        t0 = time.time()
        try: code, lines = run_builder(builder_command(deck))
        except OSError as e: code, lines = -1, [f"{type(e).__name__}: {e}"]
        tail = "\n".join(lines[-40:]); took = round(time.time() - t0)
        if code != 0:
            why = "Сборка не уложилась в 15 минут и остановлена." if code == -9 else f"Сборка PDF завершилась с ошибкой (код {code})."
            return dict(ok=False, saved=True, error=why + " Правки сохранены; PDF остался прежним.", log_tail=tail, seconds=took)
        state, issues = layout_report(lines)
        return dict(ok=True, saved=True, layout=state, issues=issues, log_tail=tail, seconds=took, **pdf_info())
    finally: BUILD["lock"].release()


# ---------- publication: site build, git, railway, a look at the live PDF ----------

def tool(name):
    """A command-line tool by name; railway lives in nvm's bin, which an app launched from the Dock may not have in PATH."""
    found = shutil.which(name)
    if found: return found
    hits = sorted(pathlib.Path.home().glob(".nvm/versions/node/*/bin/" + name)) + [p for p in (pathlib.Path("/opt/homebrew/bin") / name, pathlib.Path("/usr/local/bin") / name) if p.exists()]
    return str(hits[-1]) if hits else name

def publish_steps(message):
    """The deploy as the owner's instructions define it (CLAUDE.md): commit, push, railway up, check the live page. DECK_EDITOR_PUBLISH
    (tests) stands in for everything but the final check."""
    site = ROOT / "site"
    def copy_pdf():
        if not (ROOT / PDF).exists(): raise Problem("Нет собранного PDF — сначала «Сохранить и собрать PDF».")
        site.mkdir(exist_ok=True); shutil.copy2(ROOT / PDF, site / PDF); return [f"{PDF} → site/ ({round((ROOT / PDF).stat().st_size / 1048576, 1)} MB)"]
    if os.environ.get("DECK_EDITOR_PUBLISH"):
        return [("Публикую (тестовая команда)", shlex.split(os.environ["DECK_EDITOR_PUBLISH"]), {})]
    return [("Собираю сайт", [sys.executable, str(ROOT / "build-site.py")], {"env": {"SKIP_THUMBS": "1"}}),
            ("Кладу PDF в site/", copy_pdf, {}),
            ("Возвращаю миниатюры хаба", ["git", "checkout", "--", "site/thumbs"], {}),      # SKIP_THUMBS leaves site/thumbs emptied; the committed thumbnails stay
            ("Сохраняю в git", ["git", "add", "-A"], {}),
            ("Коммит", ["git", "commit", "-m", message + "\n\nPublished from the deck editor (src/deck-editor.py)."], {"nothing_to_commit_ok": True}),
            ("Отправляю на GitHub", ["git", "push"], {}),
            ("Деплой на Railway (5–12 минут)", [tool("railway"), "up", "-y", "-c", "--service", "obiimy-landing"], {"timeout": 25 * 60})]

def run_step(step):
    """Runs one step of the publication, filling its log; raises Problem when it fails."""
    name, what, opt = step; step_log = step_rec(name)
    if callable(what):
        step_log["lines"] += what(); return
    env = dict(os.environ, PYTHONUNBUFFERED="1", **opt.get("env", {}))
    try: p = subprocess.Popen(what, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=env)
    except OSError as e: raise Problem(f"Не запускается «{what[0]}»: {e}")
    killed = []; guard = threading.Timer(opt.get("timeout", BUILD_TIMEOUT), lambda: (killed.append(1), p.kill())); guard.start()
    try:
        for line in p.stdout: step_log["lines"].append(line.rstrip("\n")[:300])
        code = p.wait()
    finally: guard.cancel()
    if killed: raise Problem(f"Шаг «{name}» не уложился во время и остановлен.")
    if code != 0:
        if opt.get("nothing_to_commit_ok") and any("nothing to commit" in ln for ln in step_log["lines"]): step_log["note"] = "нечего коммитить — пропускаю"; return
        raise Problem(f"Шаг «{name}» завершился с ошибкой (код {code}).")

def step_rec(name):
    rec = dict(name=name, state="running", started=time.time(), lines=[], seconds=0)
    for r in PUBLISH["steps"]:
        if r["state"] == "running": r["state"] = "done"; r["seconds"] = round(time.time() - r["started"])
    PUBLISH["steps"].append(rec); return rec

def live_size(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "deck-editor", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r: return int(r.headers.get("Content-Length") or 0)

def check_live(url, want, minutes=12):
    """The live PDF must be the one just built: same size as the local file. Polls for up to 12 minutes."""
    rec = step_rec("Проверяю PDF на сайте"); t0 = time.time(); last = None
    while time.time() - t0 < minutes * 60:
        try: last = live_size(url); rec["lines"] = [f"на сайте {round(last / 1048576, 2)} MB, нужно {round(want / 1048576, 2)} MB"]
        except Exception as e: rec["lines"] = [f"{type(e).__name__}: {str(e)[:120]}"]
        if last == want: rec["lines"].append("совпадает"); return
        time.sleep(15)
    raise Problem(f"За {minutes} минут PDF на сайте так и не обновился (на сайте {round((last or 0) / 1048576, 2)} MB, локально {round(want / 1048576, 2)} MB).")

def publish_job(message):
    PUBLISH.update(running=True, started=time.time(), steps=[], result=None)
    try:
        for step in publish_steps(message): run_step(step)
        check_live(LIVE_PDF, (ROOT / PDF).stat().st_size)
        for r in PUBLISH["steps"]:
            if r["state"] == "running": r["state"] = "done"; r["seconds"] = round(time.time() - r["started"])
        PUBLISH["result"] = dict(ok=True, seconds=round(time.time() - PUBLISH["started"]), url=LIVE_PDF, **pdf_info())
    except Exception as e:
        for r in PUBLISH["steps"]:
            if r["state"] == "running": r["state"] = "failed"; r["seconds"] = round(time.time() - r["started"])
        PUBLISH["result"] = dict(ok=False, error=str(e) if isinstance(e, Problem) else f"{type(e).__name__}: {e}", seconds=round(time.time() - PUBLISH["started"]))
    finally:
        PUBLISH["running"] = False; BUILD["lock"].release()

def api_publish(body):
    message = str(body.get("message") or "").strip().replace("\r", "")[:300] or "Правки из редактора"
    if not BUILD["lock"].acquire(blocking=False): raise Problem("Сборка или публикация уже идёт — дождитесь её окончания.", 409)
    if not (ROOT / PDF).exists(): BUILD["lock"].release(); raise Problem("Нет собранного PDF — сначала «Сохранить и собрать PDF».")
    threading.Thread(target=publish_job, args=(message,), daemon=True).start()
    return dict(ok=True, started=True)

def publish_status():
    steps = [dict(name=r["name"], state=r["state"], seconds=r["seconds"] if r["state"] != "running" else round(time.time() - r["started"]),
                  tail=r["lines"][-6:], note=r.get("note")) for r in PUBLISH["steps"]]
    return dict(running=PUBLISH["running"], seconds=round(time.time() - PUBLISH["started"]) if PUBLISH["started"] else 0, steps=steps, result=PUBLISH["result"])


# ---------- pictures ----------

def open_image(p):
    """The picture as a browser shows it: turned according to the EXIF orientation."""
    return ImageOps.exif_transpose(Image.open(p))

def has_alpha(im):
    if im.mode not in ("RGBA", "LA", "PA") and "transparency" not in im.info: return False
    return im.convert("RGBA").getchannel("A").getextrema()[0] < 255

def master(p):
    """The 2400 px master of a SOLO frame (ads/solo/src/…-2k.webp) when it is the same picture, else the file itself — full-bleed pages need the pixels."""
    k2 = ROOT / "ads" / "solo" / "src" / (p.stem + "-2k.webp")
    if rel(p).startswith("photo/solo/") and k2.is_file():
        try:
            (w, h), (W, H) = open_image(p).size, Image.open(k2).size
            if abs(w / h - W / H) < 0.005 and W > w: return k2
        except OSError: pass
    return p

def _gray(im, box=None, n=40):
    im = im.convert("RGBA"); im = Image.alpha_composite(Image.new("RGBA", im.size, (128, 128, 128, 255)), im).convert("L")
    return im.resize((n, n), Image.BILINEAR, box=box)

def guess_box(orig, cur, crops):
    """Where the pre-cropped copy `cur` sits in its original, as fractions of the original, or None. The editor's own crops are on record;
    the generator's copies in review/lb/ carry the framing in their names (see pic() in src/build-team-pdf.py) — every reading of a name
    is checked against the pixels, so a changed naming scheme costs nothing but the starting position of «Кадр»."""
    if orig == cur: return [0, 0, 1, 1]
    rec = crops.get(rel(cur))
    if rec and rec.get("src") == rel(orig): return rec["box"]
    try: o = open_image(orig); c = open_image(cur)
    except OSError: return None
    (W, H), (w, h) = o.size, c.size
    sizes = [(W, H)]; k2 = master(orig)
    if k2 != orig: sizes.append(Image.open(k2).size)
    cands = []
    m = re.search(r"-\d+x\d+-box(\d+)-(\d+)-(\d+)-(\d+)$", cur.stem)
    if m:
        x0, y0, x1, y1 = map(int, m.groups())
        cands += [(x0 / sw, y0 / sh, x1 / sw, y1 / sh) for sw, sh in sizes if x1 <= sw and y1 <= sh]
    m = re.search(r"-(\d+)x(\d+)-(\d+)-(\d+)-z(\d+)(-2k)?$", cur.stem)
    if m:
        fw, fh, px, py, z = [int(v) for v in m.groups()[:5]]
        cw, ch = (W, W * fh / fw) if W * fh / fw <= H else (H * fw / fh, H)
        cw, ch = cw * 100 / z, ch * 100 / z; x0, y0 = (W - cw) * px / 100, (H - ch) * py / 100
        cands.append((x0 / W, y0 / H, (x0 + cw) / W, (y0 + ch) / H))
    cands.append((0, 0, 1, 1))
    best, target = None, _gray(c)
    for b in cands:
        if not (-0.001 <= b[0] < b[2] <= 1.001 and -0.001 <= b[1] < b[3] <= 1.001): continue
        if abs((b[2] - b[0]) * W / ((b[3] - b[1]) * H) / (w / h) - 1) > 0.03: continue
        d = ImageStat.Stat(ImageChops.difference(_gray(o, (b[0] * W, b[1] * H, b[2] * W, b[3] * H)), target)).mean[0]
        if d < 9 and (best is None or d < best[0]): best = (d, b)
    return [round(min(1, max(0, v)), 5) for v in best[1]] if best else None

def api_picinfo(q):
    """Size and transparency of an original, and where the picture shown now (cur) sits in it — the starting point of «Кадр»."""
    orig = picture(q.get("orig")); cur = safe_path(q.get("cur") or "")
    im = open_image(orig); W, H = im.size
    with FILES: crops = read_json(CROPS, {}) if CROPS.exists() else {}
    box = guess_box(orig, cur, crops) if cur and cur.is_file() and cur.suffix.lower() in PICS else None
    mw = Image.open(master(orig)).size[0]
    return dict(ok=True, w=W, h=H, alpha=has_alpha(im), box=box, px=mw)

def api_crop(body):
    """A part of a picture (box = x0, y0, x1, y1 as fractions of the source) → img/edit/<name>-<hash>.jpg at 200 ppi for a slot w_mm wide.
    Transparent sources stay PNG; for them the box may reach beyond the picture (the margin is transparent)."""
    src = picture(body.get("src"))
    try:
        box = [float(v) for v in body.get("box")]; w_mm = float(body.get("w_mm")); assert len(box) == 4
    except (TypeError, ValueError, AssertionError): raise Problem("Неверные параметры кадра.")
    if not (0 < w_mm <= 600) or any(v != v or abs(v) > 6 for v in box): raise Problem("Неверные параметры кадра.")
    hi = master(src); im = open_image(hi); alpha = has_alpha(im); W, H = im.size
    if not alpha: box = [min(1.0, max(0.0, v)) for v in box]
    if box[2] - box[0] < 0.005 or box[3] - box[1] < 0.005: raise Problem("Кадр слишком мал.")
    px = (round(box[0] * W), round(box[1] * H), round(box[2] * W), round(box[3] * H))
    im = im.convert("RGBA" if alpha else "RGB").crop(px)             # outside the picture an RGBA crop is transparent
    src_px = im.width; tw = max(1, round(w_mm / 25.4 * PPI))
    if im.width > tw: im = im.resize((tw, max(1, round(tw * im.height / im.width))), Image.LANCZOS)
    key = hashlib.sha1("|".join([rel(src), str(hi.stat().st_mtime_ns), ",".join(f"{v:.5f}" for v in box), f"{w_mm:.2f}"]).encode()).hexdigest()[:10]
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", src.stem).strip("-")[:60] or "pic"
    out = EDIT_DIR / f"{stem}-{key}{'.png' if alpha else '.jpg'}"
    buf = io.BytesIO()
    if alpha: im.save(buf, "PNG", optimize=True)
    else: im.save(buf, "JPEG", quality=84, optimize=True, progressive=True)
    write_atomic(out, buf.getvalue())
    with FILES:
        crops = read_json(CROPS, {}) if CROPS.exists() else {}
        crops[rel(out)] = dict(src=rel(src), box=[round(v, 5) for v in box], w_mm=round(w_mm, 2))
        write_atomic(CROPS, json.dumps(crops, ensure_ascii=False, indent=1) + "\n")
    return dict(ok=True, path=rel(out), w=im.width, h=im.height, ppi=round(src_px / (w_mm / 25.4)), kb=round(len(buf.getvalue()) / 1024))

def api_uncrop(body):
    """Deletes re-framed pictures the editor no longer needs — only files under img/edit/ that are on record in crops.json."""
    paths = body.get("paths") if isinstance(body.get("paths"), list) else []
    gone = []
    with FILES:
        crops = read_json(CROPS, {}) if CROPS.exists() else {}
        for rp in paths:
            p = safe_path(str(rp)) if isinstance(rp, str) else None
            if not p or rel(p) not in crops or not rel(p).startswith("img/edit/") or p.parent != EDIT_DIR: continue
            crops.pop(rel(p), None)
            try: p.unlink(); gone.append(rel(p))
            except OSError: pass
        if CROPS.exists(): write_atomic(CROPS, json.dumps(crops, ensure_ascii=False, indent=1) + "\n")
    return dict(ok=True, deleted=gone)

TRANSLIT = dict(zip("абвгґдеєёжзиіїйклмнопрстуфхцчшщъыьэюя", "a b v g g d e ie e zh z i i i i k l m n o p r s t u f kh ts ch sh shch  y  e iu ia".split(" ")))

def api_upload(name, data):
    """A person's own picture → photo/user/<latin-name>.<ext>. Turned upright if the camera recorded a rotation: PIL crops raw pixels."""
    if not data: raise Problem("Файл пустой.")
    try: im = Image.open(io.BytesIO(data)); im.load()
    except Exception: raise Problem("Этот файл не открывается как картинка. Подходят JPEG, PNG и WebP (HEIC с телефона сначала сохраните как JPEG).")
    ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}.get(im.format)
    if not ext or im.getexif().get(0x0112, 1) != 1 or getattr(im, "n_frames", 1) > 1:
        im = ImageOps.exif_transpose(im); alpha = has_alpha(im); buf = io.BytesIO()
        if alpha: im.convert("RGBA").save(buf, "PNG", optimize=True); ext = ".png"
        else: im.convert("RGB").save(buf, "JPEG", quality=92, optimize=True); ext = ".jpg"
        data = buf.getvalue()
    stem = "".join(TRANSLIT.get(ch, ch) for ch in pathlib.PurePath(str(name).replace("\\", "/")).stem.lower())
    stem = re.sub(r"[^a-z0-9]+", "-", stem).strip("-")[:60] or "foto"
    n = 1
    while True:
        out = USER_DIR / f"{stem}{'' if n == 1 else '-' + str(n)}{ext}"
        if not out.exists() or out.read_bytes() == data: break
        n += 1
    if not out.exists(): write_atomic(out, data)
    return dict(ok=True, path=rel(out), w=im.width, h=im.height)

def api_library():
    """Pictures a page can take. The resized copies for the site (…-480.webp, …-800.webp, …-1200.webp) are left out when the full one is here."""
    out = []
    for d, title in LIBRARY:
        folder = ROOT / d
        if not folder.is_dir(): continue
        files = sorted((f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in PICS and not f.name.startswith(".")), key=lambda f: f.name.lower())
        stems = {f.stem for f in files}
        for f in files:
            m = re.match(r"(.+)-(480|800|1200)$", f.stem)
            if m and m.group(1) in stems: continue
            st = f.stat(); out.append(dict(f=rel(f), dir=d, group=title, name=f.name, kb=round(st.st_size / 1024), v=int(st.st_mtime)))
    return dict(ok=True, groups=[t for _, t in LIBRARY], files=out)

def thumb(p):
    st = p.stat(); key = hashlib.sha1(f"{rel(p)}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:16]
    for ext in (".jpg", ".png"):
        if (THUMBS / (key + ext)).exists(): return THUMBS / (key + ext)
    im = Image.open(p)
    if im.format == "JPEG": im.draft("RGB", (480, 480))
    im = ImageOps.exif_transpose(im); alpha = has_alpha(im); im = im.convert("RGBA" if alpha else "RGB"); im.thumbnail((240, 240), Image.LANCZOS)
    buf = io.BytesIO()
    if alpha: im.save(buf, "PNG", optimize=True)
    else: im.save(buf, "JPEG", quality=80, optimize=True)
    out = THUMBS / (key + (".png" if alpha else ".jpg")); write_atomic(out, buf.getvalue())
    return out


# ---------- versions: named snapshots of the edits file and the built PDF (local, review/ is not in git) ----------
VERS = ROOT / "review" / "deck-versions"
VID_OK = re.compile(r"^[0-9]{8}-[0-9]{6}-[a-z0-9-]{1,40}$")

def version_dir(vid):
    if not isinstance(vid, str) or not VID_OK.match(vid): raise Problem("Такой версии нет.", 404)
    d = VERS / vid
    if not d.is_dir(): raise Problem("Такой версии нет.", 404)
    return d

def version_slug(name):
    t = "".join(TRANSLIT.get(c, c) for c in name.lower())
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40]
    return t or "versiia"

def edits_digest(data=None):
    if data is None: data = EDITS.read_bytes() if EDITS.exists() else b"{}"
    try: obj = json.loads(data.decode("utf-8") if isinstance(data, bytes) else data)
    except ValueError: obj = None
    return hashlib.sha1(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest() if obj is not None else hashlib.sha1(data).hexdigest()

def version_meta(d):
    m = read_json(d / "meta.json", {}) if (d / "meta.json").exists() else {}
    pdf = d / "deck.pdf"
    return dict(id=d.name, name=m.get("name") or d.name, note=m.get("note") or "", created=m.get("created") or int(d.stat().st_mtime), pages=m.get("pages"),
                pdf=("/" + rel(pdf)) if pdf.exists() else None, pdf_mb=round(pdf.stat().st_size / 1048576, 1) if pdf.exists() else None,
                thumb=("/" + rel(d / "thumb.jpg")) if (d / "thumb.jpg").exists() else None, digest=m.get("digest"))

def api_versions():
    cur = edits_digest(); out = []
    if VERS.is_dir():
        for d in sorted(VERS.iterdir(), reverse=True):
            if d.is_dir() and VID_OK.match(d.name): v = version_meta(d); v["current"] = v["digest"] == cur; out.append(v)
    return dict(ok=True, versions=out, current=cur)

def version_thumb(src, dst):
    try:
        import fitz
        doc = fitz.open(str(src)); pix = doc[0].get_pixmap(matrix=fitz.Matrix(0.35, 0.35)); pix.save(str(dst)); doc.close()
    except Exception: pass

def api_version_save(body):
    name = str(body.get("name") or "").strip()[:80] or time.strftime("Версия %d.%m %H:%M")
    note = str(body.get("note") or "").strip()[:500]
    if BUILD["running"]: raise Problem("Идёт сборка — сохраните версию, когда она закончится.", 409)
    vid = time.strftime("%Y%m%d-%H%M%S") + "-" + version_slug(name)
    d = VERS / vid; d.mkdir(parents=True, exist_ok=True)
    with FILES:
        data = EDITS.read_bytes() if EDITS.exists() else b'{"pages": {}, "hidden": [], "order": []}\n'
        write_atomic(d / "edits.json", data)
    pdf = ROOT / PDF
    if pdf.exists(): shutil.copy2(pdf, d / "deck.pdf"); version_thumb(pdf, d / "thumb.jpg")
    pages = None
    try: pages = len([p for p in load_pages().get("pages", []) if not p.get("hidden")])
    except Problem: pass
    write_atomic(d / "meta.json", json.dumps(dict(name=name, note=note, created=int(time.time()), pages=pages, digest=edits_digest(data), pdf_time=pdf_info().get("pdf_time")), ensure_ascii=False, indent=1))
    return dict(ok=True, version=version_meta(d))

def api_version_load(body):
    d = version_dir(body.get("id"))
    if not (d / "edits.json").exists(): raise Problem("В этой версии нет файла правок.", 500)
    if not BUILD["lock"].acquire(blocking=False): raise Problem("Сборка или публикация уже идёт — дождитесь её окончания.", 409)
    try:
        with FILES: write_atomic(EDITS, (d / "edits.json").read_bytes())
        deck = load_pages(); t0 = time.time()
        try: code, lines = run_builder(builder_command(deck))
        except OSError as e: code, lines = -1, [f"{type(e).__name__}: {e}"]
        tail = "\n".join(lines[-40:]); took = round(time.time() - t0)
        if code != 0: return dict(ok=False, saved=True, error=f"Правки версии восстановлены, но сборка PDF завершилась с ошибкой (код {code}).", log_tail=tail, seconds=took)
        state, issues = layout_report(lines)
        return dict(ok=True, saved=True, layout=state, issues=issues, log_tail=tail, seconds=took, **pdf_info())
    finally: BUILD["lock"].release()

def api_version_delete(body):
    d = version_dir(body.get("id")); shutil.rmtree(d); return dict(ok=True)

def api_version_rename(body):
    d = version_dir(body.get("id")); m = read_json(d / "meta.json", {}) if (d / "meta.json").exists() else {}
    name = str(body.get("name") or "").strip()[:80]; note = body.get("note")
    if name: m["name"] = name
    if isinstance(note, str): m["note"] = note.strip()[:500]
    write_atomic(d / "meta.json", json.dumps(m, ensure_ascii=False, indent=1)); return dict(ok=True, version=version_meta(d))


# ---------- http ----------

# ─── content edits of the corporate landing ─────────────────────────────────────────────────────────────────────────────────
import html.parser as _hp
CORP_TAGS = {"b", "i", "em", "strong", "br", "u", "s", "small", "sup", "sub", "span", "a"}
CORP_ATTRS = {"a": {"href", "target", "rel"}, "span": {"class"}}

class _Sanitize(_hp.HTMLParser):
    """Edited HTML from the page keeps only inline formatting: other tags are dropped (their text stays), every on* attribute and
    javascript: link goes."""
    def __init__(self): super().__init__(convert_charrefs=False); self.out = []
    def handle_starttag(self, tag, attrs):
        if tag not in CORP_TAGS: return
        ok = []
        for k, v in attrs:
            if k not in CORP_ATTRS.get(tag, set()) or v is None: continue
            if k == "href" and not re.match(r"^(https?:|mailto:|tel:|#|/)", v.strip(), re.I): continue
            ok.append(f' {k}="{v.replace(chr(34), "&quot;")}"')
        self.out.append(f"<{tag}{''.join(ok)}>" if tag != "br" else "<br>")
    def handle_startendtag(self, tag, attrs): self.handle_starttag(tag, attrs)
    def handle_endtag(self, tag):
        if tag in CORP_TAGS and tag != "br": self.out.append(f"</{tag}>")
    def handle_data(self, d): self.out.append(d.replace("<", "&lt;"))
    def handle_entityref(self, n): self.out.append(f"&{n};")
    def handle_charref(self, n): self.out.append(f"&#{n};")

def corp_clean(h):
    p = _Sanitize(); p.feed(str(h)); p.close(); return "".join(p.out)[:20000]

KEY_RE = re.compile(r"^[a-z0-9-]{1,80}$")
CORP_PAGES = ("b2b-deck", "b2b-team-main")                               # the pages that take edits; each keeps its own file data/corp/pages/<slug>.json
def corp_page(name): return name if name in CORP_PAGES else "b2b-deck"

def api_corp_save(body):
    """POST /api/corp: the full set of overrides {text: {key: {html}}, img: {key: {src}}}; written atomically, the previous file kept in history/."""
    text = body.get("text") or {}; img = body.get("img") or {}
    if not isinstance(text, dict) or not isinstance(img, dict): raise Problem("Очікую text і img як словники.")
    page = corp_page(str(body.get("page") or ""))
    out = {"page": page, "text": {}, "img": {}, "saved": time.strftime("%Y-%m-%dT%H:%M:%S")}
    for k, v in text.items():
        if KEY_RE.match(str(k)) and isinstance(v, dict) and isinstance(v.get("html"), str): out["text"][k] = {"html": corp_clean(v["html"])}
    for k, v in img.items():
        src = (v or {}).get("src") if isinstance(v, dict) else None
        if KEY_RE.match(str(k)) and isinstance(src, str) and re.match(r"^(https?://[^\s\"'<>]+|/pub/corp/[a-z0-9._-]+)$", src): out["img"][k] = {"src": src}
    (CORP_DIR / "pages").mkdir(parents=True, exist_ok=True); (CORP_DIR / "history").mkdir(exist_ok=True)
    f = CORP_DIR / "pages" / f"{page}.json"
    if f.exists(): shutil.copy(f, CORP_DIR / "history" / f"{page}-{time.strftime('%Y%m%d-%H%M%S')}.json")
    write_atomic(f, json.dumps(out, ensure_ascii=False, indent=1).encode("utf-8"))
    return dict(ok=True, page=page, text=len(out["text"]), img=len(out["img"]), saved=out["saved"])

def api_corp_upload(name, data, base):
    """POST /api/corp-upload?name=…: a picture for the landing → data/corp/<latin-name>.jpg|png (≤ 2000 px), served as /pub/corp/<file>."""
    if not data: raise Problem("Файл порожній.")
    try: im = Image.open(io.BytesIO(data)); im.load()
    except Exception: raise Problem("Це не відкривається як картинка. Підходять JPEG, PNG і WebP.")
    im = ImageOps.exif_transpose(im); im.thumbnail((2000, 2000))
    buf = io.BytesIO()
    if has_alpha(im): im.convert("RGBA").save(buf, "PNG", optimize=True); ext = ".png"
    else: im.convert("RGB").save(buf, "JPEG", quality=88, optimize=True, progressive=True); ext = ".jpg"
    data = buf.getvalue()
    stem = "".join(TRANSLIT.get(ch, ch) for ch in pathlib.PurePath(str(name).replace("\\", "/")).stem.lower())
    stem = re.sub(r"[^a-z0-9]+", "-", stem).strip("-")[:50] or "foto"
    CORP_DIR.mkdir(parents=True, exist_ok=True)
    out = CORP_DIR / f"{stem}-{time.strftime('%Y%m%d-%H%M%S')}{ext}"
    write_atomic(out, data)
    return dict(ok=True, src=f"{base}/pub/corp/{out.name}", w=im.width, h=im.height)

# ─── early-access registrations of the KRAЇNA EDEM × OBIIMY landing ─────────────────────────────────────────────────────────
EDEM_DIR = ROOT / "data" / "edem"
def api_edem_register(body, ip="", origin="", base=""):
    """POST /api/edem from the landing: one JSON line per registration or order on the volume (data/edem/registrations.jsonl).
    An order (kind=order, from edem.obiimy.world since 04.11.2026) also carries city, branch (Nova Poshta), qty, comment and total;
    since 06.11.2026 it gets a reference (EDEM-date-time-xxxx), the server's own amount, and — when WayForPay is configured —
    the signed Purchase fields the browser posts to secure.wayforpay.com (returnUrl on the landing's own origin, serviceUrl here)."""
    t = lambda k, n: str(body.get(k) or "").strip()[:n]
    name, phone = t("name", 120), t("phone", 60)
    if len(name) < 2 or len(phone) < 5: raise Problem("Потрібні ім’я та телефон.")
    kind = "order" if body.get("kind") == "order" else "register"
    if kind == "order" and len(t("city", 80)) < 2: raise Problem("Потрібне місто.")   # the branch is optional since 17.11.2026 (the client); the manager asks for it when it is missing
    rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "name": name, "phone": phone, "email": t("email", 120),
           "interest": t("interest", 80), "note": t("note", 1000), "page": t("page", 200), "ip": ip}
    out = dict(ok=True)
    if kind == "order":
        try: qty = min(5, max(1, int(t("qty", 3) or 1)))
        except ValueError: qty = 1
        ref = f"EDEM-{time.strftime('%Y%m%d-%H%M%S')}-{os.urandom(2).hex()}"
        lang = "en" if t("lang", 2) == "en" or "-en" in t("page", 200).split("?")[0][-12:] else "uk"
        rec.update(city=t("city", 80), branch=t("branch", 120), qty=str(qty), comment=t("comment", 300), total=t("total", 30), ref=ref, amount=qty * EDEM_PRICE, lang=lang)
        out["ref"] = ref
        if WFP_ACCOUNT and WFP_SECRET and origin in CORP_ORIGINS and base:
            # the reference rides in the returnUrl too: a cancelled payment comes back without a body
            ret = f"{origin}/thank-you-edem/?lang={lang}&ref={ref}" if "edem.obiimy.world" in origin else f"{origin}/pay/return?lang={lang}&ref={ref}"   # the Edem host returns to its thank-you page (16.11.2026); other origins keep the old route
            out["pay"] = wfp_purchase(rec, ret, f"{base}/api/wfp"); out["url"] = WFP_PAY_URL; rec["pay"] = "wayforpay"
    EDEM_DIR.mkdir(parents=True, exist_ok=True)
    with open(EDEM_DIR / ("orders.jsonl" if kind == "order" else "registrations.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")   # orders apart from the early-access registrations (06.11)
    if kind == "order" and keycrm.configured():   # 14.11.2026: the order goes to KeyCRM too (source «лендинг»), off the request thread; failures land in data/edem/keycrm.jsonl
        threading.Thread(target=keycrm.push_order, args=(dict(rec), EDEM_PRICE), daemon=True).start()
    return out

def _jsonl(name):
    f = EDEM_DIR / name
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.exists() else []

def wfp_sign(parts):
    """WayForPay's merchantSignature: HMAC-MD5 (hex) with the secret key over the values joined with «;» (UTF-8)."""
    import hmac
    return hmac.new(WFP_SECRET.encode("utf-8"), ";".join(str(x) for x in parts).encode("utf-8"), hashlib.md5).hexdigest()

def wfp_purchase(rec, return_url, service_url):
    """The fields of the Purchase form for one order (https://wiki.wayforpay.com/en/view/852102): one product line, the
    quantity from the order, amount = qty × price in UAH; the signature covers account, domain, reference, date, amount,
    currency and the product arrays, in that order."""
    qty = int(rec["qty"]); amount = qty * EDEM_PRICE; date = int(time.time())
    fields = {"merchantAccount": WFP_ACCOUNT, "merchantDomainName": WFP_DOMAIN, "merchantAuthType": "SimpleSignature", "merchantTransactionSecureType": "AUTO",
              "orderReference": rec["ref"], "orderDate": date, "amount": amount, "currency": "UAH",
              "productName[]": EDEM_PRODUCT, "productCount[]": qty, "productPrice[]": EDEM_PRICE,
              "clientFirstName": rec["name"], "clientPhone": rec["phone"], "clientEmail": rec.get("email") or "", "clientCity": rec.get("city") or "",
              "language": "EN" if rec.get("lang") == "en" else "UA", "returnUrl": return_url, "serviceUrl": service_url, "orderTimeout": 49000}
    fields["merchantSignature"] = wfp_sign([WFP_ACCOUNT, WFP_DOMAIN, rec["ref"], date, amount, "UAH", EDEM_PRODUCT, qty, EDEM_PRICE])
    return {k: v for k, v in fields.items() if v != ""}

def api_wfp_callback(body):
    """POST /api/wfp from WayForPay (serviceUrl) after a payment attempt: the signature is checked over
    merchantAccount;orderReference;amount;currency;authCode;cardPan;transactionStatus;reasonCode, the result is appended to
    data/edem/payments.jsonl, and the required acknowledgement {orderReference, status: accept, time, signature} goes back —
    otherwise WayForPay keeps retrying for four days."""
    import hmac
    if not WFP_SECRET: raise Problem("WayForPay не налаштовано.", 503)
    g = lambda k: "" if body.get(k) is None else str(body.get(k))
    expect = wfp_sign([g(k) for k in ("merchantAccount", "orderReference", "amount", "currency", "authCode", "cardPan", "transactionStatus", "reasonCode")])
    if not hmac.compare_digest(expect, g("merchantSignature")): raise Problem("Невірний підпис.", 403)
    if g("merchantAccount") != WFP_ACCOUNT: raise Problem("Чужий акаунт.", 403)
    rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "ref": g("orderReference")[:60], "status": g("transactionStatus")[:40], "amount": g("amount")[:20], "currency": g("currency")[:8],
           "cardPan": g("cardPan")[:24], "cardType": g("cardType")[:20], "paymentSystem": g("paymentSystem")[:30], "reasonCode": g("reasonCode")[:10], "reason": g("reason")[:120],
           "fee": g("fee")[:20], "processingDate": g("processingDate")[:20], "email": g("email")[:120], "phone": g("phone")[:40]}
    EDEM_DIR.mkdir(parents=True, exist_ok=True)
    with open(EDEM_DIR / "payments.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    sys.stderr.write(f"{time.strftime('%H:%M:%S')}  wayforpay {rec['ref']} {rec['status']} {rec['amount']} {rec['currency']}\n")
    if rec["status"] == "Approved" and FB_PIXEL_ID and FB_CAPI_TOKEN:   # the server-side Purchase for Meta, off the request thread (16.11.2026)
        threading.Thread(target=fb_capi_purchase, args=(dict(rec), edem_order(rec["ref"])), daemon=True).start()
    if rec["status"] == "Approved" and keycrm.configured():   # the card payment becomes a «paid» payment line on the KeyCRM order (refunds stay manual)
        try: amount = float(rec["amount"])
        except ValueError: amount = 0
        threading.Thread(target=keycrm.add_payment, args=(rec["ref"], amount, "paid", f"WayForPay {rec['ref']}" + (f", картка {rec['cardPan']}" if rec["cardPan"] else "") + (f", {rec['paymentSystem']}" if rec["paymentSystem"] else "")), daemon=True).start()
    now = int(time.time())
    return {"orderReference": rec["ref"], "status": "accept", "time": now, "signature": wfp_sign([rec["ref"], "accept", now])}

def edem_payment(ref):
    """The latest WayForPay result of an order, or None."""
    rows = [r for r in _jsonl("payments.jsonl") if r.get("ref") == ref]
    return rows[-1] if rows else None

def api_edem_status(ref):
    """GET /api/edem-status?ref=… for the page the visitor returns to: only the payment state, no personal data."""
    if not re.match(r"^EDEM-[0-9]{8}-[0-9]{6}-[0-9a-f]{4}$", ref or ""): raise Problem("Невідоме замовлення.", 404)
    p = edem_payment(ref); o = edem_order(ref)
    st = (p or {}).get("status") or ""
    try: qty = int(o.get("qty") or 1)
    except ValueError: qty = 1
    amount = None
    try: amount = float((p or {}).get("amount") or o.get("amount") or 0) or None
    except ValueError: pass
    return dict(ok=True, ref=ref, status="paid" if st == "Approved" else "declined" if st in ("Declined", "Expired") else "refunded" if st.startswith("Refund") or st == "Voided" else "pending" if p else "new",
                amount=amount, qty=qty, price=EDEM_PRICE, currency="UAH", sku=keycrm.SKU or "88-91-D")   # the thank-you page's purchase event (16.11.2026): the sum and the quantity, no personal data

def edem_rows():
    """Registrations and orders together (orders written before 06.11 sit in registrations.jsonl with kind=order), each order
    with its latest WayForPay result under `payment`."""
    rows = _jsonl("registrations.jsonl") + _jsonl("orders.jsonl"); pays = _jsonl("payments.jsonl")
    last = {}
    for p in pays: last[p["ref"]] = p
    for r in rows:
        if r.get("ref"): r["payment"] = last.get(r["ref"])
    return rows, pays

def api_edem_list():
    rows, pays = edem_rows()
    return dict(ok=True, count=len(rows), rows=rows, payments=len(pays))

PAY_WORDS = {"Approved": ("Оплачено", "#1f7a3a"), "Declined": ("Відхилено", "#b3261e"), "Expired": ("Прострочено", "#b3261e"), "Pending": ("В обробці", "#8a6a12"),
             "InProcessing": ("В обробці", "#8a6a12"), "inProcessing": ("В обробці", "#8a6a12"), "WaitingAuthComplete": ("Очікує підтвердження", "#8a6a12"),
             "Refunded": ("Повернено", "#555"), "Voided": ("Скасовано", "#555"), "RefundInProcessing": ("Повернення…", "#555")}

def edem_orders_page(csv=False):
    """GET /edem-orders?key=… — the orders of the Trypillia scarf as a page for the manager (newest first, the payment state from
    WayForPay beside each) or, with &csv=1, the same as a CSV for a spreadsheet."""
    import html as _h, csv as _csv, io as _io
    rows, _ = edem_rows()
    orders = sorted([r for r in rows if r.get("kind") == "order"], key=lambda r: r.get("at", ""), reverse=True)
    cols = [("at", "Час"), ("ref", "№"), ("name", "Ім’я"), ("phone", "Телефон"), ("email", "Email"), ("city", "Місто"), ("branch", "Відділення НП"), ("qty", "К-сть"), ("amount", "Сума, грн"),
            ("pay_status", "Оплата"), ("pay_card", "Картка"), ("pay_at", "Час оплати"), ("comment", "Коментар"), ("lang", "Мова"), ("page", "Сторінка")]
    def cell(r, k):
        p = r.get("payment") or {}
        if k == "pay_status": return PAY_WORDS.get(p.get("status"), (p.get("status") or ("без оплати" if r.get("pay") != "wayforpay" else "не оплачено"), "#777"))[0]
        if k == "pay_card": return p.get("cardPan") or ""
        if k == "pay_at": return p.get("at") or ""
        if k == "amount": return r.get("amount") if r.get("amount") is not None else r.get("total", "")
        return r.get(k, "")
    if csv:
        buf = _io.StringIO(); w = _csv.writer(buf); w.writerow([t for _, t in cols])
        for r in orders: w.writerow([cell(r, k) for k, _ in cols])
        return ("\ufeff" + buf.getvalue()).encode("utf-8"), "text/csv; charset=utf-8"
    paid = sum(1 for r in orders if (r.get("payment") or {}).get("status") == "Approved")
    trs = ""
    for r in orders:
        p = r.get("payment") or {}; st, color = PAY_WORDS.get(p.get("status"), (None, "#777"))
        tds = ""
        for k, _ in cols:
            v = _h.escape(str(cell(r, k)))
            if k == "pay_status": v = f'<b style="color:{color}">{v}</b>'
            if k == "phone": v = f'<a href="tel:{_h.escape(str(r.get("phone", "")))}">{v}</a>'
            if k == "page": v = v.replace("https://", "").split("?")[0][:40]
            tds += f"<td>{v}</td>"
        trs += f'<tr class="{"ok" if st == "Оплачено" else ""}">{tds}</tr>'
    page = f"""<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>Замовлення · Trypillia — The Art of Origins</title>
<style>body{{margin:0;padding:24px;font:14px/1.4 -apple-system,Segoe UI,Roboto,sans-serif;color:#1b1613;background:#f7f1e6}} h1{{font-size:22px;margin:0 0 6px}} p{{margin:0 0 16px;color:#5a5048}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:13px}} th,td{{padding:8px 10px;border-bottom:1px solid #e6dfd2;text-align:left;vertical-align:top;white-space:nowrap}} th{{background:#efe7d8;position:sticky;top:0}} td:nth-child(13){{white-space:normal;min-width:180px}}
tr.ok td{{background:#f3faf4}} a{{color:#7b1f24}} .tools a{{margin-right:16px;font-weight:600}}</style></head><body>
<h1>Замовлення хустки «Trypillia — The Art of Origins»</h1>
<p>Усього {len(orders)} · оплачено {paid} · стан оплати — з WayForPay (оновлюється, коли приходить сповіщення після оплати). <span class="tools"><a href="?key=KEY&amp;csv=1">Завантажити CSV</a><a href="javascript:location.reload()">Оновити</a></span></p>
<table><thead><tr>{"".join(f"<th>{t}</th>" for _, t in cols)}</tr></thead><tbody>{trs or '<tr><td colspan="15">Замовлень ще немає.</td></tr>'}</tbody></table>
</body></html>"""
    return page.encode("utf-8"), "text/html; charset=utf-8"

class Handler(SimpleHTTPRequestHandler):
    server_version = "DeckEditor/1"
    extensions_map = dict(SimpleHTTPRequestHandler.extensions_map, **{".webp": "image/webp", ".woff2": "font/woff2", ".woff": "font/woff", ".svg": "image/svg+xml",
                                                                    ".mjs": "text/javascript", ".js": "text/javascript", ".json": "application/json", ".pdf": "application/pdf"})

    def log_message(self, fmt, *args):
        if os.environ.get("DECK_EDITOR_LOG") or (args and str(args[0]).startswith("POST")) or (len(args) > 1 and str(args[1])[:1] in "45"):
            sys.stderr.write("%s  %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def local(self, post=False):
        """Only this machine's browser, and only the editor's own page for anything that writes: another site open in the browser
        must not be able to save edits or start a build through a request to 127.0.0.1. With a password (Railway) any host is
        allowed, but a write must still come from the editor's own origin."""
        hdr = self.headers.get("Host") or ""
        host = hdr.rsplit(":", 1)[0] if ":" in hdr and not hdr.endswith("]") else hdr
        origin = self.headers.get("Origin")
        if PASSWORD or PUBLIC:
            if post and origin and urllib.parse.urlsplit(origin).netloc != hdr: return False
            return True
        if host not in ("127.0.0.1", "localhost", "[::1]"): return False
        if post and origin and urllib.parse.urlsplit(origin).hostname not in ("127.0.0.1", "localhost", "::1"): return False
        return True

    def keyed(self, q):
        """The sync and discounts pages change live prices, and the editor on Railway is public — they need the manager's key
        (CORP_EDIT_PASSWORD, the same as /edem-orders) as ?key= or X-Key, unless the whole editor already sits behind Basic auth."""
        import hmac, base64
        if PASSWORD: return True
        if not CORP_PASSWORD: return not PUBLIC                      # local use without any key is fine; public without a key — no
        if hmac.compare_digest(q.get("key") or self.headers.get("X-Key") or "", CORP_PASSWORD): return True
        a = self.headers.get("Authorization") or ""                    # or the browser's login dialog: user obiimy, password = the key (the client, 14.11)
        if a.startswith("Basic "):
            try:
                user, _, pw = base64.b64decode(a[6:].strip()).decode("utf-8").partition(":")
                if hmac.compare_digest(pw, CORP_PASSWORD): return True   # any user name (08.12.2026: the owner typed the key at the «Портрет» dialog, which says «логін будь-який», and was refused)
            except Exception: pass
        return False

    def guest(self, q):
        """The advertisers' simple password (GUEST_PASSWORD): ?key=… or the browser's login dialog with any user name."""
        import hmac, base64
        if not GUEST_PASSWORD: return False
        if hmac.compare_digest(q.get("key") or "", GUEST_PASSWORD): return True
        a = self.headers.get("Authorization") or ""
        if a.startswith("Basic "):
            try: user, _, pw = base64.b64decode(a[6:].strip()).decode("utf-8").partition(":"); return hmac.compare_digest(pw, GUEST_PASSWORD)
            except Exception: pass
        return False

    def sets_user(self):
        """The «Набори» page and feed have a login and password of their own (SETS_LOGIN, SETS_PASSWORD), HTTP Basic: the browser's login
        dialog, or https://login:password@host/sets.xml for a system that fetches the feed. The advertisers' guest password does not open it."""
        import hmac, base64
        if not (SETS_LOGIN and SETS_PASSWORD): return False
        a = self.headers.get("Authorization") or ""
        if a.startswith("Basic "):
            try: user, _, pw = base64.b64decode(a[6:].strip()).decode("utf-8").partition(":")
            except Exception: return False
            return hmac.compare_digest(user.encode("utf-8"), SETS_LOGIN.encode("utf-8")) & hmac.compare_digest(pw.encode("utf-8"), SETS_PASSWORD.encode("utf-8"))
        for part in (self.headers.get("Cookie") or "").split(";"):      # or the cookie of the page's own login form (the client, 26.11: no browser dialog appeared)
            k, _, v = part.strip().partition("=")
            if k == "obiimy_sets" and hmac.compare_digest(v.encode("utf-8"), self.sets_token().encode("utf-8")): return True
        return False

    @staticmethod
    def sets_token():
        """What the login form's cookie holds: an HMAC of the login under the password — no state on the server, and a new password ends the old sessions."""
        import hmac, hashlib
        return hmac.new(SETS_PASSWORD.encode("utf-8"), ("sets:" + SETS_LOGIN).encode("utf-8"), hashlib.sha256).hexdigest()

    def sets_login_page(self, wrong=False):
        """The login form of «Набори» — shown instead of the browser's Basic dialog, which some browsers do not open."""
        self.send_bytes(setsfeed.login_page(wrong).encode("utf-8"), "text/html; charset=utf-8", 401)

    def sets_login_post(self):
        import hmac
        try: n = int(self.headers.get("Content-Length") or 0)
        except ValueError: n = -1
        if n < 0 or n > 4096: return self.send_error(413)
        f = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace")).items()}
        ok = bool(SETS_LOGIN and SETS_PASSWORD) and (hmac.compare_digest((f.get("login") or "").strip().encode("utf-8"), SETS_LOGIN.encode("utf-8"))
                                                     & hmac.compare_digest((f.get("password") or "").encode("utf-8"), SETS_PASSWORD.encode("utf-8")))
        if not ok:
            time.sleep(1); return self.sets_login_page(wrong=True)
        self.send_response(303); self.send_header("Location", "/sets")
        self.send_header("Set-Cookie", "obiimy_sets=%s; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax%s" % (self.sets_token(), "; Secure" if PUBLIC else ""))
        self.send_header("Content-Length", "0"); self.end_headers()

    def brand_user(self):
        """The «Бренд» page: its own login and password (BRAND_LOGIN, BRAND_PASSWORD) — the cookie of its login form or HTTP Basic.
        The advertisers' guest password does not open it."""
        import hmac, base64
        if not (BRAND_LOGIN and BRAND_PASSWORD): return False
        a = self.headers.get("Authorization") or ""
        if a.startswith("Basic "):
            try: user, _, pw = base64.b64decode(a[6:].strip()).decode("utf-8").partition(":")
            except Exception: return False
            return hmac.compare_digest(user.encode("utf-8"), BRAND_LOGIN.encode("utf-8")) & hmac.compare_digest(pw.encode("utf-8"), BRAND_PASSWORD.encode("utf-8"))
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "obiimy_brand" and hmac.compare_digest(v.encode("utf-8"), self.brand_token().encode("utf-8")): return True
        return False

    @staticmethod
    def brand_token():
        import hmac, hashlib
        return hmac.new(BRAND_PASSWORD.encode("utf-8"), ("brand:" + BRAND_LOGIN).encode("utf-8"), hashlib.sha256).hexdigest()

    def brand_login_page(self, wrong=False):
        self.send_bytes(brandpage.login_page(wrong).encode("utf-8"), "text/html; charset=utf-8", 401)

    def brand_login_post(self):
        import hmac
        try: n = int(self.headers.get("Content-Length") or 0)
        except ValueError: n = -1
        if n < 0 or n > 4096: return self.send_error(413)
        f = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace")).items()}
        ok = bool(BRAND_LOGIN and BRAND_PASSWORD) and (hmac.compare_digest((f.get("login") or "").strip().encode("utf-8"), BRAND_LOGIN.encode("utf-8"))
                                                       & hmac.compare_digest((f.get("password") or "").encode("utf-8"), BRAND_PASSWORD.encode("utf-8")))
        if not ok:
            time.sleep(1); return self.brand_login_page(wrong=True)
        self.send_response(303); self.send_header("Location", "/brand")
        self.send_header("Set-Cookie", "obiimy_brand=%s; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax%s" % (self.brand_token(), "; Secure" if PUBLIC else ""))
        self.send_header("Content-Length", "0"); self.end_headers()

    def stats_redirect(self):
        """Where Google sends the manager back: this service's own /stats/oauth (both addresses are registered in the OAuth client)."""
        return os.environ.get("GA4_REDIRECT") or ("%s://%s/stats/oauth" % ("https" if PUBLIC else "http", self.headers.get("Host") or "localhost"))

    def stats_oauth(self, q):
        """GET /stats/oauth?code=…&state=… — the end of «Подключить Google Analytics»: the code becomes a refresh token on the volume."""
        import html
        def page(text, status=200):
            body = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Статистика</title>'
                    '<body style="font:16px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;background:#f7f3ec;color:#141110;padding:48px 24px;max-width:560px;margin:0 auto">'
                    '<p>%s</p><p><a href="/stats" style="color:#141110">Открыть «Статистику»</a></p></body>' % text).encode("utf-8")
            self.send_bytes(body, "text/html; charset=utf-8", status)
        if not statspanel.state_ok(q.get("state"), CORP_PASSWORD): return page("Ссылка устарела или выдана не этим сервисом. Начните подключение заново со страницы «Статистика».", 400)
        if q.get("error") or not q.get("code"): return page("Google не дал доступа (%s)." % html.escape(q.get("error") or "нет кода"), 400)
        try: statspanel.exchange(q["code"], self.stats_redirect())
        except Exception as e:
            sys.stderr.write("stats oauth: %s\n" % e); return page("Не удалось подключить Google Analytics: %s" % html.escape(str(e)[:300]), 502)
        page("Google Analytics подключён.")

    def need_key(self, guest=False, sets=False):
        self.send_response(401); self.send_header("WWW-Authenticate", 'Basic realm="%s", charset="UTF-8"' % ("OBIIMY sets" if sets else "OBIIMY"))   # a realm of its own, so the browser does not offer the guest password here
        body = ("Потрібен вхід: логін і пароль сторінки «Товари й набори»." if sets else "Потрібен вхід: логін будь-який, пароль — ключ команди." if not guest else "Потрібен вхід: логін будь-який, пароль — від OBIIMY.").encode("utf-8")
        self.send_header("Content-Type", "text/plain; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def authed(self):
        """HTTP Basic auth when DECK_EDITOR_PASSWORD is set (any user name); /pub/* is public — the site fetches the published PDF."""
        if not PASSWORD or urllib.parse.urlsplit(self.path).path.startswith("/pub/"): return True
        a = self.headers.get("Authorization") or ""
        if a.startswith("Basic "):
            try:
                import base64, hmac
                user, _, pw = base64.b64decode(a[6:].strip()).decode("utf-8").partition(":")
                if hmac.compare_digest(pw, PASSWORD): return True
            except Exception: pass
        self.send_response(401); self.send_header("WWW-Authenticate", 'Basic realm="Obiimy deck editor", charset="UTF-8"'); self.send_header("Content-Length", "0"); self.end_headers()
        return False

    def send_bytes(self, data, ctype, status=200, cache="no-store"):
        self.send_response(status); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache); self.end_headers()
        if self.command != "HEAD": self.wfile.write(data)

    def send_sets_xml(self, q, scope="sets"):
        """The gift sets feed (src/setsfeed.py), or with scope "all" every product; ?download=1 → saved as a file. 503 while there is no feed yet."""
        data = setsfeed.xml(scope)
        if not data: return self.send_bytes("Файл ще не зібрано — спробуйте за хвилину.".encode("utf-8"), "text/plain; charset=utf-8", 503)
        self.send_response(200); self.send_header("Content-Type", "application/xml; charset=utf-8"); self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", "no-store")
        if q.get("download") == "1": self.send_header("Content-Disposition", 'attachment; filename="%s"' % ("obiimy-products.xml" if scope == "all" else "obiimy-sets.xml"))
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(data)

    def send_json(self, obj, status=200): self.send_bytes(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", status)

    def end_headers(self):
        if not any(h.lower().startswith(b"cache-control") for h in getattr(self, "_headers_buffer", [])): self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def translate_path(self, path):
        p = safe_path(urllib.parse.urlsplit(path).path)
        return str(p) if p and p.is_file() else str(ROOT / ".nothing")

    def list_directory(self, path):
        self.send_error(404, "Not found"); return None

    def api(self, fn):
        try: self.send_json(fn())
        except Problem as e: self.send_json(dict(ok=False, error=str(e)), e.status)
        except Exception as e:
            sys.stderr.write(f"{type(e).__name__}: {e}\n")
            self.send_json(dict(ok=False, error=f"Внутренняя ошибка редактора: {type(e).__name__}: {e}"), 500)

    def corp_cors(self):
        o = self.headers.get("Origin") or ""
        if o in CORP_ORIGINS: self.send_header("Access-Control-Allow-Origin", o); self.send_header("Vary", "Origin")

    def corp_pub(self, u):
        """/pub/corp.json and /pub/corp/<file>: public, read-only — the site server and the landing read them from any origin."""
        if u.path == "/pub/corp.json":
            page = corp_page({k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}.get("page", ""))
            f = CORP_DIR / "pages" / f"{page}.json"; data = f.read_bytes() if f.is_file() else b'{"text": {}, "img": {}}'
            self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers()
            if self.command != "HEAD": self.wfile.write(data)
            return True
        if u.path.startswith("/pub/corp/"):
            name = u.path[len("/pub/corp/"):]
            f = CORP_DIR / name if re.match(r"^[a-z0-9._-]+$", name) else None
            if not f or not f.is_file(): self.send_error(404, "No such file"); return True
            ctype = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp"}.get(f.suffix, "application/octet-stream")
            data = f.read_bytes(); self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "public, max-age=31536000, immutable"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers()   # any origin may read the published pictures (the Horoshop admin pulls blog covers from here, 17.11.2026)
            if self.command != "HEAD": self.wfile.write(data)
            return True
        return False

    def do_GET(self):
        u0 = urllib.parse.urlsplit(self.path)
        if u0.path == "/pub/corp.json" or u0.path.startswith("/pub/corp/"): self.corp_pub(u0); return
        if not self.authed(): return
        if not self.local(): return self.send_error(403, "Local use only")
        u = urllib.parse.urlsplit(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if u.path == "/pub/deck.pdf":
            f = PUBLISHED / "deck.pdf"
            if not f.is_file(): return self.send_error(404, "Not published yet")
            return self.send_bytes(f.read_bytes(), "application/pdf", cache="no-cache")
        if u.path in ("/", "/index.html") and (self.headers.get("Host") or "").startswith("marketing."):   # marketing.obiimy.world opens on the audience portrait (the client, 15.11.2026)
            self.send_response(302); self.send_header("Location", "/portrait" + (("?" + u.query) if u.query else "")); self.send_header("Cache-Control", "no-store"); self.end_headers(); return
        if u.path in ("/", "/index.html", "/deck"): return self.send_bytes(marketingnav.wrap(UI.read_text(encoding="utf-8"), "deck", editor=True).encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/edem-list":
            import hmac
            if not CORP_PASSWORD or not hmac.compare_digest(q.get("key") or "", CORP_PASSWORD): return self.send_json(dict(ok=False, error="Потрібен ключ."), 401)
            return self.api(api_edem_list)
        if u.path == "/api/wfp": return self.send_json(dict(ok=True, configured=bool(WFP_ACCOUNT and WFP_SECRET), account=WFP_ACCOUNT[:3] + "…" if WFP_ACCOUNT else "", domain=WFP_DOMAIN, price=EDEM_PRICE))   # a health check: is WayForPay set up here, and at which unit price?
        if u.path == "/api/keycrm": return self.send_json(dict(ok=True, configured=keycrm.configured(), source_id=keycrm.SOURCE_ID, sku=keycrm.SKU, payment_method=keycrm.PAYMENT_METHOD_ID or keycrm.PAYMENT_METHOD, delivery_service_id=keycrm.DELIVERY_SERVICE_ID))   # is KeyCRM set up here? (no key shown)
        if u.path == "/edem-orders":
            import hmac
            if not CORP_PASSWORD or not hmac.compare_digest(q.get("key") or "", CORP_PASSWORD): return self.send_json(dict(ok=False, error="Потрібен ключ."), 401)
            data, ctype = edem_orders_page(csv=q.get("csv") == "1")
            if ctype.startswith("text/html"): data = data.replace(b"?key=KEY", ("?key=" + urllib.parse.quote(q.get("key") or "")).encode("utf-8"))
            self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", "no-store")
            if ctype.startswith("text/csv"): self.send_header("Content-Disposition", 'attachment; filename="edem-orders.csv"')
            self.end_headers(); return self.wfile.write(data)
        if u.path == "/api/edem-status":
            try: data = json.dumps(api_edem_status(q.get("ref") or ""), ensure_ascii=False).encode("utf-8"); status = 200
            except Problem as e: data = json.dumps(dict(ok=False, error=str(e)), ensure_ascii=False).encode("utf-8"); status = e.status
            self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store"); self.corp_cors(); self.end_headers(); return self.wfile.write(data)
        if u.path == "/login":   # «Вхід для команди» in the guest menu: asks for the key, then opens the same start page with the full menu
            if not self.keyed(q): return self.need_key()
            self.send_response(302); self.send_header("Location", "/portrait"); self.send_header("Cache-Control", "no-store"); self.end_headers(); return
        if (u.path in ("/portrait", "/contacts", "/api/contacts", "/partners", "/api/partners", "/wedding", "/shopify-tasks") or u.path.startswith("/wedding/")) and not (self.keyed(q) or self.guest(q)): return self.need_key(guest=True)
        if u.path in ("/brand", "/brand/obiimy-brand.zip") and not (self.keyed(q) or self.brand_user()): return self.brand_login_page()   # its own login form; the guest password does not open it
        if u.path in ("/sets", "/api/sets", "/sets.xml", "/products.xml") and not (self.keyed(q) or self.sets_user()):
            return self.sets_login_page() if u.path == "/sets" else self.need_key(sets=True)   # the page → its own form; the feed → 401 Basic, for systems
        if u.path == "/portrait": return self.send_bytes(marketingnav.wrap(portraitpage.PAGE, "portrait", guest=not self.keyed(q)).encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/partners": return self.send_bytes(marketingnav.wrap(partnerspage.PAGE, "partners", guest=not self.keyed(q)).encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/partners": return self.api(partnerspage.rows)
        if u.path == "/shopify-tasks": return self.send_bytes(marketingnav.wrap(shoptaskspage.PAGE, "shoptasks", guest=not self.keyed(q)).encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/wedding": return self.send_bytes(marketingnav.wrap(weddingpage.PAGE, "wedding", guest=not self.keyed(q)).encode("utf-8"), "text/html; charset=utf-8")
        if u.path.startswith("/wedding/") and u.path.endswith(".pdf"):   # the proposals for wedding salons (weddingpage.PDFS): a download, or ?inline=1 to read it in the tab
            got = weddingpage.pdf(u.path[len("/wedding/"):])
            if got is None: return self.send_bytes("PDF не знайдено".encode("utf-8"), "text/plain; charset=utf-8", 404)
            data, name = got
            self.send_response(200); self.send_header("Content-Type", "application/pdf"); self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Disposition", ("inline" if q.get("inline") == "1" else "attachment") + f'; filename="{name}"'); self.end_headers(); self.wfile.write(data); return
        if u.path == "/sets": return self.send_bytes(marketingnav.wrap(setsfeed.PAGE, "sets", guest=False if self.keyed(q) else ("sets",)).encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/sets": return self.api(lambda: setsfeed.state(force=q.get("refresh") == "1"))
        if u.path == "/sets.xml": return self.send_sets_xml(q)
        if u.path == "/products.xml": return self.send_sets_xml(q, "all")   # 22.12.2026: every product of the storefront, the same login
        if u.path == "/brand": return self.send_bytes(marketingnav.wrap(brandpage.PAGE, "brand", guest=False if self.keyed(q) else ("brand",)).encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/brand/obiimy-brand.zip":
            data = brandpage.zip_bytes()
            self.send_response(200); self.send_header("Content-Type", "application/zip"); self.send_header("Content-Length", str(len(data))); self.send_header("Content-Disposition", 'attachment; filename="obiimy-brand.zip"'); self.send_header("Cache-Control", "no-store"); self.end_headers(); return self.wfile.write(data)
        if u.path == "/contacts": return self.send_bytes(marketingnav.wrap(customerspanel.CONTACTS_PAGE, "contacts", guest=not self.keyed(q)).encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/contacts": return self.api(customerspanel.contacts)   # open for now (the client, 14.11): the advertisers read it without a login
        if u.path in ("/sync", "/discounts", "/promo", "/api/promo", "/api/promo/usage", "/popup", "/popup/preview", "/api/popup", "/customers", "/api/sync", "/api/discounts", "/api/discounts/log", "/api/discounts/drafts", "/api/customers") and not self.keyed(q): return self.need_key()
        if u.path == "/stats/oauth": return self.stats_oauth(q)                 # Google comes back here without the key: the signed `state` stands in for it
        if u.path in ("/stats", "/api/stats", "/api/stats/status", "/stats/connect") and not self.keyed(q): return self.need_key()
        if u.path == "/stats": return self.send_bytes(marketingnav.wrap(statspanel.PAGE, "stats").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/stats/status": return self.api(statspanel.status)
        if u.path == "/api/stats":
            try: return self.send_json(statspanel.report(q))
            except statspanel.StatsError as e: return self.send_json(dict(ok=False, error=str(e), connected=statspanel.connected()), e.status)
            except Exception as e:
                sys.stderr.write(f"stats: {type(e).__name__}: {e}\n"); return self.send_json(dict(ok=False, error=f"Внутренняя ошибка: {type(e).__name__}: {e}"), 500)
        if u.path == "/stats/connect":
            if not statspanel.configured(): return self.send_bytes("GA4_PROPERTY_ID / GA4_CLIENT_ID / GA4_CLIENT_SECRET не заданы.".encode("utf-8"), "text/plain; charset=utf-8", 409)
            self.send_response(302); self.send_header("Location", statspanel.auth_url(self.stats_redirect(), statspanel.state(CORP_PASSWORD))); self.send_header("Cache-Control", "no-store"); self.end_headers(); return
        if u.path in ("/b2b", "/api/b2b", "/b2b-plan", "/b2b-report") and not self.keyed(q): return self.need_key()
        if u.path in ("/year", "/api/year", "/api/year/stock", "/api/year/reorder", "/api/year/status", "/api/year/review", "/ai", "/api/ai/chats", "/api/ai/chat") and not self.keyed(q): return self.need_key()
        if u.path == "/year": return self.send_bytes(marketingnav.wrap(yearpanel.PAGE, "year").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/year": return self.api(lambda: yeardata.analysis(q.get("year") if (q.get("year") or "").isdigit() else None))
        if u.path == "/api/year/stock": return self.api(yeardata.stock)
        if u.path == "/api/year/reorder": return self.api(lambda: dict(ok=True, **yeardata.reorder(dict(days=90, limit=25, sort=q.get("sort") if q.get("sort") in ("risk", "dead") else "risk"))))
        if u.path == "/api/year/status": return self.api(yeardata.status)
        if u.path == "/api/year/review": return self.api(yearpanel.review)
        if u.path == "/ai": return self.send_bytes(marketingnav.wrap(aimarketer.PAGE, "ai").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/ai/chats": return self.api(aimarketer.chats)
        if u.path == "/api/ai/chat": return self.api(lambda: aimarketer.chat_view(q.get("id") or ""))
        if u.path in ("/budget", "/api/budget", "/api/budget/rate") and not self.keyed(q): return self.need_key()
        if u.path == "/budget": return self.send_bytes(marketingnav.wrap(budgetpanel.PAGE, "budget").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/budget":   # a broken state file comes back as 500 with what to do, not as an empty budget
            try: budgetpanel.load()
            except budgetpanel.Problem as e: return self.send_json(dict(ok=False, error=str(e)), e.status)
            return self.api(budgetpanel.payload)
        if u.path == "/api/budget/rate":
            try: d = q.get("date") or ""; r = budgetpanel.rate(q.get("cur") or "", d); return self.send_json(dict(ok=bool(r), rate=r, date=min(d, budgetpanel.now().strftime("%Y-%m-%d"))))
            except budgetpanel.Problem as e: return self.send_json(dict(ok=False, error=str(e)), e.status)
        if u.path == "/b2b": return self.send_bytes(marketingnav.wrap(b2bpanel.PAGE, "b2b").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/b2b-plan": return self.send_bytes(marketingnav.wrap(b2bplan.PAGE, "b2bplan").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/b2b-report": return self.send_bytes(marketingnav.wrap(b2breview.page(), "b2breport").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/b2b": return self.api(b2bpanel.report)
        if u.path == "/customers": return self.send_bytes(marketingnav.wrap(customerspanel.PAGE, "customers").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/customers": return self.api(customerspanel.customers)
        if u.path == "/api/discounts/log": return self.api(lambda: dict(ok=True, entries=discountpanel.log_entries(store=q.get("store"))))
        if u.path == "/api/discounts/drafts": return self.api(lambda: dict(ok=True, drafts=discountpanel.drafts_list()))
        if u.path == "/promo": return self.send_bytes(marketingnav.wrap(promopanel.PAGE, "promo").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/popup": return self.send_bytes(marketingnav.wrap(popuppanel.PAGE, "popup").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/popup/preview": return self.send_bytes(popuppanel.preview(q).encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/popup": return self.api(popuppanel.state)
        if u.path == "/api/promo": return self.api(promopanel.codes)
        if u.path == "/api/promo/usage": return self.api(lambda: promopanel.usage(q.get("code")))
        if u.path == "/sync": return self.send_bytes(marketingnav.wrap(syncpanel.PAGE, "sync").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/sync": return self.api(syncpanel.state)
        if u.path == "/discounts": return self.send_bytes(marketingnav.wrap(discountpanel.PAGE, "discounts").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/discounts": return self.api(lambda: (discountpanel.shop_rows if q.get("store") == "shopify" else discountpanel.rows)(q.get("refresh") == "1"))
        if u.path == "/api/pages": return self.api(api_pages)
        if u.path == "/api/library": return self.api(api_library)
        if u.path == "/api/versions": return self.api(api_versions)
        if u.path == "/api/picinfo": return self.api(lambda: api_picinfo(q))
        if u.path == "/api/status":
            return self.send_json(dict(ok=True, running=BUILD["running"], seconds=round(time.time() - BUILD["started"]) if BUILD["running"] else 0,
                                       last=(BUILD["lines"] or [""])[-1][:200], publish=publish_status()))
        if u.path == "/api/thumb":
            try:
                t = thumb(picture(q.get("f")))
                return self.send_bytes(t.read_bytes(), "image/png" if t.suffix == ".png" else "image/jpeg", cache="max-age=604800" if q.get("v") else "no-cache")
            except Problem as e: return self.send_error(e.status, "No such picture")
            except Exception as e: return self.send_error(500, type(e).__name__)
        if u.path.startswith("/api/"): return self.send_error(404, "Not found")
        return super().do_GET()

    def do_HEAD(self):
        u0 = urllib.parse.urlsplit(self.path)
        if u0.path == "/pub/corp.json" or u0.path.startswith("/pub/corp/"): self.corp_pub(u0); return
        if not self.authed(): return
        if not self.local(): return self.send_error(403, "Local use only")
        if urllib.parse.urlsplit(self.path).path == "/pub/deck.pdf":
            f = PUBLISHED / "deck.pdf"
            if not f.is_file(): return self.send_error(404, "Not published yet")
            self.send_response(200); self.send_header("Content-Type", "application/pdf"); self.send_header("Content-Length", str(f.stat().st_size)); self.send_header("Cache-Control", "no-cache"); self.end_headers(); return
        return super().do_HEAD()

    CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "86400"}

    def do_OPTIONS(self):
        # the KP generator on the site asks this service for a PDF: a cross-origin POST, so the browser asks first
        p = urllib.parse.urlsplit(self.path).path
        if p in ("/api/corp", "/api/corp-upload", "/api/edem"):
            self.send_response(204); self.corp_cors()
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS"); self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Corp-Key"); self.send_header("Access-Control-Max-Age", "86400")
            self.send_header("Content-Length", "0"); self.end_headers(); return
        if p != "/api/kp-pdf": return self.send_error(404, "Not found")
        self.send_response(204)
        for k, v in self.CORS.items(): self.send_header(k, v)
        self.send_header("Content-Length", "0"); self.end_headers()

    def selection_pdf(self, body):
        """POST /discounts/pdf {store, title, rows} → the rows the «Знижки» page shows, as a compact A4 table with dollar prices."""
        try: doc, title, n = discountpanel.selection_html(body)
        except ValueError as e: return self.send_json(dict(ok=False, error=str(e)), 400)
        except Exception as e:
            sys.stderr.write(f"selection pdf: {type(e).__name__}: {e}\n"); return self.send_json(dict(ok=False, error=f"{type(e).__name__}: {e}"[:300]), 500)
        with tempfile.TemporaryDirectory() as td:
            src = pathlib.Path(td) / "selection.html"; out = pathlib.Path(td) / "selection.pdf"; src.write_text(doc, encoding="utf-8")
            r = subprocess.run([tool("node"), str(ROOT / "src" / "html-pdf.mjs"), str(src), str(out)], cwd=ROOT, capture_output=True, text=True, timeout=240)
            if r.returncode or not out.exists():
                sys.stderr.write(r.stderr[-2000:] + "\n"); return self.send_json(dict(ok=False, error="Chromium не зібрав PDF: " + (r.stderr.strip().splitlines() or ["?"])[-1][:200]), 500)
            # no image re-encoding here: the table carries 120 px thumbnails only, and PyMuPDF's rewrite crashed the process on them (05.12.2026)
            pdf = out.read_bytes()
        name = "obiimy-" + (re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "selection") + time.strftime("-%Y%m%d")
        self.send_response(200); self.send_header("Content-Type", "application/pdf"); self.send_header("Content-Length", str(len(pdf))); self.send_header("Cache-Control", "no-store")
        self.send_header("X-File-Name", name); self.send_header("Content-Disposition", f'attachment; filename="{name}.pdf"'); self.end_headers(); self.wfile.write(pdf)

    def kp_pdf(self, data):
        """POST /api/kp-pdf with the proposal's state (JSON): kp.html is rendered by Chromium with that state and the A4 PDF comes back.
        Read-only, so any origin may ask; the page itself is built from src/build-kp.py when missing."""
        try: state = json.loads(data.decode("utf-8")); assert isinstance(state, dict)
        except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Стан пропозиції не розібрати."), 400)
        html = ROOT / "kp.html"
        if not html.exists(): subprocess.run([sys.executable, str(ROOT / "src" / "build-kp.py")], cwd=ROOT, capture_output=True, timeout=120)
        if not html.exists(): return self.send_json(dict(ok=False, error="Немає kp.html — генератор не зібрано."), 500)
        with tempfile.TemporaryDirectory() as td:
            st = pathlib.Path(td) / "state.json"; out = pathlib.Path(td) / "kp.pdf"
            st.write_text(json.dumps(state, ensure_ascii=False))
            r = subprocess.run([tool("node"), str(ROOT / "review" / "pp" / "kp-pdf.mjs"), str(st), str(out), str(html)], cwd=ROOT, capture_output=True, text=True, timeout=180)
            if r.returncode or not out.exists():
                sys.stderr.write(r.stderr[-2000:] + "\n"); return self.send_json(dict(ok=False, error="Chromium не зібрав PDF: " + (r.stderr.strip().splitlines() or ["?"])[-1][:200]), 500)
            try:        # Chromium embeds the photographs losslessly (20 MB for three pages): re-encode them as JPEG at 200 dpi
                import fitz
                d = fitz.open(out); d.rewrite_images(dpi_threshold=201, dpi_target=200, quality=85, lossy=True, lossless=True, set_to_gray=False)
                small = pathlib.Path(td) / "kp-small.pdf"; d.save(small, garbage=4, deflate=True); d.close(); out = small
            except Exception as e: sys.stderr.write(f"pdf compression skipped: {e}\n")
            pdf = out.read_bytes()
        self.send_response(200); self.send_header("Content-Type", "application/pdf"); self.send_header("Content-Length", str(len(pdf))); self.send_header("Cache-Control", "no-store")
        for k, v in self.CORS.items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(pdf)

    def do_POST(self):
        u = urllib.parse.urlsplit(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if u.path == "/api/kp-pdf":
            try: n = int(self.headers.get("Content-Length") or 0)
            except ValueError: n = -1
            if n < 0 or n > 80 * 1048576: return self.send_json(dict(ok=False, error="Запит завеликий (понад 80 МБ)."), 413)
            return self.kp_pdf(self.rfile.read(n))
        if u.path in ("/api/corp", "/api/corp-upload"): return self.corp_post(u, q)
        if u.path == "/api/edem": return self.edem_post()
        if u.path == "/api/wfp": return self.wfp_post()
        if u.path == "/sets/login": return self.sets_login_post()
        if u.path == "/brand/login": return self.brand_login_post()
        if not self.authed(): return
        if not self.local(post=True): return self.send_error(403, "Local use only")
        try: n = int(self.headers.get("Content-Length") or 0)
        except ValueError: n = -1
        if n < 0 or n > 80 * 1048576: return self.send_json(dict(ok=False, error="Файл слишком большой (больше 80 МБ)."), 413)
        data = self.rfile.read(n)
        if u.path in ("/api/sync", "/api/popup", "/api/popup/install", "/api/promo", "/api/promo/toggle", "/api/promo/update", "/api/promo/archive", "/api/promo/delete", "/api/discounts", "/api/discounts/rollback", "/api/discounts/pages", "/discounts/pdf", "/api/discounts/drafts", "/api/discounts/drafts/delete", "/api/customers/refresh") and not self.keyed(q): return self.need_key()
        if u.path == "/api/customers/refresh": return self.api(lambda: customerspanel.refresh(full=q.get("full") == "1"))
        if u.path == "/api/budget":   # every rule of the budget is checked in budgetpanel.apply; a broken one comes back with the reason
            if not self.keyed(q): return self.need_key()
            try: return self.send_json(budgetpanel.apply(json.loads(data.decode("utf-8") or "{}")))
            except budgetpanel.Problem as e: return self.send_json(dict(ok=False, error=str(e), **e.extra), e.status)
            except ValueError: return self.send_json(dict(ok=False, error="Невірний запит."), 400)
        if u.path in ("/api/year/refresh", "/api/year/review", "/api/ai/chat", "/api/ai/delete", "/api/ai/restore", "/api/ai/stop"):
            if not self.keyed(q): return self.need_key()
            if u.path == "/api/year/refresh": return self.api(lambda: yeardata.refresh(full=q.get("full") == "1"))
            if u.path == "/api/year/review":
                try: return self.send_json(yearpanel.save_review(data))
                except (ValueError, UnicodeDecodeError) as e: return self.send_json(dict(ok=False, error=str(e) or "Невірний текст."), 400)
            try: body = json.loads(data.decode("utf-8") or "{}"); assert isinstance(body, dict)
            except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запит не розібрати."), 400)
            if u.path == "/api/ai/delete": return self.api(lambda: aimarketer.delete_chat(body.get("id") or ""))
            if u.path == "/api/ai/restore": return self.api(lambda: aimarketer.restore_chat(body.get("id") or ""))
            if u.path == "/api/ai/stop": return self.api(lambda: aimarketer.stop_chat(body.get("id") or ""))
            return aimarketer.serve_sse(self, body)
        if u.path in ("/api/b2b/costs", "/api/b2b/snapshot", "/api/b2b/report-review"):
            if not self.keyed(q): return self.need_key()
            try:
                if u.path == "/api/b2b/snapshot": return self.send_json(b2bpanel.save_snapshot(data))
                if u.path == "/api/b2b/report-review": return self.send_json(b2breview.save(data))
                return self.send_json(b2bpanel.save_costs(json.loads(data.decode("utf-8") or "{}")))
            except b2bpanel.Problem as e: return self.send_json(dict(ok=False, error=str(e)), e.status)
            except ValueError: return self.send_json(dict(ok=False, error="Невірний запит."), 400)
        if u.path == "/api/sync": return self.api(syncpanel.start)
        if u.path in ("/api/popup", "/api/popup/install"):
            try: body = json.loads(data.decode("utf-8") or "{}"); assert isinstance(body, dict)
            except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запит не розібрати."), 400)
            who = dict(ip=(self.headers.get("X-Forwarded-For") or self.client_address[0] or "").split(",")[0].strip(), ua=(self.headers.get("User-Agent") or "")[:120])
            return self.api(lambda: popuppanel.install(body, who) if u.path.endswith("/install") else popuppanel.save(body, who))
        if u.path in ("/api/promo", "/api/promo/toggle", "/api/promo/update", "/api/promo/archive", "/api/promo/delete"):
            try: body = json.loads(data.decode("utf-8")); assert isinstance(body, dict)
            except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запит не розібрати."), 400)
            who = dict(ip=(self.headers.get("X-Forwarded-For") or self.client_address[0] or "").split(",")[0].strip(), ua=(self.headers.get("User-Agent") or "")[:120])
            fn = {"/api/promo": promopanel.create, "/api/promo/toggle": promopanel.toggle, "/api/promo/update": promopanel.update, "/api/promo/archive": promopanel.archive, "/api/promo/delete": promopanel.delete}[u.path]
            return self.api(lambda: fn(body, who))
        if u.path == "/discounts/pdf":
            try: body = json.loads(data.decode("utf-8")); assert isinstance(body, dict)
            except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запит не розібрати."), 400)
            return self.selection_pdf(body)
        if u.path == "/api/discounts/pages":
            try: body = json.loads(data.decode("utf-8")); assert isinstance(body, dict)
            except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запит не розібрати."), 400)
            return self.api(lambda: discountpanel.shop_page_create(body))
        if u.path in ("/api/discounts/drafts", "/api/discounts/drafts/delete"):
            try: body = json.loads(data.decode("utf-8")); assert isinstance(body, dict)
            except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запит не розібрати."), 400)
            return self.api(lambda: discountpanel.draft_delete(body) if u.path.endswith("/delete") else discountpanel.draft_save(body))
        if u.path in ("/api/discounts", "/api/discounts/rollback"):
            try: body = json.loads(data.decode("utf-8")); assert isinstance(body, dict)
            except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запит не розібрати."), 400)
            who = dict(ip=(self.headers.get("X-Forwarded-For") or self.client_address[0] or "").split(",")[0].strip(), ua=(self.headers.get("User-Agent") or "")[:120])
            return self.api(lambda: discountpanel.rollback(body, who) if u.path.endswith("/rollback") else discountpanel.apply(body, who))
        if u.path == "/api/upload": return self.api(lambda: api_upload(q.get("name") or "foto", data))
        routes = {"/api/save": api_save, "/api/crop": api_crop, "/api/publish": api_publish, "/api/version/save": api_version_save, "/api/version/load": api_version_load, "/api/version/delete": api_version_delete, "/api/version/rename": api_version_rename}
        if u.path not in routes: return self.send_error(404, "Not found")
        if "application/json" not in (self.headers.get("Content-Type") or ""): return self.send_json(dict(ok=False, error="Ожидается JSON."), 415)
        try: body = json.loads(data.decode("utf-8")); assert isinstance(body, dict)
        except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запрос не разобрать."), 400)
        return self.api(lambda: routes[u.path](body))

    def corp_post(self, u, q):
        """Writes from the landing (cms.js on corporate.obiimy.world or the Railway host): the origin must be one of ours and, when
        CORP_EDIT_PASSWORD is set, the X-Corp-Key header must match."""
        def reply(obj, status=200):
            data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store"); self.corp_cors(); self.end_headers(); self.wfile.write(data)
        origin = self.headers.get("Origin") or ""
        if origin and origin not in CORP_ORIGINS: return reply(dict(ok=False, error="Чужий сайт."), 403)
        if CORP_PASSWORD:
            import hmac
            if not hmac.compare_digest(self.headers.get("X-Corp-Key") or "", CORP_PASSWORD): return reply(dict(ok=False, error="Невірний пароль редагування."), 401)
        try: n = int(self.headers.get("Content-Length") or 0)
        except ValueError: n = -1
        if n < 0 or n > 40 * 1048576: return reply(dict(ok=False, error="Завеликий запит (понад 40 МБ)."), 413)
        data = self.rfile.read(n)
        try:
            if u.path == "/api/corp-upload":
                base = ("https://" if self.headers.get("X-Forwarded-Proto") == "https" else "http://") + (self.headers.get("Host") or f"127.0.0.1:{PORT}")
                return reply(api_corp_upload(q.get("name") or "foto", data, base))
            body = json.loads(data.decode("utf-8")); assert isinstance(body, dict)
            return reply(api_corp_save(body))
        except (ValueError, AssertionError): return reply(dict(ok=False, error="Запит не розібрати."), 400)
        except Problem as e: return reply(dict(ok=False, error=str(e)), e.status)
        except Exception as e:
            sys.stderr.write(f"{type(e).__name__}: {e}\n"); return reply(dict(ok=False, error=f"Помилка редактора: {type(e).__name__}"), 500)

    def edem_post(self):
        """A registration from the landing: our origins only, no password (it is a public form), 16 KB max."""
        def reply(obj, status=200):
            data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store"); self.corp_cors(); self.end_headers(); self.wfile.write(data)
        origin = self.headers.get("Origin") or ""
        if origin and origin not in CORP_ORIGINS: return reply(dict(ok=False, error="Чужий сайт."), 403)
        try: n = int(self.headers.get("Content-Length") or 0)
        except ValueError: n = -1
        if n < 0 or n > 16384: return reply(dict(ok=False, error="Завеликий запит."), 413)
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8")); assert isinstance(body, dict)
            base = ("https://" if self.headers.get("X-Forwarded-Proto") == "https" else "http://") + (self.headers.get("Host") or f"127.0.0.1:{PORT}")
            return reply(api_edem_register(body, self.headers.get("X-Forwarded-For") or self.client_address[0], origin, base))
        except (ValueError, AssertionError): return reply(dict(ok=False, error="Запит не розібрати."), 400)
        except Problem as e: return reply(dict(ok=False, error=str(e)), e.status)
        except Exception as e:
            sys.stderr.write(f"{type(e).__name__}: {e}\n"); return reply(dict(ok=False, error="Помилка сервера."), 500)

    def wfp_post(self):
        """The payment result from WayForPay's servers (JSON, no browser origin): checked by signature, acknowledged as the
        service expects; any problem is answered with its status so the service retries later."""
        try: n = int(self.headers.get("Content-Length") or 0)
        except ValueError: n = -1
        if n < 0 or n > 65536: return self.send_json(dict(ok=False, error="Завеликий запит."), 413)
        raw = self.rfile.read(n)
        try:
            try: body = json.loads(raw.decode("utf-8"))
            except ValueError: body = json.loads(urllib.parse.unquote_plus(raw.decode("utf-8")).split("=", 1)[-1])   # some gateways post the JSON as a form field
            assert isinstance(body, dict)
            return self.send_json(api_wfp_callback(body))
        except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запит не розібрати."), 400)
        except Problem as e: return self.send_json(dict(ok=False, error=str(e)), e.status)
        except Exception as e:
            sys.stderr.write(f"{type(e).__name__}: {e}\n"); return self.send_json(dict(ok=False, error="Помилка сервера."), 500)

    def do_DELETE(self):
        if not self.authed(): return
        if not self.local(post=True): return self.send_error(403, "Local use only")
        u = urllib.parse.urlsplit(self.path)
        if u.path != "/api/crop": return self.send_error(404, "Not found")
        try: n = int(self.headers.get("Content-Length") or 0); body = json.loads(self.rfile.read(n).decode("utf-8")); assert isinstance(body, dict)
        except (ValueError, AssertionError): return self.send_json(dict(ok=False, error="Запрос не разобрать."), 400)
        return self.api(lambda: api_uncrop(body))


class Server(ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = True
    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError): super().handle_error(request, client_address)      # a browser dropping a request is not news

def main():
    try: srv = Server((BIND, PORT), lambda *a, **k: Handler(*a, directory=str(ROOT), **k))
    except OSError as e: sys.exit(f"Порт {PORT} занят — редактор, похоже, уже запущен: http://127.0.0.1:{PORT}/  ({e})")
    customerspanel.start_scheduler()   # the «Клієнти» cache refreshes itself from KeyCRM once a day
    yeardata.start_scheduler()         # the orders of «Підсумки року» and the ІІ-маркетолог: pulled once, then refreshed from KeyCRM once a day
    setsfeed.start_scheduler()         # the XML feed of the gift sets rebuilds itself from Horoshop once an hour
    print(f"Редактор колоды: http://{BIND}:{PORT}/   (правки → {EDITS}; пароль: {'да' if PASSWORD else 'нет, только localhost'}; остановить — Ctrl+C)", flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: print("\nОстановлен.")

if __name__ == "__main__":
    main()
