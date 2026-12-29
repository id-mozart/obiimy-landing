"""The photo of the piece worn on hover, in every product grid of the Shopify store (29.12.2026, the client: «везде в
товарах сделать так, чтобы при ховере было изображение товара на модели»).

  python3 src/shopify_hover.py          → chooses, writes the product metafield obiimy.hover_media (number: the media id)
  python3 src/shopify_hover.py --dry    → only the report (data/shopify-theme/hover.json)

Each active product's own photos are checked by the macOS Vision framework (src/vision/people.swift: people, faces,
the «people» label). The hover photo is the first photo after the main one that shows a person; when the second photo
already does, or no photo does, nothing is written and the card keeps its second photo (snippets/card-product.liquid,
snippets/obiimy-hover-media.liquid). Where the main photo is itself worn and a flat one exists, obiimy.card_media names the flat
photo for the grid and the worn main photo becomes the hover (NO_SWAP: checked by eye). A metafield that no longer fits (the photo was removed, or became the second) is deleted.
Thresholds checked by eye on 29.12.2026 (contact sheets of every group): faces > 0, or «people» ≥ 0.2, or a body box
≥ 60 % of the frame, or ≥ 15 % with «people» ≥ 0.1 — a scarf knotted round a ring on a stand scored 0.55 / 0.02 and stays out.
"""
import concurrent.futures as cf, json, os, pathlib, subprocess, sys, tempfile, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shopify")); import shop
CACHE = pathlib.Path(tempfile.gettempdir()) / "obiimy-hover"
# 29.12.2026, the experts: where the main photo is itself worn, the grid shows a flat photo of the piece first and the worn one on
# hover (metafield obiimy.card_media). Checked by eye: here the first «flat» photo is a worn detail or a size drawing — no swap.
NO_SWAP = {"silk-pocket-square-falling-in-love-17-x17", "shirt-with-authors-print-poppy-flower", "silk-scarf-summer-field-26-x26-double-sided-print", "italian-silk-sleep-mask-morning-coffee"}; OUT = ROOT / "data" / "shopify-theme" / "hover.json"

def G(q, v=None):
    r = shop.gql(q, v or {}); return r.get("data", r)

def products():
    out, cur = [], None
    while True:
        r = G("""query($c:String){products(first:100, after:$c, query:"status:active"){pageInfo{hasNextPage endCursor} nodes{id handle
            media(first:40){nodes{id mediaContentType ... on MediaImage{image{url}}}} metafield(namespace:"obiimy", key:"hover_media"){id value} card:metafield(namespace:"obiimy", key:"card_media"){id value}}}}""", {"c": cur})["products"]
        out += r["nodes"]
        if not r["pageInfo"]["hasNextPage"]: return out
        cur = r["pageInfo"]["endCursor"]

def main(dry):
    P = products(); (CACHE / "img").mkdir(parents=True, exist_ok=True)
    jobs = [(CACHE / "img" / (m["id"].split("/")[-1] + ".jpg"), m["image"]["url"]) for p in P for m in p["media"]["nodes"] if m.get("image")]
    def get(j):
        f, u = j
        if not f.exists(): urllib.request.urlretrieve(u + ("&" if "?" in u else "?") + "width=360", f)
    with cf.ThreadPoolExecutor(12) as ex: list(ex.map(get, jobs))
    exe = CACHE / "people"
    src = ROOT / "src/vision/people.swift"
    if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime: subprocess.run(["swiftc", "-O", str(src), "-o", str(exe)], check=True)
    V = {}
    for l in subprocess.run([str(exe), str(CACHE / "img")], capture_output=True, text=True, check=True).stdout.splitlines():
        r = json.loads(l)
        if "err" not in r: V[r["f"][:-4]] = r
    def worn(mid):
        r = V.get(mid)
        if not r: return False
        pl = r["labels"].get("people", 0)
        return r["faces"] > 0 or pl >= 0.2 or r["hmax"] >= 0.6 or (r["hmax"] >= 0.15 and pl >= 0.1)
    report, sets, dels = {}, [], []
    for p in P:
        ids = [m["id"].split("/")[-1] for m in p["media"]["nodes"] if m.get("image")]
        main, hover = (ids[0] if ids else None), None
        flat = next((i for i in ids if not worn(i)), None)
        if len(ids) > 1 and worn(ids[0]) and flat and p["handle"] not in NO_SWAP:
            main, hover = flat, ids[0]          # the main photo is worn: the grid shows the piece itself and the worn photo on hover
        elif len(ids) > 1:
            hover = next((i for i in ids[1:] if worn(i)), None) or ids[1]
        want_main = main if main and main != (ids[0] if ids else None) else None
        want_hover = hover if hover and len(ids) > 1 and hover != ids[1] else None
        report[p["handle"]] = dict(photos=len(ids), worn=[i for i in ids if worn(i)], main=main, hover=hover, set=bool(want_hover), swap=bool(want_main))
        for key, want, mf in (("hover_media", want_hover, p["metafield"]), ("card_media", want_main, p["card"])):
            if want and want != (mf or {}).get("value"): sets.append({"ownerId": p["id"], "namespace": "obiimy", "key": key, "type": "number_integer", "value": want})
            if not want and mf: dels.append({"ownerId": p["id"], "namespace": "obiimy", "key": key})
    json.dump(report, open(OUT, "w"), indent=1)
    n = len(P); none = sum(1 for x in report.values() if x["photos"] > 1 and x["hover"] not in x["worn"]); one = sum(1 for x in report.values() if x["photos"] < 2)
    print(f"{n} active products: main photo swapped for the flat one {sum(1 for x in report.values() if x['swap'])}; hover set {sum(1 for x in report.values() if x['set'])}, second photo already worn "
          f"{sum(1 for x in report.values() if not x['set'] and not x['swap'] and x['photos'] > 1 and x['hover'] in x['worn'])}, no worn photo {none}, one photo {one}; "
          f"to write {len(sets)}, to delete {len(dels)}")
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
