# -*- coding: utf-8 -*-
"""Alt text for the Shopify product photos that have none (30.12.2026: 1 382 of 2 639 photos had an empty alt).

For every photo of an active, draft or unlisted product with an empty alt, a vision model (claude-haiku-5-5 through
Venice, the key in ~/.config/obiimy/venice.env) looks at a 512 px copy and writes one plain alt: the product as named,
then what the photo shows (worn by a model and how, laid flat, a close-up of the print, in the gift box...). An alt that
drops the print name or runs past 125 characters falls back to the product title. Photos that already have an alt are
never touched. Archived products are skipped. The OBIIMY Light pieces (collections obiimy-light and faux-silk-scarves)
are not silk: their alts never say «silk».

  python3 src/shopify_alts.py draft    # writes data/shopify-alts.json (cached: a photo is described once)
  python3 src/shopify_alts.py show     # prints the drafts
  python3 src/shopify_alts.py apply    # writes them to Shopify (fileUpdate), only where the alt is still empty

Run it again after new photos are uploaded."""
import base64, concurrent.futures as cf, json, os, pathlib, re, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shopify"))
import shop  # noqa: E402

CACHE = ROOT / "data/shopify-alts.json"
MODEL = os.environ.get("ALT_MODEL", "claude-haiku-5-5")
BASE = "https://api.venice.ai/api/v1"
G = lambda q, v=None: (lambda r: r.get("data", r))(shop.gql(q, v or {}))

SYSTEM = """You write alt text for product photos of OBIIMY, a brand of silk scarves, twillies, pocket squares, scrunchies, sleep masks and gift sets.
Write one alt text for the photo: what a shopper who cannot see it needs to know.
- Start with the product as named, short and natural (e.g. "Courage silk scarf", "Freedom silk twilly", "Summer Field gift set"). A product titled "Silk twill" or "twill" is a twilly: call it "silk twilly", never "silk twill twilly".
- Then say what the photo shows: worn by a model and how (tied as a headband, knotted at the neck, on the shoulders, wrapped on the wrist, in a ponytail, on a bag handle), laid flat, folded, a close-up of the print or the hem, in the gift box, the pieces of a set side by side.
- Plain English, 6 to 16 words, at most 120 characters. One sentence fragment, no full stop.
- No "image of", "photo of", "picture of". No marketing words (beautiful, luxurious, elegant, stunning, premium).
- Never guess a print name, size, material, price or anything not given to you or plainly visible. Name colours only when obvious.
Reply with the alt text only."""


def load():
    return json.loads(CACHE.read_text()) if CACHE.exists() else {}


def save(c):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(c, ensure_ascii=False, indent=1))


def products():
    out, cur = [], None
    q = '''query($c:String){products(first:40, after:$c, query:"-status:archived"){pageInfo{hasNextPage endCursor}
      nodes{id handle title productType status
        variants(first:50){nodes{selectedOptions{name value} media(first:5){nodes{id}}}}
        media(first:60){nodes{id alt mediaContentType ... on MediaImage{image{url}}}}}}}'''
    while True:
        r = G(q, {"c": cur})["products"]
        out += r["nodes"]
        if not r["pageInfo"]["hasNextPage"]: return out
        cur = r["pageInfo"]["endCursor"]


_LIGHT = None
def light():
    """Handles of the OBIIMY Light pieces, which are not silk."""
    global _LIGHT
    if _LIGHT is None:
        _LIGHT = set()
        for h in ("obiimy-light", "faux-silk-scarves"):
            r = G('query($h:String!){collectionByHandle(handle:$h){products(first:250){nodes{handle}}}}', {"h": h})["collectionByHandle"]
            if r: _LIGHT |= {p["handle"] for p in r["products"]["nodes"]}
    return _LIGHT


def no_silk(alt):
    return re.sub(r"\s+", " ", re.sub(r"(?i)\bsilk\s+", "", alt)).strip()


def print_name(title):
    m = re.search(r'["“”«]\s*([^"“”»]+?)\s*["“”»]', title)
    return m.group(1).strip() if m else ""


def todo():
    rows = []
    for p in products():
        sizes = {}
        for v in p["variants"]["nodes"]:
            size = next((o["value"] for o in v["selectedOptions"] if o["name"].lower() in ("size", "розмір")), "")
            for m in v["media"]["nodes"]:
                sizes.setdefault(m["id"], set()).add(size)
        for m in p["media"]["nodes"]:
            if m["mediaContentType"] != "IMAGE" or (m["alt"] or "").strip() or not m.get("image"): continue
            s = sizes.get(m["id"], set()) - {""}
            rows.append({"id": m["id"], "url": m["image"]["url"], "title": p["title"].strip(), "type": p["productType"],
                         "handle": p["handle"], "size": next(iter(s)) if len(s) == 1 else ""})
    return rows


def ask(row):
    u = row["url"] + ("&" if "?" in row["url"] else "?") + "width=512"
    img = base64.b64encode(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()).decode()
    pn = print_name(row["title"])
    info = f"Product: {row['title']}\nKind: {row['type'] or 'unknown'}" + (f"\nPrint name: {pn}" if pn else "") + (f"\nSize shown: {row['size']}" if row["size"] else "") + \
           ("\nMaterial: a lightweight fabric, NOT silk: never use the word silk" if row["handle"] in light() else "")
    body = {"model": MODEL, "max_completion_tokens": 400, "reasoning_effort": "low",
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": [{"type": "text", "text": info},
                                                      {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + img}}]}]}
    req = urllib.request.Request(BASE + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + os.environ["VENICE_API_KEY"], "Content-Type": "application/json"})
    for k in range(4):
        try:
            j = json.load(urllib.request.urlopen(req, timeout=120)); break
        except Exception as e:  # rate limits and the odd 5xx
            if k == 3: raise
            time.sleep(3 * (k + 1))
    alt = (j["choices"][0]["message"].get("content") or "").strip().strip('"').rstrip(".").strip()
    alt = re.sub(r"\s+", " ", alt)
    if row["handle"] in light(): alt = no_silk(alt)
    ok = alt and len(alt) <= 125 and (not pn or pn.lower() in alt.lower()) and not re.match(r"(?i)(image|photo|picture) of", alt)
    u = j.get("usage") or {}
    return {"alt": alt if ok else "", "raw": alt, "title": row["title"], "handle": row["handle"],
            "in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0)}


def fallback(title):
    t = re.sub(r"\s+", " ", title.replace("“", '"').replace("”", '"')).strip()
    return t[:125]


def draft():
    c, rows = load(), todo()
    new = [r for r in rows if r["id"] not in c]
    print(f"{len(rows)} photos without alt, {len(new)} to describe", flush=True)
    done = 0
    with cf.ThreadPoolExecutor(8) as ex:
        fut = {ex.submit(ask, r): r for r in new}
        for f in cf.as_completed(fut):
            r = fut[f]
            try: c[r["id"]] = f.result()
            except Exception as e: print("  fail", r["handle"], str(e)[:120], flush=True); continue
            done += 1
            if done % 50 == 0: save(c); print(f"  {done}/{len(new)}", flush=True)
    save(c)
    tin = sum(v.get("in", 0) for v in c.values()); tout = sum(v.get("out", 0) for v in c.values())
    bad = sum(1 for v in c.values() if not v["alt"])
    print(f"done: {len(c)} described, {bad} fall back to the title; tokens in {tin}, out {tout}")


def show():
    for k, v in load().items(): print(("OK  " if v["alt"] else "FB  ") + (v["alt"] or v["raw"]), " ||", v["title"])


def apply():
    c, rows = load(), todo()
    ups = [{"id": r["id"], "alt": c[r["id"]]["alt"] or fallback(r["title"])} for r in rows if r["id"] in c]
    for u, r in zip(ups, [r for r in rows if r["id"] in c]):
        if r["handle"] in light(): u["alt"] = no_silk(u["alt"])
    ups = list({u["id"]: u for u in ups}.values())   # a file shared by two products is listed twice
    print(len(ups), "to write")
    for i in range(0, len(ups), 25):
        r = G('mutation($f:[FileUpdateInput!]!){fileUpdate(files:$f){files{id} userErrors{field message code}}}', {"f": ups[i:i + 25]})["fileUpdate"]
        if r["userErrors"]: print("  errors", r["userErrors"][:3])
    print("written")


if __name__ == "__main__":
    {"draft": draft, "show": show, "apply": apply}[sys.argv[1] if len(sys.argv) > 1 else "draft"]()
