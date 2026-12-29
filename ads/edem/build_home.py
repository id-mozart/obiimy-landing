"""KRAЇNA EDEM × OBIIMY banners for the home page of obiimy.world (1920 × 576, as the SOLO ones; 06.11.2026, «сделай несколько
вариантов баннеров для главной про эту коллаборацию, трипільську»). The lock-up: the partners' line, «Трипілля» in Cormorant,
«Мистецтво витоків» in italic (07.11: the Ukrainian name on the Ukrainian page, as on the landing), a gold pill with the facts (88 × 88 см, шовк, лімітований випуск), the outlined «Замовити хустку».
No price on the banners (06.11: the price lives only in the order section of the page). Art: the client's print and its cut-outs
(photo/edem) — the figure, the medallion, the pendants, the scarf; palette from the sale page (ink #16100C, cream #F3E9D8, gold #D9B86A).
  python3 edem/build_home.py                                   → edem/home.html
  cd ads && VW=2000 ADS=edem/home.html OUT=edem/out-home node render.mjs
The tall phone slide of the Shopify store (19.12.2026: the 5 : 2 phone slide is 156 px high on a 390 px screen and cannot be read) —
1080 × 1350 (4 : 5), English, its own file so that the frames of home.html are not re-rendered:
  cd ads && DPR=2 VW=1200 QUALITY=85 ADS=edem/home-tall.html OUT=edem/out-shopify-mobile-tall node render.mjs   → edem-shopify-mobile-tall.jpg (2160 × 2700)"""
import pathlib, sys
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "solo"))
from kit import GRAIN

INK, INK2, CREAM, CREAM2, GOLD, GOLD2, PAPER = "#16100C", "#1F1610", "#F3E9D8", "rgba(243,233,216,.72)", "#D9B86A", "#B48A3A", "#F5EAD7"   # PAPER = the print's own background
PH = "../../photo/edem"
def E(name): return f"{PH}/{name}"

CSS = """
* { box-sizing: border-box; }
body { margin: 0; background: #666; font-family: 'Montserrat', sans-serif; -webkit-font-smoothing: antialiased; }
.ad { width: 1920px; height: 576px; position: relative; overflow: hidden; background: INK; margin: 20px auto; color: CREAM; }
.ad > * { position: absolute; margin: 0; }
.ad p { margin: 0; }
.ad::after { content: ""; position: absolute; inset: 0; z-index: 90; pointer-events: none; opacity: .16; mix-blend-mode: soft-light; background-image: GRAIN; }
.ph { overflow: hidden; } .ph img { width: 100%; height: 100%; object-fit: cover; display: block; }
.cut img { display: block; width: 100%; height: auto; }
.lock { left: 84px; top: 50%; transform: translateY(-50%); line-height: 1; }
.lock .k { font-size: 24px; font-weight: 500; letter-spacing: .2em; text-transform: uppercase; color: GOLD; }
.lock .k i { font-style: normal; font-family: 'Cormorant Garamond', serif; font-weight: 400; font-size: 28px; letter-spacing: 0; margin: 0 10px; opacity: .8; }
.lock .s { font-family: 'Cormorant Garamond', serif; font-weight: 400; font-size: 168px; letter-spacing: -.005em; margin-top: 16px; margin-left: -6px; }
.lock .t { font-family: 'Cormorant Garamond', serif; font-style: italic; font-weight: 400; font-size: 64px; letter-spacing: .005em; margin-top: 2px; color: CREAM2; }
.ad .pill { display: inline-block; margin-top: 34px; font-size: 26px; font-weight: 500; letter-spacing: .01em; padding: 17px 28px; border-radius: 999px; background: GOLD; color: INK; line-height: 1; }
.ad .more { display: flex; width: max-content; align-items: center; gap: 14px; margin-top: 18px; font-size: 26px; font-weight: 500; letter-spacing: .02em; padding: 15px 28px 15px 30px; border: 1.5px solid rgba(243,233,216,.8); border-radius: 999px; color: CREAM; }
.ad .more::after { content: "→"; font-weight: 400; font-size: 24px; line-height: 1; transform: translateY(-1px); }
.ad.mobile { height: 768px; }
.light { background: PAPER; color: INK; } .light .lock .k { color: #9A7430; font-weight: 600; } .light .lock .t { color: rgba(22,16,12,.72); }
.light .more { color: INK; border-color: rgba(22,16,12,.7); }
.glow { border-radius: 50%; filter: blur(70px); opacity: .55; background: radial-gradient(circle, rgba(217,184,106,.55), rgba(217,184,106,0) 70%); }
.shadow { filter: drop-shadow(0 30px 40px rgba(22,16,12,.28)); }
/* G · the landing's header: the light page (--bg #F7F1E6, ink text, gold #B48A3A), the mandala faint behind, the scarf as a tilted card */
.hero { background: radial-gradient(70% 60% at 68% 45%, rgba(180,138,58,.18), transparent 65%), #F7F1E6; color: #2A2017; }
.hero .mandala { opacity: .14; filter: sepia(.4) saturate(.7); } .hero .mandala img { width: 100%; height: auto; display: block; }
.hero .card { perspective: 1400px; } .hero .card img { width: 100%; height: auto; display: block; transform: rotateY(-11deg) rotateX(5deg); filter: drop-shadow(0 40px 50px rgba(58,42,28,.42)) drop-shadow(0 4px 10px rgba(58,42,28,.2)); }
.hero .sheen { position: absolute; inset: 6% 10%; background: linear-gradient(115deg, transparent 38%, rgba(255,255,255,.26) 48%, transparent 58%); mix-blend-mode: screen; transform: rotateY(-11deg) rotateX(5deg); }
.hero .orn img { width: 100%; height: auto; display: block; filter: drop-shadow(0 18px 20px rgba(58,42,28,.3)); }
.hero .dust { width: 4px; height: 4px; border-radius: 50%; background: #B48A3A; box-shadow: 0 0 6px rgba(180,138,58,.9); }
.hero .copy { left: 84px; top: 50%; transform: translateY(-50%); line-height: 1; }
.hero .logos { display: flex; align-items: center; gap: 18px; } .hero .logos img { display: block; height: 26px; width: auto; } .hero .logos img.edem { height: 72px; margin-top: -6px; } .hero .logos i { font-family: 'Cormorant Garamond', serif; font-style: normal; font-size: 22px; opacity: .55; }
.hero .eyebrow { margin-top: 24px; font-size: 19px; font-weight: 600; letter-spacing: .28em; text-transform: uppercase; color: #8A6628; }
.hero h1 { margin: 10px 0 0 -4px; font-family: 'Cormorant Garamond', serif; font-weight: 400; font-size: 88px; line-height: .98; letter-spacing: -.005em; } .hero h1 i { font-style: italic; color: #B48A3A; }
.hero .lead { margin-top: 18px; max-width: 640px; font-family: 'Cormorant Garamond', serif; font-weight: 300; font-size: 31px; line-height: 1.3; color: rgba(42,32,23,.68); }
.hero .btn { display: inline-block; margin-top: 28px; font-size: 19px; font-weight: 600; letter-spacing: .14em; text-transform: uppercase; padding: 21px 30px; background: #B48A3A; color: #F7F1E6; }
.hero .facts { margin-top: 24px; display: flex; gap: 28px; font-size: 16px; font-weight: 500; letter-spacing: .12em; text-transform: uppercase; color: rgba(42,32,23,.68); } .hero .facts b { color: #B48A3A; font-weight: 600; }
""".replace("GRAIN", GRAIN).replace("CREAM2", CREAM2).replace("CREAM", CREAM).replace("INK", INK).replace("GOLD2", GOLD2).replace("GOLD", GOLD).replace("PAPER", PAPER)

ads = []
def ad(id, body, cls="", note=""):
    ads.append(f'\n<!-- {note} -->\n<section class="ad {cls}" id="{id}">{body}\n</section>')

LOCK_T = {"uk": ("Трипілля", "Мистецтво витоків", "Шовк · 88 × 88 см · лімітований випуск", "Замовити хустку"),
          "en": ("Trypillia", "The Art of Origins", "Silk · 88 × 88 cm · limited edition", "Order the scarf")}   # the landing's own English (edem.obiimy.world/en)
def lock(size=168, pill=True, more=True, sub=64, lang="uk"):
    t1, t2, t3, t4 = LOCK_T[lang]
    return (f'<div class="lock"><p class="k">KRAЇNA EDEM<i>×</i>OBIIMY</p><p class="s" style="font-size:{size}px">{t1}</p>'
            f'<p class="t" style="font-size:{sub}px{";margin-top:18px" if lang == "en" else ""}">{t2}</p>'   # EN: the p of «Trypillia» would touch the f of «of» below
            + (f'<p class="pill">{t3}</p>' if pill else "") + (f'<p class="more">{t4}</p>' if more else "") + '</div>')

def feathered(img, left, feather, pos, veil=INK, w=None):
    """The picture from `left` to the right edge, melting into the field over `feather` px (as the chosen SOLO banner)."""
    r, g, b = int(veil[1:3], 16), int(veil[3:5], 16), int(veil[5:7], 16)
    return (f'<div class="ph" style="left:{left}px;right:0;top:0;bottom:0;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 {feather}px);mask-image:linear-gradient(90deg,transparent 0,#000 {feather}px)"><img src="{img}" alt="" style="object-position:{pos}"></div>'
            f'<div style="left:{left}px;top:0;bottom:0;width:{int(feather * .9)}px;background:linear-gradient(90deg,{veil} 0,rgba({r},{g},{b},.15) 40%,rgba({r},{g},{b},0) 100%)"></div>')

# A · the print itself to the right edge, melting into the ink — the medallion and the figures in the window
ad("home-e-canvas-dark", f'''
  <div style="inset:0;background:{INK}"></div>
  <div style="left:640px;right:0;top:0;bottom:0;overflow:hidden;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 320px);mask-image:linear-gradient(90deg,transparent 0,#000 320px)"><img src="{E('art-2400.webp')}" alt="" style="position:absolute;left:10px;top:-482px;width:1500px;height:1500px"></div>
  <div style="left:640px;top:0;bottom:0;width:290px;background:linear-gradient(90deg,{INK} 0,rgba(22,16,12,.15) 40%,rgba(22,16,12,0) 100%)"></div>
  {lock()}''', note="The print on ink, feathered")

# B · the same on the print's own cream — the picture simply continues into the field, no mask needed
ad("home-e-canvas-light", f'''
  <img src="{E('art-2400.webp')}" alt="" style="left:860px;top:-262px;width:1100px;height:1100px">
  <div style="left:880px;top:0;bottom:0;width:140px;background:linear-gradient(90deg,{PAPER} 0,{PAPER} 30%,rgba(245,234,215,0))"></div>
  {lock()}''', cls="light", note="The print on its own cream")

# B-mobile · the same on 5:2 for the Horoshop mobile slider (3840 × 1536 at DPR 2, 14.11.2026): the print larger, the lock-up a fifth bigger
ad("home-e-canvas-light-mobile", f'''
  <img src="{E('art-2400.webp')}" alt="" style="left:830px;top:-330px;width:1430px;height:1430px">
  <div style="left:850px;top:0;bottom:0;width:170px;background:linear-gradient(90deg,{PAPER} 0,{PAPER} 30%,rgba(245,234,215,0))"></div>
  <div style="left:0;top:0;bottom:0;width:1000px;transform:scale(1.2);transform-origin:0 50%">{lock().replace('<div class="lock">', '<div class="lock" style="position:absolute">')}</div>''', cls="light mobile", note="The print on its own cream · 5:2 for the mobile slider")

for lang in ("en",):
    ad(f"home-e-canvas-light-{lang}", f'''
  <img src="{E('art-2400.webp')}" alt="" style="left:860px;top:-262px;width:1100px;height:1100px">
  <div style="left:880px;top:0;bottom:0;width:140px;background:linear-gradient(90deg,{PAPER} 0,{PAPER} 30%,rgba(245,234,215,0))"></div>
  {lock(lang=lang)}''', cls="light", note=f"The print on its own cream · {lang}")
    ad(f"home-e-canvas-light-mobile-{lang}", f'''
  <img src="{E('art-2400.webp')}" alt="" style="left:830px;top:-330px;width:1430px;height:1430px">
  <div style="left:850px;top:0;bottom:0;width:170px;background:linear-gradient(90deg,{PAPER} 0,{PAPER} 30%,rgba(245,234,215,0))"></div>
  <div style="left:0;top:0;bottom:0;width:1000px;transform:scale(1.2);transform-origin:0 50%">{lock(lang=lang).replace('<div class="lock">', '<div class="lock" style="position:absolute">')}</div>''', cls="light mobile", note=f"5:2 for the mobile slider · {lang}")

# the Shopify slide (14.11.2026): the same English frame without the drawn button — the theme's own button goes there
ad("home-e-canvas-light-en-nobtn", f'''
  <img src="{E('art-2400.webp')}" alt="" style="left:860px;top:-262px;width:1100px;height:1100px">
  <div style="left:880px;top:0;bottom:0;width:140px;background:linear-gradient(90deg,{PAPER} 0,{PAPER} 30%,rgba(245,234,215,0))"></div>
  {lock(lang="en", more=False).replace('<div class="lock">', '<div class="lock" style="transform:translateY(calc(-50% - 26px))">')}''', cls="light", note="The print on its own cream · en · no button (Shopify); the lock-up a little higher so the theme button fits under the pill")

# C · the medallion alone on ink, a warm glow behind it, the pendants beside
ad("home-e-medallion-dark", f'''
  <div class="glow" style="left:965px;top:-160px;width:900px;height:900px"></div>
  <div class="cut" style="left:1105px;top:53px;width:470px"><img src="{E('mandala.webp')}" alt=""></div>
  {lock()}''', note="The medallion on ink")

# D · the scarf as a thing: the draped square on cream, a soft shadow under it
ad("home-e-scarf-light", f'''
  <div class="cut shadow" style="left:1080px;top:2px;width:580px"><img src="{E('scarf.webp')}" alt=""></div>
  {lock()}''', cls="light", note="The scarf on cream")

# E · the corner of the print close up — the Trypillian figure among the cords, the border and the corner ornament — melting into the ink
ad("home-e-figure-dark", f'''
  <div style="inset:0;background:{INK}"></div>
  {feathered(E("art-corner.webp"), 820, 460, "50% 28%")}
  {lock()}''', note="The corner of the print on ink")

# F · the print full-bleed: a horizontal band through the medallion, the lock-up on a cream veil at the left
ad("home-e-strip", f'''
  <img src="{E('art-2400.webp')}" alt="" style="left:700px;top:-412px;width:1400px;height:1400px">
  <div style="inset:0;background:linear-gradient(90deg,{PAPER} 0%,{PAPER} 42%,rgba(245,234,215,0) 52%)"></div>
  {lock()}''', cls="light", note="The print full width, cream veil")

# G · the landing's header as a banner: logos, eyebrow, the title in two lines with the italic gold second one, the lead, the gold
#     button and the facts at the left; the faint mandala, the tilted scarf card, the figurine and the pendants at the right (edem-motion-light)
_dust = "".join(f'<i class="dust" style="left:{x}px;top:{y}px;opacity:{o}"></i>' for x, y, o in
                [(960, 110, .7), (1010, 470, .6), (1270, 540, .5), (1610, 520, .7), (1700, 300, .5), (1860, 150, .8), (1880, 470, .6), (1420, 560, .6), (1790, 60, .5)])
def hero(id, card, fig, pend=None, mandala="left:900px;top:-130px;width:860px", tilt=None, note=""):   # mandala=None — without the faint medallion
    """The header banner with the scarf card placed by `card` (left/top/width css); 07.11 «давай несколько вариантов, так, чтобы крупнее была сама хустка»."""
    t = f' style="transform:{tilt}"' if tilt else ""
    ad(id, f'''
  {f'<div class="mandala" style="{mandala}"><img src="{E("mandala.webp")}" alt=""></div>' if mandala else ""}
  {_dust}
  <div class="card" style="{card}"><img src="{E('scarf.webp')}" alt=""{t}><i class="sheen"{t}></i></div>
  {f'<div class="orn" style="{pend}"><img src="{E("pendant-round.webp")}" alt=""></div>' if pend else ""}
  <div class="orn" style="{fig}"><img src="{E('figure.webp')}" alt=""></div>
  <div class="copy">
    <div class="logos"><img src="../../brand/logo-ink.svg" alt="OBIIMY"><i>×</i><img class="edem" src="../../brand/edem-mark.png" alt="Kraїna Edem"></div>
    <p class="eyebrow">Спільний мистецький проєкт</p>
    <h1>Трипілля —<br><i>Мистецтво витоків</i></h1>
    <p class="lead">Мистецтво бути ближче. Шовкова хустка за трипільськими мотивами.</p>
    <p class="btn">Замовити хустку</p>
  </div>''', cls="hero", note=note)

# the header variants hero-light, hero-big, hero-tilt, hero-right were dropped by the client on 07.11 («1, 4, 5, 6 удаляй»)
# H2 · the header, the scarf large (636 px) but a touch smaller than full height, so the scarf stays clear of the top and bottom edges («чуточку поменьше хустка, чтобы в края не влипало», 07.11)
hero("home-e-hero-mid", card="left:1120px;top:-22px;width:636px", fig="left:1066px;top:330px;width:112px", mandala="left:880px;top:-170px;width:940px;opacity:.12", note="The header, the scarf large but clear of the edges")
# I · the scarf over the edges: the card 920 wide, the medallion of the print in the middle of the field, the corners cut by the frame
hero("home-e-hero-bleed", card="left:980px;top:-160px;width:920px", fig="left:958px;top:326px;width:118px", mandala="left:820px;top:-260px;width:1100px", note="The header, the scarf over the edges")

# V · frames from the client's video (photo/edem/video, 720 × 1280 stills from edem-video.mp4, 07.11 «пару вариантов из кадров из видео»):
#     the photo from x = 960 to the right edge melting into the ink over 420 px, the lock-up at the left — the technique of the chosen SOLO banner
# panel, round 7: a shorter melt on the tree frame (the pendants and the border of the print stay), the sky frame a moment earlier (the sun behind
# the silk) with a dark vignette from the top, the portrait replaced by the frame at the sculpture (1:09) where the scarf lies across the body
for id, img, left, feather, pos, extra, note in [
        ("home-e-video-tree", "frame-tree.jpg", 1000, 300, "50% 7%", "", "Video frame: the scarf open, in the tree")]:   # sky and sculpture frames dropped by the client on 07.11 («4,5 -- удаляй»)
    ad(id, f'''
  <div style="inset:0;background:{INK}"></div>
  {feathered(E("video/" + img), left, feather, pos)}{extra}
  {lock()}''', note=note)

HEAD = """<!DOCTYPE html>
<html lang="uk"><head><meta charset="utf-8"><title>Obiimy · EDEM home banners</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500;600&family=Cormorant+Garamond:ital,wght@0,400;0,500;1,300;1,400&display=swap">
<style>""" + CSS + "</style></head><body>"
(HERE / "home.html").write_text(HEAD + "".join(ads) + "\n</body></html>")
print(len(ads), "edem home banners")

# The tall phone slide, 1080 × 1350 (4 : 5; 2160 × 2700 at DPR 2), shown some 390 px wide (× 0,36): «Trypillia» 270 px (97 on the
# phone), the italic line 96 px (35), the partners' line, the pill and the drawn button 42 px (15). The light frame (home-e-canvas-light):
# the lock-up on top, the print on its own cream under it with the medallion whole. Nothing that matters within 6 % of the edges;
# the lowest 9 % carries the print only.
TALL_CSS = """<style>
.ad.tall { width: 1080px; height: 1350px; }
.tall .lock { left: 65px; top: 98px; transform: none; }
.tall .lock .k { font-size: 42px; letter-spacing: .16em; } .tall .lock .k i { font-size: 48px; margin: 0 14px; }
.tall .lock .s { font-size: 270px; margin-top: 10px; margin-left: -10px; } .tall .lock .t { font-size: 96px; margin-top: 22px; }
.ad.tall .pill { font-size: 42px; padding: 24px 36px; margin-top: 48px; }
.ad.tall .more { font-size: 42px; padding: 23px 44px 23px 46px; margin-top: 26px; gap: 22px; border-width: 3px; } .ad.tall .more::after { font-size: 42px; }
</style>"""
t1, t2, t3, t4 = LOCK_T["en"]
tall = f"""
<section class="ad light tall" id="edem-shopify-mobile-tall">
  <img src="{E('art-2400.webp')}" alt="" style="left:-100px;top:445px;width:1280px;height:1280px">
  <div style="left:0;right:0;top:0;height:900px;background:linear-gradient(180deg,{PAPER} 0,{PAPER} 86%,rgba(245,234,215,0))"></div>
  <div class="lock"><p class="k">KRAЇNA EDEM<i>×</i>OBIIMY</p><p class="s">{t1}</p><p class="t">{t2}</p><p class="pill">{t3}</p><p class="more">{t4}</p></div>
</section>"""
(HERE / "out-shopify-mobile-tall").mkdir(exist_ok=True)
(HERE / "home-tall.html").write_text(HEAD.replace("EDEM home banners", "EDEM · Shopify tall phone slide").replace("</head>", TALL_CSS + "</head>") + tall + "\n</body></html>")
print("→ home-tall.html")

# The 10 : 9 phone slide, 1080 × 972 (2160 × 1944; 29.12.2026: the client's banners that lead the Shopify slider are 1920 × 1728 on
# phones and the slider takes its height from the first slide, so the 4 : 5 frame lost a quarter of its height). The lock-up on the left,
# the medallion to the right of it, cut by the right edge — the words never over the print.
#   cd ads && DPR=2 VW=1200 QUALITY=85 ADS=edem/home-109.html OUT=edem/out-shopify-mobile-tall node render.mjs   → edem-shopify-mobile-109.jpg (2160 × 1944)
SQ_CSS = """<style>
.ad.sq { width: 1080px; height: 972px; }
.sq .lock { left: 65px; top: 70px; transform: none; }
.sq .lock .k { font-size: 34px; letter-spacing: .16em; } .sq .lock .k i { font-size: 38px; margin: 0 12px; }
.sq .lock .s { font-size: 184px; margin-top: 10px; margin-left: -8px; } .sq .lock .t { font-size: 68px; margin-top: 14px; }
.ad.sq .pill { font-size: 33px; padding: 19px 30px; margin-top: 32px; }
.ad.sq .more { font-size: 33px; padding: 18px 34px 18px 36px; margin-top: 20px; gap: 18px; border-width: 2.5px; } .ad.sq .more::after { font-size: 33px; }
</style>"""
# 29.12.2026, the experts: on the Shopify slides the tag and the button follow the store (as the New Year slide) — the tag in plain
# tracked capitals, the button a 2 px rectangle in tracked capitals; the size in inches, as the store gives sizes (88 cm = 34.6 in);
# on the phone the print 40 px lower (the button sat on its border); on the computer the cream veil wider (the print's own border
# showed as a seam).
# The store's own face (Assistant 600, as the New Year slide; it also has the ″ sign) for the tag and the button, a quarter larger on
# the computer frame (the experts: tablets show the 5 : 2 art some 300 px high).
STORE_CSS = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Assistant:wght@600&display=swap">
<style>
.store .pill { background: none; padding: 0; border-radius: 0; color: #8A6628; font-family: 'Assistant', sans-serif; font-size: 26px; font-weight: 600; letter-spacing: .18em; text-transform: uppercase; line-height: 1.2; margin-top: 30px; }
.store .more { border-radius: 2px; border-width: 2px; border-color: rgba(22,16,12,.8); font-family: 'Assistant', sans-serif; font-size: 25px; font-weight: 600; letter-spacing: .2em; text-transform: uppercase; padding: 18px 28px 18px 30px; margin-top: 26px; }
.store .more::after { font-size: 26px; letter-spacing: 0; }
.store.sq .pill { font-size: 30px; margin-top: 34px; letter-spacing: .14em; padding: 0; background: none; }
.store.sq .more { font-size: 29px; padding: 20px 32px 20px 34px; margin-top: 30px; border-width: 2.5px; } .store.sq .more::after { font-size: 30px; }
</style>"""
t3s = "Silk · 35″ × 35″ · limited edition"
sq = f"""
<section class="ad light sq store" id="edem-shopify-mobile-109">
  <img src="{E('art-2400.webp')}" alt="" style="left:-60px;top:600px;width:1200px;height:1200px">
  <div style="left:0;right:0;top:0;height:740px;background:linear-gradient(180deg,{PAPER} 0,{PAPER} 86%,rgba(245,234,215,0))"></div>
  <div class="lock"><p class="k">KRAЇNA EDEM<i>×</i>OBIIMY</p><p class="s">{t1}</p><p class="t">{t2}</p><p class="pill">{t3s}</p><p class="more">{t4}</p></div>
</section>"""
wide = f"""
<section class="ad light mobile store" id="edem-shopify-desktop-52">
  <img src="{E('art-2400.webp')}" alt="" style="left:830px;top:-330px;width:1430px;height:1430px">
  <div style="left:830px;top:0;bottom:0;width:300px;background:linear-gradient(90deg,{PAPER} 0,{PAPER} 48%,rgba(245,234,215,0))"></div>
  <div style="left:0;top:0;bottom:0;width:1000px;transform:scale(1.2);transform-origin:0 50%"><div class="lock" style="position:absolute"><p class="k">KRAЇNA EDEM<i>×</i>OBIIMY</p><p class="s" style="font-size:168px">{t1}</p><p class="t" style="font-size:64px;margin-top:18px">{t2}</p><p class="pill">{t3s}</p><p class="more">{t4}</p></div></div>
</section>"""
(HERE / "home-52.html").write_text(HEAD.replace("EDEM home banners", "EDEM · Shopify 5:2 computer slide").replace("</head>", STORE_CSS + "</head>") + wide + "\n</body></html>")
print("→ home-52.html   (cd ads && DPR=2 VW=2000 QUALITY=85 ADS=edem/home-52.html OUT=edem/out-shopify-mobile-tall node render.mjs → edem-shopify-desktop-52.jpg, 3840 × 1536)")
(HERE / "home-109.html").write_text(HEAD.replace("EDEM home banners", "EDEM · Shopify 10:9 phone slide").replace("</head>", SQ_CSS + STORE_CSS + "</head>") + sq + "\n</body></html>")
print("→ home-109.html")
