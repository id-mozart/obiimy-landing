"""New Year 2027 — the home slide for the Shopify store shop.obiimy.world (08.12.2026, the client: «на шопифай тоже добавь новогодний
баннер на главную, ссылку в меню на новогоднюю страничку и оставь только баннеры новый год, соло и трипилля»). The frame is ny-home-a
(ads/ny/build_home.py), in English, but the goods and the numbers are the store's own: Shopify prices and discounts are kept apart from
the site's. The circles are computed from the store's price and compare-at price of the goods in the frame as the collection
/collections/newyear showed them on 08.12.2026: the set «Golden Light» $92 instead of $115 (−20 %), three silk scrunchies $41 instead
of $51 (−20 %), the sleep mask «Self-Care» $65 instead of $76 (−15 % before the price was rounded to a whole dollar). 22 of the collection's 37 goods are discounted, hence «up to».
  cd ads/ny && python3 build_home_shopify.py          → home-shopify.html
  cd ads && DPR=2 VW=2000 ADS=ny/home-shopify.html OUT=ny/out-home-shopify node render.mjs   → ny-shopify-desktop.jpg (3840 × 1152), ny-shopify-mobile.jpg (3840 × 1536)
The tall phone slide (19.12.2026, the advertisers: the 2,5 : 1 phone slide is 156 px high on a 390 px screen and cannot be read) —
1080 × 1350 (4 : 5), its own file so that the frames above are not re-rendered:
  cd ads && DPR=2 VW=1200 QUALITY=85 ADS=ny/home-shopify-tall.html OUT=ny/out-shopify-mobile-tall node render.mjs   → ny-shopify-mobile-tall.jpg (2160 × 2700)"""
import importlib.util, pathlib
HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("ny_home", HERE / "build_home.py"); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
NB = " "
SHOP = {"NTD84-65-35-03": 20, "NR-300-08": 20, "M-94-04": 15}          # frame → the store's discount of its goods, %. The mask: the discount set is 15 %, the dollar price is rounded ($76 × 0,85 = $64,6 → $65, i.e. 14,5 %); the client, 08.12: «на маску поставь −15, а не −14»
B.pct = lambda f: SHOP[f]
FRAMES = [("NTD84-65-35-03", "56% 26%", "56% 26%"), ("NR-300-08", "50% 40%", "50% 40%"), ("M-94-04", "50% 26%", "50% 26%")]
BIG, SMALL, MORE = f"New Year at{NB}OBIIMY", f"Silk gift sets and sleep masks — up to{NB}20%{NB}off", "Shop gifts"
H = 576
body = B.tiles(FRAMES, 920, 1856, 78, 498, 104, False, gap=18)
lock = (f'<div style="left:110px;width:780px;top:0;height:{H}px;display:flex;flex-direction:column;justify-content:center;z-index:5">'
        f'<p class="big" style="font-size:86px">{BIG}</p><p class="sub" style="font-size:38px;margin-top:16px">{SMALL}</p>'
        f'<p style="margin-top:30px"><span class="more" style="font-size:28px;padding:15px 32px">{MORE}</span></p></div>')
ad = f'<section class="ad" id="ny-shopify-desktop" style="height:{H}px"><div style="inset:0;background:{B.GREEN}"></div>' + B.deco("shopify", H, [(60, 20, 880, 84), (60, 506, 880, 560), (920, 12, 1880, 60)]) + body + lock + '</section>'
# the phone frame, 1920 × 768 (the proportion of the Solo and Trypillia mobile banners, so that the three slides share one height): larger words and circles
HM = 768
mob = (f'<section class="ad" id="ny-shopify-mobile" style="height:{HM}px"><div style="inset:0;background:{B.GREEN}"></div>' + B.deco("shopifym", HM, [(60, 26, 900, 104), (60, 676, 900, 748)], k=1.3)
       + B.tiles(FRAMES, 960, 1820, 110, 690, 150, True, gap=18)
       + f'<div style="left:100px;width:800px;top:0;height:{HM}px;display:flex;flex-direction:column;justify-content:center;z-index:5"><p class="big" style="font-size:112px">{BIG}</p><p class="sub" style="font-size:56px;margin-top:14px">{SMALL}</p>'
       + f'<p style="margin-top:36px"><span class="more" style="font-size:46px;padding:25px 53px">{MORE}</span></p></div></section>')
ad += mob
# the top of the collection page /collections/newyear: the same two frames without the button (the banner stands on the page itself)
inner = (f'<section class="ad" id="ny-shopify-inner" style="height:{H}px"><div style="inset:0;background:{B.GREEN}"></div>' + B.deco("shopify", H, [(60, 20, 880, 84), (60, 506, 880, 560), (920, 12, 1880, 60)]) + body
         + f'<div style="left:110px;width:780px;top:0;height:{H}px;display:flex;flex-direction:column;justify-content:center;z-index:5"><p class="big" style="font-size:98px">{BIG}</p><p class="sub" style="font-size:42px;margin-top:16px">{SMALL}</p></div></section>')
inner_m = (f'<section class="ad" id="ny-shopify-inner-mobile" style="height:{HM}px"><div style="inset:0;background:{B.GREEN}"></div>' + B.deco("shopifym", HM, [(60, 26, 900, 104), (60, 676, 900, 748)], k=1.3)
           + B.tiles(FRAMES, 960, 1820, 110, 690, 150, True, gap=18)
           + f'<div style="left:100px;width:800px;top:0;height:{HM}px;display:flex;flex-direction:column;justify-content:center;z-index:5"><p class="big" style="font-size:124px">{BIG}</p><p class="sub" style="font-size:60px;margin-top:16px">{SMALL}</p></div></section>')
ad += inner + inner_m
(HERE / "home-shopify.html").write_text(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Obiimy · New Year · Shopify home slide</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500&family=Onest:wght@400;500;600;700&display=swap">
<style>{B.CSS}</style></head><body>{ad}</body></html>""", encoding="utf-8")
print("→ home-shopify.html")

# the tall phone slide, 1080 × 1350 (4 : 5; 2160 × 2700 at DPR 2), shown some 390 px wide (× 0,36): the headline 116 px (42 on the
# phone), the line under it 50 px (18), the button 44 px (16), the circles 160 px with 54 px figures (20). Words on top, the three
# frames with their circles under them, the drawn button last (the whole slide is one link). Nothing that matters within 6 % of the
# edges (65 px at the sides, 81 px at the top); the lowest 9 % (from 1228 px) carries only sparkles and snow.
WT, HT = 1080, 1350
tall = (f'<section class="ad" id="ny-shopify-mobile-tall" style="width:{WT}px;height:{HT}px"><div style="inset:0;background:{B.GREEN}"></div>'
        + B.deco("shopifytall", HT, [(40, 30, 1040, 104), (40, 1236, 1040, 1326), (700, 250, 1030, 330)], n=15, snow=60, k=1.3)
        + B.tiles(FRAMES, 65, 1015, 556, 1056, 160, True, gap=18)
        + f'<div style="left:65px;width:950px;top:118px;z-index:5"><p class="big" style="font-size:116px">New Year<br>at{NB}OBIIMY</p><p class="sub" style="font-size:50px;margin-top:20px">{SMALL}</p></div>'
        + f'<p style="left:65px;top:1098px;z-index:5"><span class="more" style="font-size:44px;padding:24px 50px;border-width:4px">{MORE}</span></p></section>')
(HERE / "out-shopify-mobile-tall").mkdir(exist_ok=True)
(HERE / "home-shopify-tall.html").write_text(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Obiimy · New Year · Shopify home slide · tall phone frame</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500&family=Onest:wght@400;500;600;700&display=swap">
<style>{B.CSS}</style></head><body>{tall}</body></html>""", encoding="utf-8")
print("→ home-shopify-tall.html")
