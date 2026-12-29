"""Etsy reviews on the Shopify store (29.12.2026, the client: «надо перенести все отзывы с Etsy — причём в карточки товара втч»).

The reviews themselves come from the Etsy shop page (Etsy refuses scripted requests, so they are read in a browser — the
built-in browser of the Claude app — and saved as data/etsy/reviews-<date>.json; the extractor is in the README, section
«Shopify: відгуки з Etsy»). This module does the rest:

  python3 src/etsy_reviews.py orders     KeyCRM orders of the ETSY_NEW source (each line keeps the Etsy listing id and SKU)
                                         → data/etsy/keycrm-etsy-orders-<date>.json
  python3 src/etsy_reviews.py map        review → Shopify products (by the order of that buyer, else by the listing) → data/etsy/mapped.json
  python3 src/etsy_reviews.py photos     the buyers' photos → Shopify Files (once each; data/etsy/photos.json keeps the CDN urls)
  python3 src/etsy_reviews.py push       everything into the shop metafield obiimy.etsy_reviews (json), which the theme reads
                                         (sections/obiimy-reviews.liquid, snippets/obiimy-rating.liquid)

A review is tied to a product only when it is known which piece was bought: the buyer's own order of that listing
(first name + listing id, ordered before the review), or a listing that only ever sold one product. Listings that sold
several prints, orders without a SKU and the reviews older than the ETSY_NEW source stay shop reviews (no product).
Scarf rings: Etsy SKUs like «NEW 3 GOLD» say nothing, so the listings are matched to the ring designs by their photo (RING).
"""
import collections, datetime as dt, glob, json, pathlib, re, sys, time, urllib.request, uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "etsy"
sys.path.insert(0, str(ROOT / "shopify")); sys.path.insert(0, str(ROOT / "src"))

SHOP_URL = "https://www.etsy.com/shop/OBIIMYWorld#reviews"
# Etsy listing → Shopify ring family (SKU prefix), matched by the listing photo on 29.12.2026
RING = {"1746460126": "111", "4426787589": "111", "1851032930": "333", "4426790621": "333", "1858078690": "444", "1876136249": "222", "1878085411": "555"}
# photos not shown: a screenshot of a carrier's e-mail (not the piece, someone's correspondence)
SKIP_PHOTOS = {"4922147211-0"}
CYR = str.maketrans("МАВСЕНКОРТХ", "MABCEHKOPTX")
MON = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8, "Sept": 9, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}


def latest(pattern):
    fs = sorted(glob.glob(str(DATA / pattern)))
    if not fs: raise SystemExit(f"no {pattern} in {DATA}")
    return json.load(open(fs[-1]))


# 29.12.2026, the client: the store does not say where the reviews come from («не надо подписывать, что ревью с Etsy»):
# no «Etsy» in what a shopper sees — an anonymous buyer is signed «Customer».
ANON = "Customer"

def G(q, v=None):
    import shop
    r = shop.gql(q, v or {}); return r.get("data", r)


def edate(s):
    d, m, y = re.match(r"(\d+) (\w+), (\d+)", s).groups(); return dt.date(int(y), MON[m], int(d))


def orders():
    import keycrm as K
    out, page = [], 1
    while True:
        d = K.api("GET", "/order", params={"limit": 50, "page": page, "include": "products,buyer", "sort": "id", "filter[source_id]": 10})
        out += [dict(id=o["id"], created=o["created_at"], uuid=o.get("source_uuid"), buyer=(o.get("buyer") or {}).get("full_name"), status=o.get("status_id"),
                     L=[dict(sku=p.get("sku"), lid=p.get("publication_source_uuid"), name=p.get("name"), props=p.get("properties"), q=p.get("quantity")) for p in o["products"]])
                for o in d.get("data", [])]
        if page >= (d.get("last_page") or 1): break
        page += 1; time.sleep(0.5)
    f = DATA / f"keycrm-etsy-orders-{dt.date.today():%Y%m%d}.json"; json.dump(out, open(f, "w"), ensure_ascii=False); print(f, len(out))


def products():
    out, cur = [], None
    while True:
        r = G("""query($c:String){products(first:100, after:$c){pageInfo{hasNextPage endCursor} nodes{id handle title status variants(first:30){nodes{sku}}}}}""", {"c": cur})["products"]
        out += r["nodes"]
        if not r["pageInfo"]["hasNextPage"]: return out
        cur = r["pageInfo"]["endCursor"]


def tokens(raw):
    """Etsy SKUs as typed by hand: «84-26, R-26, RING», «111-2 US», «65-6 DOUBLE SIDED», «SILK:84-11», «М-13», «N13-50-70»."""
    out = []
    for t in re.split(r"[,+;]", (raw or "").upper().translate(CYR)):
        t = re.sub(r"\s*\(.*?\)", "", t.split(":")[-1].strip()); dbl = "DOUBLE" in t
        t = re.sub(r"\s+(US|USA|STOCK.*|DOUBLE SIDED|SALE.*)$", "", t).strip().replace("-50-70", "-50*70")
        if "-" in t and re.fullmatch(r"[A-Z]{0,2}\d*-?\d+(-\d+)*(-D)?", t):
            c = ([t + "-D"] if dbl else []) + [t]
            if re.fullmatch(r"M-\d+-\d+", t): c.append(re.sub(r"-\d+$", "", t))
            out.append(c)
    return out


def do_map():
    R = latest("reviews-*.json"); O = latest("keycrm-etsy-orders-*.json"); P = [p for p in products() if p["status"] == "ACTIVE"]
    sku2 = collections.defaultdict(list)
    for p in P:
        for v in p["variants"]["nodes"]:
            if v["sku"]: sku2[v["sku"].strip().upper()].append(p["handle"])
    def hs_for(raw):
        hs = []
        for c in tokens(raw):
            for x in c:
                if x in sku2: hs += sku2[x]; break
        return hs
    lines = collections.defaultdict(list)
    for o in O:
        for l in o["L"]:
            if l["lid"]: lines[l["lid"]].append((o, l))
    ring = {f: sorted({h for k, hs in sku2.items() if k.startswith(f + "-") for h in hs}) for f in set(RING.values())}
    out, st = [], collections.Counter()
    for r in R:
        rd = edate(r["date"]); lid = r["listing_id"]; cands = lines.get(lid, [])
        fn = r["author"].split()[0].lower() if r["author"] and r["author"] != "Etsy buyer" else None
        own = [(o, l) for o, l in cands if fn and (o["buyer"] or "").lower().split(" ")[0] == fn and dt.date.fromisoformat(o["created"][:10]) <= rd]
        if lid in RING: hs, how = ring[RING[lid]], "ring"
        else:
            hs, how = sorted({h for o, l in own for h in hs_for(l["sku"])}), "order"
            if not hs:
                fam = collections.Counter(h for o, l in cands for h in set(hs_for(l["sku"])))
                base = {h.replace("-копия", "") for h in fam}
                if fam and len(base) == 1: hs, how = sorted(fam), "listing"
                else: hs, how = [], ("several prints" if fam else ("no SKU" if cands else "before ETSY_NEW"))
        st[how] += 1
        out.append(dict(r, rdate=rd.isoformat(), match=how, handles=hs))
    titles = {p["handle"]: p["title"] for p in P}
    json.dump(dict(items=out, titles=titles), open(DATA / "mapped.json", "w"), ensure_ascii=False, indent=1)
    print(dict(st), "| tied to a product:", sum(1 for x in out if x["handles"]), "of", len(out), "| products:", len({h for x in out for h in x["handles"]}))


def upload(path, alt="Photo from a customer review"):
    data = path.read_bytes()
    t = G("""mutation($i:[StagedUploadInput!]!){stagedUploadsCreate(input:$i){stagedTargets{url resourceUrl parameters{name value}} userErrors{message}}}""",
          {"i": [{"resource": "FILE", "filename": path.name, "mimeType": "image/jpeg", "httpMethod": "POST", "fileSize": str(len(data))}]})["stagedUploadsCreate"]["stagedTargets"][0]
    b = "----obi" + uuid.uuid4().hex; body = b""
    for p in t["parameters"]: body += f'--{b}\r\nContent-Disposition: form-data; name="{p["name"]}"\r\n\r\n{p["value"]}\r\n'.encode()
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + data + f"\r\n--{b}--\r\n".encode()
    urllib.request.urlopen(urllib.request.Request(t["url"], data=body, method="POST", headers={"Content-Type": f"multipart/form-data; boundary={b}"}), timeout=120)
    fc = G("""mutation($f:[FileCreateInput!]!){fileCreate(files:$f){files{id} userErrors{message}}}""",
           {"f": [{"originalSource": t["resourceUrl"], "contentType": "IMAGE", "alt": alt, "filename": path.name}]})["fileCreate"]
    if fc["userErrors"]: raise SystemExit(fc)
    fid = fc["files"][0]["id"]
    for _ in range(40):
        n = G("""query($id:ID!){node(id:$id){... on MediaImage{fileStatus image{url}}}}""", {"id": fid})["node"]
        if n["fileStatus"] == "READY" and n["image"]: return n["image"]["url"]
        time.sleep(2)
    raise SystemExit("not ready " + fid)


def photos():
    R = latest("reviews-*.json"); f = DATA / "photos.json"; done = json.load(open(f)) if f.exists() else {}
    (DATA / "photos").mkdir(exist_ok=True)
    for r in R:
        for i, u in enumerate(r["photos"]):
            k = f'{r["id"]}-{i}'
            if k in done or k in SKIP_PHOTOS: continue
            p = DATA / "photos" / f"etsy-review-{k}.jpg"
            if not p.exists(): p.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())
            done[k] = upload(p); print(k, done[k]); json.dump(done, open(f, "w"), indent=1)
    print(len(done), "photos on Shopify")


def short_listing(t):
    t = (t or "").split(",")[0].strip()
    return "" if re.match(r"(cost adjustment|order for)", t, re.I) else t


def push():
    M = json.load(open(DATA / "mapped.json")); ph = json.load(open(DATA / "photos.json")) if (DATA / "photos.json").exists() else {}
    titles = M["titles"]; cards = {}; rows = {}
    # Etsy keeps one review per listing of an order: a buyer of three pieces leaves the same words three times. One card
    # here, with every piece under «Bought:»; the count stays Etsy's (175 reviews on 29.12.2026).
    for r in sorted(M["items"], key=lambda x: (x["rdate"], x["id"]), reverse=True):
        hs = r["handles"]; main = next((h for h in hs if "копия" not in h), hs[0] if hs else None)
        bought = [titles.get(main, ""), f"/products/{main}"] if main else [short_listing(r["listing_title"]), ""]
        if r["match"] == "ring":       # the design is known from the listing photo, the colour is not: no «gold» / «silver» in the label
            bought[0] = re.sub(r"\s+(gold|silver)\b", "", bought[0], flags=re.I).strip()
        key = (r["author"], r["rdate"], r["rating"], r["text"].strip())
        if key in cards:
            c = cards[key]; c["h"] += [h for h in hs if h not in c["h"]]
            if bought[0] and bought not in c["b"]: c["b"].append(bought)
            c["ph"] += [ph[f'{r["id"]}-{i}'] for i in range(len(r["photos"])) if f'{r["id"]}-{i}' in ph]
            if r.get("response") and not c["re"]: c["re"], c["rd"] = reply(r["response"])
            c["k"] += 1; rows[key].append(r); continue
        re_text, re_date = reply(r["response"]) if r.get("response") else ("", ""); rows[key] = [r]
        cards[key] = dict(n=r["author"] if r["author"] and r["author"] != "Etsy buyer" else ANON, d=r["rdate"], r=r["rating"], t=r["text"], h=list(hs), b=[bought] if bought[0] else [], ds=1 if r["match"] == "ring" else 0,
                          ph=[ph[f'{r["id"]}-{i}'] for i in range(len(r["photos"])) if f'{r["id"]}-{i}' in ph], re=re_text, rd=re_date, k=1)
    items = list(cards.values())
    # the home page and the «more reviews» rows (29.12.2026, the experts): five-star reviews that say something and fit a card, of a piece
    # the store sells (with a link), one per buyer and one per piece, signed with a name (not «Etsy buyer»), newest first; a review that
    # compares the price with another brand stays on /pages/reviews only (it makes the pieces read as a copy)
    seen, buyers, picks = set(), set(), []
    for i, x in enumerate(items):
        what = x["b"][0][0] if x["b"] else ""
        ok = (x["r"] == 5 and 60 <= len(x["t"]) <= 200 and x["n"] != ANON and x["b"] and x["b"][0][1]
              and not re.search(r"herm[eè]s|cheaper|cost far less|issue|problem|refund|customs|lost", x["t"], re.I))
        if ok and what not in seen and x["n"].lower() not in buyers:
            picks.append(i); seen.add(what); buyers.add(x["n"].lower())
    for i in picks[:12]: items[i]["pick"] = 1
    n = sum(x["k"] for x in items); avg = round(sum(x["r"] * x["k"] for x in items) / n, 1)
    dist = {str(k): sum(x["k"] for x in items if x["r"] == k) for k in range(5, 0, -1)}
    # per piece, counted as Etsy counts (the experts, 29.12.2026: a card may hold two Etsy reviews of one design — gold and silver):
    # {handle: [reviews, average, 1 when every one is tied by a ring design and the colour is unknown]}
    # An order of two prints gives Etsy reviews that the order ties to both pieces, and which words belong to which piece is not known:
    # such an order counts once per piece (one buyer, one date). Two reviews of one ring design (gold and silver in one order) are two
    # reviews of that design: counted each.
    per, seen = {}, set()
    for r in M["items"]:
        ring = r["match"] == "ring"
        for h in set(r["handles"]):
            if not ring:
                if (h, r["author"], r["rdate"]) in seen: continue
                seen.add((h, r["author"], r["rdate"]))
            x = per.setdefault(h, [0, 0, 1]); x[0] += 1; x[1] += r["rating"]; x[2] &= 1 if ring else 0
    per = {h: [x[0], round(x[1] / x[0], 1), x[2]] for h, x in per.items()}
    value = dict(count=n, cards=len(items), avg=avg, dist=dist, url=SHOP_URL, updated=dt.date.today().isoformat(), per=per, items=items)
    shop_id = G("{shop{id}}")["shop"]["id"]
    s = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    r = G("""mutation($m:[MetafieldsSetInput!]!){metafieldsSet(metafields:$m){metafields{id key} userErrors{field message code}}}""",
          {"m": [{"ownerId": shop_id, "namespace": "obiimy", "key": "etsy_reviews", "type": "json", "value": s}]})["metafieldsSet"]
    print(r["userErrors"] or r["metafields"], "|", n, "reviews in", len(items), "cards,", avg, "avg,", len(s), "chars,", sum(1 for x in items if x["h"]), "cards tied to products,", len(picks[:12]), "picks")


def reply(text):
    first, _, rest = text.partition("\n")
    m = re.search(r"responded on (.+)$", first)
    return (rest.strip(), edate(m.group(1)).isoformat()) if m else (text.strip(), "")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"orders": orders, "map": do_map, "photos": photos, "push": push}.get(cmd, lambda: print(__doc__))()
