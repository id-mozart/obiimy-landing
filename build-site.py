#!/usr/bin/env python3
"""Build the deployable static site into ./site: every landing version wrapped in a full HTML document, assets copied, hub index generated."""
import pathlib, shutil, re, subprocess, os

ROOT = pathlib.Path(__file__).resolve().parent
SITE = ROOT / "site"

VERSIONS = [
    ("garden",   "garden.html",     "Garden",    "Мега-арт: одна 3D-сцена на весь скрол. Частинки збираються в логотип, шовк пропливає каруселлю, тунель зі станів, зграя і жовта коробка з тканиною (WebGL)."),
    ("maison",   "maison.html",     "Maison",    "Головна преміум-версія. Фото-hero, каталог за настроєм, підбір подарунка, довіра, FAQ. Доведена до 9/10 арт-директором і маркетологом."),
    ("journal",  "f-journal.html",  "Journal",   "Журнал бренду: обкладинка, три фотоісторії з кредитами, натюрморти, розмова із засновницею."),
    ("campaign", "f-campaign.html", "Campaign",  "Темна кампейн-версія: сім повноекранних образів із хотспотами «shop the look»."),
    ("lookbook", "f-lookbook.html", "Lookbook",  "Сім способів носити шовк: закріплене фото змінюється разом із текстом."),
    ("studio",   "v-studio.html",   "Studio",    "Світла студія: хустка на двох булавках під вітром, симуляція тканини, фактура шовку (WebGL)."),
    ("noir",     "v-noir.html",     "Noir",      "Нуар: невагомий шовк з анізотропним блиском і 3D-стрічка твіллі (WebGL)."),
    ("form",     "v-form.html",     "Form",      "Хустка падає на форму й драпірується, розмір змінює драпіровку (WebGL)."),
    ("art",      "art.html",        "Art",       "Артова версія: 3D-хустка з реальним принтом, дев’ять станів, зали-галереї."),
    ("classic",  "index.html",      "Classic",   "Перша, класична версія: колекції, хіти, розміри у масштабі, місія, подарунки."),
    ("edem",     "edem.html",       "Kraїna Edem × Obiimy", "Лендинг колаборації «Trypillia — The Art of Origins»: шовкова хустка 88 × 88 за трипільськими мотивами, маніфест і символи принту з прес-релізу, два бренди, механіка покупки й форма раннього доступу (реєстрації — на сервері редактора)."),
]
B2B = [
    ("b2b-unboxing",  "art",      "Розпакування · набори в 3D",         "Артова сторінка: жовта CSS 3D-коробка відкривається на скролі, у кожному розділі з неї з’являється інший корпоративний набір — welcome-box, «Відрядження», «Керівнику», «Співоча душа»."),
    ("b2b-sets",      "maison",   "Каталог корпоративних наборів",      "Дев’ять наборів від 700 до 6 000 грн: чотири з каталогу Obiimy і п’ять комбінацій під запит, фільтр за бюджетом на людину, кнопка «Запросити цей набір» заповнює форму."),
    ("b2b-monoprint", "journal",  "Один принт — уся компанія",          "Обираєш принт компанії — і всі рівні подарунків (команда, ключові люди, керівники, нові співробітники) перефарбовуються в нього; калькулятор тиражу по рівнях."),
    ("b2b-atelier",   "art",      "3D-конструктор подарунка",                "Конструктор корпоративного подарунка на живому 3D-шовку: принт, річ, кількість, текст листівки — ціна рахується одразу, конфігурацію можна переслати колегам посиланням і надіслати на розрахунок."),
    ("b2b-garden",    "garden",   "3D-історія для бізнесу",             "Корпоративна версія Garden: одна 3D-сцена на весь скрол — логотип із частинок, карусель принтів, тунель бюджетів, «Співоча душа», жовта коробка з листівкою, форма запиту."),
    ("b2b-team-main", "form",     "Подарунки для команди · головна",   "Головна сторінка для HR: брендовий перший екран, каталог із цінами й фільтром, список запиту, три програми на рік і калькулятор по нагодах, речі для всіх, привітання, причини, кроки, FAQ."),
    ("b2b-team",      "form",     "Подарунки для команди · HR",         "Внутрішні подарунки: вісім нагод на шляху людини в компанії — від першого дня до річниці, речі для всієї команди, калькулятор плану на рік, який підставляється в запит."),
    ("b2b-team-quiz", "studio",   "Команді · підбір за чотири запитання", "Внутрішні подарунки як підбір: кому, нагода, бюджет на людину, кількість — і одразу рекомендація з каталогу, альтернативи та сума; підбір підставляється в запит."),
    ("b2b-team-card", "journal",  "Команді · подарунок із листівкою",   "Внутрішні подарунки через слова: приклади привітань для восьми нагод, живий перегляд тексту поруч із подарунком, текст і подарунок ідуть у запит."),
    ("b2b-team-plans", "maison",    "Команді · програма на рік",          "Внутрішні подарунки як три рівні річної програми: 700, 2 300 і 5 400 грн на людину, окремий подарунок ключовим людям, сума на рік."),
    ("b2b-team-catalog", "classic", "Команді · каталог із цінами",      "Внутрішні подарунки як каталог: 18 речей і наборів із роздрібними цінами на першому екрані, фільтр за бюджетом, список запиту з кількістю та сумою."),
    ("b2b-team-budget", "lookbook", "Команді · три бюджети",            "Внутрішні подарунки як три полиці за бюджетом на людину: до 1 000, 2 500 і 5 000 грн — усе, що є в бюджеті, з цінами, і спільний список запиту."),
    ("b2b-team-offer", "maison", "Команді · пропозиція на одному екрані", "Внутрішні подарунки як комерційна пропозиція: таблиця з вісьмома позиціями і цінами, умови й причини поруч, список і форма — усе на одному екрані."),
    ("b2b-sets-gallery", "maison", "Команді · набори чотирма способами", "Подарункові набори як вітрина: вісім родин із перемикачем принтів, стрічки за нагодами, конструктор власного набору з реальних фото речей і таблиця порівняння — зі спільним списком запиту."),
    ("b2b-deck",      "form",     "Команді · за презентацією",         "Лендинг за презентацією для команд: мозаїчна обкладинка, про бренд, хустки, твіллі, аксесуари, три набори й інші, подарунки для чоловіків, колекція SOLO, запитання й відповіді, запит."),
    ("b2b-deck-budget", "form",   "Команді · три полиці за бюджетом",   "У стилі презентації, логіка HR: три полиці за бюджетом на людину, змішана команда з однаковим бюджетом, що у ціні, кроки, запитання."),
    ("b2b-deck-story",  "form",   "Команді · подарунок, який носять",   "У стилі презентації, редакційна логіка: кадр на весь екран, «одна річ — багато образів», три способи подарувати, чоловікам, SOLO."),
    ("b2b-team-details", "form",   "Команді · переваги й деталі",       "Окрема сторінка з усім, про що питають перед корпоративним замовленням: шовк і друк, формати й ціни, колекції, пакування, догляд, привітання, доставка й оплата, сертифікати, бренд."),
    ("b2b-newyear",   "maison",   "Новий рік · корпоративні подарунки", "Подарунки для команди та партнерів: чотири бюджети від 700 до 4 800 грн, листівка від компанії, графік до свят, доставка кожному співробітнику, форма запиту."),
    ("b2b-horeca",    "noir",     "HoReCa · уніформа",                  "Шовк у дрес-коді готелів, ресторанів, авіації, банків і салонів: шість сценаріїв, три речі для уніформи, догляд і дозамовлення, запит капсули принтів."),
    ("b2b-wholesale", "journal",  "Опт · для магазинів",                "Obiimy на полиці бутика чи корнера: шість категорій, що отримує партнер, три формати співпраці, запит оптового прайсу."),
    ("b2b-wedding",   "maison",   "Весільним салонам · сім форматів",   "Співпраця з весільним салоном: полиця, комплімент до сукні, сертифікат, промокод, зйомки, події, іменна серія; набір «Білий», блакитна твіллі, подарунки подружкам — з роздрібними цінами."),
    ("b2b-calendar",  "lookbook", "Календар · подарунки цілий рік",     "Річна програма корпоративних подарунків: вісім приводів від Нового року до welcome-box, бюджети, один список адрес — і відправки за графіком."),
    ("b2b-certificates", "studio", "Сертифікати для команд",            "Подарункові сертифікати: номінали від 700 до 4 400 грн, електронні або друковані, без збору розмірів і адрес — для віддалених команд і клієнтів."),
    ("b2b-agencies",  "form",     "Для агенцій",                        "Партнерська програма для event-, HR- і подарункових агенцій: лукбук для пітчу, зразки, брендинг клієнта, рахунок на агенцію або клієнта."),
    ("b2b-speakers",  "classic",  "Спікерам і гостям подій",            "Подарунки для конференцій: твіллі спікерам, резинки гостям, набори партнерам; один принт події, графік за три тижні."),
    ("b2b-en",        "campaign", "English · corporate gifts",          "Англомовна B2B-сторінка для команд і партнерів за кордоном: бюджети в гривнях, листівка у коробці, доставка по світу за тарифами перевізника."),
]
HIDDEN = ["cards", "kp", "b2b-set-twilly", "b2b-set-scarf-ring", "b2b-set-mask", "b2b-set-scarf-twilly", "edem-gold", "edem-museum", "edem-zoom", "edem-canvas", "edem-spread", "edem-silk", "edem-motion", "edem-motion-light", "edem-motion-light-en", "edem-thank-you", "edem-thank-you-en", "edem-shop", "edem-book"]   # service pages: wrapped and deployed, but not in the hub, footer or menus
EXTRA_PRODUCTS = {"maison": [("twilly", "твіллі"), ("set", "набір")], "journal": [("twilly", "твіллі")], "campaign": [("mask", "маска для сну")], "lookbook": [("set", "набір")], "studio": [("mask", "маска для сну")], "noir": [("scrunchie", "резинка")], "form": [("set", "набір")], "art": [("twilly", "твіллі")], "garden": [("mask", "маска для сну")], "classic": [("scrunchie", "резинка")]}
ASSET_DIRS = ["img", "photo", "tex", "brand"]

KEEP = {"", "/", "/pro-nas/", "/vidhuky/", "/oplata-i-dostavka/", "/obmin-ta-povernennya/", "/rekomendatsii-po-dohliadu/", "/en/", "/en"}
def relink(src: str, slug: str) -> str:
    def sub(m):
        path = m.group(1) or ""
        return m.group(0) if path in KEEP else f"product-{slug}"
    return re.sub(r'https://obiimy\.world(/[A-Za-z0-9\-]+/?)?(?=["\'\s<>?])', sub, src)

def wrap(src: str, lang: str = "uk") -> str:
    m = re.match(r'\s*<html lang="([a-z-]+)">\s*', src)      # a generator may name the page's language itself (Edem pages, the English one among them)
    if m: lang, src = m.group(1), src[m.end():]
    i = src.index("</style>") + len("</style>")
    head, body = src[:i], src[i:]
    head = re.sub(r'<meta charset="utf-8">\s*', "", head, count=1)
    return f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n{head}\n</head>\n<body>\n{body}\n</body>\n</html>\n'

def prune_unused():
    """photo/solo, photo/site, photo/lookbook are casting pools (hundreds of frames): keep in site/ only what a page references."""
    html = "".join(p.read_text() for p in SITE.glob("*.html"))
    kept = removed = 0
    for sub in ("photo/solo", "photo/site", "photo/lookbook"):
        for f in (SITE / sub).glob("*"):
            base = re.sub(r"-(480|800|1200)(?=\.(webp|jpg)$)", "", f.name)
            if f"{sub}/{base}" in html or f"{sub}/{f.name}" in html:
                kept += 1
            else:
                f.unlink(); removed += 1
    print(f"casting pools: kept {kept}, pruned {removed}")

def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    for d in ASSET_DIRS:
        shutil.copytree(ROOT / d, SITE / d)
    for pdf in list(ROOT.glob("lookbook-obiimy-2026*.pdf")) + list(ROOT.glob("obiimy-podarunky-*.pdf")) + list(ROOT.glob("obiimy-vesilnym-*.pdf")):
        shutil.copy(pdf, SITE / pdf.name)
    shutil.copy(ROOT / "src" / "cms.js", SITE / "cms.js")      # the content editor of the corporate landing («?edit»)
    for slug, fname, title, desc in VERSIONS:
        (SITE / f"{slug}.html").write_text(wrap(relink((ROOT / fname).read_text(), slug)))
        pp = ROOT / f"p-{slug}.html"
        if pp.exists():
            (SITE / f"product-{slug}.html").write_text(wrap(pp.read_text()))
        for suffix, _ in EXTRA_PRODUCTS.get(slug, []):
            (SITE / f"product-{slug}-{suffix}.html").write_text(wrap((ROOT / f"p-{slug}-{suffix}.html").read_text()))
    for slug, skin, title, desc in B2B:
        (SITE / f"{slug}.html").write_text(wrap(relink((ROOT / f"{slug}.html").read_text(), skin), "en" if slug.endswith("-en") else "uk"))
    for slug in HIDDEN:
        (SITE / f"{slug}.html").write_text(wrap((ROOT / f"{slug}.html").read_text()))
    prune_unused()
    # hub page
    cards = "\n".join(
        f'''      <div class="card">
        <a class="ph" href="{slug}"><img src="thumbs/{slug}.jpg" alt="{title}" loading="lazy"></a>
        <div class="body"><span class="no">{i+1:02d}</span><h2><a href="{slug}">{title}</a></h2><p>{desc}</p><div class="links"><a class="go" href="{slug}">Відкрити лендинг →</a><a class="go sub" href="product-{slug}">Товар: хустка →</a>{"".join(f'<a class="go sub" href="product-{slug}-{suf}">{lab} →</a>' for suf, lab in EXTRA_PRODUCTS.get(slug, []))}</div></div>
      </div>''' for i, (slug, fname, title, desc) in enumerate(VERSIONS))
    b2b_cards = "\n".join(
        f'''      <div class="card">
        <a class="ph" href="{slug}"><img src="thumbs/{slug}.jpg" alt="{title}" loading="lazy"></a>
        <div class="body"><span class="no">B2B · стиль {skin.capitalize()}</span><h2><a href="{slug}">{title}</a></h2><p>{desc}</p><div class="links"><a class="go" href="{slug}">Відкрити лендинг →</a></div></div>
      </div>''' for slug, skin, title, desc in B2B)
    hub = f'''<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Obiimy — версії лендингу та B2B</title>
<meta name="description" content="Десять версій преміум-лендингу для бренду шовкових хусток Obiimy.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Prata&family=Onest:wght@300;400;500;600&display=swap">
<style>
  :root {{ --bg:#F4F3EF; --card:#fff; --ink:#171519; --ink-2:#4A4750; --ink-3:#807C86; --line:rgba(23,21,25,.12); --gold:#F2B705; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font-family:'Onest','Helvetica Neue',Arial,sans-serif; line-height:1.6; -webkit-font-smoothing:antialiased; }}
  .wrap {{ width:min(1280px,100%); margin-inline:auto; padding:clamp(24px,5vw,64px) clamp(16px,4vw,48px); }}
  header {{ display:flex; justify-content:space-between; align-items:center; gap:20px; margin-bottom:clamp(28px,4vw,56px); }}
  header img {{ height:26px; width:auto; }}
  header a {{ color:var(--ink-2); text-decoration:none; font-size:.9rem; }}
  .grid.b2b .card:first-child {{ grid-column:auto; grid-template-columns:none; }}
  .grid.b2b .card:first-child .ph {{ aspect-ratio:16/10; border-right:0; border-bottom:1px solid var(--line); min-height:0; }}
  .grid.b2b .card:first-child .body {{ padding:18px 20px 22px; align-content:start; }}
  .grid.b2b .card:first-child h2 {{ font-size:1.5rem; }}
  h1 {{ font-family:'Prata',serif; font-weight:400; font-size:clamp(2rem,4.5vw,3.6rem); margin:0 0 10px; line-height:1.05; }}
  .lede {{ color:var(--ink-2); max-width:38em; font-weight:300; font-size:1.05rem; margin:0 0 clamp(28px,4vw,56px); }}
  .grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:20px; }}
  .card {{ display:grid; grid-template-rows:auto 1fr; background:var(--card); border-radius:6px; overflow:hidden; color:inherit; border:1px solid var(--line); transition:transform .3s ease, box-shadow .3s ease; }}
  .card:hover {{ transform:translateY(-4px); box-shadow:0 30px 60px -30px rgba(23,21,25,.35); }}
  .card .ph {{ display:block; aspect-ratio:16/10; overflow:hidden; background:#ECEAE4; border-bottom:1px solid var(--line); }}
  .card h2 a {{ text-decoration:none; color:inherit; }}
  .card .links {{ display:flex; flex-wrap:wrap; gap:6px 18px; margin-top:6px; }}
  .card img {{ width:100%; height:100%; object-fit:cover; object-position:top; }}
  .card .body {{ padding:18px 20px 22px; display:grid; gap:6px; align-content:start; }}
  .card .no {{ font-size:.7rem; letter-spacing:.2em; color:var(--ink-3); font-weight:600; }}
  .card h2 {{ font-family:'Prata',serif; font-weight:400; font-size:1.5rem; margin:0; }}
  .card p {{ margin:0; color:var(--ink-2); font-size:.92rem; }}
  .card .go {{ font-size:.82rem; font-weight:500; text-decoration:underline; text-underline-offset:4px; color:var(--ink); }}
  .card .go.sub {{ color:var(--ink-2); }}
  .card:first-child {{ grid-column:span 3; grid-template-columns:1.2fr 1fr; }}
  .card:first-child .ph {{ aspect-ratio:auto; border-bottom:0; border-right:1px solid var(--line); min-height:320px; }}
  .card:first-child .body {{ padding:32px; align-content:center; }}
  .card:first-child h2 {{ font-size:2.2rem; }}
  footer {{ margin-top:clamp(32px,5vw,64px); padding-top:20px; border-top:1px solid var(--line); font-size:.82rem; color:var(--ink-3); display:flex; flex-wrap:wrap; gap:8px 24px; justify-content:space-between; }}
  @media (max-width:900px) {{ .grid {{ grid-template-columns:1fr 1fr; }} .card:first-child {{ grid-column:span 2; grid-template-columns:1fr; }} .card:first-child .ph {{ border-right:0; border-bottom:1px solid var(--line); min-height:0; aspect-ratio:16/10; }} }}
  @media (max-width:560px) {{ .grid {{ grid-template-columns:1fr; }} .card:first-child {{ grid-column:span 1; }} }}
</style>
</head>
<body>
<div class="wrap">
  <header><img src="brand/logo-ink.png" alt="Obiimy"><a href="https://obiimy.world/" target="_blank" rel="noopener">obiimy.world ↗</a></header>
  <h1>Десять версій лендингу Obiimy</h1>
  <p class="lede">Український бренд шовкових хусток з авторськими принтами художниці Світлани Сніжко. Від класичного лендингу до 3D-сцен та фешн-лукбуків. Головна версія — Maison, найартовіша — Garden. У кожної версії є приклад сторінки товару в тому ж стилі.</p>
  <div class="grid">
{cards}
  </div>
  <h1 style="margin-top:72px">Корпоративні та B2B-лендинги</h1>
  <p class="lede">Три 3D-версії, каталог наборів, монопринт і вісім сценаріїв для бізнес-клієнтів у стилях основних версій: 3D-ательє подарунка, 3D-історія, новорічні подарунки, річна програма, сертифікати, HoReCa, опт, агенції, події й англомовна сторінка. Ціни роздрібні з obiimy.world; корпоративні умови — пропозиція, яку має підтвердити бренд.</p>
  <div class="grid b2b">
{b2b_cards}
  </div>
  <h1 style="margin-top:72px">Рекламні креативи</h1>
  <p class="lede">Колекція SOLO. Шлях до себе — основна серія з 21 сторіс 1080 × 1920 у стилі попередніх кампаній Obiimy, тексти за прес-релізом, плюс альтернативні напрями та 20 сторіс попередніх серій. <a href="creatives" style="color:inherit;font-weight:600">Відкрити галерею →</a> · <a href="home-preview" style="color:inherit;font-weight:600">Банери для головної obiimy.world — на макеті сайту →</a></p>
  <footer><span>Фото та логотип — obiimy.world.</span><span>Зроблено за допомогою Claude Code.</span></footer>
</div>
</body>
</html>
'''
    (SITE / "index.html").write_text(hub)
    import importlib.util
    spec = importlib.util.spec_from_file_location("gallery", ROOT / "ads" / "build_gallery.py"); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    print("creatives:", g.build(SITE))
    # thumbnails via headless chrome (first screen, 1440x900)
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    thumbs = SITE / "thumbs"; thumbs.mkdir()
    if os.path.exists(chrome) and not os.environ.get("SKIP_THUMBS"):      # SKIP_THUMBS=1: hub thumbnails are not re-shot (restore them with git checkout -- site/thumbs)
        from PIL import Image
        for slug, *_ in VERSIONS + B2B:
            png = thumbs / f"{slug}.png"
            try:      # a hung headless Chrome must not stall the whole build: the committed thumbnail is restored afterwards anyway
                subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                                "--window-size=1440,900", "--virtual-time-budget=9000", f"--screenshot={png}", f"file://{SITE / (slug + '.html')}"],
                               capture_output=True, timeout=90)
            except subprocess.TimeoutExpired:
                print("thumbnail timed out:", slug)
            if png.exists():
                im = Image.open(png).convert("RGB"); im.thumbnail((960, 600)); im.save(thumbs / f"{slug}.jpg", quality=82); png.unlink()
    for t in (ROOT / "thumbs-src").glob("*.jpg"):
        shutil.copy(t, SITE / "thumbs" / t.name)
    print("site built:", sorted(p.name for p in SITE.iterdir()))

if __name__ == "__main__":
    main()
