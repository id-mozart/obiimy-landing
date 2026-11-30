#!/usr/bin/env python3
"""«Бренд» — a page of the editor service (30.11.2026, the client: «сделать страничку на marketing.obiimy.world, где будет возможность
скачать логотипы, шрифты, указаны фирменные цвета»). Nothing here is invented: the logo files are the repo's brand/ folder (the yellow
wordmark is the shop's own logo file, the ink and white ones are its recolourings, the «O» mark is cut from it), the fonts are the
files in brand/fonts (Montserrat is the only typeface of obiimy.world — see the shop's stylesheet, weights 400 and 700 — and the main one of the business cards), and
the colours come from three sources named on the page: the logo file, the shop's stylesheet (styles.*.css, read 30.11.2026) and
the approved print/campaign layouts (business cards, the Black Friday banners). OBIIMY has no brand book — the page says so.
Mounted by src/deck-editor.py: GET /brand (behind a login and password of its own, BRAND_LOGIN and BRAND_PASSWORD, like /sets — the client, 30.11), GET /brand/obiimy-brand.zip
(everything in one archive, built by zip_bytes()); the single files download straight from /brand/… as the service serves the repo."""
import io, pathlib, zipfile
HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
BRAND = ROOT / "brand"

LOGOS = [  # (file, what it is) — the files that go into the archive and onto the page
    ("logo-yellow.svg", "Логотип, жовтий — вектор"),
    ("logo-original.png", "Логотип, жовтий — PNG 1200 × 255, прозорий фон (файл логотипа з сайту)"),
    ("logo-ink.svg", "Логотип, чорнильний — вектор"),
    ("logo-ink.png", "Логотип, чорнильний — PNG 1200 × 255, прозорий фон"),
    ("logo-white.svg", "Логотип, білий — вектор"),
    ("logo-white.png", "Логотип, білий — PNG 1200 × 255, прозорий фон"),
    ("logo-o.svg", "Знак «O», чорнильний — вектор"),
    ("logo-o-white.svg", "Знак «O», білий — вектор"),
    ("logo-o-yellow.svg", "Знак «O», жовтий — вектор"),
    ("favicon.ico", "Фавікон сайту (ICO: 16 / 32 / 48 px)"),
]
FONTS = [
    ("fonts/Montserrat-Light.ttf", "Montserrat Light 300"),
    ("fonts/Montserrat-Regular.ttf", "Montserrat Regular 400"),
    ("fonts/Montserrat-Medium.ttf", "Montserrat Medium 500"),
    ("fonts/Montserrat-SemiBold.ttf", "Montserrat SemiBold 600"),
    ("fonts/playfair-latin-400-normal.woff2", "Playfair Display 400 (латиниця)"),
    ("fonts/playfair-cyrillic-400-normal.woff2", "Playfair Display 400 (кирилиця)"),
    ("fonts/playfair-latin-400-italic.woff2", "Playfair Display 400 Italic (латиниця)"),
    ("fonts/playfair-cyrillic-400-italic.woff2", "Playfair Display 400 Italic (кирилиця)"),
    ("fonts/tenor-latin-400-normal.woff2", "Tenor Sans 400 (латиниця)"),
    ("fonts/tenor-cyrillic-400-normal.woff2", "Tenor Sans 400 (кирилиця)"),
]
# (group, note on the source) → [(name, hex, where it is used)]
COLORS = [
    ("Кольори логотипа", "Жовтий — колір файлу логотипа на obiimy.world; чорнильний і білий — його версії для темного і світлого тла в матеріалах.", [
        ("Жовтий логотипа", "#EDD641", "логотип на сайті, фавікон"),
        ("Чорнильний", "#141110", "темна версія логотипа; текст на світлому в макетах, тло банерів Чорної п’ятниці"),
        ("Білий", "#FFFFFF", "біла версія логотипа на темному й на фото"),
    ]),
    ("Сайт obiimy.world", "Тема магазину — зі стилів сайту (styles.css, знято 30.11.2026).", [
        ("Лавандовий", "#977FC2", "посилання при наведенні, активні елементи, маркери банерів"),
        ("Фіолетовий", "#7E6D9E", "верхня смуга шапки, іконки пошуку й телефону"),
        ("Темний текст", "#17100A", "основний текст сайту"),
        ("Сірий", "#544E58", "другорядний текст, хлібні крихти, плейсхолдери"),
        ("Помаранчевий", "#DF591D", "подарункові й акційні блоки, таймер акції"),
        ("Жовтий рейтингу", "#FFD200", "зірки відгуків"),
    ]),
    ("Друк і кампанії", "Затверджені макети: візитки (10.11.2026) і банери Чорної п’ятниці (11.2026).", [
        ("Золотий", "#F2B705", "акцент: «Чорна п’ятниця», кружки зі знижкою, жовта візитка"),
        ("Чорнильний", "#141110", "той самий, що в логотипі: тло темних макетів, текст на світлих"),
        ("Кремовий", "#F3EADB", "текст і логотип на темному"),
        ("Папір", "#F1E8D8", "світле тло візиток і креативів серії SOLO"),
    ]),
]

def _rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def zip_bytes():
    """The whole kit as one archive: logos, fonts and a colours.txt with the palette above."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f, _ in LOGOS: z.write(BRAND / f, "obiimy-brand/logo/" + f)
        for f, _ in FONTS: z.write(BRAND / f, "obiimy-brand/" + f)
        lines = ["OBIIMY — фірмові кольори (marketing.obiimy.world/brand)", ""]
        for group, note, items in COLORS:
            lines += [group, note] + ["  %-18s %s  RGB %d %d %d  — %s" % ((name, hx) + _rgb(hx) + (where,)) for name, hx, where in items] + [""]
        lines += ["Шрифти: Montserrat (основний; сайт і візитки), Playfair Display і Tenor Sans (презентації). Усі три — SIL Open Font License, файли також на fonts.google.com."]
        z.writestr("obiimy-brand/colours.txt", "\n".join(lines))
    return buf.getvalue()

def _swatches():
    out = ""
    for group, note, items in COLORS:
        cards = "".join(f'<button class="sw" data-hex="{hx}" title="Скопіювати {hx}"><span class="chip" style="background:{hx}"></span><span class="cp">Копіювати</span><span class="nm">{name}</span><span class="hx">{hx}<small>{" ".join(map(str, _rgb(hx)))}</small></span><span class="wh">{where}</span></button>' for name, hx, where in items)
        out += f'<h3>{group}</h3><p class="note">{note}</p><div class="sws">{cards}</div>'
    return out

def _logo_cards():
    def dl(files): return "".join(f'<a href="/brand/{f}" download>{f.rsplit(".", 1)[1].upper()}</a>' for f in files)
    return (
        f'<div class="lg"><div class="pv white"><img src="/brand/logo-yellow.svg" alt="OBIIMY жовтий"></div><div class="lm"><b>Логотип, жовтий</b><span>колір файлу з сайту, #EDD641</span><div class="dls">{dl(["logo-yellow.svg", "logo-original.png"])}</div></div></div>'
        f'<div class="lg"><div class="pv light"><img src="/brand/logo-ink.svg" alt="OBIIMY чорнильний"></div><div class="lm"><b>Логотип, чорнильний</b><span>на світлому тлі, #141110</span><div class="dls">{dl(["logo-ink.svg", "logo-ink.png"])}</div></div></div>'
        f'<div class="lg"><div class="pv dark"><img src="/brand/logo-white.svg" alt="OBIIMY білий"></div><div class="lm"><b>Логотип, білий</b><span>на темному тлі й на фото</span><div class="dls">{dl(["logo-white.svg", "logo-white.png"])}</div></div></div>'
        f'<div class="lg"><div class="pv light marks"><img src="/brand/logo-o.svg" alt="O"><img src="/brand/logo-o-yellow.svg" alt="O"><span class="dk"><img src="/brand/logo-o-white.svg" alt="O"></span></div><div class="lm"><b>Знак «O»</b><span>для аватарів, фавіконів, печаток — коли повний напис не читається</span><div class="dls"><a href="/brand/logo-o.svg" download>SVG чорнильний</a><a href="/brand/logo-o-yellow.svg" download>SVG жовтий</a><a href="/brand/logo-o-white.svg" download>SVG білий</a><a href="/brand/favicon.ico" download>Фавікон ICO 16/32/48</a></div></div></div>'
    )

PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Бренд OBIIMY</title>
<style>
@font-face{font-family:'Montserrat';font-weight:300;src:url(/brand/fonts/Montserrat-Light.ttf) format('truetype');font-display:swap}
@font-face{font-family:'Montserrat';font-weight:400;src:url(/brand/fonts/Montserrat-Regular.ttf) format('truetype');font-display:swap}
@font-face{font-family:'Montserrat';font-weight:500;src:url(/brand/fonts/Montserrat-Medium.ttf) format('truetype');font-display:swap}
@font-face{font-family:'Montserrat';font-weight:600;src:url(/brand/fonts/Montserrat-SemiBold.ttf) format('truetype');font-display:swap}
@font-face{font-family:'Playfair Display';font-weight:400;src:url(/brand/fonts/playfair-cyrillic-400-normal.woff2) format('woff2'),url(/brand/fonts/playfair-latin-400-normal.woff2) format('woff2');font-display:swap}
@font-face{font-family:'Playfair Display';font-weight:400;font-style:italic;src:url(/brand/fonts/playfair-cyrillic-400-italic.woff2) format('woff2'),url(/brand/fonts/playfair-latin-400-italic.woff2) format('woff2');font-display:swap}
@font-face{font-family:'Tenor Sans';font-weight:400;src:url(/brand/fonts/tenor-cyrillic-400-normal.woff2) format('woff2'),url(/brand/fonts/tenor-latin-400-normal.woff2) format('woff2');font-display:swap}
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--ok:#1f7a3a;--gold:#9a7430}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 'Montserrat',-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1240px;margin:0 auto;padding:28px 20px 70px}h1{font-weight:500;font-size:26px;margin:0}.hd{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:10px}.hd .sp{flex:1}
a.btn,button.ghost{appearance:none;border:1px solid var(--ink);border-radius:999px;background:var(--ink);color:#fff;font:inherit;padding:8px 16px;cursor:pointer;font-size:13.5px;text-decoration:none;display:inline-block}a.btn:hover{background:#2a2420}
.how{font-size:13.5px;color:var(--muted);margin:0 0 22px;max-width:72em}
h2{font-weight:500;font-size:20px;margin:34px 0 12px;padding-top:22px;border-top:1px solid var(--line)}h3{font-weight:500;font-size:17px;margin:24px 0 2px}.note{font-size:13px;color:var(--muted);margin:0 0 10px;max-width:70em}
.lgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:14px}.lg{background:#fff;border:1px solid var(--line);border-radius:14px;overflow:hidden}
.pv{height:150px;display:flex;align-items:center;justify-content:center;padding:28px}.pv.light{background:#fff;background-image:linear-gradient(45deg,#f7f4ee 25%,transparent 25%,transparent 75%,#f7f4ee 75%),linear-gradient(45deg,#f7f4ee 25%,transparent 25%,transparent 75%,#f7f4ee 75%);background-size:16px 16px;background-position:0 0,8px 8px}.pv.white{background:#fff}.pv.dark{background:#141110}
.pv img{max-width:100%;max-height:100%}.pv.marks{gap:22px}.pv.marks img{height:60px}.pv.marks .dk{background:#141110;padding:12px 18px;display:flex}.pv.marks .dk img{height:60px}
.lm{padding:12px 14px 14px;border-top:1px solid var(--line)}.lm b{display:block;font-weight:500}.lm span{display:block;font-size:12.5px;color:var(--muted);margin:2px 0 8px}.dls{display:flex;gap:6px;flex-wrap:wrap}.dls a{border:1px solid var(--line);border-radius:999px;padding:4px 10px;font-size:12.5px;color:var(--ink);text-decoration:none;background:#fbf9f5}.dls a:hover{border-color:var(--ink)}
.fonts{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}.ft{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px 20px}.ft .big{font-size:40px;line-height:1.1;margin:6px 0 10px;letter-spacing:-.01em}.ft .big.pf{font-family:'Playfair Display',serif}.ft .big.tn{font-family:'Tenor Sans',sans-serif}
.ft .abc{font-size:14px;color:#3a3530;margin:0 0 10px;overflow-wrap:anywhere;letter-spacing:-.01em}.ft .abc span{display:block}.ft .big.pf{font-size:44px}.ft .big.tn{font-size:37px}.dls a.ext{border-color:transparent;background:transparent;color:var(--gold)}.ft .w{display:flex;gap:14px;flex-wrap:wrap;margin:0 0 12px;font-size:14px}.ft .w span{display:block}.ft .w small{display:block;color:var(--muted);font-size:11.5px}.ft p.d{font-size:13px;color:var(--muted);margin:0 0 10px}
.sws{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px}@media(max-width:700px){.sws{grid-template-columns:1fr 1fr;gap:8px}}.sw{appearance:none;border:1px solid var(--line);border-radius:12px;background:#fff;padding:0 0 10px;text-align:left;cursor:pointer;font:inherit;color:var(--ink);display:block;width:100%}.sw:hover{border-color:var(--ink)}
.sw{position:relative}.sw .chip{display:block;height:72px;border-radius:11px 11px 0 0;box-shadow:inset 0 0 0 1px rgba(20,17,16,.12)}.sw .cp{position:absolute;right:8px;top:8px;font-size:11px;background:rgba(255,255,255,.92);border-radius:999px;padding:2px 8px;color:var(--ink);opacity:0;transition:opacity .15s;padding:3px 8px}.sw:hover .cp{opacity:1}@media(max-width:700px){.sw .chip{height:56px}}.sw span{display:block;padding:0 12px}.sw .nm{font-weight:500;margin-top:8px}.sw .hx{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:14.5px;margin-top:3px}.sw .hx small{color:var(--muted);font-size:11.5px;font-family:inherit;margin-left:6px}.sw .wh{font-size:12px;color:var(--muted);margin-top:5px;line-height:1.35}
.msg{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:var(--ink);color:#fff;border-radius:999px;padding:8px 16px;font-size:13.5px;opacity:0;transition:opacity .2s;pointer-events:none}.msg.on{opacity:1}
@media(max-width:700px){main{padding:16px 12px 50px}.ft .big{font-size:30px}.ft .big.pf{font-size:33px}.ft .big.tn{font-size:28px}}
</style></head><body><main>
<div class="hd"><h1>Бренд OBIIMY</h1><span class="sp"></span><a class="btn" href="/brand/obiimy-brand.zip" download>Завантажити все одним ZIP</a></div>
<p class="how">Логотипи, шрифти й кольори OBIIMY для дизайнерів, друкарень і партнерів. Окремого брендбуку в OBIIMY немає: тут зібрано те, чим бренд реально користується — файл логотипа з сайту obiimy.world, шрифт сайту і візиток, кольори теми магазину та затверджених макетів.</p>

<h2>Логотип</h2>
<p class="note">Напис — вектор (контури, шрифт не потрібен), пропорція 1200 × 255. Жовтий — так логотип стоїть на сайті; чорнильний і білий — його версії для світлого й темного тла в матеріалах і банерах.</p>
<div class="lgs">__LOGOS__</div>

<h2>Шрифти</h2>
<div class="fonts">
 <div class="ft"><p class="d">Основний шрифт — сайт obiimy.world (накреслення 400 і 700) і візитки (300–600)</p><p class="big">Montserrat</p>
  <p class="abc"><span>АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ</span><span>абвгґдеєжзиіїйклмнопрстуфхцчшщьюя</span><span>ABCDEFGHIJKLMNOPQRSTUVWXYZ</span><span>abcdefghijklmnopqrstuvwxyz</span><span>0123456789 «»—₴%</span></p>
  <div class="w"><span style="font-weight:300">Light<small>300</small></span><span style="font-weight:400">Regular<small>400</small></span><span style="font-weight:500">Medium<small>500</small></span><span style="font-weight:600">SemiBold<small>600</small></span></div>
  <div class="dls"><a href="/brand/fonts/Montserrat-Light.ttf" download>Light TTF</a><a href="/brand/fonts/Montserrat-Regular.ttf" download>Regular TTF</a><a href="/brand/fonts/Montserrat-Medium.ttf" download>Medium TTF</a><a href="/brand/fonts/Montserrat-SemiBold.ttf" download>SemiBold TTF</a><a class="ext" href="https://fonts.google.com/specimen/Montserrat" target="_blank" rel="noopener">Bold 700 і решта накреслень — Google Fonts ↗</a></div></div>
 <div class="ft"><p class="d">Допоміжний — заголовки й курсивні підписи в презентаціях і КП, курсив — підпис на одній із візиток · тут лише WOFF2 для вебу</p><p class="big pf">Playfair Display</p>
  <p class="abc" style="font-family:'Playfair Display',serif"><span>АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ</span><span>абвгґдеєжзиіїйклмнопрстуфхцчшщьюя</span><span>ABCDEFGHIJKLMNOPQRSTUVWXYZ</span><span>abcdefghijklmnopqrstuvwxyz</span><span>0123456789</span><span style="font-style:italic">Курсив — Playfair Display Italic: авторські шовкові вироби</span></p>
  <div class="dls"><a href="/brand/fonts/playfair-latin-400-normal.woff2" download>400 латиниця</a><a href="/brand/fonts/playfair-cyrillic-400-normal.woff2" download>400 кирилиця</a><a href="/brand/fonts/playfair-latin-400-italic.woff2" download>Italic латиниця</a><a href="/brand/fonts/playfair-cyrillic-400-italic.woff2" download>Italic кирилиця</a><a class="ext" href="https://fonts.google.com/specimen/Playfair+Display" target="_blank" rel="noopener">TTF для Figma й друку — Google Fonts ↗</a></div></div>
 <div class="ft"><p class="d">Допоміжний — текст у презентаціях і обкладинках · тут лише WOFF2 для вебу</p><p class="big tn">Tenor Sans</p>
  <p class="abc" style="font-family:'Tenor Sans',sans-serif"><span>АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ</span><span>абвгґдеєжзиіїйклмнопрстуфхцчшщьюя</span><span>ABCDEFGHIJKLMNOPQRSTUVWXYZ</span><span>abcdefghijklmnopqrstuvwxyz</span><span>0123456789</span></p>
  <div class="dls"><a href="/brand/fonts/tenor-latin-400-normal.woff2" download>400 латиниця</a><a href="/brand/fonts/tenor-cyrillic-400-normal.woff2" download>400 кирилиця</a><a class="ext" href="https://fonts.google.com/specimen/Tenor+Sans" target="_blank" rel="noopener">TTF для Figma й друку — Google Fonts ↗</a></div></div>
</div>
<p class="note" style="margin-top:10px">Усі три шрифти — під вільною ліцензією SIL Open Font License: можна вбудовувати в макети, PDF і сайти, передавати друкарні. TTF — для Figma, Office і друку; WOFF2 — для вебу.</p>

<h2>Кольори</h2>
<p class="note">Натисніть на колір, щоб скопіювати HEX. Значення в RGB для екрана; для офсету друкарня переводить у CMYK за своїм профілем — узгодьте пробний відбиток.</p>
__SWATCHES__
</main>
<div class="msg" id="msg"></div>
<script>
const msg=document.getElementById('msg');let t;
document.querySelectorAll('.sw').forEach(b=>b.addEventListener('click',async()=>{const h=b.dataset.hex;try{await navigator.clipboard.writeText(h);msg.textContent='Скопійовано '+h;}catch(e){msg.textContent=h;}msg.classList.add('on');clearTimeout(t);t=setTimeout(()=>msg.classList.remove('on'),1400);}));
const KEY=new URLSearchParams(location.search).get('key');if(KEY)document.querySelectorAll('a[href^="/brand/"]').forEach(a=>{a.href+=(a.href.includes('?')?'&':'?')+'key='+encodeURIComponent(KEY);});
</script></body></html>""".replace("__LOGOS__", _logo_cards()).replace("__SWATCHES__", _swatches())


def login_page(wrong=False):
    """The login form of the page (POST /brand/login) — the form of «Набори» with this page's name and address."""
    import setsfeed
    page = setsfeed.LOGIN.replace('action="/sets/login"', 'action="/brand/login"').replace("<title>Набори — вхід", "<title>Бренд — вхід").replace("<h1>Набори</h1>", "<h1>Бренд</h1>").replace("Файл із подарунковими наборами.", "Логотипи, шрифти й кольори OBIIMY.")
    return page.replace("<!--ERR-->", '<div class="err" role="alert">Логін або пароль не підходять.</div>' if wrong else "")
