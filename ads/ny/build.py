"""New Year 2027 — creatives for the page obiimy.world/new-year/ (06.12.2026, the client: «нужны новые новогодние креативы и баннер
для новогодней страницы»). The layouts are those of the final Black Friday series (ads/bf/build_final.py: frames with a discount circle
on the foot, the outlined button, no captions); the look is the season's — a deep fir-green or wine field, the brand yellow headline
«Новий рік в OBIIMY», thin gold sparkles and snow drawn in SVG (nothing photographic is generated).
Goods and discounts: ads/ny/live-discounts.json — what the marketing service showed for the page on 06.12.2026 (154 goods: gift sets
−15 %, sleep masks −10 %). Photos: the goods' own galleries on obiimy.world, photo/ny/<article>-NN.webp (1600 px squares).
  cd ads/ny && python3 build.py                 → ny.html        (FORMAT=story|feed|square → ny-<format>.html)
  cd ads && ADS=ny/ny.html OUT=ny/out node render.mjs            (and FORMAT=… OUT=ny/out-<format>)"""
import json, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "bf"))
from common import *
HERE = pathlib.Path(__file__).parent          # after the import: common exports its own HERE
LIVE = json.load(open(HERE / "live-discounts.json", encoding="utf-8"))
PL = "../../photo/ny/"
NBSP = " "
GREEN, WINE = "#12352B", "#4A1420"
def pct(a): return int(LIVE[a]["disc"])

ONE = SQ or FORMAT == "story"          # the square and the story (its safe zones eat 590 px) have room for one line only
BIG = f"Новий рік в{NBSP}OBIIMY" if ONE else f"Новий рік<br>в{NBSP}OBIIMY"
SMALL = f"Шовкові подарунки зі{NBSP}знижками до{NBSP}15%"          # «до»: 86 of the page's 154 goods are discounted, sets −15, masks −10
CTA, HDR = "Обрати подарунок", "Шовкові набори та маски"          # the header names the goods: the circle on a worn scarf is the discount of its gift set
GIFTS = ((f"Подарунки до{NBSP}−15%" if ONE else f"Подарунки<br>до{NBSP}−15%"), f"Новий рік в{NBSP}OBIIMY: шовкові набори")
MASKS = ((f"Маски для сну −10%" if ONE else f"Маски для сну<br>−10%"), f"Новий рік в{NBSP}OBIIMY: шовкові подарунки", "Шовкові маски для сну")          # all ten sleep masks of the page are −10
EXTRA = """
.big.yel { color: #F2B705; }
.sub { font-family: 'Montserrat', sans-serif; font-weight: 400; color: #E6DCC8; line-height: 1.2; letter-spacing: -.01em; }
.ci { display: flex; align-items: center; justify-content: center; border-radius: 50%; background: #F2B705; color: #141110; box-shadow: 0 16px 30px -12px rgba(0,0,0,.6); font-family: 'Onest', 'Montserrat', sans-serif; font-weight: 700; letter-spacing: -.07em; line-height: 1; white-space: nowrap; font-variant-numeric: tabular-nums; z-index: 6; }
.more { display: inline-flex; align-items: center; gap: .45em; font-family: 'Onest', sans-serif; font-weight: 600; letter-spacing: .02em; border: 3.5px solid #FBF5EA; border-radius: 999px; color: #FBF5EA; white-space: nowrap; background: rgba(251,245,234,.1); }
.more.fill { background: #F2B705; border-color: #F2B705; color: #141110; }
.more::after { content: "→"; font-weight: 400; }
.tile { overflow: hidden; background: #0C241D; z-index: 3; } .tile img { width: 100%; height: 100%; object-fit: cover; display: block; }
.tile.box { background: #fff; } .tile.box.fit img { object-fit: contain; }
.deco { z-index: 2; pointer-events: none; }
"""
# frame = (file in photo/ny, focus for a tall slice, focus for the hero, is it a packshot of the box)
F = {
 "red":     ("NTD84-65-36-01", "46% 30%", "50% 30%", 0),   # the set «…» — the red scarf with white flowers over the white blazer, the autumn street
 "redbox":  ("NTD84-44-36-03", "50% 76%", "50% 76%", 1),   # the same set in the yellow box
 "wine":    ("NTD84-65-38-03", "52% 30%", "50% 30%", 0),   # the burgundy scarf over the brown coat, the street
 "winebox": ("NTD84-65-38-01", "50% 76%", "50% 76%", 1),
 "orange":  ("NTD84-65-35-03", "56% 30%", "55% 30%", 0),   # the orange scarf over the black shirt
 "orbox":   ("NTD84-65-35-01", "50% 76%", "50% 76%", 1),
 "trench":  ("NTD84-88-5-01",  "56% 30%", "55% 30%", 0),   # the cream-and-blue scarf on the trench
 "green":   ("NTD84-44-34-02", "58% 30%", "55% 35%", 0),   # the green scarf, the grey coat, the street
 "greenbox":("NTD84-44-34-01", "50% 76%", "50% 76%", 1),
 "belt":    ("NTD84-65-7-02",  "50% 35%", "50% 35%", 0),   # the yellow twilly as a belt on the brown blazer
 "blue":    ("NTD84-65-8-01",  "56% 35%", "55% 35%", 0),   # the blue blazer, the yellow-blue scarf
 "white":   ("NTD84-65-4-01",  "48% 35%", "50% 35%", 0),   # the white blazer, the blue scarf at the waist
 "grey":    ("NTD84-88-32-03", "50% 30%", "50% 30%", 0),   # the grey coat, the polka-dot scarf flying
 "cream":   ("NTD84-88-18-01", "50% 35%", "50% 35%", 0),   # the cream suit, the lilac scarf as a belt
 "florbox": ("NTD84-65-11-01", "50% 76%", "50% 76%", 1),   # the red floral set in the box
 "mintbox": ("NTD84-44-2-02",  "50% 76%", "50% 76%", 1),
 "mask":    ("M-94-03",        "46% 28%", "50% 30%", 0),   # the sleep mask pushed up, the silk pyjamas
 "mask2":   ("M-94-04",        "50% 28%", "50% 30%", 0),   # the sleep mask on, the smile
 "hearts":  ("M-96-06",        "50% 88%", "50% 88%", 1),   # the red heart mask with its yellow box
 "maskbox": ("M-11-04",        "50% 88%", "50% 88%", 1),   # the floral mask with its box
 "pinkbox": ("M-24-04",        "50% 88%", "50% 88%", 1),
 "sleepset":("NM-11-03",       "50% 88%", "50% 88%", 1),   # the sleep set: the mask and the scrunchie
}
def art(k): return F[k][0].rsplit("-", 1)[0]
LID = ("hearts", "maskbox", "pinkbox", "sleepset")

def star(x, y, s, col="#F2B705", op=1.0):
    return f'<path d="M{x},{y - s} Q{x},{y} {x + s},{y} Q{x},{y} {x},{y + s} Q{x},{y} {x - s},{y} Q{x},{y} {x},{y - s}Z" fill="{col}" opacity="{op}"/>'

def deco(seed, zones, n=12, snow=60):
    """Gold four-point sparkles (two tones) and snow scattered inside `zones` — rectangles (x0, y0, x1, y1) of free field, chosen
    so that nothing touches the words (the reviewers: a sparkle sat on the headline's «к»)."""
    r = random.Random(seed); out = ""
    for i in range(n):
        x0, y0, x1, y1 = zones[i % len(zones)]; s = round(r.choice([10, 12, 14, 18, 22, 30]) * K)
        out += star(round(r.uniform(x0 + s, x1 - s)), round(r.uniform(y0 + s, y1 - s)), s, col=r.choice(["#F2B705", "#F2B705", "#D9A521"]))
    for i in range(snow):
        x0, y0, x1, y1 = zones[i % len(zones)]
        out += f'<circle cx="{round(r.uniform(x0, x1))}" cy="{round(r.uniform(y0, y1))}" r="{round(r.uniform(2, 5.5) * K, 1)}" fill="#F3EADB" opacity="{round(r.uniform(.35, .8), 2)}"/>'
    return f'<svg class="deco" style="left:0;top:0" width="1080" height="{H}" viewBox="0 0 1080 {H}">{out}</svg>'

def circle(x, y, d, k):
    return f'<p class="ci" style="left:{x}px;top:{y}px;width:{d}px;height:{d}px;font-size:{int(d * .34)}px">−{pct(art(k))}%</p>'

BS = 100 if SQ else (88 if ONE else 128)          # the headline's size before the format's scale
LH = 196 if SQ else (220 if ONE else int(400 * K))          # the lock-up's height: one line and the sub-line, or two lines and the sub-line
def lockup(top, words=None, width=952):
    big, small = (words or (BIG, SMALL))[:2]
    return (f'<div style="left:64px;width:{width}px;top:{top}px;z-index:5">'
            f'<p class="big yel" style="font-size:{int(BS * K)}px;white-space:nowrap">{big}</p>'
            f'<p class="sub" style="font-size:{int((48 if SQ else 44) * K)}px;margin-top:{int(16 * K)}px">{small}</p></div>')

def ctabar(fill=False):
    return (f'<div style="left:64px;right:64px;bottom:{BOTB}px;height:{BAR}px;display:flex;align-items:center;justify-content:space-between;z-index:6">'
            f'<span class="more{" fill" if fill else ""}" style="font-size:{int(38 * K)}px;padding:{int(22 * K)}px {int(44 * K)}px">{CTA}</span>'
            f'<span class="hdr" style="font-size:{int(26 * K)}px;color:{CREAM};letter-spacing:.1em;text-transform:none">obiimy.world</span></div>')

def tile(k, x, y, w, h, d, hero=False, up=None):
    f, pos, hpos, box = F[k]; ins = int(12 * K); up = int(10 * K) if up is None else up
    cls = (" box" + ("" if w >= h * .7 else " fit")) if box else ""          # a packshot is cropped to its middle unless the tile is a tall slice
    cy = y + ins if k in LID else y + h - d - ins - up          # a mask packshot: the mask lies at the foot, so the circle goes up onto the lid
    return (f'<div class="tile{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><img src="{PL}{f}.webp" alt="" style="object-position:{hpos if hero else pos}"></div>'
            + circle(x + w - d - ins, cy, d, k))

def tiles(keys, left, right, top, bottom, cols=None, gap=None):
    n = len(keys); cols = cols or n; rows = (n + cols - 1) // cols; gap = gap or int(16 * K)
    w = (right - left - gap * (cols - 1)) // cols; h = (bottom - top - gap * (rows - 1)) // rows
    d = min(int(168 * K), int(min(w, h) * (.42 if rows == 1 else .34)))          # the circle never takes more than two fifths of the tile's short side, a third in a grid
    return "".join(tile(k, left + (i % cols) * (w + gap), top + (i // cols) * (h + gap), w, h, d) for i, k in enumerate(keys))

SHORT = SQ or FORMAT == "feed"
TOP = Y0 + int(10 * K)                    # the lock-up's top in the layouts with the words above
BODY = TOP + LH + int(30 * K)             # the frames start here
def free_zone(top, words=None):
    """The free field to the right of the headline's shortest line (line widths are estimated); nothing if no line leaves room."""
    big = (words or (BIG, SMALL))[0]; size = BS * K; best = None
    for i, l in enumerate(big.split("<br>")):
        x0 = 64 + int(len(re.sub(r"&\w+;", " ", l)) * .66 * size) + int(70 * K)
        if x0 < 880 and (best is None or x0 < best[0]): best = (x0, top + int(i * size * 1.06) + int(10 * K), 1040, top + int((i + 1) * size * 1.06) - int(10 * K))
    return [best] if best else []
def sparkle(id, top, words):
    z = free_zone(top, words)
    if not z and FORMAT == "story": return deco(id, [(64, H - BOTB + 40, 1016, H - 90)], n=9, snow=40)          # one-line headline, no room beside it: the free strip under the button
    return deco(id, z, n=6, snow=22) if z else ""
def hdr(words): return header(True, words[2] if words and len(words) > 2 else HDR)
def base(id, field, words): return f'<div style="inset:0;background:{field}"></div>' + sparkle(id, TOP, words) + hdr(words) + lockup(TOP, words)

def many(id, keys, note, cols=None, field=GREEN, words=None, fill=False):
    """The words above, the frames in a row or a grid, the bar below."""
    ad(id, base(id, field, words) + tiles(keys, 64, 1016, BODY, Y1 - int(16 * K), cols=cols) + ctabar(fill), note)

def mosaic(id, keys, note, field=GREEN, words=None, fill=False):
    """One large frame and two small ones: beside it in the short formats, under it in the tall ones (no tall slices for the boxes)."""
    if not SHORT: return stack(id, keys, note, field, words, fill, big_hero=True)
    left, right, top, bottom = 64, 1016, BODY, Y1 - int(16 * K)
    gap = int(16 * K); bw = int((right - left - gap) * .62); sw = right - left - gap - bw; sh = (bottom - top - gap) // 2
    out = tile(keys[0], left, top, bw, bottom - top, int(190 * K), hero=True)
    for i, k in enumerate(keys[1:3]): out += tile(k, left + bw + gap, top + i * (sh + gap), sw, sh, int(120 * K))
    ad(id, base(id, field, words) + out + ctabar(fill), note)

def stack(id, keys, note, field=GREEN, words=None, fill=False, big_hero=False):
    """One large frame across the top, two side by side under it (in the short formats — the mosaic)."""
    if SHORT: return mosaic(id, keys, note, field, words, fill)
    left, right, top, bottom = 64, 1016, BODY, Y1 - int(16 * K); gap = int(16 * K)
    bh = int((bottom - top - gap) * .6); sw = (right - left - gap) // 2; sh = bottom - top - gap - bh
    out = tile(keys[0], left, top, right - left, bh, int(190 * K), hero=big_hero) + tile(keys[1], left, top + bh + gap, sw, sh, int(140 * K)) + tile(keys[2], left + sw + gap, top + bh + gap, sw, sh, int(140 * K))
    ad(id, base(id, field, words) + out + ctabar(fill), note)

def hero(id, key, note, field=GREEN, words=None, fill=False):
    """One frame from the top edge down to the words, melting into the field just above them; one circle by the words."""
    f, _, pos, _b = F[key]; d = int(240 * K); rgb = _rgb(field)
    if SQ or FORMAT == "feed": pos = pos.split()[0] + " 8%"          # the short formats crop the square photo from below: keep the head
    lt = Y1 - LH - int(20 * K)
    body = f'''
  <div style="inset:0;background:{field}"></div>
  <div class="tile" style="left:0;right:0;top:0;height:{lt + int(40 * K)}px;z-index:0;background:{field}"><img src="{PL}{f}.webp" alt="" style="object-position:{pos}"></div>
  <div style="left:0;right:0;top:0;height:{TOPL + int(240 * K)}px;background:linear-gradient(180deg,rgba(8,20,16,{.6 if FORMAT == "story" else .8}),rgba(8,20,16,{.34 if FORMAT == "story" else .62}) {TOPL + int(70 * K)}px,rgba(8,20,16,0))"></div>
  <div style="left:0;right:0;top:{lt - int(190 * K)}px;height:{int(232 * K)}px;background:linear-gradient(180deg,rgba({rgb},0),rgba({rgb},.9) 72%,{field})"></div>
  {sparkle(id, lt, words)}
  {header(True, '') if FORMAT == 'story' else hdr(words)}
  {circle(1080 - 64 - d, lt - d - int(30 * K), d, key)}
  {lockup(lt, words)}
  {ctabar(fill)}'''
    ad(id, body, note)

# ─── the series ──────────────────────────────────────────────────────────────────────────────────────────────────────────
# after the first round (the art director 7,5, the advertiser 7,5, the brand editor 8,0): no thin slices of four, smaller circles,
# the sparkles away from the words, the frame with other brands' logos (the belt buckle, the earrings) dropped, the calm mask frame,
# neutral backgrounds for the heroes, two more messages for rotation («Подарунки до −15%», «Маски для сну −10%»), duplicates removed
many("ny-01-trio", ["trench", "green", "mask2"], "Three frames: two gift sets worn, the sleep mask")
many("ny-02-grid", ["green", "greenbox", "mask2", "hearts"], "Grid: the green set worn and in its box, the mask worn and the heart mask with its box", cols=2)
hero("ny-03-hero-trench", "trench", "One frame: the trench with the cream-and-blue scarf −15", fill=True)
hero("ny-04-hero-green", "green", "One frame: the green scarf, the grey coat −15", fill=True)
hero("ny-05-hero-mask", "mask2", "One frame: the sleep mask −10, the headline names the masks", words=MASKS, fill=True)
mosaic("ny-06-mosaic-green", ["green", "greenbox", "florbox"], "Mosaic: the green set worn, its box and the red floral box")
mosaic("ny-07-mosaic-wine", ["grey", "winebox", "orbox"], "Mosaic on the wine field: the grey coat with the polka-dot scarf, two boxes", field=WINE)
stack("ny-08-boxes", ["florbox", "greenbox", "redbox"], "Three gift boxes, the headline says the discount", words=GIFTS, fill=True)
if FORMAT != "story": many("ny-09-six", ["trench", "greenbox", "mask2", "hearts", "orbox", "grey"] if not SHORT else ["trench", "greenbox", "mask2", "orbox", "grey", "hearts"], "A wall of six: worn and boxed in turn", cols=3 if SHORT else 2)
hero("ny-10-hero-grey", "grey", "One frame: the grey coat, the polka-dot scarf −15", fill=True)
mosaic("ny-11-masks", ["mask2", "hearts", "pinkbox"], "Sleep masks −10: worn, the red hearts, the pink with its box", words=MASKS, fill=True)
stack("ny-12-wine-boxes", ["winebox", "orbox", "redbox"], "Three gift boxes on the wine field, the discount headline", field=WINE, words=GIFTS, fill=True)

HEAD = f"""<!DOCTYPE html>
<html lang="uk"><head><meta charset="utf-8"><title>Obiimy · New Year</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:wght@500;600&family=Montserrat:wght@300;400;500&family=Onest:wght@400;500;600;700&display=swap">
<style>{CSS}{EXTRA}</style></head><body>"""
name = "ny" + ("" if FORMAT == "plain" else f"-{FORMAT}") + ".html"
(HERE / name).write_text(HEAD + "".join(ads) + "\n</body></html>", encoding="utf-8")
print(len(ads), "New Year banners →", name)
