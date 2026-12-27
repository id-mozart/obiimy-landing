#!/usr/bin/env python3
"""OBIIMY × Armonia · Lanesta — the concept of cooperation for one wedding-dress group (27.12.2026).

Why it exists. The client met Armonia (wedding dresses for Ukraine) and Lanesta (for Europe) — two brands with one owner — and asked for the
proposal to wedding salons to be redone: «стандартизована історія, не персоналізована»; «ціну ніде не писала, це дуже рано для ціни»;
«просто виписати формат співпраці, концепцію і що можемо отримати в результаті»; «має бути текст, а не картинки»; for the next meeting —
«чіткі кроки, таймлайни». The five formats are the user's list of 27.12: a gift to the dress for the veil-removal rite, a limited collection
for the partner, pocket squares for men and scarves for the bridesmaids, an OBIIMY shelf in their salon, joint events — the presentation of
the Lanesta / Armonia collection in Barcelona (and a master class on tying a scarf, from the client's voice note).

Facts. About the partners — only their own sites, read 27.12.2026: armonia.com.ua (about-us: Ukrainian maker of wedding and evening dresses,
Khmelnytskyi, «команда з понад 70 професіоналів», «2-3 колекції на рік», designer Iryna Kayuk; «Де купити» — salons in many countries;
BBFW 2023 and BBFW'24; collections 2027 — Eden Temptation, Armonia for Soul «Marry me in Rome») and lanesta.com (about-us: «Established in
2014 in both Poland and Ukraine», office in Lublin; BBFW 2025; 2028 collection «Every Shade of You»). BBFW 2027 — 14–18 April 2027
(shows 14–15, trade show 16–18; barcelonabridalweek.com). About OBIIMY — review/SITE-FACTS.md. No prices, quantities, lead times or
terms: they go into the calculation after the formats are chosen («уточнимо в розрахунку»). The timeline is a proposal, marked as such.

One source for both forms: the A4 PDF obiimy-armonia-lanesta.pdf (python3 src/weddingoffer.py → renders with src/html-pdf.mjs) and the
text on the «Весільні салони» page of the marketing service (src/weddingpage.py imports article())."""
import html, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
PDF = ROOT / "obiimy-armonia-lanesta.pdf"
PDF_NAME = "OBIIMY-Armonia-Lanesta.pdf"
PHONE, PHONE_HREF, MAIL, TG = "+38 073 925 99 49", "tel:+380739259949", "sale@obiimy.world", "https://t.me/OBIIMY_sales"
SHOWROOM = "Київ, вул. Петра Сагайдачного, 12"

TITLE = "Шовк, що продовжує сукню"
EYEBROW = "OBIIMY × Armonia · Lanesta"
DATE = "Грудень 2026"
LEAD = ("Сукня лишається на весільних фото, а шовкова хустка — з нареченою ще довгі роки. І щоразу нагадує їй день, коли вона "
        "виходила заміж у вашій сукні.")
SUB = ("П’ять форматів співпраці: як кожен працює, що він дає вам і OBIIMY, і кроки до Barcelona Bridal Fashion Week 2027. "
       "Ціни, умови й деталі — в окремому розрахунку, щойно оберемо формати.")
WHO = [
    ("Armonia і Lanesta", "Armonia — весільні сукні передусім для України, Lanesta — для Європи. Ваші сукні продаються в салонах-партнерах "
     "багатьох країн, а колекції ви показуєте на Barcelona Bridal Fashion Week."),
    ("OBIIMY", "Авторські шовкові вироби з України: хустки, твіллі й паше зі 100% натурального шовку з ручною обробкою краю. "
     "Засновниця й художниця — Світлана Сніжко."),
]
FORMATS = [   # (title, where it works, how it works, for you, for OBIIMY)
    ("Хустка на обряд зняття фати", "Armonia в Україні · Lanesta в Польщі",
     "Коли знімають фату, нареченій покривають голову хусткою; у Польщі схожий звичай називають oczepiny. Шовкова хустка OBIIMY приходить "
     "до нареченої разом із сукнею — у подарунковому пакуванні OBIIMY з наліпкою вашого бренду. Замовляєте її ви, як подарунок до сукні, "
     "або салон. В інших країнах хустка — подарунок нареченій на згадку.",
     "Ваш бренд поруч у мить, яка потрапляє у весільні фото й відео. А салон отримує ще один аргумент обрати вашу колекцію.",
     "Знайомство з нареченою, яка вже тримає наш шовк у руках."),
    ("Лімітована серія для ваших брендів", "Armonia і Lanesta",
     "Серія шовкових хусток і твіллі з підписом «OBIIMY × Armonia» чи «OBIIMY × Lanesta» на полотні — за мотивами вашої колекції: уже "
     "показаної, як Eden Temptation чи Every Shade of You, або нової для BBFW 2027 (до показу тримаємо її в таємниці). Мотиви обираєте "
     "ви, ескізи робить художниця OBIIMY з вашими дизайнерами. OBIIMY уже робила таку серію з KRAЇNA EDEM.",
     "Аксесуар до образів у Барселоні, подарунок вашим байєрам і салонам-партнерам, привід для спільного запуску — і те, що вирізняє "
     "вас серед інших брендів на BBFW.",
     "Колаборація з двома брендами суконь і знайомство з вашими салонами в Україні та Європі."),
    ("Паше для чоловіків і хустинки для дружок", "Усі ринки",
     "Шовкові паше нареченому, батькам і дружбам; хустки чи твіллі дружкам — із принтів OBIIMY або з лімітованої серії. Консультант "
     "пропонує паше й хустинки нареченій ще на примірці, а замовити можна через салон або напряму в OBIIMY. Кожна річ — в окремому пакуванні.",
     "Салони-партнери продають більше з кожної нареченої: не лише сукню, а й образ для молодят, батьків, дружок і дружбів.",
     "Замовлення одразу на кількох людей і нові покупці — дружки й гості."),
    ("Поличка обіймів у салоні", "Пілот: 1–2 салони на ваш вибір",
     "Поличка з шовком OBIIMY: хустки для обряду, паше, твіллі, подарунки дружкам. Для пілоту — салон Lanesta Suknie Ślubne у Любліні "
     "чи Варшаві або салони-партнери Armonia в Україні, які захочуть. OBIIMY добирає асортимент під наречених і показує консультантам, "
     "як зав’язати хустку й що до чого пасує.",
     "Додатковий продаж для салону з візиту, який уже відбувся: наречена, мама чи дружки купують подарунок одразу на примірці.",
     "Постійна присутність там, де наречені обирають сукню."),
    ("Барселона й майстер-класи", "Armonia і Lanesta",
     "На Barcelona Bridal Fashion Week 2027 шовк OBIIMY може бути в образах вашої презентації — на показі чи на стенді, якщо це "
     "впишеться в задум ваших дизайнерів. Лімітована серія — поруч. Майстер-клас — як зав’язати хустку й носити паше — для ваших гостей у Барселоні "
     "й наречених у салонах; формат і дати узгодимо.",
     "Гості затримуються біля вашого стенду, а обидва бренди отримують контент.",
     "Знайомство з вашими салонами-партнерами з різних країн."),
]
STORY = [   # how we tell about it — the marketing part, as short as the client asked
    ("Запуск", "Спільний анонс у соцмережах: історія хустки для обряду зняття фати й лімітованої серії."),
    ("Салони", "Короткий опис форматів і фото для ваших салонів-партнерів, щоб консультанти могли пропонувати шовк."),
    ("Барселона", "Показ чи стенд, майстер-клас — і контент із них для обох брендів."),
    ("Наречені", "Фото й відео наречених у ваших сукнях із шовком OBIIMY — з їхньої згоди — для соцмереж і сайтів."),
]
STEPS = [   # (when, what, the formats it belongs to)
    ("Січень", "Обираємо формати й відповідальних. OBIIMY надсилає розрахунок: кількість, вартість, строки; ви — матеріали колекції "
     "для лімітованої серії й плани на Барселону.", ""),
    ("Лютий", "Затверджуємо ескізи принта. Перші хустки до сукні й паше — вашим нареченим.", "01 · 02 · 03"),
    ("Березень", "Виготовляємо лімітовану серію, якщо встигаємо до квітня. Готуємося до Барселони: образи, майстер-клас, матеріали "
     "для салонів.", "02 · 05"),
    ("Квітень", "Barcelona Bridal Fashion Week 2027: покази 14–15, виставка 16–18 квітня.", "05"),
    ("Травень", "Підсумки: скільки хусток вручено, скільки замовлено паше й хустинок, публікації, відгуки салонів. Рішення щодо "
     "полички й розширення.", "01 · 03 · 04"),
]
STEPS_NOTE = "Орієнтир, а не зобов’язання: точні дати й строки виготовлення підтвердимо, коли оберемо формати."
DECIDE = [
    "Які формати беремо першими.",
    "Хто замовляє хустки до сукні — ви чи салон — і як їх доставляємо в салон.",
    "Де пілот: салони Lanesta в Польщі чи салони-партнери Armonia в Україні.",
    "Для якої колекції лімітована серія і чи згодні ви на підпис «OBIIMY × …» на полотні.",
    "Чи показуємо шовк у Барселоні і як: в образах, на стенді, майстер-клас.",
    "Хто відповідальний з кожного боку.",
]

def esc(s): return html.escape(s, quote=False).replace(" —", "\u00a0—")   # a dash never starts a line

def article():
    """The text as semantic HTML — the same for the PDF and the page; each form brings its own CSS (classes wo-*)."""
    who = "".join(f'<div><h3>{esc(h)}</h3><p>{esc(t)}</p></div>' for h, t in WHO)
    fm = "".join(
        f'<section class="wo-f"><h3><span class="wo-n">{i:02d}</span>{esc(t)}</h3><p class="wo-tag">{esc(where)}</p><p class="wo-t">{esc(how)}</p>'
        f'<dl><dt>Вам</dt><dd>{esc(you)}</dd><dt>OBIIMY</dt><dd>{esc(us)}</dd></dl></section>'
        for i, (t, where, how, you, us) in enumerate(FORMATS, 1))
    st = "".join(f'<dt>{esc(h)}</dt><dd>{esc(t)}</dd>' for h, t in STORY)
    steps = "".join((f'<tr><th>{esc(w)}</th><td>{esc(t)}</td><td class="wo-fx">{("формат " if len(f) == 2 else "формати ") + f}</td></tr>' if f else f'<tr><th>{esc(w)}</th><td colspan="2">{esc(t)}</td></tr>') for w, t, f in STEPS)
    dec = "".join(f'<li>{esc(t)}</li>' for t in DECIDE)
    return f"""<article class="wo">
<div class="wo-cover"><header class="wo-head"><p class="wo-eb">{esc(EYEBROW)}</p><h1>{esc(TITLE)}</h1><p class="wo-lead">{esc(LEAD)}</p><p class="wo-sub">{esc(SUB)}</p></header>
<div class="wo-who">{who}</div></div>
<section class="wo-formats"><h2>П’ять форматів</h2>{fm}</section>
<section class="wo-story"><h2>Як розповідаємо про співпрацю</h2><dl>{st}</dl></section>
<section class="wo-steps"><h2>Кроки й терміни</h2><table>{steps}</table><p class="wo-note">{esc(STEPS_NOTE)}</p></section>
<section class="wo-decide"><h2>Що вирішимо на зустрічі</h2><ol>{dec}</ol></section>
<section class="wo-contacts"><h2>Контакти OBIIMY</h2><p><a href="{PHONE_HREF}">{PHONE}</a> · <a href="mailto:{MAIL}">{MAIL}</a> · <a href="{TG}">Telegram @OBIIMY_sales</a></p><p>Шоурум: {esc(SHOWROOM)}</p></section>
</article>"""

FONTS = """
@font-face{font-family:'Playfair';font-style:normal;font-weight:400;src:url(__F__/playfair-cyrillic-400-normal.woff2) format('woff2');unicode-range:U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116}
@font-face{font-family:'Playfair';font-style:normal;font-weight:400;src:url(__F__/playfair-latin-400-normal.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0141-0142,U+0152-0153,U+015A-015B,U+0179-017C,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+2074,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
@font-face{font-family:'Montserrat';font-weight:300;src:url(__F__/Montserrat-Light.ttf) format('truetype')}
@font-face{font-family:'Montserrat';font-weight:400;src:url(__F__/Montserrat-Regular.ttf) format('truetype')}
@font-face{font-family:'Montserrat';font-weight:500;src:url(__F__/Montserrat-Medium.ttf) format('truetype')}
@font-face{font-family:'Montserrat';font-weight:600;src:url(__F__/Montserrat-SemiBold.ttf) format('truetype')}
"""
# The article's typography, shared by both forms; the PDF scales it in pt, the page in px (the --u unit).
TYPE = """
.wo{color:#171519;font-family:'Montserrat',sans-serif;font-weight:400}
.wo h1,.wo h2,.wo h3{font-family:'Playfair',Georgia,serif;font-weight:400;margin:0}
.wo a{color:inherit;text-decoration:none;border-bottom:1px solid rgba(23,21,25,.25)}
.wo-eb{font-size:calc(var(--u)*7);letter-spacing:.22em;text-transform:uppercase;font-weight:500;color:#6b645c;margin:0}
.wo h1{font-size:calc(var(--u)*36);line-height:1.08;margin-top:calc(var(--u)*8);letter-spacing:-.005em}
.wo-lead{font-family:'Playfair',Georgia,serif;font-size:calc(var(--u)*18);line-height:1.45;margin:calc(var(--u)*18) 0 0;max-width:27em}
.wo-sub{font-size:calc(var(--u)*10.4);line-height:1.6;color:#3f3a35;margin:calc(var(--u)*16) 0 0;max-width:40em}
.wo-who{display:grid;grid-template-columns:1fr 1fr;gap:calc(var(--u)*24);margin-top:calc(var(--u)*30);padding-top:calc(var(--u)*16);border-top:1px solid #d9d2c6}
.wo-who h3{font-size:calc(var(--u)*13);margin-bottom:calc(var(--u)*6)}
.wo-who p{font-size:calc(var(--u)*9.8);line-height:1.6;margin:0;color:#3f3a35}
.wo h2{font-size:calc(var(--u)*20);line-height:1.2;margin:0 0 calc(var(--u)*10)}
.wo section{margin-top:calc(var(--u)*28)}
.wo-formats h2{margin-bottom:0}
.wo-f{margin-top:calc(var(--u)*16)!important;padding-top:calc(var(--u)*14);border-top:1px solid #d9d2c6;break-inside:avoid;page-break-inside:avoid;padding-left:calc(var(--u)*30);position:relative}
.wo-f h3{font-size:calc(var(--u)*15);line-height:1.25}
.wo-n{position:absolute;left:0;top:calc(var(--u)*18);font-family:'Montserrat',sans-serif;font-size:calc(var(--u)*8);font-weight:600;letter-spacing:.12em;color:#9a8c75}
.wo-tag{font-size:calc(var(--u)*7);letter-spacing:.16em;text-transform:uppercase;font-weight:600;color:#9a8c75;margin:calc(var(--u)*5) 0 0}
.wo-t{font-size:calc(var(--u)*10.2);line-height:1.6;margin:calc(var(--u)*8) 0 0}
.wo dl{display:grid;grid-template-columns:calc(var(--u)*62) 1fr;gap:calc(var(--u)*5) calc(var(--u)*12);margin:calc(var(--u)*9) 0 0}
.wo dt{font-size:calc(var(--u)*7);letter-spacing:.16em;text-transform:uppercase;font-weight:600;color:#6b645c;padding-top:calc(var(--u)*2.5)}
.wo dd{margin:0;font-size:calc(var(--u)*10.2);line-height:1.6}
.wo-story dl{grid-template-columns:calc(var(--u)*92) 1fr;gap:calc(var(--u)*8) calc(var(--u)*12);margin-top:calc(var(--u)*4)}
.wo-decide ol{margin:0;padding:0 0 0 calc(var(--u)*18);font-size:calc(var(--u)*10.2);line-height:1.6}
.wo-decide li{margin-bottom:calc(var(--u)*5)}
.wo-story,.wo-decide,.wo-contacts,.wo-steps{break-inside:avoid;page-break-inside:avoid}
.wo-steps table{width:100%;border-collapse:collapse;font-size:calc(var(--u)*10.2);line-height:1.55}
.wo-steps th{text-align:left;font-weight:600;white-space:nowrap;vertical-align:top;padding:calc(var(--u)*7) calc(var(--u)*16) calc(var(--u)*7) 0;width:calc(var(--u)*76);border-top:1px solid #d9d2c6}
.wo-steps td{padding:calc(var(--u)*7) 0;border-top:1px solid #d9d2c6;vertical-align:top}
.wo-steps td.wo-fx{white-space:nowrap;text-align:right;padding-left:calc(var(--u)*14);font-size:calc(var(--u)*7.5);letter-spacing:.12em;font-weight:600;color:#9a8c75;padding-top:calc(var(--u)*8.5)}
.wo-steps tr:last-child th,.wo-steps tr:last-child td{border-bottom:1px solid #d9d2c6}
.wo-note{font-size:calc(var(--u)*8.6);color:#6b645c;margin:calc(var(--u)*8) 0 0}
.wo-contacts p{font-size:calc(var(--u)*10.2);margin:0 0 calc(var(--u)*4)}
"""

def pdf_html():
    css = FONTS.replace("__F__", "brand/fonts") + TYPE + f"""
@page{{size:A4;margin:20mm 20mm 22mm;background:#F6F3EE;
  @bottom-left{{content:"OBIIMY × Armonia · Lanesta — концепція співпраці";font:400 7pt 'Montserrat',sans-serif;color:#6b645c;vertical-align:top;padding-top:4mm}}
  @bottom-right{{content:counter(page) " / " counter(pages);font:400 7pt 'Montserrat',sans-serif;color:#6b645c;vertical-align:top;padding-top:4mm}}}}
html{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{margin:0;background:#F6F3EE}}
.wo{{--u:1pt}}
.top{{display:flex;justify-content:space-between;align-items:center;margin-bottom:16mm}}
.top img{{height:7mm;display:block}}.top span{{font:500 7pt 'Montserrat',sans-serif;letter-spacing:.2em;text-transform:uppercase;color:#6b645c}}
.wo-formats{{break-before:page;page-break-before:always;margin-top:0!important}}
.wo-formats h2{{margin-bottom:2mm}}
.wo-head{{padding-top:14mm}}
.wo-cover{{height:222mm;display:flex;flex-direction:column}}.wo-cover .wo-who{{margin-top:auto}}
"""
    return (f'<!doctype html><html lang="uk"><head><meta charset="utf-8"><title>{esc(EYEBROW)} — {esc(TITLE)}</title><style>{css}</style></head>'
            f'<body><div class="top"><img src="brand/logo-ink.svg" alt="OBIIMY"><span>{esc(DATE)}</span></div>{article()}</body></html>')

def main():
    src = ROOT / "wedding-armonia-pdf.html"   # the print source next to brand/ (relative urls); not committed
    src.write_text(pdf_html(), encoding="utf-8")
    r = subprocess.run(["node", str(ROOT / "src" / "html-pdf.mjs"), str(src), str(PDF)], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip()[-800:])
    if r.returncode: sys.exit(r.returncode)
    try:
        import fitz
        doc = fitz.open(str(PDF)); print("pages", doc.page_count)
    except ImportError: pass

if __name__ == "__main__": main()
