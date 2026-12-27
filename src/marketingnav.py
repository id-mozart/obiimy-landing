#!/usr/bin/env python3
"""The sticky «Маркетинг» header of the manager pages on the editor service (15.11.2026, «хедер прилипающий с логотипом обийми и надпись
маркетинг, в меню — аудитория, знижки, клієнти, шопіфай»). `wrap(page, active)` puts the CSS before the page's first </style> and the
header right after <body>; the menu links carry ?key=… when the page was opened with the manager's key, so /discounts, /customers and
/sync stay reachable from /portrait and back. The logo is the repo file brand/logo-ink.svg, served by the editor as /brand/logo-ink.svg.

05.12.2026 («улучши навигацию и весь интерфейс… на планшете и мобилке тоже удобно должно быть»): eleven links no longer sit in one line
that scrolls out of sight. They are sorted into four groups. From 1400 px up the header shows them all in a row, the groups parted by a
hairline; below that the header shows the page you are on and a «Меню» button that opens a sheet with the groups and 44 px links —
the same on a tablet and on a phone. A guest menu of four links or fewer always stays a plain row."""
NAV = [("discounts", "Знижки", "/discounts"), ("sync", "Синхронізація", "/sync"), ("sets", "Товари й набори", "/sets"),
       ("promo", "Промокоди", "/promo"), ("popup", "Попап", "/popup"),
       ("portrait", "Аудиторія", "/portrait"), ("customers", "Клієнти", "/customers"), ("contacts", "Контакти", "/contacts"), ("partners", "Партнери", "/partners"),
       ("stats", "Статистика", "/stats"), ("b2b", "B2B-фінанси", "/b2b"), ("b2breport", "Звіт B2B: коментар", "/b2b-report"), ("b2bplan", "B2B-рекомендації", "/b2b-plan"), ("budget", "Бюджет", "/budget"), ("year", "Підсумки року", "/year"), ("ai", "ІІ-маркетолог", "/ai"),
       ("brand", "Бренд", "/brand"), ("deck", "Презентація", "/deck"), ("wedding", "Весільні салони", "/wedding"), ("shoptasks", "Задачі Shopify", "/shopify-tasks"), ("creatives", "Креативи", "https://obiimy-landing-production.up.railway.app/creatives")]   # the corporate deck editor (this service’s root) and the creatives gallery on the landing service (15.11)
GROUPS = [("Товари й ціни", ("discounts", "sync", "sets")), ("Промо", ("promo", "popup")), ("Аудиторія й клієнти", ("portrait", "customers", "contacts", "partners")), ("Аналітика", ("ai", "year", "budget", "stats", "b2b", "b2breport", "b2bplan")), ("Матеріали", ("brand", "deck", "wedding", "shoptasks", "creatives"))]
LONG = {"discounts": "Знижки й ціни", "promo": "Промокоди Shopify", "popup": "Попап підписки в магазині", "sync": "Синхронізація з Shopify", "sets": "Товари й набори: XML із залишками", "portrait": "Аудиторія: портрет клієнта", "customers": "Клієнти для розсилок", "contacts": "Контакти",
        "partners": "Партнери", "stats": "Статистика сайту", "b2b": "B2B: продажі й склади", "b2breport": "B2B: коментар до звіту менеджера", "b2bplan": "B2B: рекомендації", "budget": "Бюджет і стратегія: січень–червень 2027", "year": "Підсумки року: що, де й хто продавав", "ai": "ІІ-маркетолог: чат з даними", "brand": "Бренд: логотипи, шрифти", "deck": "Презентація для команд", "wedding": "Весільні салони: сторінка й PDF", "shoptasks": "Задачі рекламістів для Shopify", "creatives": "Креативи для реклами ↗"}   # what the sheet says: the short word of the row, spelled out
CSS = (".mk{position:sticky;top:0;z-index:50;background:linear-gradient(rgba(255,255,255,.55),rgba(255,255,255,.35));-webkit-backdrop-filter:blur(22px) saturate(1.7);backdrop-filter:blur(22px) saturate(1.7);border-bottom:1px solid rgba(20,17,16,.08);box-shadow:inset 0 1px 0 rgba(255,255,255,.75),0 10px 30px -14px rgba(20,17,16,.25)}@supports not (backdrop-filter:blur(1px)){.mk{background:rgba(247,243,236,.96)}}"
       ".mk .in{max-width:1560px;margin:0 auto;padding:0 20px;height:52px;display:flex;align-items:center;gap:16px}.mk img{height:19px;width:auto;display:block}.mk .in>a[title]{flex:none}"
       ".mk .t{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#6b645c;padding-left:14px;border-left:1px solid #e6e0d6;line-height:1}"
       ".mk nav{margin-left:auto;display:flex;align-items:center;gap:2px}.mk nav a{color:#141110;text-decoration:none;font-size:14px;padding:7px 11px;border-radius:999px;white-space:nowrap}.mk nav a:hover{background:rgba(255,255,255,.7)}.mk nav a.on{background:#141110;color:#fff}"
       ".mk nav i{width:1px;height:18px;background:#d9d2c6;margin:0 8px;flex:none}"
       ".mk .mb{display:none;margin-left:auto;align-items:center;gap:10px;min-height:44px;padding:0 6px 0 14px;border:1px solid #e0d9cd;border-radius:999px;background:rgba(255,255,255,.75);color:#141110;font:inherit;font-size:14px;cursor:pointer;max-width:70vw}"
       ".mk .mb b{font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.mk .mb span{display:inline-flex;align-items:center;gap:7px;background:#141110;color:#fff;border-radius:999px;padding:8px 13px;font-size:13px;flex:none}"
       ".mk .mb span::before{content:'';width:13px;height:9px;border-top:1.5px solid #fff;border-bottom:1.5px solid #fff;background:linear-gradient(#fff,#fff) center/100% 1.5px no-repeat}.mk .mb[aria-expanded=true] span::before{width:13px;height:13px;border:0;background:linear-gradient(#fff,#fff) center/100% 1.5px no-repeat,linear-gradient(#fff,#fff) center/1.5px 100% no-repeat;transform:rotate(45deg)}.mk .bd{display:none;position:fixed;inset:0;top:0;background:rgba(20,17,16,.38);z-index:-1}"
       ".mk .sh{display:none;position:absolute;left:0;right:0;top:100%;background:#fbf9f5;border-bottom:1px solid #e0d9cd;box-shadow:0 24px 40px -18px rgba(20,17,16,.35);max-height:calc(100vh - 52px);max-height:calc(100dvh - 52px);overflow:auto;-webkit-overflow-scrolling:touch}"
       ".mk .sh .w{max-width:1560px;margin:0 auto;padding:14px 20px 20px;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px 20px}.mk .sh h4{margin:6px 0 4px;font-size:11.5px;font-weight:500;letter-spacing:.12em;text-transform:uppercase;color:#6b645c}"
       ".mk .sh a{display:flex;align-items:center;min-height:44px;padding:4px 12px;margin:0 -12px;border-radius:10px;color:#141110;text-decoration:none;font-size:15px;line-height:1.25}.mk .sh a:hover{background:#f1ece3}.mk .sh a.on{background:#141110;color:#fff}"
       "@media(max-width:1499px){.mk:not(.few) nav{display:none}.mk:not(.few) .mb{display:inline-flex}.mk.open .sh{display:block}.mk.open .bd{display:block}.mk.open{z-index:60;background:#fbf9f5;-webkit-backdrop-filter:none;backdrop-filter:none}.mk.open .in{position:relative;background:#fbf9f5}}"
       "@media(max-width:820px){.mk .sh .w{grid-template-columns:repeat(2,minmax(0,1fr))}}"
       ".mk .tm{margin-left:auto;flex:none;font-size:13px;color:#6b645c;text-decoration:underline;text-underline-offset:3px;white-space:nowrap;padding:8px 2px}.mk .tm:hover{color:#141110}"
       "@media(max-width:700px){.mk .in{height:48px;gap:10px;padding:0 12px}.mk .t{display:none}.mk .sh{max-height:calc(100dvh - 48px)}.mk .sh .w{padding:10px 16px 18px;gap:4px 16px}.mk.few nav a{padding:6px 9px;font-size:13px}}"
       "@media(max-width:420px){.mk .sh .w{grid-template-columns:minmax(0,1fr)}.mk .sh h4{margin-top:12px}}"
       "@media(max-width:480px){.mk:not(.few) .tm{font-size:12px;white-space:nowrap;padding-left:6px;padding-right:6px}.mk:not(.few) .mb b{max-width:6.5ch;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.mk:not(.few) .in{gap:8px;padding:0 12px}}"   # the guest menu grew to five pages (19.12.2026) and got the button: it must still fit a phone with the team link beside it
       ".mk.fold nav{display:none}.mk.fold .mb{display:inline-flex}.mk.fold.open .sh{display:block}.mk.fold.open .bd{display:block}.mk.fold.open{z-index:60;background:#fbf9f5;-webkit-backdrop-filter:none;backdrop-filter:none}.mk.fold.open .in{position:relative;background:#fbf9f5}"   # the row is wider than the screen (24.12.2026: 19 links no longer fit 1560 px) → the button
       "@media print{.mk{display:none}}")
JS = ("(()=>{const h=document.querySelector('.mk');if(!h)return;const k=new URLSearchParams(location.search).get('key');if(k)h.querySelectorAll('a[href^=\"/\"]').forEach(a=>{a.href+=(a.href.includes('?')?'&':'?')+'key='+encodeURIComponent(k);});"
      "const fit=()=>{if(h.classList.contains('few'))return;h.classList.remove('fold');const n=h.querySelector('nav'),i=h.querySelector('.in');if(getComputedStyle(n).display!=='none'&&i.scrollWidth>i.clientWidth+1)h.classList.add('fold')};fit();addEventListener('resize',fit);"
      "const b=h.querySelector('.mb');if(!b)return;const set=o=>{h.classList.toggle('open',o);b.setAttribute('aria-expanded',o)};b.addEventListener('click',e=>{e.stopPropagation();set(!h.classList.contains('open'))});"
      "document.addEventListener('click',e=>{if(!h.contains(e.target)||e.target.classList.contains('bd'))set(false)});document.addEventListener('keydown',e=>{if(e.key==='Escape')set(false)});})();")

GUEST = ("portrait", "contacts", "partners", "wedding", "shoptasks")   # what the advertisers' password opens; a tuple passed as `guest` narrows the menu to those pages («Набори» and «Бренд» have logins of their own)

def header(active, guest=False):
    allowed = None if not guest else (guest if isinstance(guest, tuple) else GUEST)
    by = {key: (title, href) for key, title, href in NAV}
    home = by[guest[0]][1] if isinstance(guest, tuple) else "/portrait"
    groups = [(name, [k for k in keys if allowed is None or k in allowed]) for name, keys in GROUPS]; groups = [(n, ks) for n, ks in groups if ks]
    gname = {k: name for name, ks in GROUPS for k in ks}
    def link(k, text): return '<a href="%s" title="%s"%s>%s</a>' % (by[k][1], gname.get(k, ""), ' class="on" aria-current="page"' if k == active else "", text)   # external links (https://…) get no key
    row = "<i></i>".join("".join(link(k, by[k][0]) for k in ks) for _, ks in groups)
    n = sum(len(ks) for _, ks in groups); few = n <= 4
    sheet = "" if few else '<div class="sh" id="mkm"><div class="w">' + "".join("<div><h4>%s</h4>%s</div>" % (name, "".join(link(k, LONG.get(k, by[k][0])) for k in ks)) for name, ks in groups) + "</div></div>"
    bd = "" if few else '<div class="bd"></div>'   # the dimmed page behind the open sheet
    cur = by.get(active, ("Меню", ""))[0]
    # the advertisers' password opens three pages only; the team gets to the full menu from here (08.12.2026: the owner landed on the
    # guest menu and took it for the old one)
    team = '<a class="tm" href="/login" title="Повне меню: знижки, промо, клієнти, статистика">Вхід для команди</a>' if guest is True else ""
    btn = "" if few else f'<button class="mb" type="button" aria-expanded="false" aria-controls="mkm" aria-label="Меню розділів, зараз: {cur}"><b>{cur}</b><span>Меню</span></button>'
    return (f'<header class="mk{" few" if few else ""}"><div class="in"><a href="{home}" title="OBIIMY"><img src="/brand/logo-ink.svg" alt="OBIIMY"></a><span class="t">Маркетинг</span><nav aria-label="Розділи">{row}</nav>{btn}{team}</div>{sheet}{bd}</header>'
            f"<script>{JS}</script>")

EDITOR_CSS = ("body{grid-template:\"mk mk mk\" 46px \"top top top\" 52px \"ctx ctx ctx\" 40px \"rail work lib\" minmax(0,1fr) / 324px minmax(0,1fr) auto}"
              ".mk{grid-area:mk;position:relative;background:#f7f3ec;-webkit-backdrop-filter:none;backdrop-filter:none;box-shadow:none}.mk .in{height:46px;max-width:none;padding:0 14px}")

def wrap(page, active, editor=False, guest=False):
    """The page with the header: CSS into the last <style> before <body> (the editor's first <style> is a slot its script refills),
    the header right after <body>. `editor` adds the grid row the editor's body layout needs for it."""
    body = page.index("<body>")
    j = page.rindex("</style>", 0, body)
    page = page[:j] + CSS + (EDITOR_CSS if editor else "") + "\n" + page[j:]
    i = page.index("<body>") + len("<body>")
    return page[:i] + header(active, guest) + page[i:]
