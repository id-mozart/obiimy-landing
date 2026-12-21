"""New Year 2027 — the home slide of shop.obiimy.world in the store's premium dress (21.12.2026, «весь дизайн сайта …
сделай более премиальным, должно восприниматься как утончённые шёлковые аксессуары, а не ширпотреб»; the art director's
review: the slide in Montserrat with big yellow stickers argued with everything under it). The same frames, words, link
and discounts as build_home_shopify.py (the client asked for the circles, 08.12: «на маску поставь −15»), drawn the way
the store now is: the headline in Playfair (the store's serif) in ivory, the line under it and the button in the store's
sans, a button with 2 px corners in small capitals, the discounts as small ivory medallions with a gold ring and serif
figures, gold sparkles only (no snow), no grain over the photographs' colours changed.
  cd ads/ny && python3 build_home_shopify_premium.py      → home-shopify-premium.html
  cd ads && DPR=2 VW=2000 QUALITY=88 ADS=ny/home-shopify-premium.html OUT=ny/out-shopify-premium node render.mjs
     → ny-shopify-desktop-p.jpg (3840 × 1152), ny-shopify-mobile-tall-p.jpg (2160 × 2700)"""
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
