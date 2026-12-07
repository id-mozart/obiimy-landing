"""New Year 2027, the second series (07.12.2026, the client: «и ещё много разных креативов новогодних и вариантов баннера, креативов
разных штук 20–30 ещё и баннеров версий штук 10»). Twenty-four more banners for obiimy.world/new-year/ in eight new layouts, so that the
series does not look like one post: baubles (round frames hanging on gold strings), gift tags with the price, «2027» filled with a print,
a ribbon-wrapped box, «Кому?» lists, the light paper field, walls of nine boxes, the giant number.
The rules are those of ads/ny/build.py: photos only from the goods' own galleries (photo/ny), a discount circle is the discount of the
goods in the frame (ads/ny/live-discounts.json), prices are the site's retail ones from the same file, no dates, «до» wherever the
words speak of the whole page (86 of its 154 goods are discounted: 76 by −15 %, the ten sleep masks by −10 %).
  cd ads/ny && python3 build2.py                → ny2.html       (FORMAT=story|feed|square → ny2-<format>.html)
  cd ads && ADS=ny/ny2.html OUT=ny/out2 node render.mjs          (and FORMAT=… OUT=ny/out2-<format>)"""
import json, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "bf"))
from common import *
HERE = pathlib.Path(__file__).parent
LIVE = json.load(open(HERE / "live-discounts.json", encoding="utf-8"))
PL = "../../photo/ny/"; NBSP = " "
GREEN, WINE, PAPERF, GOLD = "#12352B", "#4A1420", "#F3EADB", "#D9A521"
ONE = SQ or FORMAT == "story"; SHORT = SQ or FORMAT == "feed"
def art(f): return f.rsplit("-", 1)[0]
def pct(f): return int(LIVE[art(f)]["disc"])
def money(v): return f"{int(round(v)):,}".replace(",", NBSP)
HDR = "Шовкові набори та маски"; CTA = "Обрати подарунок"
NY = f"Новий рік в{NBSP}OBIIMY"

EXTRA = """
.big.yel { color: #F2B705; } .big.ink { color: #141110; } .big.cream { color: #F3EADB; }
.serif { font-family: 'EB Garamond', serif; font-weight: 500; font-style: italic; letter-spacing: -.01em; line-height: 1.02; }
.sub { font-family: 'Montserrat', sans-serif; font-weight: 400; color: #E6DCC8; line-height: 1.22; letter-spacing: -.01em; }
.pp .sub { color: #4B423B; }
.ci { display: flex; align-items: center; justify-content: center; border-radius: 50%; background: #F2B705; color: #141110; box-shadow: 0 16px 30px -12px rgba(0,0,0,.55); font-family: 'Onest', 'Montserrat', sans-serif; font-weight: 700; letter-spacing: -.07em; line-height: 1; white-space: nowrap; font-variant-numeric: tabular-nums; z-index: 6; }
.more { display: inline-flex; align-items: center; gap: .45em; font-family: 'Onest', sans-serif; font-weight: 600; letter-spacing: .02em; border: 3.5px solid #FBF5EA; border-radius: 999px; color: #FBF5EA; white-space: nowrap; background: rgba(251,245,234,.1); }
.more.fill { background: #F2B705; border-color: #F2B705; color: #141110; } .more.dk { background: #141110; border-color: #141110; color: #F3EADB; }
.more::after { content: "→"; font-weight: 400; }
.tile { overflow: hidden; background: #0C241D; z-index: 3; } .tile img { width: 100%; height: 100%; object-fit: cover; display: block; } .tile.w { background: #fff; }
.deco { z-index: 2; pointer-events: none; }
.ball { border-radius: 50%; overflow: hidden; border-style: solid; border-color: #D9A521; background: #fff; box-shadow: 0 30px 50px -22px rgba(0,0,0,.6); z-index: 4; } .ball img { width: 100%; height: 100%; object-fit: cover; display: block; } .ball { position: absolute; }
.gtag { background: #FBF5EA; color: #141110; border-radius: 14px; box-shadow: 0 26px 46px -18px rgba(0,0,0,.6); z-index: 7; font-family: 'Onest', sans-serif; display: flex; flex-direction: column; justify-content: center; }
.gtag s { color: #4B423B; } .gtag b { font-weight: 700; letter-spacing: -.03em; line-height: 1; white-space: nowrap; }
.yr { font-family: 'Montserrat', sans-serif; font-weight: 800; line-height: .86; letter-spacing: -.045em; color: transparent; -webkit-background-clip: text; background-clip: text; background-repeat: no-repeat; white-space: nowrap; z-index: 4; }
.num { color: #F2B705; }
.row { border-top: 2px solid rgba(243,234,219,.22); z-index: 3; } .lab { font-family: 'Montserrat', sans-serif; font-weight: 400; color: #F3EADB; letter-spacing: -.01em; white-space: nowrap; z-index: 4; }
"""
# frame = (file, focus) — the goods of /new-year/ with a discount; boxes are cropped below the lid's logo
BOX = "50% 76%"
F = {
 "trench": ("NTD84-88-5-01", "56% 22%"), "green": ("NTD84-44-34-02", "58% 26%"), "grey": ("NTD84-88-32-03", "50% 22%"),
 "belt": ("NTD84-65-7-02", "50% 30%"), "mint": ("NTD84-65-2-03", "46% 28%"), "brown": ("NTD84-88-33-03", "50% 26%"),
 "mask": ("M-94-04", "50% 26%"), "maskf": ("M-11-05", "50% 24%"), "maskc": ("M-19-05", "50% 24%"),
 "redbox": ("NTD84-44-36-03", BOX), "greenbox": ("NTD84-44-34-01", BOX), "florbox": ("NTD84-65-11-01", BOX), "winebox": ("NTD84-65-38-01", BOX),
 "orbox": ("NTD84-65-35-01", BOX), "bluebox": ("NTD84-88-9-01", BOX), "leobox": ("NTD84-65-21-01", BOX), "poppybox": ("NTD84-65-15-01", BOX),
 "yelbox": ("NTD84-65-7-01", BOX), "mintbox": ("NTD84-65-2-01", BOX), "pinkbox": ("NTD84-88-18-03", BOX), "skybox": ("NTD84-65-4-02", BOX),
 "dotbox": ("NTD84-88-33-01", BOX), "goldbox": ("NTD84-65-8-03", BOX),
 "hearts": ("M-96-06", "50% 80%"), "blackh": ("M-95-05", "50% 80%"), "birds": ("M-31-04", "50% 80%"), "teal": ("M-27-03", "50% 80%"), "rose": ("M-24-04", "50% 80%"),
 "sleepset": ("NM-11-03", "50% 60%"), "scr3": ("NR-300-08", "50% 45%"), "card": ("GC-01", "50% 40%"), "twbox": ("NT-84-10-01", "50% 55%"), "twhair": ("NT-140-8-03", "50% 25%"),
}
def src(k): return PL + F[k][0] + ".webp"

def star(x, y, s, col="#F2B705"): return f'<path d="M{x},{y - s} Q{x},{y} {x + s},{y} Q{x},{y} {x},{y + s} Q{x},{y} {x - s},{y} Q{x},{y} {x},{y - s}Z" fill="{col}"/>'
def deco(seed, zones, n=8, snow=30, gold=("#F2B705", "#F2B705", "#D9A521"), white="#F3EADB"):
    """Sparkles and snow inside `zones` — rectangles of free field; a zone too small for a sparkle is skipped."""
    zones = [z for z in zones if z[2] - z[0] > 70 * K and z[3] - z[1] > 70 * K]
    if not zones: return ""
    r = random.Random(seed); out = ""
    for i in range(n):
        x0, y0, x1, y1 = zones[i % len(zones)]; s = round(r.choice([10, 12, 14, 18, 22, 28]) * K)
        out += star(round(r.uniform(x0 + s, x1 - s)), round(r.uniform(y0 + s, y1 - s)), s, r.choice(gold))
    for i in range(snow):
        x0, y0, x1, y1 = zones[i % len(zones)]
        out += f'<circle cx="{round(r.uniform(x0, x1))}" cy="{round(r.uniform(y0, y1))}" r="{round(r.uniform(2, 5.5) * K, 1)}" fill="{white}" opacity="{round(r.uniform(.35, .8), 2)}"/>'
    return f'<svg class="deco" style="left:0;top:0" width="1080" height="{H}" viewBox="0 0 1080 {H}">{out}</svg>'
def under(id, paper=False):
    """The story's free strip under the button — decoration only (the interface may cover it); gold alone on the paper field."""
    if FORMAT != "story": return ""
    return deco(id, [(64, H - BOTB + 40, 1016, H - 90)], n=9, snow=0, gold=(GOLD, "#C2861A")) if paper else deco(id, [(64, H - BOTB + 40, 1016, H - 90)], n=9, snow=40)

def circle(x, y, d, f, text=None):
    return f'<p class="ci" style="left:{int(x)}px;top:{int(y)}px;width:{int(d)}px;height:{int(d)}px;font-size:{int(d * .34)}px">{text or "−%d%%" % pct(f)}</p>'
SILK = (.27, .43, .73, .64)          # where the silk lies in a box packshot (fractions of the square photo): the lid and its logo stay outside
def crop(k, w, h, region=SILK):
    """A box packshot zoomed onto its silk, so that no tile shows a cut logo: the photo scaled until the region covers the tile."""
    x0, y0, x1, y1 = region; S = max(w / (x1 - x0), h / (y1 - y0)); l = min(0, max(w - S, w / 2 - S * (x0 + x1) / 2)); t = min(0, max(h - S, h / 2 - S * (y0 + y1) / 2))
    return f'<img src="{src(k)}" alt="" style="position:absolute;left:{int(l)}px;top:{int(t)}px;width:{int(S)}px;height:{int(S)}px;max-width:none;object-fit:fill">'
def is_box(k): return F[k][1] == BOX
def tile(k, x, y, w, h, pos=None, white=False, whole=False):
    """A frame. A box packshot is shown whole only in a square frame asked for it (`whole`); otherwise it is cropped onto its silk."""
    inner = crop(k, w, h) if is_box(k) and not whole else f'<img src="{src(k)}" alt="" style="object-position:{pos or F[k][1]}">'
    return f'<div class="tile{" w" if white or is_box(k) else ""}" style="left:{int(x)}px;top:{int(y)}px;width:{int(w)}px;height:{int(h)}px">{inner}</div>'
def est(big, size, sub_lines=1, sub=44):
    """The height of a lock-up: the headline's lines and the sub-line."""
    return int((big.count("<br>") + 1) * size * 1.08 * K + (16 + sub * 1.22 * sub_lines) * K)
def words(top, big, small, size=120, cls="yel", sub=44, width=952, left=64, serif=False, pp=False):
    return (f'<div class="{"pp" if pp else ""}" style="left:{left}px;width:{width}px;top:{int(top)}px;z-index:5">'
            f'<p class="big {cls}{" serif" if serif else ""}" style="font-size:{int(size * K)}px">{big}</p>'
            + (f'<p class="sub" style="font-size:{int(sub * K)}px;margin-top:{int((30 if serif else 16) * K)}px">{small}</p>' if small else "") + '</div>')
def ctabar(kind="fill", dark=True):
    col = CREAM if dark else "#1B1613"
    return (f'<div style="left:64px;right:64px;bottom:{BOTB}px;height:{BAR}px;display:flex;align-items:center;justify-content:space-between;z-index:6">'
            f'<span class="more {kind}" style="font-size:{int(38 * K)}px;padding:{int(22 * K)}px {int(44 * K)}px">{CTA}</span>'
            f'<span class="hdr" style="font-size:{int(26 * K)}px;color:{col};letter-spacing:.1em;text-transform:none">obiimy.world</span></div>')
def bg(field): return f'<div style="inset:0;background:{field}"></div>'
TOP = Y0 + int(10 * K); BOT = Y1 - int(16 * K)
def one(two, single): return single if ONE else two
BS = 96 if SQ else (88 if ONE else 120)          # the headline's size: one line in the square and the story, two lines elsewhere
PGOLD = {"gold": (GOLD, "#C2861A"), "white": "#C9B48C"}          # sparkles on the paper field: gold only, no grey snow

# ─── 1. baubles ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def ball(k, cx, b, d, rail):
    """A bauble: the string from the rail, a cap with a loop, the round frame with a highlight, the discount on its lower right."""
    ty = b - d; bw = max(5, int(d * .022)); dd = d * .36; cw = d * .13; inner = crop(k, d, d, (.25, .38, .75, .69)) if is_box(k) else f'<img src="{src(k)}" alt="" style="object-position:{F[k][1]}">'
    return (f'<div style="left:{int(cx) - 1}px;top:{rail}px;width:3px;height:{int(ty - rail - cw * .9)}px;background:{GOLD};z-index:3"></div>'
            f'<div style="left:{int(cx - cw * .32)}px;top:{int(ty - cw * 1.25)}px;width:{int(cw * .64)}px;height:{int(cw * .64)}px;border-radius:50%;border:{max(3, int(cw * .12))}px solid {GOLD};z-index:3"></div>'
            f'<div style="left:{int(cx - cw / 2)}px;top:{int(ty - cw * .62)}px;width:{int(cw)}px;height:{int(cw * .8)}px;border-radius:{int(cw * .2)}px;background:linear-gradient(90deg,#B8861B,#F2C94C 45%,#D9A521 70%,#A87816);z-index:5"></div>'
            f'<div class="ball" style="left:{int(cx - d / 2)}px;top:{int(ty)}px;width:{int(d)}px;height:{int(d)}px;border-width:{bw}px">{inner}'
            f'<i style="position:absolute;inset:0;border-radius:50%;background:radial-gradient(circle at 30% 24%,rgba(255,255,255,.5),rgba(255,255,255,0) 34%);box-shadow:inset {-int(d * .05)}px {-int(d * .07)}px {int(d * .16)}px rgba(0,0,0,.28)"></i></div>'
            + circle(cx + d / 2 - dd * .86, b - dd * .92, dd, F[k][0]))
def baubles(id, keys, big, small, note, field=GREEN, hdr=HDR, paper=False):
    """Three baubles on gold strings from a thin rail under the header; the words under them."""
    th = est(big, BS); text_top = BOT - th; rail = Y0 - int(6 * K); avail = text_top - rail - int(34 * K)
    if avail > 760:          # tall: two above, a larger one below between them — its string passes through the gap
        D = min(470, avail * .42); ds = [D * .9, D * .9, D]; bottoms = [rail + avail * .46, rail + avail * .56, rail + avail]; cxs = [64 + ds[0] / 2 + 8, 1016 - ds[1] / 2 - 8, 540]
        z = []
    else:
        D = min(avail * .76, 330); ds = [D * .86, D, D * .8]; bottoms = [rail + avail * .84, rail + avail, rail + avail * .76]
        cxs = [64 + ds[0] / 2 + 6, 64 + ds[0] + 12 + (952 - ds[0] - ds[2] - 24) / 2, 1016 - ds[2] / 2 - 6]; z = []
    out = bg(field) + f'<div style="left:64px;right:64px;top:{rail}px;height:3px;background:{GOLD};z-index:3"></div>'
    for k, cx, d, b in zip(keys, cxs, ds, bottoms): out += ball(k, cx, b, d, rail)
    out += under(id) if not paper else (deco(id, [(64, H - BOTB + 40, 1016, H - 90)], n=9, snow=0, **PGOLD) if FORMAT == "story" else "")
    out += header(not paper, hdr) + words(text_top, big, small, BS, cls="ink" if paper else "yel", pp=paper) + ctabar("dk" if paper else "fill", dark=not paper)
    ad(id, out, note)

# ─── 2. gift tag with the price ─────────────────────────────────────────────────────────────────────────────────────────
def tagged(id, key, big, note, field=GREEN, pos=None, corner="tr", paper=False, hdr=HDR):
    """One product whole in a square frame, a paper gift tag with the old and the new price; the product's kind in words."""
    f = F[key][0]; r = LIVE[art(f)]; small = f"{NY}: знижка {pct(f)}%"
    TS = BS if ONE else 96; th = est(big, TS); tw, tg = int(470 * K), int(250 * K); over = int(tg * .52)
    ph = min(952, BOT - TOP - th - int(40 * K) - over); w = min(952, int(ph * 1.25)) if SHORT else 952; x = 64 + (952 - w) // 2
    y0 = TOP + max(0, (BOT - th - int(30 * K) - over - ph - TOP) // 2)
    tx = x + w - tw - int(14 * K); ty = y0 + ph - tg + over
    out = bg(field) + tile(key, x, y0, w, ph, pos, white=True, whole=True)
    out += (f'<div class="gtag" style="left:{tx}px;top:{ty}px;width:{tw}px;height:{tg}px;padding:0 {int(30 * K)}px 0 {int(78 * K)}px;transform:rotate(-4deg)">'
            f'<i style="position:absolute;left:{int(24 * K)}px;top:{int(24 * K)}px;width:{int(26 * K)}px;height:{int(26 * K)}px;border-radius:50%;background:{field};box-shadow:inset 0 0 0 {max(2, int(3 * K))}px {GOLD}"></i>'
            f'<s style="font-size:{int(50 * K)}px;color:#4B423B;text-decoration-thickness:{max(2, int(2.5 * K))}px">{money(r["full"])}{NBSP}грн</s><b style="font-size:{int(76 * K)}px;margin-top:{int(4 * K)}px">{money(r["now"])}{NBSP}грн</b></div>')
    d = int(150 * K); out += circle(x + (w - d - int(18 * K) if corner == "tr" else int(18 * K)), y0 + int(18 * K), d, f)
    out += under(id, paper) + header(not paper, hdr) + words(BOT - th, big, small, TS, cls="ink" if paper else "yel", pp=paper) + ctabar("dk" if paper else "fill", dark=not paper)
    ad(id, out, note)

# ─── 3. «2027» filled with a print ──────────────────────────────────────────────────────────────────────────────────────
def year(id, key, strip, note, field=GREEN):
    """The year set across the frame and filled with one unbroken piece of a set's silk; three sets under it."""
    big, small = NY, f"Шовкові подарунки зі{NBSP}знижками до{NBSP}15%"; ws = 84 if not SQ else 76
    ys = int(min(952 / 2.46, (BOT - TOP) * .40)); th = est(big, ws)
    S = int(max(ys * 2.5 / .36, ys * .9 / .22))          # the scarf alone (some 36 % × 22 % of the photo) covers all four digits
    out = bg(field) + f'<p class="yr" style="left:56px;top:{TOP - int(10 * K)}px;font-size:{ys}px;background-image:url({src(key)});background-size:{S}px {S}px;background-position:-{int(S * .36)}px -{int(S * .50)}px">2027</p>'
    wt = TOP + int(ys * .86); out += words(wt, big, small, ws)
    ty = wt + th + int(26 * K); n = len(strip); gap = int(14 * K)
    for i, k in enumerate(strip):
        if SHORT or ONE: w = (952 - gap * (n - 1)) // n; h = BOT - ty; x, y = 64 + i * (w + gap), ty
        else: w = 952; h = (BOT - ty - gap * (n - 1)) // n; x, y = 64, ty + i * (h + gap)
        d = min(int(150 * K), int(min(w, h) * .46)); out += tile(k, x, y, w, h) + circle(x + w - d - int(12 * K), y + h - d - int(12 * K), d, F[k][0])
    ad(id, out + under(id) + header(True, HDR) + ctabar("fill"), note)

# ─── 4. the ribbon ───────────────────────────────────────────────────────────────────────────────────────────────────────
def ribbon(id, key, big, small, note, field=GREEN):
    """The gift box as a present: a gold ribbon along its right and lower sides, a soft bow at the crossing — away from the lid's logo."""
    th = est(big, BS); s = min(952, BOT - TOP - th - int(40 * K)); x = (1080 - s) // 2; y0 = TOP + max(0, (BOT - th - int(30 * K) - s - TOP) // 2)
    rw = int(48 * K); vx = x + int(s * .88); hy = y0 + int(s * (.74 if SHORT or ONE else .84)); gid = "g" + id[-3:].replace("-", "")
    gr = "linear-gradient(90deg,#B8861B,#F2C94C 45%,#D9A521 70%,#A87816)"; gr2 = "linear-gradient(180deg,#B8861B,#F2C94C 45%,#D9A521 70%,#A87816)"
    out = bg(field) + tile(key, x, y0, s, s, "50% 50%", white=True, whole=True)
    out += f'<div style="left:{vx}px;top:{y0}px;width:{rw}px;height:{s}px;background:{gr};z-index:4;box-shadow:0 0 16px rgba(0,0,0,.3)"></div><div style="left:{x}px;top:{hy}px;width:{s}px;height:{rw}px;background:{gr2};z-index:4;box-shadow:0 0 16px rgba(0,0,0,.3)"></div>'
    cx, cy, Lb = vx + rw // 2, hy + rw // 2, int((110 if SHORT or ONE else 150) * K)
    loop = lambda sg: f'M{cx},{cy} C{cx + sg * Lb * .5},{cy - Lb * 1.15} {cx + sg * Lb * 1.7},{cy - Lb * .75} {cx + sg * Lb * 1.25},{cy - Lb * .02} C{cx + sg * Lb * .9},{cy + Lb * .32} {cx + sg * Lb * .3},{cy + Lb * .12} {cx},{cy}Z'
    tail = lambda sg: f'M{cx},{cy} L{cx + sg * Lb * .62},{cy + Lb * 1.2} L{cx + sg * Lb * .34},{cy + Lb * 1.02} L{cx + sg * Lb * .12},{cy + Lb * 1.3}Z'
    out += (f'<svg style="left:0;top:0;z-index:5" width="1080" height="{H}" viewBox="0 0 1080 {H}"><defs>'
            f'<linearGradient id="{gid}a" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F6D365"/><stop offset=".5" stop-color="#D9A521"/><stop offset="1" stop-color="#A87816"/></linearGradient>'
            f'<linearGradient id="{gid}b" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F6D365"/><stop offset=".5" stop-color="#D9A521"/><stop offset="1" stop-color="#A87816"/></linearGradient>'
            f'<filter id="{gid}s" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="{int(8 * K)}" stdDeviation="{int(9 * K)}" flood-color="#000" flood-opacity=".35"/></filter></defs>'
            f'<g filter="url(#{gid}s)"><path d="{tail(-1)}" fill="url(#{gid}b)"/><path d="{tail(1)}" fill="url(#{gid}a)"/><path d="{loop(-1)}" fill="url(#{gid}b)"/><path d="{loop(1)}" fill="url(#{gid}a)"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{int(Lb * .2)}" ry="{int(Lb * .24)}" fill="#F2C94C"/></g></svg>')
    d = int(200 * K); out += circle(x + s - d - int(16 * K), y0 + int(16 * K), d, F[key][0])
    ad(id, out + under(id) + header(True, HDR) + words(BOT - th, big, small, BS) + ctabar("fill"), note)

# ─── 5. «Кому?» ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def forwhom(id, rows, big, note, field=GREEN, paper=False):
    """A list: a frame, a word (for whom), the discount of the goods in the frame."""
    FS = BS if ONE else 100; th = est(big, FS, 0); ty = TOP + th + int(10 * K); n = len(rows); rh = (BOT - ty) // n; line = "rgba(20,17,16,.2)" if paper else "rgba(243,234,219,.22)"
    out = bg(field) + words(TOP, big, None, FS, cls="ink" if paper else "yel")
    for i, (k, lab) in enumerate(rows):
        y = ty + i * rh; t = rh - int(18 * K); d = int(t * .66)
        out += f'<div class="row" style="left:64px;right:64px;top:{y}px;height:0;border-color:{line}"></div>' + tile(k, 64, y + int(9 * K), int(t * 1.25), t)
        out += f'<p class="lab" style="left:{64 + int(t * 1.25) + int(40 * K)}px;top:{y + int(9 * K)}px;height:{t}px;display:flex;align-items:center;font-size:{int(min(74 * K, t * .42))}px;{"color:#141110" if paper else ""}">{lab}</p>'
        out += circle(1016 - d, y + int(9 * K) + (t - d) // 2, d, F[k][0])
    ad(id, out + under(id, paper) + header(not paper, HDR) + ctabar("dk" if paper else "fill", dark=not paper), note)

# ─── 6. the paper field ─────────────────────────────────────────────────────────────────────────────────────────────────
def paper(id, key, big, small, note, pos=None, hdr=HDR):
    """The light version: the photo from the top edge melting into warm paper, an ink serif headline, the dark button."""
    size = 124 if not ONE else 96; th = est(big, size) + int(14 * K); lt = BOT - th; f = F[key][0]; d = int(230 * K); pos = pos or F[key][1]
    if SHORT: pos = pos.split()[0] + " 8%"
    out = bg(PAPERF) + f'<div class="tile" style="left:0;right:0;top:0;height:{lt + int(30 * K)}px;z-index:0;background:{PAPERF}"><img src="{src(key)}" alt="" style="object-position:{pos};transform:scale(1.26);transform-origin:{pos}"></div>'
    out += f'<div style="left:0;right:0;top:0;height:{TOPL + int(170 * K)}px;background:linear-gradient(180deg,rgba(243,234,219,.62),rgba(243,234,219,.3) {TOPL + int(64 * K)}px,rgba(243,234,219,0))"></div>'
    out += f'<div style="left:0;right:0;top:{lt - int(200 * K)}px;height:{int(240 * K)}px;background:linear-gradient(180deg,rgba(243,234,219,0),rgba(243,234,219,.92) 72%,{PAPERF})"></div>'
    out += (deco(id, [(64, H - BOTB + 40, 1016, H - 90)], n=9, snow=0, **PGOLD) if FORMAT == "story" else "")
    out += header(False, "" if FORMAT == "story" else hdr) + circle(1016 - d, lt - d - int(30 * K), d, f) + words(lt, big, small, size, cls="ink", serif=True, pp=True) + ctabar("dk", dark=False)
    ad(id, out, note)

# ─── 7. the wall of nine ─────────────────────────────────────────────────────────────────────────────────────────────────
def wall(id, keys, big, small, note, field=GREEN):
    """Nine prints, silk by silk; the discount stands in the words (each of the nine is discounted by the same percent)."""
    assert len({pct(F[k][0]) for k in keys}) == 1
    th = est(big, BS); ty = TOP + th + int(26 * K); gap = int(12 * K); w = (952 - 2 * gap) // 3; h = (BOT - ty - 2 * gap) // 3
    out = bg(field) + words(TOP, big, small, BS)
    for i, k in enumerate(keys): out += tile(k, 64 + (i % 3) * (w + gap), ty + (i // 3) * (h + gap), w, h)
    ad(id, out + under(id) + header(True, HDR) + ctabar("fill"), note)

# ─── 8. the giant number ─────────────────────────────────────────────────────────────────────────────────────────────────
def giant(id, keys, note, field=GREEN):
    """The number is the hero: «до» a third of its height, close to it; the frames in a row under it."""
    ns = int((250 if SQ else 290) * K); kick = int(40 * K)
    out = bg(field) + f'<p class="sub" style="left:64px;top:{TOP}px;font-size:{kick}px;z-index:5">{NY}: шовкові подарунки</p>'
    ny_ = TOP + int(kick * 1.5)
    out += (f'<p class="num" style="left:60px;top:{ny_}px;font-size:{ns}px;z-index:5;display:flex;align-items:baseline;gap:{int(ns * .03)}px">'
            f'<span style="font-size:{int(ns * .38)}px;letter-spacing:-.02em;font-weight:300">до</span>−15%</p>')
    ty = ny_ + int(ns * .98) + int(20 * K); n = len(keys); gap = int(14 * K); w = (952 - gap * (n - 1)) // n; h = BOT - ty; d = min(int(150 * K), int(min(w, h) * .4))
    for i, k in enumerate(keys):
        x = 64 + i * (w + gap); out += tile(k, x, ty, w, h, white=k in ("hearts", "birds", "teal", "rose", "blackh")) + circle(x + w - d - int(12 * K), ty + h - d - int(12 * K), d, F[k][0])
    ad(id, out + under(id) + header(True, HDR) + ctabar("fill"), note)

# ─── the series ──────────────────────────────────────────────────────────────────────────────────────────────────────────
# after the first round on this series (the advertiser 8,5, the art director 8,0): boxes never show a cut logo (cropped onto the silk
# or whole in a square frame), baubles got volume and no longer hide each other's strings, the ribbon and its bow moved off the lid,
# «2027» is one unbroken piece of silk, the old price on the tag is larger, the wall's discount went into the words, «до» grew;
# dropped: the wine «2027», the card, the third ribbon, the second wall; two more layouts moved to the paper field
SM = f"Шовкові подарунки зі{NBSP}знижками до{NBSP}15%"; SETS = f"Подарункові набори зі{NBSP}знижками до{NBSP}15%"
baubles("nyb-01-baubles-boxes", ["redbox", "greenbox", "florbox"], one(f"Шовк<br>під ялинку", "Шовк під ялинку"), SETS, "Baubles: the silk of three gift sets, «Шовк під ялинку»")
baubles("nyb-02-baubles-worn", ["trench", "green", "grey"], one(f"Новий рік<br>в{NBSP}OBIIMY", NY), SM, "Baubles: three sets worn", field=WINE)
baubles("nyb-03-baubles-masks", ["hearts", "rose", "mask"], one("Солодких снів<br>у новому році", "Солодких снів"), f"{NY}: маски для сну −10%", "Baubles: sleep masks −10", hdr="Шовкові маски для сну")
baubles("nyb-04-baubles-paper", ["bluebox", "leobox", "mintbox"], one("Подарунки<br>до −15%", "Подарунки до −15%"), f"{NY}: шовкові набори", "Baubles on the paper field: three prints", field=PAPERF, paper=True)
tagged("nyb-05-tag-set", "florbox", one("Твіллі й хустка<br>в одній коробці", "Твіллі + хустка"), "Tag: the set «Впевненість» 65 — 5 270 instead of 6 200", pos="50% 50%")
tagged("nyb-06-tag-twilly", "twbox", one("Твіллі й резинка<br>в одній коробці", "Твіллі + резинка"), "Tag: twilly and scrunchie «Маків цвіт» — 1 870 instead of 2 200", field=WINE, pos="50% 50%", corner="tl")
tagged("nyb-07-tag-mask", "hearts", one("Шовкова маска<br>для сну", "Маска для сну"), "Tag on the paper field: the heart mask — 2 430 instead of 2 700", pos="50% 50%", corner="tl", field=PAPERF, paper=True, hdr="Шовкові маски для сну")
tagged("nyb-08-tag-sleepset", "sleepset", one("Набір для сну:<br>маска й резинка", "Набір для сну"), "Tag: the sleep set — 2 788 instead of 3 280", field=WINE, pos="50% 50%", corner="tl")
tagged("nyb-09-tag-scrunchies", "scr3", one("Три шовкові<br>резинки", "Три резинки"), "Tag: three scrunchies — 1 530 instead of 1 800", pos="50% 50%", corner="tl")
year("nyb-11-year-green", "florbox", ["florbox", "greenbox", "redbox"], "«2027» filled with the red floral silk")
ribbon("nyb-13-ribbon-red", "redbox", one("Подарунок<br>у коробці", "Уже в коробці"), SETS, "Ribbon: the red set")
ribbon("nyb-14-ribbon-blue", "bluebox", one("Подарунок<br>готовий", "Подарунок готовий"), SETS, "Ribbon: the blue-and-yellow set, the wine field", field=WINE)
forwhom("nyb-16-forwhom-worn", [("trench", "Мамі"), ("grey", "Сестрі"), ("green", "Подрузі"), ("belt", "Собі")], one("Кому подарувати<br>шовк?", "Кому подарувати?"), "For whom: four frames worn")
forwhom("nyb-17-forwhom-paper", [("florbox", "Мамі"), ("bluebox", "Сестрі"), ("leobox", "Подрузі"), ("greenbox", "Собі")], one("Кому подарувати<br>шовк?", "Кому подарувати?"), "For whom on the paper field: four prints", field=PAPERF, paper=True)
paper("nyb-18-paper-trench", "trench", one("Шовк<br>під ялинку", "Шовк під ялинку"), SETS, "Paper: the trench")
paper("nyb-19-paper-mask", "mask", one("Солодких снів<br>у новому році", "Солодких снів"), f"{NY}: маски для сну −10%", "Paper: the sleep mask", hdr="Шовкові маски для сну")
paper("nyb-20-paper-grey", "grey", one("Час дарувати<br>шовк", "Час дарувати шовк"), SETS, "Paper: the grey coat")
wall("nyb-21-wall-green", ["florbox", "greenbox", "bluebox", "leobox", "redbox", "winebox", "poppybox", "orbox", "dotbox"], one("Оберіть<br>свій принт", "Оберіть свій принт"), f"Твіллі й{NBSP}хустка в{NBSP}коробці: знижка 15%", "Wall: nine prints, the discount in the words")
giant("nyb-23-giant-green", ["trench", "grey", "mask"], "Giant number: two sets worn, the mask")
giant("nyb-24-giant-wine", ["green", "belt", "brown"], "Giant number on the wine field: three sets worn", field=WINE)

HEAD = f"""<!DOCTYPE html>
<html lang="uk"><head><meta charset="utf-8"><title>Obiimy · New Year · the second series</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,500;0,600;1,500&family=Montserrat:wght@300;400;500;800&family=Onest:wght@400;500;600;700&display=swap">
<style>{CSS}{EXTRA}</style></head><body>"""
name = "ny2" + ("" if FORMAT == "plain" else f"-{FORMAT}") + ".html"
(HERE / name).write_text(HEAD + "".join(ads) + "\n</body></html>", encoding="utf-8")
print(len(ads), "New Year banners, series 2 →", name)
