"""Horoshop formats of the chosen home banner (06.11.2026): «Студійний кадр · темний» (home-h-reblum-dark) — the lock-up on
ink, the studio close-up of «Авантюра» to the right, and the ink melting into the picture without a hard edge. Sizes from the client's spec
(Google Doc «Розміри банерів для інтернет-магазину Хорошоп»): Desktop LINE 1 3840 × 1152 (10:3), Desktop/Mobile LINE 2–3
1440 × 864 (5:3), Mobile LINE 1 3840 × 1536 (5:2), inner pages top 2880 × 864 (10:3, the desktop art scaled).
Wide frames are drawn at 1920 px and rendered at DPR 2; the 5:3 frame is drawn at its own size.
  python3 solo/build_horoshop.py                      → solo/horoshop.html
  DPR=2 VW=2000 ADS=solo/horoshop.html OUT=solo/out-horoshop ONLY=hs-desktop,hs-mobile node render.mjs   (nine frames: uk, -ru, -en)
  DPR=1 VW=2000 ADS=solo/horoshop.html OUT=solo/out-horoshop ONLY=hs-line2 node render.mjs
  python3 solo/build_horoshop.py finish               → solo/out-horoshop/final/*.jpg|webp (named by placement and size)
The tall phone slide of the Shopify store (19.12.2026: the 5 : 2 phone slide is 156 px high on a 390 px screen and cannot be read) —
1080 × 1350 (4 : 5), English, its own file so that the frames above are not re-rendered:
  python3 solo/build_horoshop.py                      → solo/horoshop-tall.html (too)
  DPR=2 VW=1200 QUALITY=80 ADS=solo/horoshop-tall.html OUT=solo/out-shopify-mobile-tall node render.mjs   → solo-shopify-mobile-tall.jpg (2160 × 2700; quality 80 keeps the photo frame under 600 KB)"""
import os, pathlib, sys
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import build_home as HB
from build_home import HEAD, lock, tiles7

INK, PAPER = "#141110", "#F0EBE1"
ads = []
def ad(id, w, h, body, note=""):
    ads.append(f'\n<!-- {note} -->\n<section class="ad" id="{id}" style="width:{w}px;height:{h}px">{body}\n</section>')

RB = "src/reblum-avantiura-2k.webp"      # the studio close-up of «Авантюра» (home-h-reblum-dark)
# the lock-up in three languages — the shop's own wording (obiimy.world/uk|ru|en, the SOLO collection page, 06.11.2026)
T = {"uk": ("Колекція", "Соло", "Шлях до себе", "Жіноча сила крізь десятиліття", "Дивитися колекцію"),
     "ru": ("Коллекция", "Соло", "Путь к себе", "Женская сила сквозь десятилетия", "Смотреть коллекцию"),
     "en": ("Collection", "Solo", "A Journey Within", "Women’s Strength Through the Decades", "View the collection")}
def photo(left, feather, pos):
    """The frame from `left` to the right edge, feathered into the ink over `feather` px (mask) with a faint veil over the first part of
    that zone — no hard edge between the field and the picture (the client, 06.11), and the picture itself not darkened to the right."""
    return (f'<div class="ph" style="left:{left}px;right:0;top:0;bottom:0;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 {feather}px);mask-image:linear-gradient(90deg,transparent 0,#000 {feather}px)"><img src="{RB}" alt="" style="object-position:{pos}"></div>'
            f'<div style="left:{left}px;top:0;bottom:0;width:{int(feather * .9)}px;background:linear-gradient(90deg,{INK} 0,rgba(20,17,16,.15) 40%,rgba(20,17,16,0) 100%)"></div>')
NOBTN = os.environ.get("NOBTN") == "1"      # 14.11.2026: the Shopify slide gets a real theme button instead of the drawn one
def lock_l(lang, k=1.0):
    kk, so, t, pill, more = T[lang]
    inner = (f'<div class="lock" style="position:absolute"><p class="k">{kk}</p><p class="s" style="font-size:150px">{so}</p><p class="t">{t}</p>'
             f'<p class="pill">{pill}</p>' + ("" if NOBTN else f'<p class="more">{more}</p>') + '</div>')
    return inner if k == 1 else f'<div style="left:0;top:0;bottom:0;width:900px;transform:scale({k});transform-origin:0 50%">{inner}</div>'

for lang in T:
    sfx = "" if lang == "uk" else f"-{lang}"
    # Desktop LINE 1 (and the inner-page top, scaled): the lock-up on ink, the close-up to the right edge, a soft blend between
    ad(f"hs-desktop-line1{sfx}", 1920, 576, f"""
  <div style="inset:0;background:{INK}"></div>
  {photo(640, 480, "40% 36%")}
  {lock_l(lang)}""", note=f"Desktop LINE 1 · 3840 × 1152 at DPR 2 · {lang}")
    # Mobile LINE 1 · 5:2: the same, the lock-up a fifth larger for the small screen
    ad(f"hs-mobile-line1{sfx}", 1920, 768, f"""
  <div style="inset:0;background:{INK}"></div>
  {photo(700, 500, "40% 38%")}
  {lock_l(lang, 1.2)}""", note=f"Mobile LINE 1 · 3840 × 1536 at DPR 2 · {lang}")
    # LINE 2 / LINE 3 (desktop and mobile) · 5:3 at its own size
    ad(f"hs-line2{sfx}", 1440, 864, f"""
  <div style="inset:0;background:{INK}"></div>
  {photo(470, 440, "42% 40%")}
  {lock_l(lang)}""", note=f"LINE 2 / LINE 3 · 1440 × 864 · {lang}")

# The tall phone slide, 1080 × 1350 (4 : 5; 2160 × 2700 at DPR 2), shown some 390 px wide (× 0,36): «SOLO» 250 px (90 on the phone),
# the lines around it 60 px (22), the pill and the drawn button 42 px (15). The lock-up on ink on top, the same studio close-up under
# it melting upwards into the ink. The frame starts under the chin (the source cuts the face at the lips — no cut-off face here).
# Nothing that matters within 6 % of the edges; the lowest 9 % carries the picture only.
def tall_src():
    """The close-up for the tall frame: src/ is not in git, so the frame is made from the photographer's original when it is missing."""
    dst = HERE / "src/reblum-avantiura-tall.webp"
    if not dst.exists():
        from PIL import Image
        dst.parent.mkdir(exist_ok=True)
        im = Image.open(HERE / "ref/new/F44A3254_reblum.jpg").convert("RGB"); im = im.resize((2160, round(im.height * 2160 / im.width)), Image.LANCZOS)
        im.save(dst, "WEBP", quality=92, method=6)
    return "src/reblum-avantiura-tall.webp"
TALL_CSS = """<style>
.ad.tall { width: 1080px; height: 1350px; }
.tall .lock { left: 65px; top: 100px; transform: none; }
.tall .lock .k, .ad.tall .lock .t { font-size: 60px; } .ad.tall .lock .s { font-size: 250px; margin-top: 18px; margin-left: -13px; } .ad.tall .lock .t { margin-top: 12px; }
.ad.tall .pill { font-size: 42px; padding: 24px 34px; margin-top: 52px; letter-spacing: 0; }
.ad.tall .more { font-size: 42px; padding: 24px 44px 24px 46px; margin-top: 26px; gap: 22px; border-width: 3px; background: rgba(20,17,16,.55); } .ad.tall .more::after { font-size: 44px; }
</style>"""
def tall(lang="en"):
    kk, so, t, pill, more = T[lang]; top, h = 640, 1620       # the photo 1080 px wide is 1620 high; the window starts at 12 % of it
    return (f'\n<section class="ad tall" id="solo-shopify-mobile-tall"><div style="inset:0;background:{INK}"></div>'
            f'<div class="ph" style="left:0;right:0;top:{top}px;bottom:0;-webkit-mask-image:linear-gradient(180deg,transparent 0,#000 260px);mask-image:linear-gradient(180deg,transparent 0,#000 260px)"><img src="{tall_src()}" alt="" style="position:absolute;left:0;top:{-round(h * .12)}px;width:1080px;height:{h}px"></div>'
            f'<div class="lock"><p class="k">{kk}</p><p class="s">{so}</p><p class="t">{t}</p><p class="pill">{pill}</p><p class="more">{more}</p></div>\n</section>')
if "finish" not in sys.argv:
    (HERE / "out-shopify-mobile-tall").mkdir(exist_ok=True)
    (HERE / "horoshop-tall.html").write_text(HEAD.replace("SOLO home banners", "SOLO · Shopify tall phone slide").replace("</head>", TALL_CSS + "</head>") + tall() + "\n</body></html>")
    print("→ horoshop-tall.html")

if "finish" in sys.argv:
    from PIL import Image
    src = HERE / "out-horoshop"; out = src / "final"; out.mkdir(exist_ok=True)
    plan = [("hs-desktop-line1", "solo-desktop-line1-3840x1152", (3840, 1152)), ("hs-desktop-line1", "solo-inner-top-2880x864", (2880, 864)),
            ("hs-mobile-line1", "solo-mobile-line1-3840x1536", (3840, 1536)), ("hs-line2", "solo-line2-line3-1440x864", (1440, 864))]
    plan = [(id + sfx, name + sfx, size) for sfx in ("", "-ru", "-en") for id, name, size in plan]
    for id, name, size in plan:
        im = Image.open(src / f"{id}.jpg").convert("RGB")
        if im.size != size: im = im.resize(size, Image.LANCZOS)
        im.save(out / f"{name}.jpg", "JPEG", quality=90, optimize=True, progressive=True)
        im.save(out / f"{name}.webp", "WEBP", quality=86, method=6)
        print(name, im.size, (out / f"{name}.jpg").stat().st_size // 1024, "KB jpg", (out / f"{name}.webp").stat().st_size // 1024, "KB webp")
else:
    (HERE / ("horoshop-nobtn.html" if NOBTN else "horoshop.html")).write_text(HEAD.replace("SOLO home banners", "SOLO · Horoshop formats") + "".join(ads) + "\n</body></html>")
    print(len(ads), "horoshop frames")
