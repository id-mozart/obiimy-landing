#!/usr/bin/env python3
"""Extra B2B pages: certificates, agencies, speakers, English, plus two 3D/art versions (b2b-garden, b2b-atelier)."""
import importlib.util, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT.parent
_spec = importlib.util.spec_from_file_location("b2b", ROOT / "build-b2b.py")
b2b = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(b2b)
img, typo, hero, facts_html, proof_html, form_html, shell = b2b.img, b2b.typo, b2b.hero, b2b.facts_html, b2b.proof_html, b2b.form_html, b2b.shell
PHONE, PHONE_HREF, MAIL, SAMPLE_URL, EN, TG, SHOWROOM = b2b.PHONE, b2b.PHONE_HREF, b2b.MAIL, b2b.SAMPLE_URL, b2b.EN, b2b.TG, b2b.SHOWROOM
DOCS_FAQ, BATCH_FAQ = b2b.DOCS_FAQ, b2b.BATCH_FAQ
PROOF = proof_html("Де вже є Obiimy", "Obiimy продається у роздрібних партнерів в Україні та за кордоном, а історію бренду розповідали LIGA.net та INSIDER UA.", first=True)

def contact(title, text):
    return f'<div class="contact"><p class="eyebrow">Напишіть нам</p><h2>{title}</h2><p>{text}</p><p class="big"><a href="{PHONE_HREF}">{PHONE}</a></p><p><a href="mailto:{MAIL}">{MAIL}</a> · <a href="{TG}">Telegram @OBIIMY_sales</a></p><p class="show">Шоурум: {SHOWROOM} — шовк можна подивитися й торкнутися наживо.</p></div>'

BASE_FIELDS = [
    ("company", "Компанія", "input", True, {"ph": "Назва компанії", "ac": "organization"}),
    ("name", "Ваше ім’я", "input", True, {"ph": "Як до вас звертатись", "ac": "name"}),
    ("phone", "Телефон", "tel", True, {"ph": "+380", "ac": "tel", "err": "Вкажіть номер телефону"}),
    ("email", "Email", "email", True, {"ph": "для розрахунку", "ac": "email", "err": "Вкажіть коректний email"}),
]
PAY = ("payment", "Оплата", "select:Безготівково, ТОВ|Безготівково, ФОП|Карткою", False, {})


CERT_FIG = ('<figure class="cert" aria-label="Приклад подарункового сертифіката Obiimy у жовтому конверті">'
    '<img class="silk" src="tex/tysha-sertsia.jpg" alt="" width="1024" height="1024">'
    '<div class="env"></div>'
    '<div class="card"><img src="brand/logo-ink-480.webp" alt="Obiimy" width="75" height="16"><span class="k">Подарунковий сертифікат</span><span class="v">2 000 грн</span><small>На будь-який товар на obiimy.world · діє 3 місяці</small></div>'
    '</figure>')

# ---------------------------------------------------------------- certificates (Studio)
def certificates():
    body = hero("Сертифікати · для команд і віддалених колег", "Подарунок, який людина обирає сама",
        "Подарунковий сертифікат Obiimy на будь-який товар каталогу: ви тримаєте бюджет, а людина обирає хустку, твіллі, маску для сну чи набір під себе.<span class=\"m-hide\"> Без збору розмірів і адрес — для команд у різних містах.</span>",
        "Отримати умови для команди", "Сертифікати на obiimy.world", "https://obiimy.world/sertyfikaty/",
        "Номінали 1 000, 1 500, 2 000, 2 500 і 4 000 грн · діють 3 місяці.", "photo/kolo-1.webp", "", "", pos="50% 12%", figure=CERT_FIG) + facts_html([
        ("5 номіналів", "1 000 · 1 500 · 2 000 · 2 500 · 4 000 грн"),
        ("3 місяці", "Строк, протягом якого людина обирає подарунок"),
        ("2 формати", "Електронний на email або друкований"),
        ("Будь-який товар", "Хустки, твіллі, маски, набори, Obiimy HOME"),
    ]) + f"""
  <section class="block" id="how"><div class="wrap grid2">
    <div><p class="eyebrow">Як це працює</p><h2 style="margin-top:10px">Три кроки замість таблиці розмірів</h2>
      <div class="steps" style="grid-template-columns:1fr;gap:18px;margin-top:22px">
        <div><h3>Номінал і список</h3><p>Оберіть номінал на людину й надішліть список імен та email. Для ключових людей — більший номінал.</p></div>
        <div><h3>Електронний чи фізичний</h3><p>Електронний сертифікат — на email кожному; фізичний — друкований, в офіс або кожному на відділення.</p></div>
        <div><h3>Вибір протягом 3 місяців</h3><p>Людина сама обирає будь-який товар на obiimy.world у зручний час.</p></div>
      </div>
      <p class="note">Хочете подарувати конкретну річ? Зберіть її в <a href="b2b-atelier">3D-конструкторі</a> або оберіть <a href="b2b-sets">готовий набір</a>.</p>
    </div>
    <figure>{img("img/sets/cert-2000.webp", "Подарунковий сертифікат Obiimy у руках", sizes="(max-width: 960px) 100vw, 50vw")}</figure>
  </div></section>

  <section class="block alt" id="nominals"><div class="wrap">
    <div class="head"><p class="eyebrow">Номінали</p><h2>Що можна обрати на кожну суму</h2><p class="sub">Приклади з каталогу Obiimy — сертифікат діє на будь-який товар.</p></div>
    <div class="grid4">
      <div class="card photo">{img("img/sets/scr3.webp", "Набір шовкових резинок у коробці", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><p class="eyebrow">1 000 і 1 500 грн</p><h3>Резинки або обруч</h3><p>Шовкова резинка чи обруч для вмивання — 700 грн; набір резинок Zero waste (3 шт.) — 1 250 грн.</p></div></div>
      <div class="card photo">{img("photo/paris-bun.jpg", "Твіллі у волоссі", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><p class="eyebrow">2 000 грн</p><h3>Твіллі або паше</h3><p>Твіллі 84 × 5 чи хустка 44 × 44 — 1 600 грн; набір резинок Zero waste (5 шт.) — 2 000 грн.</p></div></div>
      <div class="card photo">{img("img/sets/twscr-makiv.webp", "Твіллі й резинка у святковій коробці", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><p class="eyebrow">2 500 грн</p><h3>Твіллі й резинка</h3><p>Подарунковий набір у коробці — 2 200 грн.</p></div></div>
      <div class="card photo">{img("img/sets/tw44-vpevnenist.webp", "Твіллі й хустка у жовтій коробці", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><p class="eyebrow">4 000 грн</p><h3>Набір або маска</h3><p>Твіллі й хустка 44 — 3 100–4 080, маска й резинка — 3 280, хустка 65 — 3 200.</p></div></div>
    </div>
  </div></section>

  <section class="block" id="cases"><div class="wrap grid2">
    <figure>{img("photo/mizh-2.webp", "Шовкова хустка на голові, біле пальто", sizes="(max-width: 960px) 100vw, 50vw")}</figure>
    <div><p class="eyebrow">Коли сертифікат кращий за коробку</p><h2 style="margin-top:10px">Чотири ситуації</h2>
      <div class="faq" style="margin-top:22px">
        <details open><summary>Віддалена команда</summary><p>Люди в різних містах і країнах — електронний сертифікат приходить на email, а річ людина замовляє сама.</p></details>
        <details><summary>Різні смаки</summary><p>Один принт на всіх не завжди працює. Із сертифікатом кожен обирає свій — і подарунок не доводиться передаровувати.</p></details>
        <details><summary>Коли часу обмаль</summary><p>Електронний сертифікат не залежить від пакування й пошти — зручно, коли до події лишилося кілька днів.</p></details>
        <details><summary>Подяка клієнту</summary><p>Сертифікат на 4 000 грн — стриманий жест, який не виглядає як реклама.</p></details>
      </div>
    </div>
  </div></section>

  <section class="block alt" id="faq"><div class="wrap">
    <div class="head"><p class="eyebrow">Питання</p><h2>Що зазвичай питають</h2></div>
    <div class="faq">
      <details><summary>Скільки діє сертифікат?</summary><p>Три місяці — за цей час людина обирає будь-який товар каталогу.</p></details>
      <details><summary>Електронний чи фізичний?</summary><p>Обидва варіанти: електронний — на email, фізичний — друкований, готовий до вручення.</p></details>
      <details><summary>Якщо річ дорожча за номінал?</summary><p>Умови доплати різниці підтвердимо в розрахунку.</p></details>
      <details><summary>Чи можна інший номінал?</summary><p>На сайті — 1 000, 1 500, 2 000, 2 500 і 4 000 грн. Інший номінал для компанії обговорюємо в запиті.</p></details>
      {DOCS_FAQ}
    </div>
  </div></section>
  {PROOF}

  <section class="form-block alt" id="request"><div class="wrap">
    {contact("Отримати умови для команди", "Кількість людей і номінал — повернемось із розрахунком і форматом сертифікатів.")}
    <div>{form_html("f-cert", "Сертифікати для команди", BASE_FIELDS + [
        ("qty", "Кількість сертифікатів", "number", False, {"ph": "наприклад, 25"}),
        ("nominal", "Номінал", "select:1 000 грн|1 500 грн|2 000 грн|2 500 грн|4 000 грн|Різні номінали", False, {}),
        ("format", "Формат", "select:Електронний на email|Фізичний (друкований)|Ще не знаю", False, {}),
        PAY,
        ("note", "Коментар", "textarea", False, {"ph": "Нагода, терміни, різні номінали для різних людей…"}),
    ], "")}</div>
  </div></section>"""
    return dict(slug="b2b-certificates", skin="studio", title="Подарункові сертифікати Obiimy для команд",
        desc="Корпоративні сертифікати Obiimy на будь-який товар: 1 000, 1 500, 2 000, 2 500 і 4 000 грн, діють 3 місяці, електронні або фізичні. Для віддалених команд і клієнтів.",
        og="photo/kolo-1.webp", nav=[("Як це працює", "how"), ("Номінали", "nominals"), ("Коли доречно", "cases"), ("Питання", "faq"), ("Контакт", "request")],
        cta="Запит", sticky="Сертифікати для команд · від 1 000 грн", body=body)


# ---------------------------------------------------------------- wedding salons (Maison) — the client, 16.12.2026: «придумай и оформь возможности сотрудничества обиймы со свадебным салоном»
# Every price is the retail one of obiimy.world (the Horoshop export, checked 16.12.2026); photos — the product galleries of obiimy.world (photo/wed/).
# Terms the brand has not named (wholesale price, minimum batch, what a salon earns on a promo code, re-orders, exclusivity) are «у відповіді на запит», never a number.
# Round 1 of the experts (16.12.2026): the lavender pajamas left the page (a bride gets ready in white), every format says how the salon earns, the formats go from the
# lowest entry to the shelf, the turban is «шовк і махра», free packaging + logo sticker only for the salon's own gifts (the client's letter is about corporate orders).
def wedding():
    def fmt(k, tag, t, d): return f'<div class="card"><span class="k">{k}</span><p class="eyebrow" style="margin-top:8px">{tag}</p><h3>{t}</h3><p>{d}</p></div>'
    def item(ph, alt, eyebrow, t, d, rows):
        pr = "".join(f'<div class="price-row"><span>{a}</span><span class="num">{b}</span></div>' for a, b in rows)
        return f'<div class="card photo">{img(ph, alt, sizes="(max-width: 640px) 100vw, 33vw")}<div class="in"><p class="eyebrow">{eyebrow}</p><h3>{t}</h3><p>{d}</p><div class="rows">{pr}</div></div></div>'
    formats = "".join([
        fmt("01", "Дарувати", "Комплімент до сукні", "Салон дарує нареченій, яка обрала сукню, шовкову резинку, твіллі чи маску для сну. Ви купуєте подарунки за оптовим прайсом; подарункове пакування й наліпка з логотипом салону всередині коробки — безкоштовно. Подарункові коробки Obiimy — жовті."),
        fmt("02", "Без товару на полиці", "Сертифікат від салону", "Салон купує сертифікати Obiimy на 1 000 – 4 000 грн і дарує їх нареченим; наречена сама обирає шовк на obiimy.world. Сертифікат діє 3 місяці, тож вручати його радимо ближче до весілля — на останній примірці. Умови купівлі й чи може салон продавати сертифікати — у відповіді на запит."),
        fmt("03", "За домовленістю", "Промокод салону", "Промокод салону для наречених в інтернет-магазині Obiimy. Можливість і умови — для нареченої й для салону — уточнимо у відповіді на запит."),
        fmt("04", "Продавати", "Полиця Obiimy в салоні", "Ви купуєте добірку за оптовим прайсом і продаєте за роздрібною ціною; ваш заробіток — різниця. Подарункові набори — у фірмових коробках, готові до вручення."),
        fmt("05", "Підтримка від Obiimy", "Готові фото", "Фото двох зйомок Obiimy й предметні фото речей — для ваших соцмереж. Шовк для вашої зйомки ранку нареченої — обговорюємо."),
        fmt("06", "Підтримка від Obiimy", "Подія в салоні", "День наречених із шовком у вашому салоні — можливість і формат узгодимо окремо. Майстер-клас від художниці й засновниці Світлани Сніжко — за бажанням; формат, дату й вартість також узгоджуємо окремо."),
        fmt("07", "Підтримка від Obiimy", "Персоналізація", "Підпис до подарунка за вашим текстом, нашивна бирка, друковані матеріали з логотипом, індивідуальний принт — залежно від строків; ціни й строки — у розрахунку."),
    ])
    items = "".join([
        item("photo/wed/nizhnist-portret.jpg", "Блакитна шовкова твіллі «Ніжність» під капелюхом", "Щось блакитне", "Твіллі «Ніжність»",
             "Блакитна шовкова стрічка 84 × 5 для весільної прикмети: у зачіску, на зап’ястя або на сумку.",
             [("Твіллі «Ніжність» 84 × 5", "1 600 грн"), ("Твіллі й резинка в коробці", "2 200 грн")]),
        item("photo/wed/nizhnist-nabir.jpg", "Твіллі й резинки «Ніжність» на стеблі кали", "Дружкам нареченої", "Резинки й твіллі",
             "Однаковий подарунок кожній дружці — або свій принт для кожної.",
             [("Шовкова резинка", "700 грн"), ("Твіллі й резинка в коробці", "2 200 грн")]),
        item("photo/wed/bilyi-nabir.jpg", "Набір «Білий»: наволочка, тюрбан і міні-резинка", "Ранок нареченої", "Набір «Білий»",
             "Наволочка 50 × 70, тюрбан і міні-резинка у фірмовій подарунковій коробці. Шовк — 100% італійський.",
             [("Набір «Білий»", "7 950 грн"), ("Наволочка «Біла» 50 × 70", "4 200 грн")]),
        item("photo/wed/turban-bilyi.jpg", "Білий тюрбан Obiimy із шовку й махри", "Перед церемонією", "Тюрбан «Білий»",
             "Шовк і махра: для ранку перед зачіскою й макіяжем — і для зйомки ранку нареченої.",
             [("Тюрбан «Білий»", "3 500 грн")]),
        item("photo/wed/nizhnist-khustka.jpg", "Шовкова хустка «Ніжність» на стеблі квітки", "Мамі нареченої", "Хустка «Ніжність»",
             "Подарунок від нареченої мамі або хрещеній: шовкова хустка з авторським принтом.",
             [("Хустка 65 × 65", "3 200 грн"), ("Хустка 88 × 88", "4 400 грн")]),
        item("photo/wed/melodiia-maska.jpg", "Маска для сну «Мелодія двох» із чохлом у фірмовій коробці Obiimy", "У весільну подорож", "Принт «Мелодія двох»",
             "Маска для сну в чохлі — у літак і в готель; у наборі для сну до неї додається шовкова резинка.",
             [("Маска для сну", "2 700 грн"), ("Набір для сну: маска й резинка", "3 280 грн")]),
    ])
    groom = "".join([
        item("photo/wed/pashe-nizhnist.jpg", "Шовкова хустка паше «Ніжність» — блакитна з білими квітами", "Пара в одному принті", "Паше й твіллі «Ніжність»",
             "Нареченому — паше в кишеню, нареченій — твіллі в зачіску: один принт на двох.",
             [("Паше «Ніжність» 44 × 44", "1 600 грн"), ("Твіллі «Ніжність» 84 × 5", "1 600 грн")]),
        item("photo/wed/pashe-synii.jpg", "Паше «Синій» у нагрудній кишені темного піджака", "Темний костюм", "Паше «Синій»",
             "Синій акцент для нареченого — стриманий і помітний на темному піджаку.",
             [("Паше 44 × 44", "1 600 грн")]),
        item("photo/wed/pashe-probudzhennia.jpg", "Паше «Пробудження» в нагрудній кишені синього піджака", "Синій костюм", "Паше «Пробудження»",
             "М’ятний відтінок із квітами — до синього костюма нареченого або бояр.",
             [("Паше 44 × 44", "1 600 грн"), ("Двостороннє паше 44 × 44", "2 400 грн")]),
    ])
    body = hero("Для весільних салонів і бутиків", "Шовк Obiimy у вашому весільному салоні",
        "Наречена приходить по сукню — а йде ще й із білим шовком для ранку весілля, блакитною твіллі в зачіску, паше для нареченого й подарунками дружкам. Салону — ще один продаж поруч із сукнею<span class=\"m-hide\">: почати можна з компліменту до сукні або сертифіката, без товару на полиці</span>.",
        "Отримати оптовий прайс і умови", "Пропозиція для салону (PDF)", "obiimy-vesilnym-salonam.pdf",
        f"Прайс і умови для салону — у відповідь на запит. <a href=\"{TG}\">Telegram @OBIIMY_sales</a>.", "photo/wed/bilyi-ranok.jpg", "Білий тюрбан, шовкова наволочка й резинка з набору «Білий»", "Набір «Білий» — 7 950 грн", pos="50% 22%") + facts_html([
        ("7 форматів", "Від подарунка нареченій до полиці в салоні"),
        ("Від 700 грн", "Роздрібна ціна шовкової резинки — подарунок чи покупка біля каси"),
        ("Без полиці", "Можна почати із сертифікатів Obiimy — без товару в салоні"),
        ("Шоурум у Києві", "Шовк можна побачити наживо й відчути на дотик"),
    ]) + f"""
  <style>
    #formats .card .eyebrow{{font-size:10.5px;opacity:.75}}
    #range .card.photo img,#groom .card.photo img{{aspect-ratio:1/1;object-fit:cover;width:100%;height:auto}}
    #range .card.photo,#groom .card.photo{{display:flex;flex-direction:column}} #range .card.photo .in,#groom .card.photo .in{{display:flex;flex-direction:column;flex:1}} #range .rows,#groom .rows{{margin-top:auto}}
    #groom figure img{{aspect-ratio:4/5;object-fit:cover;object-position:50% 30%;display:block;width:100%;height:auto}}
    #how figure img{{aspect-ratio:4/5;object-fit:cover;object-position:50% 20%}}
    .wed-cta{{display:flex;flex-wrap:wrap;gap:12px 18px;align-items:center;margin-top:28px}} .wed-cta p{{margin:0;color:var(--ink2)}}
    .wed-fast{{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 6px}} .wed-fast a,.wed-cta a{{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:14px 28px;border-radius:999px;font-weight:600;text-decoration:none;white-space:nowrap}}
    .wed-fast a.btn-gold,.wed-cta a.btn-gold{{background:var(--gold);color:var(--ink)}} .wed-fast a.btn-line{{border:1px solid var(--ink);color:var(--ink)}}
    #request .contact h2{{color:var(--ink)}}
    .facts div{{min-width:0}} .facts b{{overflow-wrap:anywhere}}
    #range .card.photo,#groom .card.photo{{background:#EEECE6}} #range .card.photo .in,#groom .card.photo .in{{background:#fff}} #range .card.photo img,#groom .card.photo img{{mix-blend-mode:multiply;display:block}}
    #groom .grid2{{align-items:start}}
    @media (max-width:640px){{ #formats .grid4{{grid-template-columns:1fr}} #formats .card{{padding-bottom:18px}} }}
  </style>
  <section class="block" id="why"><div class="wrap grid2">
    <figure>{img("photo/wed/nizhnist-zachiska.jpg", "Блакитна твіллі «Ніжність» у зачісці, білий жакет", sizes="(max-width: 960px) 100vw, 50vw")}</figure>
    <div><p class="eyebrow">Навіщо це салону</p><h2 style="margin-top:10px">Сукня — на один день. Шовк — надовго</h2>
      <div class="steps" style="grid-template-columns:1fr;gap:18px;margin-top:22px">
        <div><h3>Ще один продаж поруч із сукнею</h3><p>Ранок весілля, «щось блакитне», подарунки дружкам — до кожного з цих моментів у каталозі Obiimy є річ. У вас наречена може забрати її разом із сукнею.</p></div>
        <div><h3>Подарунок, який не треба пакувати</h3><p>Подарункові набори Obiimy вже зібрані у фірмових коробках: консультант дістає з полиці готовий подарунок.</p></div>
        <div><h3>Привід лишатися на зв’язку</h3><p>Сукню купують один раз. Шовк — на річницю, мамі, подрузі, яка теж виходить заміж.</p></div>
      </div>
    </div>
  </div></section>

  <section class="block alt" id="formats"><div class="wrap">
    <div class="head"><p class="eyebrow">Формати співпраці</p><h2>Сім способів працювати разом</h2><p class="sub">Чотири способи дарувати й продавати — і три, якими Obiimy підтримує салон. Можна почати з одного й додавати інші, коли побачите попит.</p></div>
    <div class="grid4">{formats}
      <div class="card" style="background:#15141a;border-color:#15141a"><span class="k" style="color:#f5b800">→</span><h3 style="color:#fff;margin-top:8px">Один формат — і далі за попитом</h3><p style="color:#d9d6d0">Найпростіший старт — комплімент до сукні або сертифікат.</p><p style="margin-top:14px"><a href="#request" style="color:#f5b800;font-weight:600">Отримати прайс і умови →</a></p></div>
    </div>
  </div></section>
  {proof_html("Obiimy вже продається в роздрібних партнерів", "В Україні, Канаді й Великій Британії: INTERTOP, Hram, Be Brave, UFD London. Історію бренду розповідали LIGA.net та INSIDER UA.", first=True)}

  <section class="block alt" id="range"><div class="wrap">
    <div class="head"><p class="eyebrow">Що запропонувати нареченій</p><h2>Шість моментів весілля — і шовк до кожного</h2><p class="sub">Кожна картка — підказка консультанту: момент весілля, річ і роздрібна ціна з obiimy.world. Біле й блакитне — для самої нареченої, принти — для дружок і мами.</p></div>
    <div class="grid3">{items}</div>
    <div class="wed-cta"><a class="btn btn-gold" href="#request">Отримати оптовий прайс</a><p>Оптові ціни на ці речі й умови для салону — у відповідь на запит.</p></div>
  </div></section>

  <section class="block" id="groom"><div class="wrap">
    <div class="grid2">
      <figure>{img("photo/wed/pashe-narechenyi.jpg", "Чоловік у світлому піджаку з двостороннім паше «Поцілунок сонця» в нагрудній кишені", sizes="(max-width: 960px) 100vw, 50vw")}</figure>
      <div><p class="eyebrow">Нареченому</p><h2 style="margin-top:10px">Паше в кишеню піджака — шовк і для нього</h2>
        <p style="margin-top:14px;color:var(--ink2);max-width:36em">Нагрудна хустка паше 44 × 44 — чоловіча частина того самого образу. Її можна запропонувати під час тієї самої примірки: з полиці або як подарунок парі до сукні.</p>
        <div class="steps" style="grid-template-columns:1fr;gap:18px;margin-top:22px">
          <div><h3>Подарунок від нареченої</h3><p>Паше — річ, яку наречена може купити нареченому сама, поки приміряє сукню.</p></div>
          <div><h3>Нареченому — в тон образу нареченої</h3><p>Частина принтів є і в паше, і у твіллі — наприклад, «Ніжність»: пару можна зібрати в одному малюнку.</p></div>
          <div><h3>Боярам і батькові</h3><p>Однакові паше для бояр або окремий принт для батька нареченої: у каталозі зараз понад 30 паше з одностороннім друком і близько 20 двосторонніх.</p></div>
        </div>
      </div>
    </div>
    <div class="grid3" style="margin-top:36px">{groom}</div>
    <div class="wed-cta"><a class="btn btn-gold" href="#request">Отримати оптовий прайс</a><p>Паше 44 × 44: з одностороннім друком — 1 600 грн, двостороннє — 2 400 грн у роздріб. Оптові ціни — у відповідь на запит.</p></div>
  </div></section>

  <section class="block alt" id="how"><div class="wrap grid2">
    <div><p class="eyebrow">Як почати</p><h2 style="margin-top:10px">Три кроки до початку співпраці</h2>
      <div class="steps" style="grid-template-columns:1fr;gap:18px;margin-top:22px">
        <div><h3>Запит</h3><p>Напишіть назву салону, місто й формат, який цікавить. Решту уточнимо самі.</p></div>
        <div><h3>Добірка й умови</h3><p>Надішлемо оптовий прайс, добірку речей для ваших наречених і умови обраного формату. Шовк можна подивитися в шоурумі: {SHOWROOM}.</p></div>
        <div><h3>Старт</h3><p>Відправляємо Новою поштою; строк відправки вашого замовлення й умови дозамовлення підтвердимо у відповіді.</p></div>
      </div>
    </div>
    <figure>{img("photo/wed/bilyi-portret.jpg", "Білий тюрбан і шовкова наволочка з набору «Білий»", sizes="(max-width: 960px) 100vw, 50vw")}</figure>
  </div></section>

  <section class="block" id="faq"><div class="wrap">
    <div class="head"><p class="eyebrow">Питання</p><h2>Часті питання</h2></div>
    <div class="faq">
      <details open><summary>Що з нерозпроданим?</summary><p>Комплімент до сукні ви замовляєте для своїх наречених, тож залишків товару немає; сертифікат не потребує товару на полиці. Для полиці радимо почати з недорогих речей — резинок, твіллі, масок для сну; розмір першого замовлення узгодимо у відповіді. Чи можливі повернення або обмін залишків, скажемо прямо — до першого замовлення.</p></details>
      <details><summary>Яка мінімальна партія й оптова ціна?</summary><p>Оптовий прайс і умови щодо мінімального замовлення надсилаємо у відповідь на запит — разом із добіркою для вашого салону.</p></details>
      <details><summary>Чи можна почати без товару на полиці?</summary><p>Так: сертифікати Obiimy не потребують товару в салоні; умови купівлі для салону — у відповіді на запит. Промокод для наречених — можливість і умови теж уточнимо у відповіді.</p></details>
      <details><summary>Що з білого й світлого є в каталозі?</summary><p>Набір «Білий» (наволочка 50 × 70, тюрбан, міні-резинка), окремо тюрбан «Білий» і наволочка «Біла». Інші однотонні речі й відтінки підберемо в добірці; хустки, твіллі й резинки — з авторськими принтами.</p></details>
      <details><summary>Чи можна додати логотип салону?</summary><p>До замовлення подарунків від салону (комплімент до сукні) подарункове пакування й наліпка з логотипом усередині коробки — безкоштовно. Подарункові коробки Obiimy — жовті; наліпка з логотипом салону — всередині коробки. Для інших форматів уточнимо у відповіді. Нашивна бирка, друковані матеріали чи індивідуальний принт — залежно від строків; ціни й строки — у розрахунку.</p></details>
      <details><summary>Чи буде Obiimy в сусідньому салоні?</summary><p>Напишіть місто — умови саме для вашого салону обговоримо до першого замовлення.</p></details>
      <details><summary>А якщо на obiimy.world акція?</summary><p>Як співвідносяться ціна в салоні й акції інтернет-магазину, обговоримо у відповіді на запит — до першого замовлення.</p></details>
      {DOCS_FAQ}
    </div>
  </div></section>

  <section class="form-block alt" id="request"><div class="wrap">
    <div class="contact"><p class="eyebrow">Напишіть нам</p><h2>Отримати оптовий прайс і умови</h2><p>Досить назви салону, міста й формату, який цікавить. У відповіді — оптовий прайс, умови мінімального замовлення, відповідь щодо повернення залишків і строк відправки.</p>
      <div class="wed-fast"><a class="btn btn-gold" href="{TG}">Написати в Telegram</a><a class="btn btn-line" href="{PHONE_HREF}">Зателефонувати</a></div>
      <p class="big"><a href="{PHONE_HREF}">{PHONE}</a></p><p><a href="mailto:{MAIL}">{MAIL}</a> · <a href="{TG}">Telegram @OBIIMY_sales</a></p><p class="show">Шоурум: {SHOWROOM} — шовк можна подивитися й торкнутися наживо.</p></div>
    <div>{form_html("f-wed", "Співпраця з весільним салоном", [
        ("company", "Салон", "input", True, {"ph": "Назва салону", "ac": "organization"}),
        ("name", "Ваше ім’я", "input", True, {"ph": "Як до вас звертатись", "ac": "name"}),
        ("phone", "Телефон", "tel", True, {"ph": "+380", "ac": "tel", "err": "Вкажіть номер телефону"}),
        ("email", "Email", "email", False, {"ph": "для прайсу й добірки", "ac": "email", "err": "Вкажіть коректний email"}),
        ("store", "Місто, сайт або Instagram салону", "input", False, {"ph": "наприклад, Львів, @salon", "full": True}),
        ("format", "Формат співпраці", "select:Комплімент до сукні|Сертифікат від салону|Промокод салону|Полиця Obiimy в салоні|Готові фото|Подія в салоні|Персоналізація|Ще не знаю", False, {}),
        ("note", "Коментар", "textarea", False, {"ph": "За бажанням: скільки наречених на місяць, що вже продаєте поруч із сукнями, коли хочете почати…"}),
    ], "Відповідаємо з прайсом і добіркою.")}</div>
  </div></section>"""
    return dict(slug="b2b-wedding", skin="maison", title="Obiimy для весільних салонів — сім форматів співпраці",
        desc="Шовк Obiimy у весільному салоні: комплімент до сукні, сертифікат, промокод, полиця, фото, події. Набір «Білий», блакитна твіллі, паше для нареченого, подарунки дружкам.",
        og="photo/wed/bilyi-ranok.jpg", nav=[("Навіщо", "why"), ("Формати", "formats"), ("Нареченій", "range"), ("Нареченому", "groom"), ("Як почати", "how"), ("Питання", "faq"), ("Контакт", "request")],
        cta="Прайс і умови", sticky="Obiimy для весільних салонів · 7 форматів", body=body)


# ---------------------------------------------------------------- agencies (Form)
def agencies():
    body = hero("Для event-, HR- і подарункових агенцій", "Шовк, який легко продати вашому клієнту",
        "Ви ведете клієнта — ми даємо продукт, матеріали й логістику: лукбук для презентації, зразки, фірмова коробка з листівкою клієнта, відправка кожному адресату.<span class=\"m-hide\"> Один контакт для всіх ваших проєктів.</span>",
        "Стати партнером", "Лукбук для клієнта, без цін (PDF)", "lookbook-obiimy-2026-noprice.pdf",
        "Агентські умови обговорюємо після першого запиту.", "photo/dotyk-2.webp", "Шовкова хустка на тренчі", "Продукт, який легко презентувати клієнту", pos="50% 14%") + facts_html([
        ("PDF-лукбук", "Пакшоти, дві зйомки й історія бренду — для ваших презентацій"),
        ("Зразки", "Речі з каталогу в роздріб — для показу клієнту"),
        ("Листівка", "З привітанням клієнта в кожній коробці"),
        ("Один контакт", "Для всіх ваших проєктів — від брифу до відправки"),
    ]) + f'''
  <section class="block" id="give"><div class="wrap">
    <div class="head"><p class="eyebrow">Що отримує агенція</p><h2>Ви продаєте ідею — ми беремо на себе решту</h2><p class="sub">Два лукбуки: <a href="lookbook-obiimy-2026-noprice.pdf" download="Obiimy-lookbook-dlia-klienta.pdf">без цін — для клієнта</a>, <a href="lookbook-obiimy-2026.pdf" download="Obiimy-lookbook-RRC.pdf">з роздрібними цінами — для вашого кошторису</a>.</p></div>
    <div class="grid4">
      <div class="card"><span class="k">01</span><h3>Матеріали для пітчу</h3><p>Лукбук без цін, пакшоти на білому, лайфстайл-зйомки й історія бренду — для презентації клієнту.</p></div>
      <div class="card"><span class="k">02</span><h3>Швидкий розрахунок</h3><p>Кількість і бюджет — повертаємось із добіркою принтів і цінами на тираж.</p></div>
      <div class="card"><span class="k">03</span><h3>Листівка від клієнта</h3><p>Листівка з привітанням клієнта в кожній коробці; логотип і підпис від руки — обговорюємо в запиті.</p></div>
      <div class="card"><span class="k">04</span><h3>Доставка і звіт</h3><p>В офіс або кожному адресату Новою поштою; після відправки — номери накладних.</p></div>
    </div>
    <div class="lbstrip" aria-label="Сторінки лукбука без цін">{img("photo/lb-page-1.jpg", "Лукбук: обкладинка", sizes="(max-width: 640px) 50vw, 25vw")}{img("photo/lb-page-2.jpg", "Лукбук: асортимент", sizes="(max-width: 640px) 50vw, 25vw")}{img("photo/lb-page-3.jpg", "Лукбук: зйомка в Парижі", sizes="(max-width: 640px) 50vw, 25vw")}{img("photo/lb-page-4.jpg", "Лукбук: зйомка на Рів’єрі", sizes="(max-width: 640px) 50vw, 25vw")}</div>
    <p class="note"><a href="lookbook-obiimy-2026-noprice.pdf" download="Obiimy-lookbook-dlia-klienta.pdf" style="font-weight:600">Завантажити лукбук без цін (PDF, 12 сторінок) →</a></p>
  </div></section>

  <section class="block alt" id="range"><div class="wrap">
    <div class="head"><p class="eyebrow">Продукт</p><h2>Що пропонувати клієнтам</h2><p class="sub">Роздрібні ціни з obiimy.world — орієнтир для кошторису.</p></div>
    <div class="grid4">
      <div class="card photo">{img("photo/scrunchie.jpg", "Резинка у фірмовій коробочці", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><h3>Резинка</h3><p>Подарунки для великих команд, welcome-box.</p><div class="price-row"><span>Роздріб</span><span class="num">700 грн</span></div></div></div>
      <div class="card photo">{img("photo/paris-belt.jpg", "Твіллі як пояс на тренчі", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><h3>Твіллі · паше</h3><p>Команда, спікери, гості.</p><div class="price-row"><span>Роздріб</span><span class="num">1 600 грн</span></div></div></div>
      <div class="card photo">{img("photo/box-gold.jpg", "Набір у фірмовій коробці", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><h3>Набори</h3><p>Ключові люди, партнери.</p><div class="price-row"><span>Роздріб</span><span class="num">2 200 – 4 800 грн</span></div></div></div>
      <div class="card photo">{img("photo/riviera-boat.jpg", "Хустка на плечах", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><h3>Хустки 65 · 88</h3><p>VIP-клієнти, керівники.</p><div class="price-row"><span>Роздріб</span><span class="num">3 200 – 4 400 грн</span></div></div></div>
    </div>
  </div></section>

  <section class="block" id="how"><div class="wrap grid2">
    <div><p class="eyebrow">Як працюємо</p><h2 style="margin-top:10px">Від брифу до накладних</h2>
      <div class="steps" style="grid-template-columns:1fr;gap:18px;margin-top:22px">
        <div><h3>Бриф</h3><p>Клієнт, нагода, кількість, бюджет, дата. Досить одного листа.</p></div>
        <div><h3>Добірка і зразок</h3><p>Принти й речі під бюджет із розрахунком на тираж; зразок — у роздріб.</p></div>
        <div><h3>Погодження</h3><p>Принти, текст листівки, список адрес. Рахунок на агенцію або на клієнта.</p></div>
        <div><h3>Відправка</h3><p>Пакування, відправка за списком, номери накладних.</p></div>
      </div>
    </div>
    <figure>{img("photo/hratsiia-belt.webp", "Хустка як пояс на синьому жакеті", sizes="(max-width: 960px) 100vw, 50vw")}</figure>
  </div></section>

  <section class="block alt" id="faq"><div class="wrap">
    <div class="head"><p class="eyebrow">Питання</p><h2>Що зазвичай питають</h2></div>
    <div class="faq">
      <details><summary>Які агентські умови?</summary><p>Обговорюємо після першого запиту — залежать від обсягу й регулярності проєктів.</p></details>
      <details><summary>Рахунок на агенцію чи на клієнта?</summary><p>Як зручно — узгоджуємо в запиті.</p></details>
      <details><summary>Відправка від імені агенції?</summary><p>Пакування без контактів Obiimy в коробці обговорюємо в запиті.</p></details>
      <details><summary>Чи можна використовувати фото Obiimy в презентаціях?</summary><p>Для презентації подарунків клієнту — так, лукбук і пакшоти для цього й надаємо.</p></details>
      {DOCS_FAQ}
      {BATCH_FAQ}
    </div>
  </div></section>
  {PROOF}

  <section class="form-block alt" id="request"><div class="wrap">
    {contact("Стати партнером", "Розкажіть про агенцію та найближчий проєкт — повернемось із матеріалами й умовами.")}
    <div>{form_html("f-ag", "Партнерство з агенцією", [
        ("company", "Агенція", "input", True, {"ph": "Назва агенції", "ac": "organization"}),
        BASE_FIELDS[1], BASE_FIELDS[2],
        ("email", "Email", "email", True, {"ph": "для матеріалів і умов", "ac": "email", "err": "Вкажіть коректний email"}),
        ("type", "Профіль агенції", "select:Event|HR / корпоративна культура|Подарунки та мерч|PR / комунікації|Інше", False, {}),
        ("qty", "Найближчий проєкт, шт.", "number", False, {"ph": "наприклад, 80"}),
        ("project", "Клієнт, нагода, дата", "input", False, {"ph": "наприклад, IT-компанія, Новий рік, до 10 грудня", "full": True}),
        ("invoice", "Рахунок", "select:На агенцію|На клієнта|Ще не знаю", False, {}),
        ("note", "Коментар", "textarea", False, {"ph": "Бюджет на подарунок, листівка клієнта, побажання до принтів…"}),
    ], "")}</div>
  </div></section>'''
    return dict(slug="b2b-agencies", skin="form", title="Obiimy для event-, HR- і подарункових агенцій",
        desc="Партнерська програма для агенцій: лукбук і пакшоти для пітчу, зразки, фірмова коробка з листівкою клієнта, відправка кожному адресату, рахунок на агенцію або клієнта.",
        og="photo/dotyk-2.webp", nav=[("Що отримує агенція", "give"), ("Продукт", "range"), ("Як працюємо", "how"), ("Питання", "faq"), ("Контакт", "request")],
        cta="Партнерство", sticky="Для агенцій · один постачальник", body=body)


# ---------------------------------------------------------------- speakers & event guests (Classic)
def speakers():
    body = hero("Конференції · форуми · корпоративні події", "Спікеру — не блокнот, а шовк",
        "Твіллі у фірмовій коробці замість чергового блокнота з логотипом: подарунок, який спікер надягне того ж вечора, а гості сфотографують.<span class=\"m-hide\"> Для спікерів, гостей і партнерів — один принт події або добірка.</span>",
        "Порахувати для події", "Замовити зразок", SAMPLE_URL,
        "Зразок — від 1 600 грн у роздріб, у тій самій коробці.", "photo/probudzhennia-3.webp", "Жінка в білому жакеті та шовковій хустці", "Один принт події — і сцена виглядає зібрано", pos="50% 16%") + facts_html([
        ("1 600 грн", "Твіллі або паше в коробці — головний формат для спікерів"),
        ("700 грн", "Резинка в коробочці — для гостей і welcome-box"),
        ("Один принт", "Принт події під кольори айдентики — з колекцій Obiimy"),
        ("3 тижні", "Рекомендований запас до дати для тиражу з листівками"),
    ]) + f'''
  <section class="block" id="formats"><div class="wrap">
    <div class="head"><p class="eyebrow">Формати</p><h2>Кому і що дарувати на події</h2></div>
    <div class="grid4">
      <div class="card photo">{img("photo/paris-bag.jpg", "Твіллі на ручці сумки", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><h3>Спікерам</h3><p>Твіллі 84 × 5 у коробці з листівкою від організаторів.</p><div class="price-row"><span>Роздріб</span><span class="num">1 600 грн</span></div></div></div>
      <div class="card photo">{img("photo/scrunchie.jpg", "Резинка у коробочці", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><h3>Гостям</h3><p>Резинка у фірмовій коробочці — маленька й помітна, таку не викидають.</p><div class="price-row"><span>Роздріб</span><span class="num">700 грн</span></div></div></div>
      <div class="card photo">{img("photo/box-dots.jpg", "Набір у жовтій коробці", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><h3>Партнерам події</h3><p>Набір «Натхнення» або хустка 65 × 65 — для спонсорів.</p><div class="price-row"><span>Роздріб</span><span class="num">3 200 грн</span></div></div></div>
      <div class="card photo">{img("photo/paris-dots.jpg", "Шаль на плечах", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><h3>Хедлайнеру</h3><p>Шаль 88 × 88 — подарунок, який запам’ятають.</p><div class="price-row"><span>Роздріб</span><span class="num">4 400 грн</span></div></div></div>
    </div>
  </div></section>

  <section class="block" id="stage" style="padding-top:0"><div class="wrap">
    <div class="stagebar">
      <figure>{img("photo/paris-blazer.jpg", "Шовкова хустка на жакеті спікерки", sizes="(max-width: 640px) 50vw, 25vw")}<figcaption><b>Спікерка</b><span>Твіллі або паше — вручають на сцені</span></figcaption></figure>
      <figure>{img("photo/paris-green.jpg", "Зелена шовкова хустка на шиї", sizes="(max-width: 640px) 50vw, 25vw")}<figcaption><b>Модераторка</b><span>Той самий принт — дрес-код сцени</span></figcaption></figure>
      <figure>{img("photo/paris-bun.jpg", "Твіллі у волоссі", sizes="(max-width: 640px) 50vw, 25vw")}<figcaption><b>Гостя</b><span>Хустка 44 або твіллі — у welcome-box</span></figcaption></figure>
      <figure>{img("photo/kolo-3.webp", "Хустка на плечах поверх пальта", sizes="(max-width: 640px) 50vw, 25vw")}<figcaption><b>Партнер події</b><span>Набір або хустка 65 × 65</span></figcaption></figure>
    </div>
    <p class="note">Один принт на всіх, хто на сцені, — і фото події виглядають як задумано.</p>
  </div></section>

  <section class="block alt" id="why"><div class="wrap grid2">
    <div><p class="eyebrow">Чому це працює</p><h2 style="margin-top:10px">Подарунок, який потрапляє в кадр</h2>
      <div class="faq" style="margin-top:22px">
        <details open><summary>Його надягають одразу</summary><p>Твіллі на шию чи на сумку — і спікер уже в кадрі фотографа події з вашим подарунком.</p></details>
        <details><summary>Принт події</summary><p>Один принт на всіх спікерів читається як дрес-код сцени; підбираємо з колекцій під кольори айдентики.</p></details>
        <details><summary>Є що розповісти зі сцени</summary><p>Авторські принти художниці Світлани Сніжко, італійський шовк, ручна обробка, українське виробництво.</p></details>
        <details><summary>Один розмір на всіх</summary><p>Твіллі, паше й резинка — не треба збирати мірки.</p></details>
      </div>
    </div>
    <figure>{img("photo/kolo-2.webp", "Хустка на бежевому пальті", sizes="(max-width: 960px) 100vw, 50vw")}</figure>
  </div></section>

  <section class="block" id="timeline"><div class="wrap">
    <div class="head"><p class="eyebrow">Терміни</p><h2>Щоб коробки були на майданчику вчасно</h2><p class="sub">Рекомендований графік для тиражу з листівками. Речі з наявності відправляємо того ж дня при замовленні до 16:00.</p></div>
    <div class="timeline">
      <div><p class="eyebrow">За 3 тижні</p><b>Запит і зразок</b><p>Кількість, формат, кольори події. Добірка принтів, розрахунок, зразок у роздріб. Або зберіть подарунок у <a href="b2b-atelier">3D-конструкторі</a>.</p></div>
      <div><p class="eyebrow">За 2 тижні</p><b>Погодження</b><p>Принт події, текст листівки, рахунок.</p></div>
      <div><p class="eyebrow">За 3–5 днів</p><b>Відправка</b><p>Одна посилка на майданчик або в офіс організатора.</p></div>
    </div>
  </div></section>

  <section class="block alt" id="faq"><div class="wrap">
    <div class="head"><p class="eyebrow">Питання</p><h2>Що зазвичай питають</h2></div>
    <div class="faq">
      <details><summary>Мінімальна кількість?</summary><p>Фіксованого мінімуму немає — обговорюємо кожен запит окремо.</p></details>
      <details><summary>Логотип події на коробці?</summary><p>Стандартно — листівка з вашим текстом усередині фірмової коробки Obiimy. Логотип та інший брендинг обговорюємо окремо.</p></details>
      <details><summary>Ви агенція, що веде подію для клієнта?</summary><p>Для агенцій є лукбук без цін і <a href="b2b-agencies">окрема партнерська програма →</a></p></details>
      {DOCS_FAQ}
      {BATCH_FAQ}
    </div>
  </div></section>
  {PROOF}

  <section class="form-block alt" id="request"><div class="wrap">
    {contact("Порахувати для події", "Дата, кількість спікерів і гостей — повернемось із добіркою принтів і розрахунком.")}
    <div>{form_html("f-sp", "Подарунки для події", [
        ("company", "Організатор", "input", True, {"ph": "Компанія або назва події", "ac": "organization"}),
        BASE_FIELDS[1], BASE_FIELDS[2], BASE_FIELDS[3],
        ("date", "Дата події", "input", False, {"ph": "наприклад, 14 травня"}),
        ("speakers", "Спікерів", "number", False, {"ph": "наприклад, 20"}),
        ("guests", "Гостей із подарунком", "number", False, {"ph": "наприклад, 150"}),
        PAY,
        ("note", "Коментар", "textarea", False, {"ph": "Кольори події, місто майданчика, побажання до принтів…"}),
    ], "")}</div>
  </div></section>'''
    return dict(slug="b2b-speakers", skin="classic", title="Подарунки спікерам і гостям подій — Obiimy",
        desc="Твіллі та хустки Obiimy у фірмовій коробці для спікерів, гостей і партнерів подій: один принт події, від 700 грн. Для тиражу радимо запас у три тижні.",
        og="photo/probudzhennia-3.webp", nav=[("Формати", "formats"), ("Чому це працює", "why"), ("Терміни", "timeline"), ("Питання", "faq"), ("Контакт", "request")],
        cta="Запит", sticky="Подарунки для події · від 700 грн", body=body)


# ---------------------------------------------------------------- English (Campaign)
def english():
    body = hero("Corporate gifts from Ukraine", "A gift that carries a story",
        "Scarves in 100% Italian silk with original prints by Ukrainian artist Svitlana Snizhko, hand-finished in Ukraine.<span class=\"m-hide\"> For teams abroad, partners and clients — in a signature yellow box with your card.</span>",
        "Request a curated selection", "International store: obiimy-world.com", "https://obiimy-world.com/",
        "Worldwide shipping at carrier rates.", "photo/vyr-3.webp", "Woman in a silk headscarf and white coat", "Every gift in a signature box with your card", pos="50% 14%", L=EN) + facts_html([
        ("100% silk", "Italian silk, original prints, hand-finished edges"),
        ("Made in Ukraine", "Founded during the war; supports charitable projects"),
        ("₴700–₴4,800", "Retail prices in hryvnia; volume terms on request"),
        ("Worldwide", "Shipping at carrier rates to one or many addresses"),
    ]).replace('aria-label="Коротко про бренд"', 'aria-label="The brand in brief"') + f'''
  <section class="block" id="why"><div class="wrap">
    <div class="head"><p class="eyebrow">Why silk from Ukraine</p><h2>Instead of another branded notebook</h2><p class="sub">A corporate gift has three enemies: it gets eaten, forgotten or re-gifted. A silk scarf stays in a wardrobe for years and tells a story every time it is worn.</p></div>
    <div class="grid4">
      <div class="card"><span class="k">01</span><h3>A story to tell</h3><p>Each print is a painting. The Singing Soul collection was created with artist Anna Klovak and the Ukrainian Society for the Protection of Birds: part of the proceeds goes towards nesting boxes for the European roller, a species listed in Ukraine’s Red Data Book.</p></div>
      <div class="card"><span class="k">02</span><h3>One budget, many pieces</h3><p>Scrunchie, twilly, sleep mask, scarves in three sizes, gift sets — a choice within one budget.</p></div>
      <div class="card"><span class="k">03</span><h3>Your card inside</h3><p>A greeting card with your message in every box; handwritten on request.</p></div>
      <div class="card"><span class="k">04</span><h3>Ships worldwide</h3><p>One parcel to your office or to each recipient, at carrier rates.</p></div>
    </div>
  </div></section>

  <section class="block" id="ship" style="padding-top:0"><div class="wrap">
    <div class="shipmap">
      <div><p class="eyebrow">Where your team is</p><h3>We ship worldwide</h3><p>One parcel to your office or a parcel to each recipient — at carrier rates, with options set out in the quote.</p></div>
      <ol>
        <li><b>Ukraine</b><span>Made and packed by hand</span></li>
        <li><b>European Union</b><span>Offices and remote teams</span></li>
        <li><b>United Kingdom</b><span>Where UFD London sells Obiimy</span></li>
        <li><b>Canada</b><span>Where Be Brave sells Obiimy</span></li>
        <li><b>Anywhere else</b><span>Quoted per destination</span></li>
      </ol>
    </div>
  </div></section>

  <section class="block alt" id="budgets"><div class="wrap">
    <div class="head"><p class="eyebrow">Budgets</p><h2>Four budgets, one level of quality</h2><p class="sub">Retail prices in Ukrainian hryvnia from our Ukrainian store, obiimy.world. Volume terms depend on quantity and timing — we quote on request.</p></div>
    <div class="grid4">
      <div class="card photo">{img("photo/scrunchie.jpg", "Silk scrunchie in a yellow box", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><p class="eyebrow">Up to ₴1,000</p><h3>A small token</h3><div class="price-row"><span>Scrunchie in a box</span><span class="num">₴700</span></div></div></div>
      <div class="card photo">{img("photo/paris-bag.jpg", "Twilly on a handbag", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><p class="eyebrow">Up to ₴2,000</p><h3>For the whole team</h3><div class="price-row"><span>Twilly 84 × 5 cm</span><span class="num">₴1,600</span></div><div class="price-row"><span>Silk square 44 × 44 cm</span><span class="num">₴1,600</span></div></div></div>
      <div class="card photo">{img("photo/box-red.jpg", "Gift set in a yellow box", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><p class="eyebrow">Up to ₴3,500</p><h3>For key people</h3><div class="price-row"><span>Sleep mask</span><span class="num">₴2,700</span></div><div class="price-row"><span>Scarf 65 × 65 cm</span><span class="num">₴3,200</span></div><div class="price-row"><span>Twilly and silk square set</span><span class="num">₴3,200</span></div></div></div>
      <div class="card photo">{img("photo/paris-dots.jpg", "Large scarf on the shoulders", sizes="(max-width: 640px) 50vw, 25vw")}<div class="in"><p class="eyebrow">Up to ₴5,000</p><h3>For partners and VIPs</h3><div class="price-row"><span>Shawl 88 × 88 cm</span><span class="num">₴4,400</span></div><div class="price-row"><span>Set of three twillies</span><span class="num">₴4,800</span></div></div></div>
    </div>
  </div></section>

  <section class="block" id="how"><div class="wrap grid2">
    <div><p class="eyebrow">How it works</p><h2 style="margin-top:10px">From request to delivery</h2>
      <div class="steps" style="grid-template-columns:1fr;gap:18px;margin-top:22px">
        <div><h3>Request</h3><p>Quantity, budget per gift, destination countries. One email is enough.</p></div>
        <div><h3>Selection and quote</h3><p>Prints and pieces for your budget with a quote; a sample can be ordered at retail from obiimy-world.com.</p></div>
        <div><h3>Approval</h3><p>Prints, the text of your card, the list of recipients. An invoice for payment by your company.</p></div>
        <div><h3>Shipping</h3><p>To one address or to each recipient, with tracking numbers after dispatch.</p></div>
      </div>
    </div>
    <figure>{img("photo/riviera-car.jpg", "Silk headscarf in a convertible", sizes="(max-width: 960px) 100vw, 50vw")}</figure>
  </div></section>

  <section class="block alt" id="faq"><div class="wrap">
    <div class="head"><p class="eyebrow">Questions</p><h2>Frequently asked questions</h2></div>
    <div class="faq">
      <details><summary>Is there a minimum order?</summary><p>No fixed minimum — we discuss every request individually. Quantity affects timing and terms.</p></details>
      <details><summary>How do we pay from abroad?</summary><p>By invoice for companies — currency and details are set out in the quote; samples and small orders by card at obiimy-world.com.</p></details>
      <details><summary>Who pays import duties?</summary><p>Duties and taxes depend on the destination country and the shipping terms. We’ll set out in the quote who pays them — your company or the recipient — so there are no surprises on delivery.</p></details>
      <details><summary>How long does shipping take?</summary><p>It depends on the destination and carrier; we quote the option and cost together with the gifts.</p></details>
      <details><summary>Are all pieces identical?</summary><p>Print and colour are identical within a batch. Size may vary by 0–2.5 cm because edges are finished by hand.</p></details>
    </div>
  </div></section>

  <section class="block" id="proof"><div class="wrap grid2" style="align-items:start">
    <div><p class="eyebrow">Trust</p><h2 style="margin-top:10px">Where to find Obiimy</h2><p style="margin-top:14px;color:var(--ink2);max-width:36em">Obiimy is sold by retail partners in Ukraine and abroad, and its story has been covered by LIGA.net and INSIDER UA.</p></div>
    <div><div class="proof">
      <div><b>INTERTOP · Hram</b><span>Retail partners in Ukraine</span></div>
      <div><b>Be Brave</b><span>Partner in Canada</span></div>
      <div><b>UFD London</b><span>Partner in the United Kingdom</span></div>
      <div><b class="num">5.0</b><span>Rating on obiimy.world</span></div>
    </div></div>
  </div></section>

  <section class="form-block alt" id="request"><div class="wrap">
    <div class="contact"><p class="eyebrow">Write to us</p><h2>Request a curated selection</h2><p>Tell us about the team and the budget — we’ll come back to you with prints, a quote and shipping options.</p><p class="big"><a href="{PHONE_HREF}">{PHONE}</a></p><p><a href="mailto:{MAIL}">{MAIL}</a> · <a href="{TG}">Telegram</a></p><p class="show">Showroom: Kyiv, 12 Petra Sahaidachnoho St.</p></div>
    <div>{form_html("f-en", "Corporate gifts request", [
        ("company", "Company", "input", True, {"ph": "Company name", "ac": "organization", "err": "Please fill in this field"}),
        ("name", "Your name", "input", True, {"ph": "How should we address you", "ac": "name", "err": "Please fill in this field"}),
        ("phone", "Phone", "tel", True, {"ph": "+1 …", "ac": "tel", "err": "Please enter a phone number"}),
        ("email", "Email", "email", True, {"ph": "for the selection and quote", "ac": "email", "err": "Please enter a valid email"}),
        ("qty", "Number of gifts", "number", False, {"ph": "e.g. 30"}),
        ("budget", "Budget per gift", "select:up to ₴1,000|up to ₴2,000|up to ₴3,500|up to ₴5,000|other", False, {}),
        ("countries", "Destination countries", "input", False, {"ph": "e.g. Germany, USA, Canada", "full": True}),
        ("delivery", "Delivery", "select:One parcel to our office|A parcel to each recipient|Not sure yet", False, {}),
        ("note", "Comments", "textarea", False, {"ph": "Occasion, deadline, card text, print preferences…"}),
    ], "", L=EN)}</div>
  </div></section>'''
    return dict(slug="b2b-en", skin="campaign", lang="en", title="Corporate gifts from Ukraine — Obiimy silk",
        desc="Silk scarves with original prints, hand-finished in Ukraine: corporate gifts from ₴700 to ₴4,800 in a signature box with your card. Worldwide shipping.",
        og="photo/vyr-3.webp", nav=[("Why", "why"), ("Budgets", "budgets"), ("How it works", "how"), ("Questions", "faq"), ("Contact", "request")],
        cta="Request", sticky="Corporate gifts · from ₴700", body=body, locale="en_GB")


# ---------------------------------------------------------------- 3D versions
def _states():
    src = (ROOT / "build.py").read_text(); ns = {}
    exec(src[src.index("STATES = ["):src.index("GARDEN = ")], {}, ns)
    return ns["STATES"]

def inline(tpl, engine_file, form):
    html = typo(tpl.replace("<!--FORM-->", form))
    html = html.replace("<script>/*ENGINE*/</script>", "<script>\n" + (ROOT / engine_file).read_text() + "\n</script>")
    states = [dict(s, price=s["old"] or s["price"], old="") for s in _states()]  # B2B: verified retail price, no promo
    return html.replace("/*STATES*/[]", json.dumps(states, ensure_ascii=False))

def garden_b2b():
    form = form_html("f-3d", "Корпоративні подарунки", BASE_FIELDS + [
        ("qty", "Кількість подарунків", "number", False, {"ph": "наприклад, 30"}),
        ("budget", "Бюджет на один подарунок", "select:до 1 000 грн|до 2 000 грн|до 3 500 грн|до 5 000 грн|інший", False, {}),
        ("deadline", "Коли потрібно", "select:До 10 грудня|До 20 грудня|Після свят|Інша дата", False, {}),
        PAY,
        ("note", "Коментар", "textarea", False, {"ph": "Нагода, побажання до принтів, текст листівки…"}),
    ], "")
    return inline((ROOT / "b2b-garden.html").read_text(), "garden.js", form)

def atelier():
    form = form_html("f-at", "Конфігурація з конструктора подарунка", BASE_FIELDS + [
        ("qty", "Кількість подарунків", "number", False, {"ph": "з конструктора"}),
        ("deadline", "Коли потрібно", "select:До 10 грудня|До 20 грудня|Після свят|Інша дата", False, {}),
        ("delivery", "Доставка", "select:В офіс однією посилкою|Кожному на відділення Нової пошти|Ще не знаю", False, {}),
        PAY,
        ("note", "Коментар", "textarea", False, {"ph": "Нагода, терміни, побажання…"}),
    ], "")
    form = form.replace('<div class="actions">', '<input type="hidden" name="config" data-label="Конфігурація"><div class="actions">', 1)
    return inline((ROOT / "b2b-atelier.html").read_text(), "silk-engine.js", form)


if __name__ == "__main__":
    b2b.build_all([certificates, wedding, agencies, speakers, english])
    for slug, fn in (("b2b-garden", garden_b2b), ("b2b-atelier", atelier)):
        html = fn(); (OUT / f"{slug}.html").write_text(html); print(slug, len(html) // 1024, "KB")
