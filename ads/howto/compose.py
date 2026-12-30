"""«Six ways to wear it» cards for the Shopify product gallery (29.12.2026, the client: «для наших товаров надо сгенерировать вот
такие же карточки и показывать в карточках товаров», after dar Grana's card). Our own drawings: icons.py holds the prompts, gen.py
draws them with an image model on Venice (nano-banana-3, key in ~/.config/obiimy/venice.env), this file lays the card out
(1600 × 2000, the store's type: Playfair Display + Assistant) and render.mjs renders it with Chrome:
    python3 gen.py ic/jobs.json   # only to draw icons again
    python3 compose.py && node render.mjs $PWD sq17 sq22 sq26 sq35 sq39 tw33 tw39 tw55 ps17
The cards go to Shopify Files as obiimy-howto-<key>.jpg (same name, replaced); snippets/obiimy-howto-slide.liquid shows them.
The cards name no material: the Obiimy Light twillies are not silk."""
import os, json
from PIL import Image, ImageOps, ImageFilter
H = os.path.dirname(os.path.abspath(__file__))
def clean(name):
    # ic/ holds the model's raw drawings (not in git: gen.py + icons.py draw them again); icons/ the cleaned ones kept in git
    if not os.path.exists(f"{H}/ic/{name}.png"):
        return f"icons/{name}.png"
    os.makedirs(f"{H}/icons", exist_ok=True)
    im = ImageOps.grayscale(Image.open(f"{H}/ic/{name}.png"))
    lo, hi = 30, 232
    im = im.point(lambda v: 0 if v <= lo else (255 if v >= hi else round((v - lo) * 255 / (hi - lo))))
    # heavier lines (the art director, round 4: about 3 px read light grey beside the photos)
    im = im.filter(ImageFilter.MinFilter(3))
    box = im.point(lambda v: 255 if v < 200 else 0).getbbox()
    im = im.crop(box); pad = 12
    out = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad), 255); out.paste(im, (pad, pad))
    out.point(lambda v: 26 + round(v * 229 / 255)).save(f"{H}/icons/{name}.png", optimize=True)   # ink #1a1a1a, grey PNG (small in git)
    return f"icons/{name}.png"
S17 = [("neck_side", "Neckerchief"), ("bag_knot", "Bag handle"), ("wrist", "Wrist"), ("ponytail_bow", "Ponytail"), ("bun_wrap", "Bun wrap"), ("ps_puff", "Pocket square")]
S26 = [("bandana", "Bandana"), ("neck_knot", "Neck knot"), ("hair_wrap", "Hair wrap"), ("bun_wrap", "Bun wrap"), ("big_bow", "Side bow"), ("bag_bow", "Bag bow")]
# 35–39″: «Top» in place of «Side bow» (30.12.2026, the client: «Я б тут як топ зробила б»); ic/top.png is ic/top-6.png
S35 = [("headscarf_chin", "Headscarf"), ("headscarf_nape", "Nape knot"), ("shoulders", "Shoulders"), ("cowl", "Cowl"), ("top", "Top"), ("belt", "Belt")]
T33 = [("tw_bag", "Bag handle"), ("tw_ponytail", "Ponytail"), ("tw_wrist", "Bracelet"), ("tw_neck", "Neck bow"), ("tw_headband", "Headband"), ("tw_hat", "Hat band")]
T55 = [("tw_bag", "Bag handle"), ("tw_longneck", "Long tie"), ("tw_belt", "Belt"), ("tw_braid", "Braid"), ("tw_ponytail", "Ponytail"), ("tw_hat", "Hat band")]
P17 = [("ps_flat", "Flat fold"), ("ps_point", "One point"), ("ps_puff", "Puff"), ("ps_crown", "Three points"), ("neck_side", "Neckerchief"), ("bag_knot", "Bag handle")]
CARDS = {
 "sq17": (S17, "17″ × 17″ scarf"), "sq22": (S26, "22″ × 22″ scarf"), "sq26": (S26, "26″ × 26″ scarf"),
 "sq35": (S35, "35″ × 35″ scarf"), "sq39": (S35, "39″ × 39″ scarf"),
 "tw33": (T33, "33″ × 2″ twilly"), "tw39": (T33, "39″ × 2″ twilly"), "tw55": (T55, "55″ × 2″ twilly"),
 "ps17": (P17, "17″ × 17″ pocket square"),
}
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400&family=Assistant:wght@400;500&display=block');
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1600px;height:2000px;background:#fff}
.card{width:1600px;height:2000px;padding:0 40px;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#1a1a1a}
h1{font:400 124px/1.05 'Playfair Display',serif;letter-spacing:0;text-align:center}
.sub{margin-top:30px;font:600 46px/1 'Assistant',sans-serif;letter-spacing:.16em;text-transform:uppercase;color:#3a3a3a}
.rule{width:64px;height:1px;background:#1a1a1a;margin:50px 0 46px;opacity:.5}
.grid{display:grid;grid-template-columns:repeat(3,500px);column-gap:10px;row-gap:56px}
figure{display:flex;flex-direction:column;align-items:center}
.ic{width:500px;height:500px;display:flex;align-items:center;justify-content:center}
.ic img{max-width:490px;max-height:490px;object-fit:contain}
figcaption{margin-top:12px;font:600 54px/1.1 'Assistant',sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#1a1a1a;text-align:center}
.logo{position:absolute;left:50%;transform:translateX(-50%);bottom:104px;width:300px;height:auto}
.card{padding-bottom:110px}
"""
SQ = """
html,body{width:1600px;height:1600px}
.card{height:1600px;padding:0 40px}
h1{font-size:120px}
.sub{margin-top:30px}
.rule{margin:36px 0 34px}
.grid{row-gap:36px}
.ic{height:390px}
.ic img{max-width:400px;max-height:390px}
.logo{bottom:58px;width:250px}
.card{padding-bottom:96px}
"""
# a small OBIIMY logo at the foot of every card (30.12.2026, the client: «давай везде на картинках как использовать разместим небольшое лого обиймы»): the yellow one, as in the store header
LOGO = os.environ.get("HOWTO_LOGO", os.path.normpath(os.path.join(H, "..", "..", "brand", "logo-yellow.svg")))
def html(key, square=False):
    extra = SQ if square else ""
    items, sub = CARDS[key]
    figs = "".join(f'<figure><div class="ic"><img src="{H}/{clean(n)}"></div><figcaption>{c}</figcaption></figure>' for n, c in items)
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{extra}</style></head><body><div class="card"><h1>Six ways to wear it</h1><div class="sub">{sub}</div><div class="rule"></div><div class="grid">{figs}</div></div><img class="logo" src="{LOGO}" alt=""></body></html>'
if __name__ == "__main__":
    os.makedirs(f"{H}/cards", exist_ok=True)
    for k in CARDS:
        open(f"{H}/cards/{k}.html", "w").write(html(k))
        open(f"{H}/cards/{k}-sq.html", "w").write(html(k, square=True))
    print(list(CARDS))
