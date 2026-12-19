#!/usr/bin/env python3
"""«Задачі Shopify» — a report page of the editor service (19.12.2026, «сделать страницу отчёт со статусами и комментариями
всех задач на нашем marketing.obiimy.world»). The advertisers' list for shop.obiimy.world (their Google doc of 19.12.2026)
plus the owner's additions (the blog, the design, the collections, the product pages): every task with its status and a
comment, what the eight reviewers said, and what is needed from the client. Mounted by src/deck-editor.py: GET /shopify-tasks,
behind the team key or the advertisers' guest password. Texts are Ukrainian. No sales figures here: the repository is public.

To change a status or a comment, edit TASKS below and deploy. Statuses: done | part | wait | no."""
import html

UPDATED = "19.12.2026"
SHOP = "https://shop.obiimy.world"

# (number, the task in the advertisers' words — shortened, status, what was done, what is left)
TASKS = [
    ("1", "Банер на головній більший: на телефоні його не можна було прочитати", "done",
     "Три слайди отримали окремі високі кадри для телефона (4:5, 2160 × 2700): Новий рік, Solo, Трипілля. Заголовок на екрані 390 px — від 42 px, кнопка намальована на банері, увесь слайд клікабельний. Знижки на новорічному слайді перевірено з цінами магазину в день випуску.",
     ""),
    ("2", "Блок «Sale» замінити на «Bestseller»: у Sale показувалися товари без знижки", "done",
     "На головній замість «Sale» — «Bestsellers»: окрема колекція /collections/bestsellers. Це справжній рейтинг — штуки, продані у 2026 році у власних каналах бренду (сайт, шоурум, виставки, Etsy) за даними CRM; лише те, що є в наявності й має щонайменше два фото. Перші чотири — по одному виробу кожного виду.",
     "Рейтинг складено вручну на 18.12.2026 — його варто оновлювати раз на квартал."),
    ("3", "Після Bestseller додати відгуки, підтягнути з Etsy", "wait",
     "Блок відгуків зроблено й поставлено на головну після Bestsellers: зірки, текст, автор, дата, що купили, джерело з посиланням. Поки відгуків немає, блок прихований — вигаданих відгуків не ставимо.",
     "Etsy не віддає сторінки автоматичним запитам (захист від роботів), обходити його не можна. Потрібне одне з двох: посилання на магазин Etsy і вхід у Chrome з розширенням Claude — або вивантаження відгуків (текст, ім’я, дата, товар). Після цього відгуки з’являться за кілька хвилин."),
    ("4", "Фото товару крупніше (як у прикладі: на всю ширину, лічильник 1/13)", "done",
     "На телефоні фото йде від краю до краю, одне на екран, в одній рамці 4:5, під ним лічильник «1/7» зі стрілками. На комп’ютері галерея займає більшу частину ширини, з мініатюрами. Фото, прив’язані до інших розмірів, більше не ховаються (раніше товар із двома фото показував одне).",
     ""),
    ("5", "Кнопка «Додати в кошик» яскрава — була непомітна", "done",
     "«Add to cart» — жовта (колір логотипа) з темним текстом, висота 54 px. «Buy it now» — друга за силою, контурна. Бузковий колір теми замінено на чорний, щоб не сперечався з жовтим.",
     ""),
    ("6", "На деяких товарах по одному фото: більше фото, показувати інші вироби з цим візерунком", "part",
     "До 59 товарів додано 96 фото з obiimy.world, яких бракувало в Shopify (старі фото й порядок не чіпали). На сторінці товару з’явився блок «The “…” print in other pieces»: усі інші вироби з тим самим принтом, знайдені пошуком магазину за назвою принта, і посилання на колекцію принта.",
     "42 товари досі мають одне фото (16 резинок, 16 паше, 5 наборів, 2 піжами, 2 футболки, 1 постіль) — на сайті для них інших фото немає. Потрібні нові зйомки; список товарів є."),
    ("7", "Кнопка «Додати в кошик» на першому екрані, краще закріпити внизу", "done",
     "Унизу екрана закріплено панель: назва, обраний розмір, ціна (зі старою ціною, якщо є знижка) і жовта кнопка. Вона з’являється, щойно основна кнопка не на екрані, і натискає саме її — тож форма, варіант, кошик і всі події аналітики лишаються рідними. Коли розмір розпродано, панель веде до вибору розміру.",
     ""),
    ("8", "Про доставку нечитабельно: доставка $20 — написати й одразу рахувати в кошику", "done",
     "Під кнопками товару — блок: «$20 flat-rate shipping per order», строк, повернення, мито. У кошику замість «Shipping calculated at checkout» три рядки: Subtotal, Shipping $20.00 (FedEx, flat rate per order), Total with shipping. Те саме на сторінці /cart. Рядок над шапкою сайту й смуга фактів на головній кажуть те саме.",
     "Ставку перевірено в налаштуваннях доставки магазину: одна зона, FedEx, $20 без умов. Якщо ставка зміниться, цифра міняється в одному файлі теми."),
    ("9", "Строк доставки теж важливий", "done",
     "«Estimated delivery 2–4 weeks» стоїть у блоці доставки на товарі, у кошику, в рядку над шапкою, у смузі фактів на головній і в розкривному блоці «Shipping & delivery» (звідки: Kyiv, Ukraine; трек-номер на пошту).",
     "Новорічний банер і строк 2–4 тижні: замовлення, зроблені зараз, приїдуть у січні. Чи писати це на банері — рішення власника."),
    ("10", "Відгуки на картці товару", "wait",
     "Той самий блок відгуків стоїть на сторінці товару; відгук можна прив’язати до принта — тоді він показується лише на товарах із цим принтом.",
     "Чекає на відгуки — див. пункт 3."),
    ("11", "Картка товару порожня, неінформативна; «ідеальний» кошик із прикладу", "done",
     "Товар: рядок під ціною (Natural silk · Original print · Made in Ukraine — лише для шовкових аксесуарів), блок доставки, три розкривні блоки (Shipping & delivery, Returns & exchanges, Silk care — тексти з політик магазину й пам’ятки з догляду). Кошик тепер відкривається шторкою: товари, одна пропозиція «Add a piece — shipping stays the same» (той самий принт, найдешевший виріб, якого ще немає в кошику), підсумок із доставкою, жовта «Check out», «Continue shopping».",
     "Смуги «до безкоштовної доставки лишилося…», як у прикладі, немає: безкоштовної доставки в магазині не існує, а вигадувати поріг не можна."),
    ("12", "Не писати «калькуляція доставки», а писати її вартість", "done",
     "Фразу «Shipping calculated at checkout» прибрано з товару й кошика — скрізь стоїть сума.",
     ""),
    ("13", "У картку товару додати товар із цієї ж колекції як пропозицію", "done",
     "Блок «той самий принт» (див. 6) із посиланням «From the collection …», нижче — «You may also like» (рекомендації Shopify), у кошику — одна пропозиція.",
     ""),
    ("+", "Перенести блог: англійською ті самі статті, що на сайті", "done",
     "Три англійські статті з obiimy.world/en/blog перенесено в блог магазину з їхніми датами: Luminous Blue, The Meaning Behind SOLO, SOLO — The Right to Experience Beauty. Текст — слово в слово; 12 зображень завантажено у файли магазину; два биті посилання на пресу виправлено.",
     "Обкладинки двох статей про SOLO — з українським написом (такі самі стоять на англійській версії сайту): потрібні англійські обкладинки. У статтях є чужі зображення (WGSN, Pantone, Vogue) — варто перевірити права перед рекламою на США."),
    ("+", "Покращити дизайн, підкреслити сторінки колекцій, доопрацювати сторінки товарів", "done",
     "Головна: смуга фактів, «Print collections» великими плитками (усі п’ять одразу, а не каруселлю), «Shop by category» сіткою, «New arrivals». Сторінка колекції: чотири товари в ряд, 24 на сторінку. Картки товарів: без рядка артикула, рівні назви, ціна помітніша. Зі сторінки /collections прибрано службові колекції.",
     "Зауваження товарознавця до самих даних каталогу — у списку нижче: їх тема не виправляє."),
]

# what the theme cannot fix: the catalogue's own data (the merchandiser's findings)
CATALOG = [
    "Один принт під двома назвами: «The Awakening» (хустка, твіллі, резинка, паше) і «Awakening» (двостороння хустка, набір). Блок «той самий принт» їх уже зводить, але назви варто уніфікувати.",
    "Опис маски «Exaltation» містить фразу про «coffee note» — схоже на текст іншого принта; немає матеріалу, розміру, догляду.",
    "Один вид виробу називається по-різному: «Silk twill» / «Twilly» / «Twill and scrunchie»; «pocket square» / «pache»; «scarf» / «shawl». Покупці в США шукають «twilly».",
    "Хустка «The Awakening» має розмір 17″×17″ за $45 — і окремо є паше 17″×17″ за ту саму ціну: це той самий виріб двічі.",
    "Набір «Delight»: в описі «Shawl 17″x17″», хоча розміри є до 35″; знижка стоїть лише на двох із шести варіантів.",
    "Плитка колекції «Sale» на /collections — банер із написом «up to 50%»: його треба замінити або підтвердити цифру.",
    "Описи загалом емоційні, без складу, розмірів і обробки краю. Потрібен короткий список характеристик для кожного виду виробу.",
]

# (who, score before, score after round 1, score after round 2, the verdict in one line)
EXPERTS = [
    ("Рекламіст (платний трафік, США)", "4", "6,5", "8", "Публікувати. Головний резерв конверсії, що лишився, — відгуки."),
    ("Арт-директор", "4,5", "7", "8", "Публікувати. Бузковий прибрано, ціни й заголовки вирівняно."),
    ("Продажник (конверсія, середній чек)", "4", "7", "8,5", "Публікувати. Сума в кошику правдива для кожної країни."),
    ("Товарознавець", "5", "6,5", "8,5", "Публікувати. Блок «той самий принт» показує правильні вироби; решта — дані каталогу."),
    ("Експерт з інтеграцій", "8,5", "8,5", "9", "Безпечно для оплати, оформлення, пікселів, аналітики й CRM."),
    ("Експерт з поведінки користувачів", "5", "7,5", "8,7", "Публікувати. Після випуску глянути на телефоні сторінку кошика й банер cookie."),
    ("Старший тестувальник", "7", "8", "9", "Жодна перевірка не блокує випуск: галерея, панель, кошик, оплата пройшли."),
    ("Старший інженер контролю якості", "6,5", "8", "8,8", "Реліз підписано. Стару тему тримати для відкату."),
]

NOT_TOUCHED = "Оплату, оформлення замовлення, піксель Meta, GA4, передавання замовлень у CRM, застосунки магазину не змінювали: правки стосуються лише теми. Перевірено проходженням шляху «товар → кошик → оплата» на живій темі й на новій: ті самі події (перегляд товару, додавання в кошик), той самий перехід на оплату з PayPal та експрес-кнопками. Стару тему збережено неопублікованою — повернення до неї займає одну хвилину."

ST = {"done": ("Зроблено", "ok"), "part": ("Частково", "part"), "wait": ("Чекає на дані", "wait"), "no": ("Не зроблено", "no")}

def _e(s): return html.escape(s, quote=False)

def _page():
    n = {k: sum(1 for t in TASKS if t[2] == k) for k in ST}
    rows = "".join(
        '<tr class="st-%s"><td class="n">%s</td><td><b>%s</b></td><td><span class="tag %s">%s</span></td><td>%s%s</td></tr>' % (
            ST[t[2]][1], _e(t[0]), _e(t[1]), ST[t[2]][1], ST[t[2]][0], _e(t[3]), ('<p class="left"><b>Що лишилося:</b> %s</p>' % _e(t[4])) if t[4] else "")
        for t in TASKS)
    ex = "".join("<tr><td>%s</td><td class=\"c\">%s</td><td class=\"c\">%s</td><td class=\"c\"><b>%s</b></td><td>%s</td></tr>" % tuple(_e(str(x)) for x in e) for e in EXPERTS)
    need = "".join("<li>%s</li>" % _e(x) for x in (
        "Відгуки з Etsy: посилання на магазин і доступ через Chrome — або вивантаження відгуків (пункти 3 і 10).",
        "Нові фото для 42 товарів, у яких одне фото (пункт 6).",
        "Англійські обкладинки для двох статей про SOLO; перевірити права на чужі зображення в статтях.",
        "Рішення щодо новорічного банера: чи писати на ньому, що замовлення приїде за 2–4 тижні.",
        "Виправлення в даних каталогу — список нижче.",
        "Рекламістам: кошик тепер відкривається шторкою, тож подія перегляду сторінки кошика (view_cart) у звітах рідшає — покупець іде з шторки одразу на оплату. Це не збій відстеження; begin_checkout і add_to_cart працюють як раніше."))
    cat = "".join("<li>%s</li>" % _e(x) for x in CATALOG)
    return """<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Задачі Shopify — OBIIMY</title>
<style>
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--yel:#f4c430}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1100px;margin:0 auto;padding:44px 20px 100px}h1{font-weight:500;font-size:32px;margin:0 0 6px;letter-spacing:-.01em}.sub{color:var(--muted);margin:0 0 8px;font-size:15px}
h2{font-weight:500;font-size:22px;margin:40px 0 12px;padding-top:26px;border-top:1px solid var(--line)}p{margin:0 0 12px}a{color:#7a5a16}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:18px 0 6px}.kpi{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px}.kpi b{display:block;font-size:28px;font-weight:500}.kpi span{font-size:14px;color:var(--muted)}
table{width:100%%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:15px;margin:12px 0}th,td{padding:12px 14px;border-top:1px solid var(--line);text-align:left;vertical-align:top}th{border-top:0;font-size:13px;color:var(--muted);font-weight:500;text-transform:uppercase;letter-spacing:.05em}
td.n{width:44px;color:var(--muted);font-weight:600}td.c{text-align:center;white-space:nowrap}td:nth-child(2){width:26%%}td:nth-child(3){width:130px}
.tag{display:inline-block;border-radius:999px;padding:3px 11px;font-size:13px;font-weight:600;white-space:nowrap}.tag.ok{background:#dff3e2;color:#1d5f2c}.tag.part{background:#fff1c9;color:#7a5a16}.tag.wait{background:#e5ecf8;color:#27457d}.tag.no{background:#f8dedb;color:#8a2a20}
.left{margin:8px 0 0;font-size:14.5px;color:#4a443d}.note{background:#fff;border-left:3px solid var(--yel);padding:12px 16px;border-radius:0 10px 10px 0;margin:16px 0;font-size:15px}
ul{margin:0 0 12px;padding-left:20px}li{margin:6px 0}
@media (max-width:720px){h1{font-size:26px}table,tbody,tr,td{display:block;width:auto!important}tr:first-child{display:none}td{border-top:0;padding:4px 14px;white-space:normal!important}td.c{text-align:left;display:inline-block;padding-right:0}td.c+td.c:before{content:'→ ';color:var(--muted)}tr{border-top:1px solid var(--line);padding:10px 0}td.n{padding-bottom:0!important}main{overflow-wrap:anywhere}}
</style></head><body><main>
<h1>Задачі рекламістів для Shopify</h1>
<p class="sub">shop.obiimy.world · стан на %(updated)s · список із документа рекламістів від 19.12.2026 і доповнення власника (блог, дизайн, колекції, сторінки товарів)</p>
<div class="kpis">
 <div class="kpi"><b>%(done)s</b><span>зроблено</span></div>
 <div class="kpi"><b>%(part)s</b><span>зроблено частково</span></div>
 <div class="kpi"><b>%(wait)s</b><span>чекає на дані від клієнта</span></div>
 <div class="kpi"><b>%(total)s</b><span>задач усього</span></div>
</div>
<div class="note"><b>Що не чіпали.</b> %(not_touched)s</div>

<h2>Задачі</h2>
<table class="t"><tr><th>№</th><th>Задача</th><th>Статус</th><th>Що зроблено</th></tr>%(rows)s</table>

<h2>Що потрібно від клієнта</h2>
<ul>%(need)s</ul>

<h2>Оцінки експертів</h2>
<p>Нову версію двічі перевіряли вісім незалежних експертів: кожен у своїй сфері, за 10-бальною шкалою. Умова випуску — жодної критичної проблеми й оцінка не нижче 7 у кожного. Після другого кола критичних проблем немає в жодного; тему опубліковано 19.12.2026.</p>
<table><tr><th>Експерт</th><th>Було</th><th>Коло 1</th><th>Коло 2</th><th>Висновок</th></tr>%(ex)s</table>

<h2>Зауваження до даних каталогу</h2>
<p>Це знайшов товарознавець. Тема цього не виправляє — правити треба самі товари (назви, описи, ціни варіантів):</p>
<ul>%(cat)s</ul>

<h2>Де подивитися</h2>
<ul>
 <li><a href="%(shop)s/" target="_blank" rel="noopener">Головна</a> · <a href="%(shop)s/collections/bestsellers" target="_blank" rel="noopener">Bestsellers</a> · <a href="%(shop)s/products/twill-and-scrunchie-delight" target="_blank" rel="noopener">сторінка товару</a> · <a href="%(shop)s/collections/twilly" target="_blank" rel="noopener">колекція</a> · <a href="%(shop)s/blogs/blog" target="_blank" rel="noopener">блог</a></li>
 <li>Дивитися найкраще з телефона: більшість правок — саме для нього.</li>
</ul>
</main></body></html>""" % dict(updated=UPDATED, done=n["done"], part=n["part"], wait=n["wait"], total=len(TASKS), not_touched=_e(NOT_TOUCHED), rows=rows, need=need, ex=ex, cat=cat, shop=SHOP)

PAGE = _page()
