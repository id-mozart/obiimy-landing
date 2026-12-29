"""New Year 2027 — the home slide of shop.obiimy.world in the store's premium dress (21.12.2026, «весь дизайн сайта …
сделай более премиальным, должно восприниматься как утончённые шёлковые аксессуары, а не ширпотреб»; the art director's
review: the slide in Montserrat with big yellow stickers argued with everything under it). The same frames, words, link
and discounts as build_home_shopify.py (the client asked for the circles, 08.12: «на маску поставь −15»), drawn the way
the store now is: the headline in Playfair (the store's serif) in ivory, the line under it and the button in the store's
sans, a button with 2 px corners in small capitals, the discounts as small ivory medallions with a gold ring and serif
figures, gold sparkles only (no snow), no grain over the photographs' colours changed.
  cd ads/ny && python3 build_home_shopify_premium.py      → home-shopify-premium.html
  cd ads && DPR=2 VW=2000 QUALITY=88 ADS=ny/home-shopify-premium.html OUT=ny/out-shopify-premium node render.mjs
     → ny-shopify-desktop-p.jpg (3840 × 1152), ny-shopify-mobile-tall-p.jpg (2160 × 2700)
29.12.2026 (the client: «часть баннеров обрезается на части экранов»): the slider takes its height from the first slide, and the
client's own banners that now lead it are 3840 × 1536 (5 : 2) and 1920 × 1728 (10 : 9) on phones, so the 10 : 3 and 4 : 5 frames lost
a quarter of their width or height. The same slide in those proportions, its own file so that the frames above stay as they are:
  cd ads && DPR=2 VW=2000 QUALITY=88 ADS=ny/home-shopify-premium-52.html OUT=ny/out-shopify-premium node render.mjs
     → ny-shopify-desktop-p52.jpg (3840 × 1536), ny-shopify-mobile-p109.jpg (2160 × 1944)"""
import importlib.util, pathlib
HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("ny_shop", HERE / "build_home_shopify.py"); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
B = S.B; NB = S.NB; FRAMES = S.FRAMES; BIG, SMALL, MORE = S.BIG, S.SMALL, S.MORE
CSS = B.CSS + """
.big { font-family: 'Playfair Display', Georgia, serif; font-weight: 400; color: #F7EFD9; letter-spacing: 0; line-height: 1.04; }
.big em { font-style: italic; color: #E2C77E; }
.sub { font-family: 'Assistant', 'Source Sans 3', sans-serif; font-weight: 400; color: #E6DCC8; letter-spacing: .01em; }
.eyebrow { font-family: 'Assistant', sans-serif; font-weight: 600; color: #D9B866; text-transform: uppercase; letter-spacing: .26em; }
.more { font-family: 'Assistant', sans-serif; font-weight: 600; text-transform: uppercase; letter-spacing: .18em; border-width: 2px; border-radius: 2px; background: transparent; border-color: rgba(247,239,217,.85); color: #F7EFD9; }
.more::after { letter-spacing: 0; }
.ci { background: #F7F0E1; color: #12352B; font-family: 'Playfair Display', Georgia, serif; font-weight: 400; letter-spacing: 0;
      box-shadow: 0 0 0 2px #12352B, 0 0 0 4px #C9A24B, 0 14px 26px -14px rgba(0,0,0,.55); }
.ph { box-shadow: 0 0 0 1px rgba(226,199,126,.35); }
"""
FONTS = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;1,400&family=Assistant:wght@400;600&display=swap">'
H = 576
desk = (f'<section class="ad" id="ny-shopify-desktop-p" style="height:{H}px"><div style="inset:0;background:{B.GREEN}"></div>'
        + B.deco("shopify", H, [(60, 20, 880, 84), (60, 506, 880, 560), (920, 12, 1880, 60)], n=8, snow=0)
        + B.tiles(FRAMES, 940, 1856, 70, 506, 92, False, gap=20)
        + f'<div style="left:110px;width:760px;top:0;height:{H}px;display:flex;flex-direction:column;justify-content:center;z-index:5">'
        + f'<p class="big" style="font-size:92px">New Year<br><em>at{NB}OBIIMY</em></p><p class="sub" style="font-size:34px;margin-top:22px">{SMALL}</p>'
        + f'<p style="margin-top:34px"><span class="more" style="font-size:22px;padding:18px 34px">{MORE}</span></p></div></section>')
WT, HT = 1080, 1350
tall = (f'<section class="ad" id="ny-shopify-mobile-tall-p" style="width:{WT}px;height:{HT}px"><div style="inset:0;background:{B.GREEN}"></div>'
        + B.deco("shopifytall", HT, [(40, 30, 1040, 104), (40, 1236, 1040, 1326), (700, 250, 1030, 330)], n=9, snow=0, k=1.3)
        + B.tiles(FRAMES, 65, 1015, 560, 1060, 136, True, gap=20)
        + f'<div style="left:65px;width:950px;top:118px;z-index:5"><p class="big" style="font-size:124px">New Year<br><em>at{NB}OBIIMY</em></p><p class="sub" style="font-size:48px;margin-top:22px">{SMALL}</p></div>'
        + f'<p style="left:65px;top:1110px;z-index:5"><span class="more" style="font-size:36px;padding:24px 46px;border-width:3px">{MORE}</span></p></section>')
(HERE / "out-shopify-premium").mkdir(exist_ok=True)
(HERE / "home-shopify-premium.html").write_text(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Obiimy · New Year · Shopify home slide · premium</title>
{FONTS}<style>{CSS}</style></head><body>{desk}{tall}</body></html>""", encoding="utf-8")
print("→ home-shopify-premium.html")

# 5 : 2 desktop (1920 × 768) and 10 : 9 phone (1080 × 972) — see the docstring (29.12.2026)
H5 = 768
d52 = (f'<section class="ad" id="ny-shopify-desktop-p52" style="height:{H5}px"><div style="inset:0;background:{B.GREEN}"></div>'
       + B.deco("shopify52", H5, [(60, 24, 880, 110), (60, 664, 880, 744), (920, 14, 1880, 84)], n=9, snow=0)
       + B.tiles(FRAMES, 940, 1856, 104, 692, 112, False, gap=20)
       + f'<div style="left:110px;width:780px;top:0;height:{H5}px;display:flex;flex-direction:column;justify-content:center;z-index:5">'
       + f'<p class="big" style="font-size:104px">New Year<br><em>at{NB}OBIIMY</em></p><p class="sub" style="font-size:38px;margin-top:24px">{SMALL}</p>'
       + f'<p style="margin-top:38px"><span class="more" style="font-size:24px;padding:20px 38px">{MORE}</span></p></div></section>')
W9, H9 = 1080, 972
m109 = (f'<section class="ad" id="ny-shopify-mobile-p109" style="width:{W9}px;height:{H9}px"><div style="inset:0;background:{B.GREEN}"></div>'
        + B.deco("shopify109", H9, [(40, 18, 1040, 58), (40, 930, 1040, 962), (720, 90, 1030, 230)], n=8, snow=0, k=1.2)
        + B.tiles(FRAMES, 65, 1015, 404, 806, 118, True, gap=20)
        + f'<div style="left:65px;width:950px;top:66px;z-index:5"><p class="big" style="font-size:98px">New Year<br><em>at{NB}OBIIMY</em></p><p class="sub" style="font-size:40px;margin-top:16px">{SMALL}</p></div>'
        + f'<p style="left:65px;top:842px;z-index:5"><span class="more" style="font-size:32px;padding:18px 38px;border-width:3px">{MORE}</span></p></section>')
(HERE / "home-shopify-premium-52.html").write_text(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Obiimy · New Year · Shopify home slide · 5:2 and 10:9</title>
{FONTS}<style>{CSS}</style></head><body>{d52}{m109}</body></html>""", encoding="utf-8")
print("→ home-shopify-premium-52.html")
