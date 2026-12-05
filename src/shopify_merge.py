#!/usr/bin/env python3
"""Sizes as variants of one Shopify product — the way Horoshop shows modifications (one card in the catalogue, the size is chosen inside).

Horoshop keeps the sizes of one print as rows with a common `parent_article`; in Shopify they were separate products. For a group this
script keeps one product (the «keeper»: the one tagged `main-variant`, else the Horoshop parent), gives it the other sizes as variants
(SKU, price, compare-at, stock and photos move over), archives the other products and redirects their addresses to the keeper. A product that already holds several
sizes is the keeper, and a size that appeared later as a product of its own joins it.
Nothing is deleted: the archived products stay in the admin, a full copy of the group before the change goes to shopify/backup/.

  python3 src/shopify_merge.py plan [<parent article> …]     what would happen (all groups when no article is given)
  python3 src/shopify_merge.py apply <parent article> …      do it for these groups
  python3 src/shopify_merge.py apply --all                   every group that is still split (the sync chain runs this after «new»)
Needs SHOPIFY_* (shopify/shop.py) and HOROSHOP_* (src/horoshop.py) — from ~/.config/obiimy/*.env or the environment.
"""
import json, pathlib, re, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "shopify"))
import shop
BACKUP = ROOT / "data" / "horoshop" / "merge"          # on the service this is the volume; copies of every group before the change
LOG = BACKUP / "merge-log.jsonl"
INCH = {"44": '17"x17"', "65": '26"x26"', "88": '35"x35"', "84": '33"x2"', "140": '55"x2"'}      # the store's own size names
ORDER = list(INCH.values())

PRODUCT = """id title handle status productType vendor tags descriptionHtml templateSuffix
  options { id name position optionValues { id name } }
  media(first: 50) { nodes { id alt mediaContentType ... on MediaImage { image { url } } } }
  variants(first: 50) { nodes { id sku price compareAtPrice title inventoryPolicy inventoryQuantity selectedOptions { name value }
    media(first: 1) { nodes { id } } inventoryItem { id tracked } } }"""

def val(v):
    if isinstance(v, dict) and "value" in v: v = v["value"]
    if isinstance(v, dict): return v.get("en") or v.get("ua") or ""
    return v or ""

def size_name(p):
    """Horoshop row → the size as the store writes it; clothing and colours keep their own value."""
    m = re.match(r"\s*(\d+)\s*[xх×]", val(p.get("Rozmir")))
    return INCH.get(m.group(1), val(p.get("Rozmir")).strip()) if m else val(p.get("Rozmir")).strip()

def strip_size(title):
    t = re.sub(r"""\s*,?\s*\d+\s*["”″]?\s*[xх×]\s*\d+\s*["”″]?""", "", title)
    return re.sub(r"\s+", " ", re.sub(r"\s+([,)])", r"\1", t)).strip(" ,")

def base(url):
    """A file name without Shopify's de-duplicating suffix — the same photo uploaded to two products."""
    n = url.split("?")[0].rsplit("/", 1)[-1]
    return re.sub(r"_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?=\.)", "", n)

def all_products():
    rows, cursor = [], None
    while True:
        d = shop.gql("query($c: String) { products(first: 40, after: $c) { pageInfo { hasNextPage endCursor } nodes { %s } } }" % PRODUCT, {"c": cursor})["products"]
        rows += d["nodes"]
        if not d["pageInfo"]["hasNextPage"]: return rows
        cursor = d["pageInfo"]["endCursor"]

def groups(hs, sh):
    """Horoshop groups whose rows sit in two or more active Shopify products."""
    by = {}
    for p in hs: by.setdefault(p.get("parent_article") or p["article"], []).append(p)
    sku = {v["sku"]: (p, v) for p in sh if p["status"] == "ACTIVE" for v in p["variants"]["nodes"] if v["sku"]}      # drafts are hidden sizes: they stay as they are
    out = {}
    for parent, rows in by.items():
        found = [(r, *sku[r["article"]]) for r in rows if r["article"] in sku]
        if len({f[1]["id"] for f in found}) < 2: continue
        out[parent] = found
    return out

def plan_one(parent, found):
    prods = {f[1]["id"]: f[1] for f in found}
    sizes = {f[0]["article"]: size_name(f[0]) for f in found}
    prints = {val(f[0].get("tipDruku")) for f in found}
    two = len(set(sizes.values())) != len(sizes)          # gift sets: three sizes × single- and double-sided print → a second option «Print»
    pr = {f[0]["article"]: ("Double-sided" if f[0]["article"].startswith("NTD") else "Single-sided") for f in found} if two else {}
    if two and len({(sizes[a], pr[a]) for a in sizes}) != len(sizes): return {"parent": parent, "skip": "одинаковые размер и печать в группе"}
    big = [p for p in prods.values() if len(p["variants"]["nodes"]) > 1]
    if len(big) > 1: return {"parent": parent, "skip": "два товара группы уже с несколькими вариантами"}
    keep = (big[0] if big else None) or next((p for p in prods.values() if "main-variant" in p["tags"]), None) or next((f[1] for f in found if f[0]["article"] == parent), None) or found[0][1]
    if big and [o["name"] for o in keep["options"]] != (["Size", "Print"] if two else ["Size"]): return {"parent": parent, "skip": "у товара с вариантами другие опции: %s" % [o["name"] for o in keep["options"]]}
    order = sorted(found, key=lambda f: (pr.get(f[0]["article"], "") != "Single-sided" if two else 0, ORDER.index(sizes[f[0]["article"]]) if sizes[f[0]["article"]] in ORDER else 99))
    title = strip_size(keep["title"])
    if two:
        nice = next((f[1]["title"] for f in order if not f[1]["title"].startswith("Set of twill")), keep["title"])
        title = re.sub(r"\s+", " ", re.sub(r"(?i),?\s*\b[12]S\b|,?\s*\(?double-sided(\s+print(ing)?)?\)?", "", strip_size(nice))).strip(" ,")
    have = {base(m["image"]["url"]) for m in keep["media"]["nodes"] if m.get("image")}
    add = []
    for r, p, v in order:
        if p["id"] == keep["id"]: continue
        for i, m in enumerate(p["media"]["nodes"]):
            if not m.get("image"): continue
            b = base(m["image"]["url"])
            if b not in have or i == 0: add.append({"from": p["handle"], "id": m["id"], "first": i == 0, "new": b not in have}); have.add(b)
    tags = sorted({t for p in prods.values() for t in p["tags"]} - {"variant-product"} | {"main-variant"})
    return {"parent": parent, "keeper": keep["handle"], "keeper_id": keep["id"], "title": title, "two": two, "was_title": keep["title"], "tags": tags,
            "variants": [{"sku": r["article"], "size": sizes[r["article"]], "print": pr.get(r["article"]), "price": v["price"], "compare": v["compareAtPrice"], "tracked": v["inventoryItem"]["tracked"], "qty": v["inventoryQuantity"],
                          "policy": v["inventoryPolicy"], "product": p["handle"], "product_id": p["id"], "variant_id": v["id"], "status": p["status"]} for r, p, v in order],
            "media": add}

def check(r, key):
    e = r[key].get("userErrors") or []
    if e: raise RuntimeError("%s: %s" % (key, json.dumps(e, ensure_ascii=False)))
    return r[key]

def apply_one(pl, sh_by_id, loc):
    kid = pl["keeper_id"]; keep = sh_by_id[kid]; log = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "parent": pl["parent"], "keeper": pl["keeper"], "steps": []}
    BACKUP.mkdir(parents=True, exist_ok=True)
    (BACKUP / ("merge-%s-%s.json" % (re.sub(r"[^\w-]", "_", pl["parent"]), time.strftime("%Y%m%d-%H%M")))).write_text(
        json.dumps([sh_by_id[i] for i in {v["product_id"] for v in pl["variants"]}], ensure_ascii=False, indent=1), encoding="utf-8")
    kv = next(v for v in pl["variants"] if v["product_id"] == kid); multi = len(keep["variants"]["nodes"]) > 1
    # 1 · the keeper's only option becomes «Size» with its own size as the value
    o = keep["options"][0]
    if not multi and (o["name"] != "Size" or o["optionValues"][0]["name"] != kv["size"]):
        check(shop.gql("""mutation($p: ID!, $o: OptionUpdateInput!, $v: [OptionValueUpdateInput!]) { productOptionUpdate(productId: $p, option: $o, optionValuesToUpdate: $v) { userErrors { field message } } }""",
                       {"p": kid, "o": {"id": o["id"], "name": "Size"}, "v": [{"id": o["optionValues"][0]["id"], "name": kv["size"]}]}), "productOptionUpdate"); log["steps"].append("option")
    if pl.get("two") and len(keep["options"]) == 1:
        check(shop.gql("""mutation($p: ID!, $o: [OptionCreateInput!]!) { productOptionsCreate(productId: $p, options: $o) { userErrors { field message } } }""",
                       {"p": kid, "o": [{"name": "Print", "values": [{"name": kv["print"]}]}]}), "productOptionsCreate"); log["steps"].append("print option")
    # 2 · photos of the other sizes join the keeper's gallery (the same files, not copies)
    if pl["media"]:
        check(shop.gql("""mutation($f: [FileUpdateInput!]!) { fileUpdate(files: $f) { userErrors { field message code } } }""",
                       {"f": [{"id": m["id"], "referencesToAdd": [kid]} for m in pl["media"]]}), "fileUpdate"); log["steps"].append("media %d" % len(pl["media"]))
    first = {m["from"]: m["id"] for m in pl["media"] if m["first"]}
    # 3 · the other sizes as variants
    new = []
    for v in pl["variants"]:
        if v["product_id"] == kid: continue
        x = {"optionValues": [{"optionName": "Size", "name": v["size"]}] + ([{"optionName": "Print", "name": v["print"]}] if pl.get("two") else []), "price": v["price"], "inventoryPolicy": v["policy"], "inventoryItem": {"sku": v["sku"], "tracked": v["tracked"]}}
        if v["compare"]: x["compareAtPrice"] = v["compare"]
        if v["tracked"]: x["inventoryQuantities"] = [{"locationId": loc, "availableQuantity": max(0, v["qty"] or 0)}]
        if first.get(v["product"]): x["mediaId"] = first[v["product"]]
        new.append(x)
    r = check(shop.gql("""mutation($p: ID!, $v: [ProductVariantsBulkInput!]!) { productVariantsBulkCreate(productId: $p, variants: $v) { productVariants { id sku selectedOptions { value } } userErrors { field message } } }""",
                       {"p": kid, "v": new}), "productVariantsBulkCreate")
    made = {x["sku"]: x["id"] for x in r["productVariants"]}
    for v in pl["variants"]:
        if v["product_id"] == kid: made[v["sku"]] = v["variant_id"]
    log["variants"] = made; log["steps"].append("variants")
    # 4 · the keeper's own variant gets its first photo; sizes go smallest first
    km = next((m["id"] for m in keep["media"]["nodes"] if m.get("image")), None)
    if km and not multi: check(shop.gql("""mutation($p: ID!, $v: [ProductVariantsBulkInput!]!) { productVariantsBulkUpdate(productId: $p, variants: $v) { userErrors { field message } } }""", {"p": kid, "v": [{"id": kv["variant_id"], "mediaId": km}]}), "productVariantsBulkUpdate")
    check(shop.gql("""mutation($p: ID!, $o: [OptionReorderInput!]!) { productOptionsReorder(productId: $p, options: $o) { userErrors { field message } } }""",
                   {"p": kid, "o": [{"name": "Size", "values": [{"name": x} for x in dict.fromkeys(v["size"] for v in sorted(pl["variants"], key=lambda v: ORDER.index(v["size"]) if v["size"] in ORDER else 99))]}]
                                 + ([{"name": "Print", "values": [{"name": x} for x in ("Single-sided", "Double-sided") if any(v["print"] == x for v in pl["variants"])]}] if pl.get("two") else [])}), "productOptionsReorder"); log["steps"].append("order")
    # 5 · the keeper: a title without the size, the tags of the whole group
    check(shop.gql("""mutation($i: ProductUpdateInput!) { productUpdate(product: $i) { userErrors { field message } } }""", {"i": {"id": kid, "title": pl["title"], "tags": pl["tags"]}}), "productUpdate"); log["steps"].append("title")
    # 6 · the other products: archived, their SKU cleared (it lives on the keeper now), their address redirected
    for v in pl["variants"]:
        if v["product_id"] == kid: continue
        p = sh_by_id[v["product_id"]]
        check(shop.gql("""mutation($p: ID!, $v: [ProductVariantsBulkInput!]!) { productVariantsBulkUpdate(productId: $p, variants: $v) { userErrors { field message } } }""", {"p": p["id"], "v": [{"id": v["variant_id"], "inventoryItem": {"sku": ""}}]}), "productVariantsBulkUpdate")
        check(shop.gql("""mutation($i: ProductUpdateInput!) { productUpdate(product: $i) { userErrors { field message } } }""", {"i": {"id": p["id"], "status": "ARCHIVED", "tags": p["tags"] + ["merged", "merged-into:" + pl["keeper"]]}}), "productUpdate")
        rr = shop.gql("""mutation($r: UrlRedirectInput!) { urlRedirectCreate(urlRedirect: $r) { urlRedirect { id } userErrors { field message } } }""",
                      {"r": {"path": "/products/" + p["handle"], "target": "/products/%s?variant=%s" % (pl["keeper"], made[v["sku"]].rsplit("/", 1)[-1])}})["urlRedirectCreate"]
        log["steps"].append("archived %s%s" % (p["handle"], " (redirect: %s)" % rr["userErrors"][0]["message"] if rr["userErrors"] else ""))
    with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps(dict(log, plan=pl), ensure_ascii=False) + "\n")
    return log

def fix_titles(hs, sh, apply):
    """A product with several variants whose option is still Shopify's placeholder «Title» (values «Default Title», «140x5»…) shows
    «Default Title» in the size picker of the storefront (the owner, 05.12.2026: ten «Twill and scrunchie» sets). The option becomes
    «Size» and every value the store's size name of the variant's Horoshop article (33"x2", 55"x2"…). A product any of whose variants
    has no size on the site is left alone and reported."""
    by = {r["article"]: r for r in hs if r.get("article")}; plan = []
    for p in sh:
        if p["status"] == "ARCHIVED" or len(p["variants"]["nodes"]) < 2 or [o["name"] for o in p["options"]] != ["Title"]: continue
        want = {}; miss = []
        for v in p["variants"]["nodes"]:
            r = by.get(v["sku"] or ""); size = size_name(r) if r else ""
            if not size or size not in ORDER: miss.append(v["sku"] or v["title"]); continue
            want[v["title"]] = size                                # a one-option variant's title is its option value
        if miss or len(set(want.values())) != len(want): plan.append((p, None, miss or "однакові розміри")); continue
        plan.append((p, want, None))
    todo = [x for x in plan if x[1]]
    print("опція «Title» замість «Size»: %d товарів, виправляється %d" % (len(plan), len(todo)))
    for p, want, why in plan: print("  %-44s %s" % (p["handle"][:44], " · ".join("%s → %s" % kv for kv in want.items()) if want else "пропущено: %s" % why))
    if not apply: return
    for p, want, _ in todo:
        o = p["options"][0]; vals = [{"id": x["id"], "name": want[x["name"]]} for x in o["optionValues"] if x["name"] in want]
        try:
            check(shop.gql("""mutation($p: ID!, $o: OptionUpdateInput!, $v: [OptionValueUpdateInput!]) { productOptionUpdate(productId: $p, option: $o, optionValuesToUpdate: $v) { userErrors { field message } } }""",
                           {"p": p["id"], "o": {"id": o["id"], "name": "Size"}, "v": vals}), "productOptionUpdate")
            check(shop.gql("""mutation($p: ID!, $o: [OptionReorderInput!]!) { productOptionsReorder(productId: $p, options: $o) { userErrors { field message } } }""",
                           {"p": p["id"], "o": [{"name": "Size", "values": [{"name": x} for x in sorted(want.values(), key=ORDER.index)]}]}), "productOptionsReorder")
            print("  ✓", p["handle"])
        except Exception as e: print("  ✗", p["handle"], type(e).__name__, str(e)[:400]); sys.exit(1)
        time.sleep(0.4)

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("plan", "apply", "titles"): sys.exit(__doc__)
    import horoshop
    hs = horoshop.Horoshop().products(); sh = all_products()
    if sys.argv[1] == "titles": return fix_titles(hs, sh, "--apply" in sys.argv)
    G = groups(hs, sh); want = sys.argv[2:]
    if sys.argv[1] == "apply" and not want: sys.exit("apply: назовите группы (артикул-родитель) или --all")
    if want == ["--all"]: want = []
    plans = [plan_one(k, G[k]) for k in (want or sorted(G)) if k in G]
    for k in want:
        if k not in G: print("нет такой группы для объединения:", k)
    ok = [p for p in plans if not p.get("skip")]
    print("групп: %d, к объединению %d (товаров %d → %d), пропущено %d" % (len(plans), len(ok), sum(len(p["variants"]) for p in ok), len(ok), len(plans) - len(ok)))
    for p in plans:
        if p.get("skip"): print("  — %-14s %s" % (p["parent"], p["skip"])); continue
        print("  %-14s %s  ←  %s" % (p["parent"], p["title"], p["was_title"]) if len(plans) < 12 else "  %-14s %-58s %s" % (p["parent"], p["title"][:58], " · ".join("%s%s $%s" % (v["size"], " " + v["print"][0] if v.get("print") else "", v["price"][:-3]) for v in p["variants"])))
        if len(plans) < 12:
            for v in p["variants"]: print("       %-11s %-9s %-13s $%-7s %s  %s%s" % (v["sku"], v["size"], v.get("print") or "", v["price"], "склад %s" % v["qty"] if v["tracked"] else "без учёта", v["product"], "  ← остаётся" if v["product_id"] == p["keeper_id"] else ""))
            print("       фото добавится: %d (новых %d)" % (len(p["media"]), sum(1 for m in p["media"] if m["new"])))
    if sys.argv[1] != "apply": return
    loc = shop.gql("{ locations(first: 5) { nodes { id name } } }")["locations"]["nodes"][0]["id"]; by = {p["id"]: p for p in sh}
    for p in ok:
        try: l = apply_one(p, by, loc); print("  ✓", p["parent"], "→", p["keeper"], "|", "; ".join(l["steps"]))
        except Exception as e: print("  ✗", p["parent"], type(e).__name__, str(e)[:600]); sys.exit(1)
        time.sleep(0.5)
    if not sys.argv[2:] or sys.argv[2:] == ["--all"]: fix_titles(hs, all_products(), True)   # the sync run also repairs a leftover «Title» option

if __name__ == "__main__": main()
