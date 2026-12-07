"""New Year 2027 — ten more versions of the wide banner (07.12.2026, the client: «…и вариантов баннера… баннеров версий штук 10»).
The first one (ny-home-a, ads/ny/build_home.py) stands on /new-year/ since 07.12; these are b … k, each in the three Horoshop frames
(home desktop 3840 × 1152 with the button, home mobile 3840 × 1536, the top of the page 2880 × 864 without the button) and in
Ukrainian, English and Russian. Layouts: three boxes, baubles, one feathered photo, the paper field, «2027» filled with a print,
sleep masks, a mosaic of a worn set and four boxes, the wine field, the ribbon, the giant number.
Rules as in the series: photos from the goods' own galleries, a circle is the discount of the goods in the frame, «до» / «up to»
wherever the words speak of the whole page, no dates.
  cd ads/ny && python3 build_home2.py           → home2.html
  cd ads && DPR=2 VW=2000 ADS=ny/home2.html OUT=ny/out-home2 node render.mjs
  cd ads/ny && python3 build_home2.py finish    → out-home2/final/ny-home-<v>[-en|-ru]-{desktop-line1-3840x1152,mobile-line1-3840x1536,inner-2880x864}.jpg"""
import json, pathlib, random, subprocess, sys
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "solo"))
from kit import GRAIN
LIVE = json.load(open(HERE / "live-discounts.json", encoding="utf-8"))
PL = "../../photo/ny/"; NB = " "
GREEN, WINE, PAPER, YEL, INK, CREAM, GOLD = "#12352B", "#4A1420", "#F3EADB", "#F2B705", "#141110", "#F3EADB", "#D9A521"
def pct(f): return int(LIVE[f.rsplit("-", 1)[0]]["disc"])
LANGS = ("", "en", "ru")
def L(uk, en, ru): return {"": uk, "en": en, "ru": ru}
NY = L(f"Новий рік в{NB}OBIIMY", f"New Year at{NB}OBIIMY", f"Новый год в{NB}OBIIMY")
SUB = L(f"Шовкові набори та{NB}маски зі{NB}знижками до{NB}15%", f"Silk gift sets and sleep masks — up to{NB}15%{NB}off", f"Шёлковые наборы и{NB}маски со{NB}скидками до{NB}15%")
SETS = L(f"Шовкові набори зі{NB}знижками до{NB}15%", f"Silk gift sets — up to{NB}15%{NB}off", f"Шёлковые наборы со{NB}скидками до{NB}15%")
MORE = L("Обрати подарунок", "Shop gifts", "Выбрать подарок")
TREE = L("Шовк під ялинку", "Silk under the tree", "Шёлк под ёлку")
GIFTS = L(f"Подарунки до{NB}−15%", f"Up to 15%{NB}off gifts", f"Подарки до{NB}−15%")
GSUB = L(f"Новий рік в{NB}OBIIMY:<br>шовкові набори та{NB}маски", f"New Year at{NB}OBIIMY:<br>silk gift sets and sleep masks", f"Новый год в{NB}OBIIMY:<br>шёлковые наборы и{NB}маски")
MASKS = L(f"Маски для{NB}сну −10%", f"Sleep masks: 10%{NB}off", f"Маски для{NB}сна −10%")
MSUB = L(f"Шовкові подарунки до{NB}Нового року в{NB}OBIIMY", f"Silk gifts for the New{NB}Year at{NB}OBIIMY", f"Шёлковые подарки к{NB}Новому году в{NB}OBIIMY")
TIME = L("Час дарувати шовк", "Time to give silk", "Время дарить шёлк")
PRINT = L("Оберіть свій принт", "Choose your print", "Выберите свой принт")
BOXED = L("Подарунок у коробці", "A gift, already boxed", "Подарок в коробке")
BOX = "50% 60%"
F = {"trench": ("NTD84-88-5-01", "56% 26%"), "green": ("NTD84-44-34-02", "58% 28%"), "grey": ("NTD84-88-32-03", "50% 26%"), "mask": ("M-94-04", "50% 26%"),
     "belt": ("NTD84-65-7-02", "50% 30%"), "maskf": ("M-11-05", "50% 24%"), "brown": ("NTD84-88-33-03", "50% 26%"),
     "redbox": ("NTD84-44-36-03", BOX), "greenbox": ("NTD84-44-34-01", BOX), "florbox": ("NTD84-65-11-01", BOX), "winebox": ("NTD84-65-38-01", BOX), "orbox": ("NTD84-65-35-01", BOX),
     "bluebox": ("NTD84-88-9-01", BOX), "leobox": ("NTD84-65-21-01", BOX), "yelbox": ("NTD84-65-7-01", BOX), "mintbox": ("NTD84-65-2-01", BOX),
     "hearts": ("M-96-06", "40% 62%"), "rose": ("M-24-04", "40% 62%"), "birds": ("M-31-04", "40% 62%")}
def src(k): return PL + F[k][0] + ".webp"
def is_box(k): return F[k][1] == BOX
SILK = (.27, .43, .73, .64)          # where the silk lies in a box packshot: the lid and its logo stay outside the crop
def crop(k, w, h, region=SILK):
    x0, y0, x1, y1 = region; S = max(w / (x1 - x0), h / (y1 - y0)); l = min(0, max(w - S, w / 2 - S * (x0 + x1) / 2)); t = min(0, max(h - S, h / 2 - S * (y0 + y1) / 2))
    return f'<img src="{src(k)}" alt="" style="position:absolute;left:{int(l)}px;top:{int(t)}px;width:{int(S)}px;height:{int(S)}px;max-width:none;object-fit:fill">'

CSS = """
* { box-sizing: border-box; } body { margin: 0; background: #555; font-family: 'Onest', Arial, sans-serif; -webkit-font-smoothing: antialiased; }
.ad { width: 1920px; position: relative; overflow: hidden; margin: 20px auto; color: #F3EADB; } .ad > * { position: absolute; margin: 0; } .ad p { margin: 0; }
.ad::after { content: ""; position: absolute; inset: 0; z-index: 90; pointer-events: none; opacity: .18; mix-blend-mode: soft-light; background-image: GRAIN; }
.big { font-family: 'Montserrat', sans-serif; font-weight: 400; line-height: 1.08; letter-spacing: -.01em; color: #F2B705; text-wrap: balance; }
.sub { font-family: 'Montserrat', sans-serif; font-weight: 400; color: #E6DCC8; line-height: 1.2; letter-spacing: -.01em; text-wrap: balance; }
.pp .big { font-family: 'EB Garamond', serif; font-weight: 500; font-style: italic; color: #141110; line-height: 1.02; } .pp .sub { color: #4B423B; }
.more { display: inline-flex; align-items: center; gap: .45em; font-family: 'Onest', sans-serif; font-weight: 600; letter-spacing: .02em; border: 3.5px solid #FBF5EA; border-radius: 999px; color: #FBF5EA; white-space: nowrap; background: rgba(251,245,234,.1); }
.pp .more { background: #141110; border-color: #141110; color: #F3EADB; }
.more::after { content: "→"; font-weight: 400; }
.ph { overflow: hidden; background: #0C241D; z-index: 3; } .ph.w { background: #fff; } .ph img { width: 100%; height: 100%; object-fit: cover; display: block; }
.ci { display: flex; align-items: center; justify-content: center; border-radius: 50%; background: #F2B705; color: #141110; box-shadow: 0 16px 30px -12px rgba(0,0,0,.6); font-family: 'Onest', 'Montserrat', sans-serif; font-weight: 700; letter-spacing: -.07em; line-height: 1; white-space: nowrap; z-index: 6; }
.ball { border-radius: 50%; overflow: hidden; border-style: solid; border-color: #D9A521; background: #fff; box-shadow: 0 30px 50px -22px rgba(0,0,0,.6); z-index: 4; } .ball img { width: 100%; height: 100%; object-fit: cover; display: block; }
.yr { font-family: 'Montserrat', sans-serif; font-weight: 800; line-height: .86; letter-spacing: -.045em; color: transparent; -webkit-background-clip: text; background-clip: text; background-repeat: no-repeat; white-space: nowrap; z-index: 4; }
.num { font-family: 'Montserrat', sans-serif; font-weight: 300; line-height: .9; letter-spacing: -.04em; color: #F2B705; white-space: nowrap; }
.deco { z-index: 2; }
""".replace("GRAIN", GRAIN)

def star(x, y, s, col): return f'<path d="M{x},{y - s} Q{x},{y} {x + s},{y} Q{x},{y} {x},{y + s} Q{x},{y} {x - s},{y} Q{x},{y} {x},{y - s}Z" fill="{col}"/>'
def deco(seed, H, zones, n=12, snow=60, k=1.0, paper=False):
    r = random.Random(seed); out = ""; gold = (GOLD, "#C2861A") if paper else (YEL, YEL, GOLD); white = "#B8A98F" if paper else CREAM
    for i in range(n):
        x0, y0, x1, y1 = zones[i % len(zones)]; s = round(r.choice([8, 10, 12, 16, 20, 26]) * k)
        out += star(round(r.uniform(x0 + s, x1 - s)), round(r.uniform(y0 + s, y1 - s)), s, r.choice(gold))
    for i in range(snow):
        x0, y0, x1, y1 = zones[i % len(zones)]; out += f'<circle cx="{round(r.uniform(x0, x1))}" cy="{round(r.uniform(y0, y1))}" r="{round(r.uniform(2, 4.6) * k, 1)}" fill="{white}" opacity="{round(r.uniform(.35, .8), 2)}"/>'
    return f'<svg class="deco" style="left:0;top:0" width="1920" height="{H}" viewBox="0 0 1920 {H}">{out}</svg>'
def circle(x, y, d, f, text=None): return f'<p class="ci" style="left:{int(x)}px;top:{int(y)}px;width:{int(d)}px;height:{int(d)}px;font-size:{int(d * .34)}px">{text or "−%d%%" % pct(f)}</p>'
def ph(k, x, y, w, h, pos=None, white=False, whole=False):
    inner = crop(k, w, h) if is_box(k) and not whole else f'<img src="{src(k)}" alt="" style="object-position:{pos or F[k][1]}">'
    return f'<div class="ph{" w" if white or is_box(k) else ""}" style="left:{int(x)}px;top:{int(y)}px;width:{int(w)}px;height:{int(h)}px">{inner}</div>'

class Fr:          # the frame: sizes of the words and the box the pictures live in
    def __init__(s, kind):
        s.kind = kind; s.mob = kind == "mobile"; s.H = 768 if s.mob else 576
        s.bs, s.ss, s.ms = (112, 54, 46) if s.mob else ((98, 42, 28) if kind == "inner" else (86, 38, 28))
        s.left, s.width = (100, 800) if s.mob else (110, 780)
        s.box = (960, 100, 1830, 668) if s.mob else (920, 70, 1860, 506)          # x0, y0, x1, y1
        s.d = 150 if s.mob else 104
        s.zones = [(60, 26, 900, 104), (60, 676, 900, 748)] if s.mob else [(60, 20, 880, 84), (60, 506, 880, 560)]
        s.k = 1.3 if s.mob else 1
def lock(fr, big, small, more, paper=False, bs=None):
    btn = "" if fr.kind == "inner" else f'<p style="margin-top:{36 if fr.mob else 30}px"><span class="more" style="font-size:{fr.ms}px;padding:{int(fr.ms * .55)}px {int(fr.ms * 1.15)}px">{more}</span></p>'
    return (f'<div class="{"pp" if paper else ""}" style="left:{fr.left}px;width:{fr.width}px;top:0;height:{fr.H}px;display:flex;flex-direction:column;justify-content:center;z-index:5">'
            f'<p class="big" style="font-size:{bs or fr.bs}px">{big}</p><p class="sub" style="font-size:{fr.ss}px;margin-top:16px">{small}</p>{btn}</div>')
def bg(c): return f'<div style="inset:0;background:{c}"></div>'

def tall(fr, keys, gap=14):
    """Tall frames in a row, the circle hanging on the foot of each (the layout of ny-home-a)."""
    x0, y0, x1, y1 = fr.box; n = len(keys); w = (x1 - x0 - gap * (n - 1)) // n; h = y1 - y0 - fr.d // 2; out = ""
    for i, k in enumerate(keys):
        x = x0 + i * (w + gap); out += ph(k, x, y0, w, h) + circle(x + (w - fr.d) // 2, y0 + h - fr.d // 2, fr.d, F[k][0])
    return out
def squares(fr, keys, gap=18):
    """Whole boxes: square frames in a row, centred in the box."""
    x0, y0, x1, y1 = fr.box; n = len(keys); s = min((x1 - x0 - gap * (n - 1)) // n, y1 - y0 - fr.d // 2); tw = s * n + gap * (n - 1); sx = x1 - tw; sy = y0 + (y1 - y0 - s - fr.d // 2) // 2; out = ""
    for i, k in enumerate(keys):
        x = sx + i * (s + gap); out += ph(k, x, sy, s, s, "50% 50%", white=True, whole=True) + circle(x + (s - fr.d) // 2, sy + s - fr.d // 2, fr.d, F[k][0])
    return out, (sx, sy, s, tw)

def ball(k, cx, b, d):
    ty = b - d; dd = d * .36; cw = d * .13; inner = crop(k, d, d, (.25, .38, .75, .69)) if is_box(k) else f'<img src="{src(k)}" alt="" style="object-position:{F[k][1]}">'
    return (f'<div style="left:{int(cx) - 1}px;top:0;width:3px;height:{int(ty - cw * .9)}px;background:{GOLD};z-index:3"></div>'
            f'<div style="left:{int(cx - cw * .32)}px;top:{int(ty - cw * 1.25)}px;width:{int(cw * .64)}px;height:{int(cw * .64)}px;border-radius:50%;border:{max(3, int(cw * .12))}px solid {GOLD};z-index:3"></div>'
            f'<div style="left:{int(cx - cw / 2)}px;top:{int(ty - cw * .62)}px;width:{int(cw)}px;height:{int(cw * .8)}px;border-radius:{int(cw * .2)}px;background:linear-gradient(90deg,#B8861B,#F2C94C 45%,#D9A521 70%,#A87816);z-index:5"></div>'
            f'<div class="ball" style="left:{int(cx - d / 2)}px;top:{int(ty)}px;width:{int(d)}px;height:{int(d)}px;border-width:{max(5, int(d * .022))}px">{inner}'
            f'<i style="position:absolute;inset:0;border-radius:50%;background:radial-gradient(circle at 30% 24%,rgba(255,255,255,.5),rgba(255,255,255,0) 34%);box-shadow:inset {-int(d * .05)}px {-int(d * .07)}px {int(d * .16)}px rgba(0,0,0,.28)"></i></div>'
            + circle(cx + d / 2 - dd * .86, b - dd * .92, dd, F[k][0]))
def v_boxes(fr, lang):
    body, _ = squares(fr, ["florbox", "greenbox", "redbox"] if not fr.mob else ["florbox", "greenbox"])
    return bg(GREEN) + deco("b" + fr.kind, fr.H, fr.zones, k=fr.k) + body + lock(fr, GIFTS[lang], GSUB[lang], MORE[lang])
def v_baubles(fr, lang):
    x0, y0, x1, y1 = fr.box; keys = ["redbox", "trench", "greenbox", "mask"] if not fr.mob else ["redbox", "trench"]; n = len(keys); out = ""
    cw = (x1 - x0) / n; D = min(cw - 16, (fr.H - 60) * (.56 if not fr.mob else .68)); fr_b = [.80, .98, .72, .92]
    for i, k in enumerate(keys): out += ball(k, x0 + cw * (i + .5), 30 + (fr.H - 70) * fr_b[i], D * (.9 if i % 2 == 0 else 1))
    return bg(WINE) + deco("c" + fr.kind, fr.H, fr.zones, k=fr.k) + out + lock(fr, TREE[lang], SUB[lang], MORE[lang])
def v_hero(fr, lang):
    px = 820 if not fr.mob else 860; d = 190 if fr.mob else 150
    out = (f'<div class="ph" style="left:{px}px;top:0;width:{1920 - px}px;height:{fr.H}px;-webkit-mask-image:linear-gradient(90deg,transparent,#000 30%);mask-image:linear-gradient(90deg,transparent,#000 30%)"><img src="{src("grey")}" alt="" style="object-position:50% 22%"></div>'
           + circle(1920 - d - 70, fr.H - d - 50, d, F["grey"][0]))
    return bg(GREEN) + deco("d" + fr.kind, fr.H, fr.zones, k=fr.k) + out + lock(fr, NY[lang], SUB[lang], MORE[lang])
def v_paper(fr, lang):
    return bg(PAPER) + deco("e" + fr.kind, fr.H, fr.zones, snow=0, k=fr.k, paper=True) + tall(fr, ["trench", "green", "grey", "belt"] if not fr.mob else ["trench", "green", "grey"], gap=14 if not fr.mob else 18) + lock(fr, TIME[lang], SETS[lang], MORE[lang], paper=True, bs=int(fr.bs * 1.14))
def v_year(fr, lang):
    x0, y0, x1, y1 = fr.box; ys = int((x1 - x0) / (3.0 if not fr.mob else 2.6)); S = int(max(ys * 2.5 / .36, ys * .9 / .22)); gap = 14
    out = f'<p class="yr" style="left:{x0 - 8}px;top:{y0 - 6}px;font-size:{ys}px;background-image:url({src("florbox")});background-size:{S}px {S}px;background-position:-{int(S * .36)}px -{int(S * .50)}px">2027</p>'
    ty = y0 + int(ys * .88) + 14; keys = ["greenbox", "redbox", "bluebox"]; w = (x1 - x0 - 2 * gap) // 3; h = y1 - ty; d = min(fr.d, int(h * .56))
    for i, k in enumerate(keys):
        x = x0 + i * (w + gap); out += ph(k, x, ty, w, h) + circle(x + w - d - 10, ty + h - d // 2, d, F[k][0])
    return bg(GREEN) + deco("f" + fr.kind, fr.H, fr.zones, k=fr.k) + out + lock(fr, NY[lang], SETS[lang], MORE[lang])
def v_masks(fr, lang):
    x0, y0, x1, y1 = fr.box; gap = 16; h = y1 - y0 - fr.d // 2
    if fr.mob:          # the mobile slot is shown some 390 px wide: one worn frame and one packshot, large circles only
        w = (x1 - x0 - gap) // 2; out = ph("mask", x0, y0, w, h) + circle(x0 + (w - fr.d) // 2, y0 + h - fr.d // 2, fr.d, F["mask"][0]) + ph("hearts", x0 + w + gap, y0, w, h, "50% 62%", white=True) + circle(x0 + w + gap + (w - fr.d) // 2, y0 + h - fr.d // 2, fr.d, F["hearts"][0])
    else:
        wt = int(h * .72); s = (h - gap) // 2; tw = wt + gap + s * 2 + gap; sx = x1 - tw; dd = int(s * .42)
        out = ph("mask", sx, y0, wt, h) + circle(sx + (wt - fr.d) // 2, y0 + h - fr.d // 2, fr.d, F["mask"][0])
        for i, k in enumerate(["hearts", "rose", "birds", "maskf"]):
            cx = sx + wt + gap + (i % 2) * (s + gap); cy = y0 + (i // 2) * (s + gap); out += ph(k, cx, cy, s, s, white=k != "maskf") + circle(cx + 8, cy + 8, dd, F[k][0])          # the circle in the upper left corner: off the lid's logo (upper right) and off the mask (below)
    return bg(GREEN) + deco("g" + fr.kind, fr.H, fr.zones, k=fr.k) + out + lock(fr, MASKS[lang], MSUB[lang], MORE[lang])
def v_mosaic(fr, lang):
    x0, y0, x1, y1 = fr.box; gap = 16; h = y1 - y0 - fr.d // 2
    if fr.mob:
        w = (x1 - x0 - gap) // 2; out = ph("green", x0, y0, w, h) + circle(x0 + (w - fr.d) // 2, y0 + h - fr.d // 2, fr.d, F["green"][0])          # the worn green set, then two other prints one under the other
        hh = (h - gap) // 2; dd = int(hh * .5)
        for i, k in enumerate(["florbox", "bluebox"]): out += ph(k, x0 + w + gap, y0 + i * (hh + gap), w, hh) + circle(x0 + w + gap + w - dd - 10, y0 + i * (hh + gap) + hh - dd - 10, dd, F[k][0])
    else:
        wt = int(h * .72); s = (h - gap) // 2; sw = int(s * 1.3); tw = wt + gap + sw * 2 + gap; sx = x1 - tw; dd = int(s * .46)
        out = ph("green", sx, y0, wt, h) + circle(sx + (wt - fr.d) // 2, y0 + h - fr.d // 2, fr.d, F["green"][0])
        for i, k in enumerate(["greenbox", "florbox", "bluebox", "leobox"]):
            cx = sx + wt + gap + (i % 2) * (sw + gap); cy = y0 + (i // 2) * (s + gap); out += ph(k, cx, cy, sw, s) + circle(cx + sw - dd - 8, cy + s - dd - 8, dd, F[k][0])
    return bg(GREEN) + deco("h" + fr.kind, fr.H, fr.zones, k=fr.k) + out + lock(fr, PRINT[lang], SETS[lang], MORE[lang])
def v_ribbon(fr, lang):
    body, (sx, sy, s, tw) = squares(fr, ["redbox", "bluebox", "leobox"] if not fr.mob else ["redbox", "bluebox"]); rw = 34 if not fr.mob else 44
    hy = sy + int(s * .86); vx = sx - (70 if not fr.mob else 84)          # the ribbon runs behind the boxes' lower part and down the gap between the words and the boxes: the bow is whole, the lids and circles are free
    gr = "linear-gradient(180deg,#B8861B,#F2C94C 45%,#D9A521 70%,#A87816)"; gr2 = "linear-gradient(90deg,#B8861B,#F2C94C 45%,#D9A521 70%,#A87816)"
    out = f'<div style="left:{vx}px;top:{hy}px;width:{1920 - vx}px;height:{rw}px;background:{gr};z-index:2;box-shadow:0 0 12px rgba(0,0,0,.25)"></div><div style="left:{vx}px;top:0;width:{rw}px;height:{fr.H}px;background:{gr2};z-index:2;box-shadow:0 0 12px rgba(0,0,0,.25)"></div>' + body
    cx, cy, Lb = vx + rw // 2, hy + rw // 2, 86 if not fr.mob else 112
    loop = lambda sg: f'M{cx},{cy} C{cx + sg * Lb * .5},{cy - Lb * 1.15} {cx + sg * Lb * 1.7},{cy - Lb * .75} {cx + sg * Lb * 1.25},{cy - Lb * .02} C{cx + sg * Lb * .9},{cy + Lb * .32} {cx + sg * Lb * .3},{cy + Lb * .12} {cx},{cy}Z'
    tail = lambda sg: f'M{cx},{cy} L{cx + sg * Lb * .62},{cy + Lb * 1.2} L{cx + sg * Lb * .34},{cy + Lb * 1.02} L{cx + sg * Lb * .12},{cy + Lb * 1.3}Z'
    out += (f'<svg style="left:0;top:0;z-index:5" width="1920" height="{fr.H}" viewBox="0 0 1920 {fr.H}"><defs>'
            f'<linearGradient id="ra" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F6D365"/><stop offset=".5" stop-color="#D9A521"/><stop offset="1" stop-color="#A87816"/></linearGradient>'
            f'<linearGradient id="rb" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F6D365"/><stop offset=".5" stop-color="#D9A521"/><stop offset="1" stop-color="#A87816"/></linearGradient>'
            f'<filter id="rs" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#000" flood-opacity=".35"/></filter></defs>'
            f'<g filter="url(#rs)"><path d="{tail(-1)}" fill="url(#rb)"/><path d="{tail(1)}" fill="url(#ra)"/><path d="{loop(-1)}" fill="url(#rb)"/><path d="{loop(1)}" fill="url(#ra)"/><ellipse cx="{cx}" cy="{cy}" rx="{int(Lb * .2)}" ry="{int(Lb * .24)}" fill="#F2C94C"/></g></svg>')
    fr.width = min(fr.width, vx - fr.left - 150)          # the words end well before the ribbon
    return bg(WINE) + deco("j" + fr.kind, fr.H, [(z[0], z[1], min(z[2], vx - 150), z[3]) for z in fr.zones], k=fr.k) + out + lock(fr, BOXED[lang], SETS[lang], MORE[lang])
def v_giant(fr, lang):
    ns = 250 if fr.mob else 210; sm = int(ns * .38)
    sp = lambda t: f'<span style="font-size:{sm}px;letter-spacing:-.02em;font-weight:300">{t}</span>'
    num = {"": sp("до") + "−15%", "ru": sp("до") + "−15%", "en": sp("up to") + "15%" + sp("off")}[lang]
    btn = "" if fr.kind == "inner" else f'<p style="margin-top:{30 if fr.mob else 24}px"><span class="more" style="font-size:{fr.ms}px;padding:{int(fr.ms * .55)}px {int(fr.ms * 1.15)}px">{MORE[lang]}</span></p>'
    lk = (f'<div style="left:{fr.left}px;width:{fr.width + 40}px;top:0;height:{fr.H}px;display:flex;flex-direction:column;justify-content:center;z-index:5">'
          f'<p class="sub" style="font-size:{fr.ss}px">{GSUB[lang]}</p><p class="num" style="font-size:{ns}px;margin-top:10px;display:flex;align-items:baseline;gap:{int(ns * .04)}px">{num}</p>{btn}</div>')
    return bg(GREEN) + deco("k" + fr.kind, fr.H, [fr.zones[0]], n=6, snow=30, k=fr.k) + tall(fr, ["green", "belt", "grey", "brown"] if not fr.mob else ["green", "grey", "brown"], gap=14 if not fr.mob else 18) + lk

# nine new versions; with ny-home-a (on the page since 07.12) that makes ten. Dropped after the first round: the wine field with the
# same frames and words as a.
VARIANTS = {"b": v_boxes, "c": v_baubles, "d": v_hero, "e": v_paper, "f": v_year, "g": v_masks, "h": v_mosaic, "j": v_ribbon, "k": v_giant}
ads = []
for var, fn in VARIANTS.items():
    for lang in LANGS:
        for kind in ("desktop", "mobile", "inner"):
            fr = Fr(kind)
            ads.append(f'\n<section class="ad" id="ny-home-{var}{"-" + lang if lang else ""}-{kind}" style="height:{fr.H}px">{fn(fr, lang)}\n</section>')

if "finish" in sys.argv:
    out = HERE / "out-home2"; fin = out / "final"; fin.mkdir(parents=True, exist_ok=True)
    for var in VARIANTS:
        for lang in LANGS:
            stem = f'ny-home-{var}{"-" + lang if lang else ""}'
            for kind, name, wpx in (("desktop", "desktop-line1-3840x1152", 3840), ("mobile", "mobile-line1-3840x1536", 3840), ("inner", "inner-2880x864", 2880)):
                subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "88", "--resampleWidth", str(wpx), str(out / f"{stem}-{kind}.jpg"), "--out", str(fin / f"{stem}-{name}.jpg")], check=True, capture_output=True)
    import shutil
    for f in (HERE / "out-home" / "final").glob("ny-home-a*.jpg"): shutil.copy2(f, fin / f.name)          # the version on the page since 07.12 joins the set: one folder for the gallery page /home-ny
    print("final →", fin, len(list(fin.glob("*.jpg"))), "files")
else:
    (HERE / "home2.html").write_text(f"""<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><title>Obiimy · New Year · wide banners, versions b–k</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,500;1,500&family=Montserrat:wght@300;400;500;800&family=Onest:wght@400;500;600;700&display=swap">
<style>{CSS}</style></head><body>""" + "".join(ads) + "\n</body></html>", encoding="utf-8")
    print(len(ads), "wide frames → home2.html")
