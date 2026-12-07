"""New Year 2027 — the wide banners for obiimy.world (06.12.2026, the client: «баннер для новогодней страницы и в неё добавить тоже
баннер сверху»): the home slider (Horoshop LINE 1: desktop 3840 × 1152, mobile 3840 × 1536) and the top of the page /new-year/
(2880 × 864). The frame is the final Black Friday banner's (the lock-up on the left, four frames with a discount circle on the foot of
each on the right) in the New Year look of ads/ny/build.py: the fir-green field, the yellow headline, gold sparkles and snow.
The inner-page frame has no button — it stands on the page itself. Ukrainian, English and Russian.
  cd ads/ny && python3 build_home.py            → home.html
  cd ads && DPR=2 VW=2000 ADS=ny/home.html OUT=ny/out-home node render.mjs
  cd ads/ny && python3 build_home.py finish     → out-home/final/ny-home-<variant>[-en|-ru]-{desktop-line1-3840x1152,mobile-line1-3840x1536,inner-2880x864}.jpg"""
import json, pathlib, random, subprocess, sys
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "solo"))
from kit import GRAIN
LIVE = json.load(open(HERE / "live-discounts.json", encoding="utf-8"))
PL = "../../photo/ny/"; NBSP = " "
GREEN, WINE, YEL, INK, CREAM = "#12352B", "#4A1420", "#F2B705", "#141110", "#F3EADB"
def pct(f): return int(LIVE[f.rsplit("-", 1)[0]]["disc"])
TEXT = {"": (f"Новий рік в{NBSP}OBIIMY", f"Шовкові набори та{NBSP}маски зі{NBSP}знижками до{NBSP}15%", "Обрати подарунок"),
        "en": (f"New Year at{NBSP}OBIIMY", f"Silk gift sets and sleep masks — up to{NBSP}15%{NBSP}off", "Shop gifts"),
        "ru": (f"Новый год в{NBSP}OBIIMY", f"Шёлковые наборы и{NBSP}маски со{NBSP}скидками до{NBSP}15%", "Выбрать подарок")}
# frame = (file, focus on desktop, focus on mobile). After the first round: calm neutral backgrounds, no frame with other brands'
# logos, the calm mask frame; the wine variant dropped (warm photos melt into it)
A = [("NTD84-88-5-01", "56% 26%", "56% 26%"), ("NTD84-44-34-02", "58% 28%", "58% 28%"), ("NTD84-88-32-03", "50% 26%", "50% 26%"), ("M-94-04", "50% 26%", "50% 26%")]
B = [("NTD84-88-32-03", "50% 26%", "50% 26%"), ("NTD84-65-35-03", "56% 26%", "56% 26%"), ("NTD84-88-5-01", "56% 26%", "56% 26%"), ("M-94-04", "50% 26%", "50% 26%")]
VARIANTS = {"a": (A, GREEN)}          # b (the orange scarf in the sunset street) read as autumn — dropped after the third round

CSS = """
* { box-sizing: border-box; } body { margin: 0; background: #555; font-family: 'Onest', Arial, sans-serif; -webkit-font-smoothing: antialiased; }
.ad { width: 1920px; position: relative; overflow: hidden; margin: 20px auto; color: #F3EADB; } .ad > * { position: absolute; margin: 0; } .ad p { margin: 0; }
.ad::after { content: ""; position: absolute; inset: 0; z-index: 90; pointer-events: none; opacity: .18; mix-blend-mode: soft-light; background-image: GRAIN; }
.big { font-family: 'Montserrat', sans-serif; font-weight: 400; line-height: 1.08; letter-spacing: -.01em; color: #F2B705; }
.sub { font-family: 'Montserrat', sans-serif; font-weight: 400; color: #E6DCC8; line-height: 1.2; letter-spacing: -.01em; text-wrap: balance; }
.more { display: inline-flex; align-items: center; gap: .45em; font-family: 'Onest', sans-serif; font-weight: 600; letter-spacing: .02em; border: 3.5px solid #FBF5EA; border-radius: 999px; color: #FBF5EA; white-space: nowrap; background: rgba(251,245,234,.1); }
.more::after { content: "→"; font-weight: 400; }
.ph { overflow: hidden; background: #0C241D; z-index: 3; } .ph img { width: 100%; height: 100%; object-fit: cover; display: block; }
.ci { display: flex; align-items: center; justify-content: center; border-radius: 50%; background: #F2B705; color: #141110; box-shadow: 0 16px 30px -12px rgba(0,0,0,.6); font-family: 'Onest', 'Montserrat', sans-serif; font-weight: 700; letter-spacing: -.07em; line-height: 1; white-space: nowrap; z-index: 6; }
.deco { z-index: 2; }
""".replace("GRAIN", GRAIN)

def star(x, y, s, col): return f'<path d="M{x},{y - s} Q{x},{y} {x + s},{y} Q{x},{y} {x},{y + s} Q{x},{y} {x - s},{y} Q{x},{y} {x},{y - s}Z" fill="{col}"/>'
def deco(seed, H, zones, n=14, snow=70, k=1.0):
    """Sparkles and snow only inside `zones` — strips of free field away from the words, the button and the frames."""
    r = random.Random(seed); out = ""
    for i in range(n):
        x0, y0, x1, y1 = zones[i % len(zones)]; s = round(r.choice([8, 10, 12, 16, 20, 26]) * k)
        out += star(round(r.uniform(x0 + s, x1 - s)), round(r.uniform(y0 + s, y1 - s)), s, r.choice([YEL, YEL, "#D9A521"]))
    for i in range(snow):
        x0, y0, x1, y1 = zones[i % len(zones)]; out += f'<circle cx="{round(r.uniform(x0, x1))}" cy="{round(r.uniform(y0, y1))}" r="{round(r.uniform(2, 4.6) * k, 1)}" fill="{CREAM}" opacity="{round(r.uniform(.35, .8), 2)}"/>'
    return f'<svg class="deco" style="left:0;top:0" width="1920" height="{H}" viewBox="0 0 1920 {H}">{out}</svg>'

def tiles(frames, left, right, top, bottom, d, mob, gap=14):
    n = len(frames); w = (right - left - gap * (n - 1)) // n; h = bottom - top - d // 2; out = ""
    for i, (f, pos, mpos) in enumerate(frames):
        x = left + i * (w + gap)
        out += f'<div class="ph" style="left:{x}px;top:{top}px;width:{w}px;height:{h}px"><img src="{PL}{f}.webp" alt="" style="object-position:{mpos if mob else pos}"></div>'
        out += f'<p class="ci" style="left:{x + (w - d) // 2}px;top:{top + h - d // 2}px;width:{d}px;height:{d}px;font-size:{int(d * .34)}px">−{pct(f)}%</p>'
    return out

def frame(var, lang, kind):
    """kind: desktop (1920 × 576, with the button), mobile (1920 × 768: three larger frames, larger words — the slot is 2,5 : 1 and
    is shown some 390 px wide), inner (1920 × 576, no button, the headline a little larger)."""
    frames, field = VARIANTS[var]; big, small, more = TEXT[lang]; mob = kind == "mobile"; H = 768 if mob else 576
    if mob:
        body = tiles([frames[0], frames[1], frames[3]], 960, 1820, 110, 690, 150, True, gap=18)
        bs, ss, ms, left, width, gapy = 112, 56, 46, 100, 800, 36
        zones = [(60, 26, 900, 104), (60, 676, 900, 748)]
    else:
        body = tiles(frames, 920, 1856, 78, 498, 104, False)
        bs, ss, ms, left, width, gapy = (98 if kind == "inner" else 86), (42 if kind == "inner" else 38), 28, 110, 780, 30
        zones = [(60, 20, 880, 84), (60, 506, 880, 560), (920, 12, 1880, 60)]
    btn = "" if kind == "inner" else f'<p style="margin-top:{gapy}px"><span class="more" style="font-size:{ms}px;padding:{int(ms * .55)}px {int(ms * 1.15)}px">{more}</span></p>'
    lock = (f'<div style="left:{left}px;width:{width}px;top:0;height:{H}px;display:flex;flex-direction:column;justify-content:center;z-index:5">'
            f'<p class="big" style="font-size:{bs}px">{big}</p><p class="sub" style="font-size:{ss}px;margin-top:{16 if not mob else 14}px">{small}</p>{btn}</div>')
    return f'<div style="inset:0;background:{field}"></div>' + deco(f"{var}{kind}", H, zones, k=1.3 if mob else 1) + body + lock, H

ads = []
for var in VARIANTS:
    for lang in TEXT:
        for kind in ("desktop", "mobile", "inner"):
            body, H = frame(var, lang, kind)
            ads.append(f'\n<section class="ad" id="ny-home-{var}{"-" + lang if lang else ""}-{kind}" style="height:{H}px">{body}\n</section>')

if "finish" in sys.argv:
    out = HERE / "out-home"; fin = out / "final"; fin.mkdir(parents=True, exist_ok=True)
    for var in VARIANTS:
        for lang in TEXT:
            stem = f'ny-home-{var}{"-" + lang if lang else ""}'
            for kind, name, wpx in (("desktop", "desktop-line1-3840x1152", 3840), ("mobile", "mobile-line1-3840x1536", 3840), ("inner", "inner-2880x864", 2880)):
                subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "88", "--resampleWidth", str(wpx), str(out / f"{stem}-{kind}.jpg"), "--out", str(fin / f"{stem}-{name}.jpg")], check=True, capture_output=True)
    print("final →", fin, len(list(fin.glob("*.jpg"))), "files")
else:
    (HERE / "home.html").write_text(f"""<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><title>Obiimy · New Year · wide banners</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500&family=Onest:wght@400;500;600;700&display=swap">
<style>{CSS}</style></head><body>""" + "".join(ads) + "\n</body></html>", encoding="utf-8")
    print(len(ads), "wide frames → home.html")
