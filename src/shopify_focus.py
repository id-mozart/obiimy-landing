"""Where to crop a square photo on the model in the product gallery (29.12.2026, the UX expert: Summer Field's profile lost the tip of
her nose when the photo filled its 4 : 5 frame from the middle).

  python3 src/shopify_focus.py          → writes the product metafield obiimy.media_focus (json: {media id: horizontal position, %})
  python3 src/shopify_focus.py --dry    → only the report (data/shopify-theme/focus.json)

Only square photos are cropped sideways (a 4 : 5 frame keeps 80 % of the width; obiimy-shop.js, galleryMats → obi-photo). Each
active product's square photos go through the macOS Vision framework (src/vision/people.swift, the union of the faces); the
position keeps the faces inside the 80 % window, centred where it can. Photos without a face, or whose face sits in the middle
anyway (45–55 %), are left out and crop from the middle. The theme reads the metafield into data-obi-focus on the media wrapper
(sections/main-product.liquid, shop_build.py → gallery_20261229) and the script sets it as object-position. Run again after new photos.
"""
import concurrent.futures as cf, json, os, pathlib, subprocess, sys, tempfile, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shopify")); import shop
CACHE = pathlib.Path(tempfile.gettempdir()) / "obiimy-hover"; OUT = ROOT / "data" / "shopify-theme" / "focus.json"
WINDOW = 0.8          # a 4 : 5 frame over a square photo

def G(q, v=None):
    r = shop.gql(q, v or {}); return r.get("data", r)

def products():
    out, cur = [], None
    while True:
        r = G("""query($c:String){products(first:100, after:$c, query:"status:active"){pageInfo{hasNextPage endCursor} nodes{id handle
            media(first:40){nodes{id ... on MediaImage{image{url width height}}}} metafield(namespace:"obiimy", key:"media_focus"){id value}}}}""", {"c": cur})["products"]
        out += r["nodes"]
        if not r["pageInfo"]["hasNextPage"]: return out
        cur = r["pageInfo"]["endCursor"]

def main(dry):
    P = products(); img, sq = CACHE / "img", CACHE / "square"
    img.mkdir(parents=True, exist_ok=True); sq.mkdir(parents=True, exist_ok=True)
    square = {}
    for p in P:
        for m in p["media"]["nodes"]:
            i = m.get("image")
            if i and i.get("width") and 0.9 <= i["width"] / i["height"] <= 1.1: square[m["id"].split("/")[-1]] = (p["handle"], i["url"], i["width"] / i["height"])
    def get(mid):
        f = img / (mid + ".jpg"); u = square[mid][1]
        if not f.exists(): urllib.request.urlretrieve(u + ("&" if "?" in u else "?") + "width=360", f)
        link = sq / f.name
        if not link.exists(): os.symlink(f, link)
    with cf.ThreadPoolExecutor(12) as ex: list(ex.map(get, square))
    exe, src = CACHE / "people", ROOT / "src/vision/people.swift"
    if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime: subprocess.run(["swiftc", "-O", str(src), "-o", str(exe)], check=True)
    focus = {}
    for l in subprocess.run([str(exe), str(sq)], capture_output=True, text=True, check=True).stdout.splitlines():
        r = json.loads(l); mid = r["f"][:-4]
        if mid not in square or "fbox" not in r: continue
        x0, _, x1, _ = r["fbox"]; v = min(1, WINDOW / square[mid][2])
        if v >= 1: continue
        pad = (x1 - x0) * 0.15; x0, x1 = max(0, x0 - pad), min(1, x1 + pad)
        left = min(max((x0 + x1) / 2 - v / 2, 0), 1 - v)
        if x1 - x0 <= v: left = min(max(left, x1 - v), x0)          # the whole face inside the window when it fits
        pos = round(left / (1 - v) * 100)
        if not 45 <= pos <= 55: focus[mid] = pos
    by = {}
    for mid, pos in focus.items(): by.setdefault(square[mid][0], {})[mid] = pos
    sets, dels, report = [], [], {}
    for p in P:
        want = by.get(p["handle"]); have = (p["metafield"] or {}).get("value")
        if want: report[p["handle"]] = want
        if want and (not have or json.loads(have) != want): sets.append({"ownerId": p["id"], "namespace": "obiimy", "key": "media_focus", "type": "json", "value": json.dumps(want)})
        if not want and p["metafield"]: dels.append({"ownerId": p["id"], "namespace": "obiimy", "key": "media_focus"})
    json.dump(report, open(OUT, "w"), indent=1)
    print(f"{len(P)} active products, {len(square)} square photos, {len(focus)} with a face off the middle in {len(by)} products; to write {len(sets)}, to delete {len(dels)}")
    if dry: return
    for i in range(0, len(sets), 25):
        r = G("""mutation($m:[MetafieldsSetInput!]!){metafieldsSet(metafields:$m){userErrors{field message}}}""", {"m": sets[i:i + 25]})["metafieldsSet"]
        if r["userErrors"]: print(r["userErrors"])
    if dels:
        r = G("""mutation($m:[MetafieldIdentifierInput!]!){metafieldsDelete(metafields:$m){userErrors{field message}}}""", {"m": dels})["metafieldsDelete"]
        if r["userErrors"]: print(r["userErrors"])
    print("written", len(sets), "deleted", len(dels))

if __name__ == "__main__":
    main("--dry" in sys.argv)
