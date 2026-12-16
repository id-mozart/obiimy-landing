#!/usr/bin/env python3
"""The proposal for wedding salons as an A4 PDF (the client, 16.12.2026: «и сайт и пдф», «подумай еще про мужскую часть — паше»).
Five pages: cover · why + seven formats · for the bride · for the groom (pocket squares) · how to start + contacts.
The same facts, prices and photos as the page b2b-wedding (src/build-b2b-extra.py, wedding()): retail prices of obiimy.world checked
16.12.2026, photos from the product galleries of obiimy.world (photo/wed/). Change a price or a wording there → change it here too.
Writes wedding-pdf.html (the print source, not committed) and renders obiimy-vesilnym-salonam.pdf with src/html-pdf.mjs."""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent; OUT = ROOT.parent
sys.path.insert(0, str(ROOT))
from imgs import typo

PHONE, PHONE_HREF, MAIL, TG = "+38 073 925 99 49", "tel:+380739259949", "sale@obiimy.world", "https://t.me/OBIIMY_sales"
SHOWROOM = "Київ, вул. Петра Сагайдачного, 12"
URL = "https://obiimy-landing-production.up.railway.app/b2b-wedding"

FORMATS = [
    ("01", "Дарувати", "Комплімент до сукні", "Салон дарує нареченій шовкову резинку, твіллі чи маску для сну. Подарунки — за оптовим прайсом; пакування й наліпка з логотипом салону всередині коробки — безкоштовно. Подарункові коробки Obiimy — жовті."),
    ("02", "Без товару на полиці", "Сертифікат від салону", "Салон купує сертифікати Obiimy на 1 000 – 4 000 грн і дарує їх нареченим. Діє 3 місяці, тож вручати радимо ближче до весілля. Умови купівлі й чи може салон їх продавати — у відповіді на запит."),
    ("03", "За домовленістю", "Промокод салону", "Промокод салону для наречених в інтернет-магазині Obiimy. Можливість і умови уточнимо у відповіді на запит."),
    ("04", "Продавати", "Полиця Obiimy в салоні", "Добірка за оптовим прайсом, продаж за роздрібною ціною; ваш заробіток — різниця. Подарункові набори — у фірмових коробках."),
    ("05", "Підтримка від Obiimy", "Готові фото", "Фото двох зйомок Obiimy й предметні фото речей — для ваших соцмереж."),
    ("06", "Підтримка від Obiimy", "Подія в салоні", "День наречених із шовком — можливість і формат узгодимо окремо. Майстер-клас від Світлани Сніжко — за бажанням; формат, дату й вартість також узгоджуємо окремо."),
    ("07", "Підтримка від Obiimy", "Персоналізація", "Підпис до подарунка, нашивна бирка, друковані матеріали з логотипом, індивідуальний принт — залежно від строків; ціни й строки — у розрахунку."),
]
BRIDE = [
    ("photo/wed/nizhnist-portret.jpg", "Щось блакитне", "Твіллі «Ніжність»", "Блакитна шовкова стрічка 84 × 5: у зачіску, на зап’ястя або на сумку.", [("Твіллі «Ніжність»", "1 600 грн"), ("Твіллі й резинка", "2 200 грн")]),
    ("photo/wed/nizhnist-nabir.jpg", "Дружкам нареченої", "Резинки й твіллі", "Однаковий подарунок кожній дружці — або свій принт для кожної.", [("Шовкова резинка", "700 грн"), ("Твіллі й резинка", "2 200 грн")]),
    ("photo/wed/bilyi-nabir.jpg", "Ранок нареченої", "Набір «Білий»", "Наволочка 50 × 70, тюрбан і міні-резинка у фірмовій подарунковій коробці.", [("Набір «Білий»", "7 950 грн"), ("Наволочка «Біла»", "4 200 грн")]),
    ("photo/wed/turban-bilyi.jpg", "Перед церемонією", "Тюрбан «Білий»", "Шовк і махра: для ранку перед зачіскою й макіяжем.", [("Тюрбан «Білий»", "3 500 грн")]),
    ("photo/wed/nizhnist-khustka.jpg", "Мамі нареченої", "Хустка «Ніжність»", "Шовкова хустка з авторським принтом — подарунок мамі або хрещеній.", [("Хустка 65 × 65", "3 200 грн"), ("Хустка 88 × 88", "4 400 грн")]),
    ("photo/wed/melodiia-maska.jpg", "У весільну подорож", "Принт «Мелодія двох»", "Маска для сну в чохлі; у наборі для сну до неї додається шовкова резинка.", [("Маска для сну", "2 700 грн"), ("Набір для сну", "3 280 грн")]),
]
GROOM = [
    ("photo/wed/pashe-nizhnist.jpg", "Пара в одному принті", "Паше й твіллі «Ніжність»", "Нареченому — паше в кишеню, нареченій — твіллі в зачіску: один принт на двох.", [("Паше «Ніжність»", "1 600 грн"), ("Твіллі «Ніжність»", "1 600 грн")]),
    ("photo/wed/pashe-synii.jpg", "Темний костюм", "Паше «Синій»", "Синій акцент для нареченого — стриманий і помітний на темному піджаку.", [("Паше 44 × 44", "1 600 грн")]),
    ("photo/wed/pashe-probudzhennia.jpg", "Синій костюм", "Паше «Пробудження»", "М’ятний відтінок із квітами — до синього костюма нареченого або бояр.", [("Одностороннє", "1 600 грн"), ("Двостороннє", "2 400 грн")]),
]

def card(ph, eb, t, d, rows, pos="50% 50%"):
    pr = "".join(f'<div class="pr"><span>{a}</span><b>{b}</b></div>' for a, b in rows)
    return f'<div class="card"><div class="ph" style="background-image:url({ph});background-position:{pos}"></div><div class="in"><p class="eb">{eb}</p><h3>{t}</h3><p>{d}</p><div class="rows">{pr}</div></div></div>'
def foot(n): return f'<p class="foot"><span>Obiimy · Пропозиція для весільних салонів · 2026</span><span><a href="{PHONE_HREF}">{PHONE}</a> · <a href="{TG}">Telegram @OBIIMY_sales</a></span><span>{n:02d}</span></p>'

CSS = """
@page{size:A4;margin:0} *{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:'Onest',sans-serif;color:#171519;font-size:9.6pt;line-height:1.5}
a{color:inherit;text-decoration:none}
.pg{width:210mm;height:297mm;position:relative;overflow:hidden;background:#F4F3EF;padding:16mm 16mm 18mm;page-break-after:always;break-after:page}
.pg:last-child{page-break-after:auto;break-after:auto}
h1,h2,h3{font-family:'Prata',serif;font-weight:400;line-height:1.14}
h2{font-size:23pt;margin-top:3mm;max-width:150mm} h3{font-size:11.5pt}
.eb{font-size:6.8pt;letter-spacing:.2em;text-transform:uppercase;color:#66626D;font-weight:500}
.sub{color:#4A4750;font-size:10pt;margin-top:3mm;max-width:150mm}
.foot{position:absolute;left:16mm;right:16mm;bottom:8mm;display:flex;justify-content:space-between;font-size:7pt;color:#66626D;border-top:.3mm solid rgba(23,21,25,.14);padding-top:2.4mm}
.cover{padding:0;background:#171519;color:#fff}
.cover .img{position:absolute;inset:0 0 108mm 0;background:url(photo/wed/bilyi-ranok.jpg) 50% 24%/cover}
.cover .txt{position:absolute;left:0;right:0;bottom:0;height:108mm;padding:13mm 16mm 0}
.cover .logo{height:6.4mm;display:block;margin-bottom:9mm}
.cover .eb{color:#F2B705} .cover h1{font-size:33pt;margin-top:3mm;max-width:170mm}
.cover .lead{margin-top:5mm;font-size:10.6pt;color:#dcd9d3;max-width:160mm}
.cover .meta{position:absolute;left:16mm;right:16mm;bottom:10mm;display:flex;justify-content:space-between;font-size:7.6pt;color:#b9b5ae;border-top:.3mm solid rgba(255,255,255,.22);padding-top:3mm}
.tag{position:absolute;left:16mm;bottom:116mm;background:#fff;color:#171519;font-size:7.6pt;padding:1.8mm 3.4mm;border-radius:1.2mm}
.why{display:grid;grid-template-columns:repeat(3,1fr);gap:6mm;margin-top:6mm}
.why div{border-top:.4mm solid #171519;padding-top:3mm} .why b{font-family:'Prata',serif;font-weight:400;font-size:11pt;display:block;margin-bottom:1.6mm} .why p{color:#4A4750;font-size:8.8pt}
.fm{display:grid;grid-template-columns:1fr 1fr;gap:2.8mm;margin-top:5mm}
.fm .f{background:#fff;border:.3mm solid rgba(23,21,25,.12);border-radius:1.6mm;padding:3.2mm 4.2mm 3.2mm;display:grid;grid-template-columns:11mm 1fr;column-gap:2mm}
.fm .k{font-family:'Prata',serif;font-size:17pt;line-height:1;grid-row:1/4} .fm .eb{font-size:6pt} .fm h3{margin:.6mm 0 1.2mm} .fm p.d{color:#4A4750;font-size:8.3pt;line-height:1.45}
.fm .f.dark{background:#171519;border-color:#171519;color:#fff} .fm .f.dark .k{color:#F2B705} .fm .f.dark p.d{color:#dcd9d3} .fm .f.dark b{color:#F2B705;font-weight:500}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm;margin-top:7mm}
.card{background:#fff;border:.3mm solid rgba(23,21,25,.12);border-radius:1.6mm;overflow:hidden;display:flex;flex-direction:column}
.card{background:#EEECE6} .card .in{background:#fff}
.card .ph{height:50mm;background-size:cover;background-repeat:no-repeat;mix-blend-mode:multiply}
.card .in{padding:3.6mm 4mm 3.4mm;display:flex;flex-direction:column;flex:1}
.card h3{margin:.8mm 0 1.2mm} .card p{font-size:8.2pt;color:#4A4750;line-height:1.42} .card .eb{font-size:6pt}
.rows{margin-top:auto;padding-top:2.4mm} .pr{display:flex;justify-content:space-between;gap:3mm;font-size:8.2pt;padding:1.5mm 0;border-top:.25mm solid rgba(23,21,25,.12)} .pr b{font-weight:500;white-space:nowrap}
.note{margin-top:5mm;font-size:8.6pt;color:#4A4750}
.groom{display:grid;grid-template-columns:78mm 1fr;gap:9mm;margin-top:7mm;align-items:start}
.groom .big{height:92mm;border-radius:1.6mm;background:url(photo/wed/pashe-narechenyi.jpg) 50% 30%/cover}
.pts div{border-top:.4mm solid #171519;padding:2.8mm 0 3.4mm} .pts b{font-family:'Prata',serif;font-weight:400;font-size:11pt;display:block;margin-bottom:1mm} .pts p{color:#4A4750;font-size:8.8pt}
.gcards .card .ph{height:44mm}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:6mm;margin-top:7mm} .steps div{border-top:.4mm solid #171519;padding-top:3mm} .steps i{font-family:'Prata',serif;font-style:normal;font-size:15pt;display:block} .steps b{font-family:'Prata',serif;font-weight:400;font-size:11pt;display:block;margin:1mm 0 1.4mm} .steps p{color:#4A4750;font-size:8.8pt}
.qa{display:grid;grid-template-columns:1fr 1fr;gap:2.4mm 8mm;margin-top:5mm} .qa div{border-top:.25mm solid rgba(23,21,25,.16);padding-top:2.6mm} .qa b{font-weight:500;display:block;margin-bottom:.8mm;font-size:9pt} .qa p{color:#4A4750;font-size:8.5pt}
.strip{height:20mm;margin-top:5mm;border-radius:2mm 2mm 0 0;background:url(photo/wed/bilyi-portret.jpg) 50% 82%/cover}
.contact{background:#171519;color:#fff;border-radius:0 0 2mm 2mm;padding:6.5mm 9mm;display:grid;grid-template-columns:1.25fr 1fr;gap:8mm;align-items:end}
.contact .eb{color:#F2B705} .contact h2{font-size:17pt;margin-top:1.5mm} .contact p{color:#dcd9d3;font-size:9pt;margin-top:2.4mm}
.contact .big{font-family:'Prata',serif;font-size:17pt;color:#fff;margin:0} .contact .r p{margin-top:1.6mm} .contact .r a{color:#fff} .contact .url{color:#F2B705}
"""

def build():
    fm = "".join(f'<div class="f"><span class="k">{k}</span><p class="eb">{tag}</p><h3>{t}</h3><p class="d">{d}</p></div>' for k, tag, t, d in FORMATS)
    fm += '<div class="f dark"><span class="k">→</span><p class="eb" style="color:#b9b5ae">З чого почати</p><h3>Один формат — і далі за попитом</h3><p class="d">Найпростіший старт — комплімент до сукні або сертифікат. Зателефонуйте або напишіть: <b>' + PHONE + '</b></p></div>'
    pos = {"photo/wed/turban-bilyi.jpg": "50% 22%", "photo/wed/nizhnist-khustka.jpg": "50% 40%", "photo/wed/nizhnist-portret.jpg": "50% 30%"}
    pages = [
        f'''<section class="pg cover"><div class="img"></div><span class="tag">Набір «Білий» — 7 950 грн</span>
  <div class="txt"><img class="logo" src="brand/logo-white-480.webp" alt="Obiimy"><p class="eb">Для весільних салонів і бутиків</p>
  <h1>Шовк Obiimy у вашому весільному салоні</h1>
  <p class="lead">Наречена приходить по сукню — а йде ще й із білим шовком для ранку весілля, блакитною твіллі в зачіску, паше для нареченого й подарунками дружкам. Сім форматів співпраці — від подарунка нареченій до полиці в салоні.</p></div>
  <p class="meta"><span>Авторські шовкові вироби · зроблено в Україні</span><span>{PHONE} · {MAIL}</span></p></section>''',
        f'''<section class="pg"><p class="eb">Навіщо це салону</p><h2>Сукня — на один день. Шовк — надовго</h2>
  <div class="why"><div><b>Ще один продаж поруч із сукнею</b><p>Ранок весілля, «щось блакитне», подарунки дружкам — до кожного з цих моментів у каталозі Obiimy є річ. У вас наречена може забрати її разом із сукнею.</p></div>
  <div><b>Подарунок, який не треба пакувати</b><p>Подарункові набори Obiimy вже зібрані у фірмових коробках: консультант дістає з полиці готовий подарунок.</p></div>
  <div><b>Привід лишатися на зв’язку</b><p>Сукню купують один раз. Шовк — на річницю, мамі, подрузі, яка теж виходить заміж.</p></div></div>
  <p class="eb" style="margin-top:8mm">Формати співпраці</p><h2 style="font-size:19pt">Сім способів працювати разом</h2>
  <p class="sub">Чотири способи дарувати й продавати — і три, якими Obiimy підтримує салон. Оптовий прайс і умови — у відповідь на запит.</p>
  <div class="fm">{fm}</div>{foot(2)}</section>''',
        f'''<section class="pg"><p class="eb">Що запропонувати нареченій</p><h2>Шість моментів весілля — і шовк до кожного</h2>
  <p class="sub">Кожна картка — підказка консультанту: момент весілля, річ і роздрібна ціна з obiimy.world.</p>
  <div class="cards">{"".join(card(ph, eb, t, d, rows, pos.get(ph, "50% 50%")) for ph, eb, t, d, rows in BRIDE)}</div>
  <p class="note">Оптові ціни на ці речі й умови для салону надсилаємо у відповідь на запит. Сертифікати Obiimy — 1 000, 1 500, 2 000, 2 500 і 4 000 грн, діють 3 місяці.</p>{foot(3)}</section>''',
        f'''<section class="pg"><p class="eb">Нареченому</p><h2>Паше в кишеню піджака — шовк і для нього</h2>
  <p class="sub">Нагрудна хустка паше 44 × 44 — чоловіча частина того самого образу. Її можна запропонувати під час тієї самої примірки: з полиці або як подарунок парі до сукні.</p>
  <div class="groom"><div class="big"></div><div class="pts">
    <div><b>Подарунок від нареченої</b><p>Паше — річ, яку наречена може купити нареченому сама, поки приміряє сукню.</p></div>
    <div><b>Нареченому — в тон образу нареченої</b><p>Частина принтів є і в паше, і у твіллі — наприклад, «Ніжність»: пару можна зібрати в одному малюнку.</p></div>
    <div><b>Боярам і батькові</b><p>Однакові паше для бояр або окремий принт для батька нареченої: у каталозі зараз понад 30 паше з одностороннім друком і близько 20 двосторонніх.</p></div>
    <div><b>Ціни</b><p>Паше 44 × 44 з одностороннім друком — 1 600 грн, двостороннє — 2 400 грн. Роздрібні ціни obiimy.world; оптові — у відповідь на запит.</p></div></div></div>
  <div class="cards gcards">{"".join(card(*c) for c in GROOM)}</div>{foot(4)}</section>''',
        f'''<section class="pg"><p class="eb">Як почати</p><h2>Три кроки до початку співпраці</h2>
  <div class="steps"><div><i>01</i><b>Запит</b><p>Напишіть назву салону, місто й формат, який цікавить. Решту уточнимо самі.</p></div>
  <div><i>02</i><b>Добірка й умови</b><p>Надішлемо оптовий прайс, добірку речей для ваших наречених і умови обраного формату.</p></div>
  <div><i>03</i><b>Старт</b><p>Відправляємо Новою поштою; строк відправки вашого замовлення й умови дозамовлення підтвердимо у відповіді.</p></div></div>
  <p class="eb" style="margin-top:7mm">Питання</p><h2 style="font-size:19pt">Часті питання</h2>
  <div class="qa">
    <div><b>Що з нерозпроданим?</b><p>Комплімент до сукні ви замовляєте для своїх наречених, тож залишків товару немає; сертифікат не потребує товару на полиці. Для полиці радимо почати з недорогих речей; розмір першого замовлення узгодимо у відповіді. Чи можливі повернення або обмін залишків, скажемо прямо — до першого замовлення.</p></div>
    <div><b>Яка мінімальна партія й оптова ціна?</b><p>Оптовий прайс і умови щодо мінімального замовлення надсилаємо у відповідь на запит — разом із добіркою для вашого салону.</p></div>
    <div><b>Чи можна почати без товару на полиці?</b><p>Так: сертифікати Obiimy не потребують товару в салоні; умови купівлі для салону — у відповіді на запит. Промокод для наречених — можливість і умови теж уточнимо у відповіді.</p></div>
    <div><b>Чи можна додати логотип салону?</b><p>До подарунків від салону (комплімент до сукні) подарункове пакування й наліпка з логотипом усередині коробки — безкоштовно. Подарункові коробки Obiimy — жовті; наліпка з логотипом салону — всередині коробки.</p></div>
    <div><b>Що з білого й світлого є в каталозі?</b><p>Набір «Білий», окремо тюрбан «Білий» і наволочка «Біла». Інші однотонні речі й відтінки підберемо в добірці.</p></div>
    <div><b>Чи буде Obiimy в сусідньому салоні?</b><p>Напишіть місто — умови саме для вашого салону обговоримо до першого замовлення.</p></div>
    <div><b>А якщо на obiimy.world акція?</b><p>Як співвідносяться ціна в салоні й акції інтернет-магазину, обговоримо у відповіді на запит.</p></div>
    <div><b>Які документи отримує салон?</b><p>Рахунок для безготівкової оплати та видаткова накладна. Працюємо з ТОВ і ФОП.</p></div>
  </div>
  <div class="strip"></div><div class="contact"><div><p class="eb">Напишіть нам</p><h2>Отримати оптовий прайс і умови</h2><p>Досить назви салону, міста й формату. У відповіді — прайс, умови мінімального замовлення, відповідь щодо залишків і строк відправки.</p></div>
  <div class="r"><p class="big"><a href="{PHONE_HREF}">{PHONE}</a></p><p><a href="mailto:{MAIL}">{MAIL}</a></p><p><a href="{TG}">Telegram @OBIIMY_sales</a></p><p>Шоурум: {SHOWROOM}</p><p><a class="url" href="{URL}">Сторінка пропозиції онлайн →</a></p></div></div>{foot(5)}</section>''',
    ]
    html = ('<!doctype html><html lang="uk"><head><meta charset="utf-8"><title>Obiimy для весільних салонів — пропозиція</title>'
            '<link href="https://fonts.googleapis.com/css2?family=Prata&family=Onest:wght@300;400;500;600&display=swap" rel="stylesheet">'
            f'<style>{CSS}</style></head><body>{"".join(pages)}</body></html>')
    src = OUT / "wedding-pdf.html"; src.write_text(typo(html), encoding="utf-8")
    r = subprocess.run(["node", str(ROOT / "html-pdf.mjs"), str(src), str(OUT / "obiimy-vesilnym-salonam.pdf")], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip()[:400])
    try:   # page previews for the «Весільні салони» page of the marketing service (src/weddingpage.py)
        import fitz
        from PIL import Image
        for i, pg in enumerate(fitz.open(str(OUT / "obiimy-vesilnym-salonam.pdf"))):
            px = pg.get_pixmap(dpi=96); im = Image.frombytes("RGB", (px.width, px.height), px.samples); im.thumbnail((700, 1000)); im.save(OUT / f"photo/wed/pdf-{i + 1}.jpg", quality=82)
    except ImportError:
        print("pymupdf is not installed: the page previews photo/wed/pdf-N.jpg were not refreshed")

if __name__ == "__main__":
    build()
