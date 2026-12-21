#!/usr/bin/env python3
"""Builds the Shopify theme changes for the advertisers' list of 19.12.2026 and pushes them to a theme.

  python3 src/shopify_theme/shop_build.py build                 baseline copy + src/shopify_theme/shop/* + patches → data/shopify-theme/work
  python3 src/shopify_theme/shop_build.py push <theme gid>      uploads the files that differ from the baseline to that theme
  python3 src/shopify_theme/shop_build.py diff                  lists the files that differ from the baseline
  python3 src/shopify_theme/shop_build.py changes <dir>         lists the files that differ from a download of the target theme
  python3 src/shopify_theme/shop_build.py push <gid> --against <dir>   uploads only those (safer: a theme already carrying earlier patches)

The baseline is a download of the live theme (data/shopify-theme/live-20261219, not in git). Every change to a file of the
theme itself is a string patch below, so the whole set can be re-applied to a fresh download or taken out again.
Pushing needs the Shopify variables of the editor service (see README, «Доступи»). Never pushes to the MAIN theme unless
--main is given."""
import io, json, pathlib, re, shutil, sys
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent
BASE = ROOT / "data" / "shopify-theme" / "live-20261219"; WORK = ROOT / "data" / "shopify-theme" / "work"; SRC = HERE / "shop"
EXTRA = ROOT / "data" / "shopify-theme" / "content.json"          # things that are data, not code: reviews, slide images, bestseller handle

def rd(p): return io.open(p, encoding="utf-8").read()
def wr(p, s): p.parent.mkdir(parents=True, exist_ok=True); io.open(p, "w", encoding="utf-8").write(s)
def once(s, old, new, name):
    if s.count(old) != 1: raise SystemExit("patch %s: anchor found %d times" % (name, s.count(old)))
    return s.replace(old, new)
def jload(p):
    t = rd(p); m = re.match(r"\s*/\*.*?\*/", t, re.S); head = m.group(0) if m else ""
    return head, json.loads(t[len(head):])
def jsave(p, head, d): wr(p, (head + "\n" if head else "") + json.dumps(d, ensure_ascii=False, indent=2) + "\n")
def between(s, a, b, name):
    i = s.index(a); j = s.index(b, i) + len(b)
    if s.count(a) != 1: raise SystemExit("patch %s: start anchor not unique" % name)
    return i, j

def build():
    if WORK.exists(): shutil.rmtree(WORK)
    shutil.copytree(BASE, WORK)
    for f in SRC.rglob("*"):
        if f.is_file(): wr(WORK / f.relative_to(SRC), rd(f))
    extra = json.loads(rd(EXTRA)) if EXTRA.exists() else {}

    # layout: the stylesheet after the polish one, the script before </body>
    p = WORK / "layout/theme.liquid"; s = rd(p)
    s = once(s, "{{ 'obiimy-polish.css' | asset_url | stylesheet_tag }}", "{{ 'obiimy-polish.css' | asset_url | stylesheet_tag }}\n    {{ 'obiimy-shop.css' | asset_url | stylesheet_tag }}\n    {{ 'obiimy-design.css' | asset_url | stylesheet_tag }}", "layout css")   # obiimy-design.css: 21.12.2026
    s = once(s, "    {% render 'obiimy-newsletter-popup' %}", "    <script>window.obiMoneyFormat = {{ shop.money_format | json }};</script>\n    <script src=\"{{ 'obiimy-shop.js' | asset_url }}\" defer=\"defer\"></script>\n\n    {% render 'obiimy-newsletter-popup' %}", "layout js")
    wr(p, s)

    # cart drawer: subtotal + shipping + total instead of «calculated at checkout», one suggested product above the totals
    p = WORK / "snippets/cart-drawer.liquid"; s = rd(p)
    i, j = between(s, '          <div class="totals" role="status">', "          </small>", "drawer totals")
    s = s[:i] + "          {%- if cart.requires_shipping -%}\n            {%- render 'obiimy-delivery-note', variant: 'cart' -%}\n          {%- else -%}\n" + s[i:j] + "\n          {%- endif -%}" + s[j:]
    # the suggestion sits in the scrolling part, under the items (the fixed footer keeps only totals and the button)
    s = once(s, "        </form>\n      </cart-drawer-items>", "        </form>\n        {%- render 'obiimy-cart-upsell' -%}\n      </cart-drawer-items>", "drawer upsell")
    s = once(s, "            {{ 'sections.cart.checkout' | t }}\n          </button>\n        </div>\n      </div>\n    </div>\n  </div>\n</cart-drawer>", "            {{ 'sections.cart.checkout' | t }}\n          </button>\n          <a href=\"{{ routes.all_products_collection_url }}\" class=\"obi-drawer-continue\" data-obi-drawer-close>{{ 'general.continue_shopping' | t }}</a>\n        </div>\n      </div>\n    </div>\n  </div>\n</cart-drawer>", "drawer continue")
    wr(p, s)

    # cart page: the same rows
    p = WORK / "sections/main-cart-footer.liquid"; s = rd(p)
    i, j = between(s, '                <div class="totals">', "                </small>", "cart totals")
    s = s[:i] + "                {%- if cart.requires_shipping -%}\n                  {%- render 'obiimy-delivery-note', variant: 'cart' -%}\n                {%- else -%}\n" + s[i:j] + "\n                {%- endif -%}" + s[j:]
    wr(p, s)

    # settings: the cart opens as a drawer
    p = WORK / "config/settings_data.json"; head, d = jload(p)
    d["current"]["cart_type"] = "drawer"
    sc = d["current"]["color_schemes"]["scheme-1"]["settings"]            # the lilac accent (#977fc2) fought the yellow, ink and cream
    sc["button"] = "#121212"; sc["button_label"] = "#ffffff"; sc["secondary_button_label"] = "#121212"
    jsave(p, head, d)

    # product template
    p = WORK / "templates/product.json"; head, d = jload(p)
    m = d["sections"]["main"]; m["settings"].update(media_size="large", mobile_thumbnails="hide", gallery_layout="thumbnail_slider", constrain_to_viewport=True, media_fit="contain", hide_variants=False)   # hide_variants hid the photos tied to the other sizes: a two-photo product showed one
    b = m["blocks"]
    b["obi_delivery"] = {"type": "custom_liquid", "settings": {"custom_liquid": "{% render 'obiimy-delivery-note', variant: 'product' %}"}}
    b["obi_sticky"] = {"type": "custom_liquid", "settings": {"custom_liquid": "{% render 'obiimy-sticky-atc', product: product, section: section %}"}}
    b["obi_value"] = {"type": "custom_liquid", "settings": {"custom_liquid": "{% render 'obiimy-value-line', product: product %}"}}
    b["obi_tabs"] = {"type": "custom_liquid", "settings": {"custom_liquid": "{% render 'obiimy-product-tabs', product: product %}"}}
    keep_off = [k for k in m["block_order"] if b[k].get("disabled")]
    sku = next(k for k in m["block_order"] if b[k]["type"] == "sku")
    m["block_order"] = ["title", sku, "price", "obi_value", "variant_picker", "quantity_selector", "buy_buttons", "obi_delivery", "obi_sticky", "description", "obi_tabs", "share"] + keep_off
    b["vendor"]["disabled"] = True; m["block_order"].append("vendor")
    d["sections"]["obi_family"] = {"type": "obiimy-print-family", "settings": {"limit": 8, "color_scheme": "scheme-1"}}
    d["sections"]["obi_reviews"] = {"type": "obiimy-reviews", "blocks": {}, "block_order": [], "settings": {"title": "What customers say", "subtitle": "", "color_scheme": "scheme-2"}}
    fill_reviews(d["sections"]["obi_reviews"], extra)
    rest = [k for k in d["order"] if k != "main"]
    d["order"] = ["main", "obi_family", "obi_reviews"] + rest
    jsave(p, head, d)

    home(extra)
    design_20261221()
    return WORK

def fill_reviews(sec, extra):
    for n, r in enumerate(extra.get("reviews", [])):
        k = "review_%02d" % n; sec["blocks"][k] = {"type": "review", "settings": {x: r[x] for x in ("text", "author", "date", "rating", "item", "source", "source_url", "match") if r.get(x) not in (None, "")}}; sec["block_order"].append(k)
    if extra.get("reviews_subtitle"): sec["settings"]["subtitle"] = extra["reviews_subtitle"]

def home(extra):
    p = WORK / "templates/index.json"; head, d = jload(p); S = d["sections"]
    for k, img in (extra.get("slides_mobile") or {}).items():
        if k in S["slideshow_home"]["blocks"]: S["slideshow_home"]["blocks"][k]["settings"]["image_mobile"] = img
    if extra.get("bestsellers"):
        f = S["featured_collection_QNLK4h"]["settings"]; f.update(collection=extra["bestsellers"], title="Bestsellers", heading_size="h2", products_to_show=4, show_secondary_image=True, enable_desktop_slider=False, swipe_on_mobile=False, columns_mobile="2")
    f = S["featured_collection"]["settings"]; f.update(collection="new", title="New arrivals", quick_add="none", products_to_show=8)
    S["obi_reviews"] = {"type": "obiimy-reviews", "blocks": {}, "block_order": [], "settings": {"title": "What customers say", "subtitle": "", "color_scheme": "scheme-2"}}
    fill_reviews(S["obi_reviews"], extra)
    S["obi_facts"] = {"type": "obiimy-facts", "settings": {}}
    # 21.12.2026: an editorial band — a real brand photo and the brand in a few lines. Every line is checked against the
    # client's own About text and review/SITE-FACTS.md (reviewed 21.12: «every print starts as a painting» is NOT a fact —
    # her paintings became the basis of the FIRST collections; other prints are made with other Ukrainian artists).
    S["obi_story"] = {"type": "obiimy-story", "settings": dict(image="shopify://shop_images/about-edge.jpg", image_alt="Silk scarf \u201cRecovery\u201d worn over a camel coat", reverse=False, mat=False,
                      product="premium-silk-scarf-recovery-26-x26",
                      eyebrow="Who we are", title="Obiimy means \u201chugs\u201d",
                      text="We are a Ukrainian brand of natural silk pieces with original prints by artist and founder Svitlana Snizhko \u2014 made in Ukraine and shipped from Kyiv to the world.",
                      link_label="Our story", link="shopify://pages/about-us"),
                      "blocks": {"f1": {"type": "fact", "settings": {"title": "Natural silk", "text": "Premium 100% natural silk with a delicate shine and soft texture."}},
                                 "f2": {"type": "fact", "settings": {"title": "Original prints", "text": "Svitlana\u2019s paintings became the basis of the first Obiimy collections."}},
                                 "f3": {"type": "fact", "settings": {"title": "Finished by hand", "text": "Seamstresses finish the corners of every scarf by hand."}}},
                      "block_order": ["f1", "f2", "f3"]}
    # the two collection sliders become plain grids of tiles (sections/obiimy-collections.liquid)
    for key, st in (("collection_list_prints", dict(title="Print collections", subtitle="Five collections of original prints.", style="feature", columns_desktop=5, show_count=False, all_label="All collections", all_link="shopify://collections", color_scheme="scheme-1")),
                    ("collection_list_Dxzm7d", dict(title="Shop by category", subtitle="", style="compact", columns_desktop=5, show_count=False, all_label="Full catalog", all_link="shopify://collections/all", color_scheme="scheme-1"))):
        old = S[key]; S[key] = {"type": "obiimy-collections", "blocks": {k: {"type": "collection", "settings": {"collection": old["blocks"][k]["settings"]["collection"]}} for k in old["block_order"]}, "block_order": list(old["block_order"]), "settings": st}
    # slideshow → facts → bestsellers → reviews → print collections → categories → the story band (21.12) → new arrivals
    d["order"] = ["slideshow_home", "obi_facts", "featured_collection_QNLK4h", "obi_reviews", "collection_list_prints", "collection_list_Dxzm7d", "obi_story", "featured_collection"]
    jsave(p, head, d)

    # collection page: four in a row on a computer, more per page, the collection's picture in the header
    for name in ("templates/collection.json", "templates/collection.newyear.json"):
        p = WORK / name; head, d = jload(p)
        for k, sec in d["sections"].items():
            if sec["type"] == "main-collection-product-grid": sec["settings"].update(columns_desktop=4, products_per_page=24, show_secondary_image=True)
        jsave(p, head, d)

    # /collections: the service collections are not for shoppers
    p = WORK / "sections/main-list-collections.liquid"; s = rd(p)
    s = once(s, "      {%- for collection in collections -%}\n        <li", "      {%- assign obi_hidden = 'optionize-add-ons,collections,frontpage' | split: ',' -%}\n      {%- for collection in collections -%}\n        {%- if obi_hidden contains collection.handle -%}{%- continue -%}{%- endif -%}\n        <li", "list collections")
    # 21.12.2026: the page is three groups of our own tiles (snippets/obiimy-collections-page.liquid), not one alphabetical grid
    a, b = between(s, "  {%- paginate collections by paginate_by -%}", "  {%- endpaginate -%}", "list collections page")
    s = s[:a] + "  {% render 'obiimy-collections-page' %}" + s[b:]
    wr(p, s)

    # the store's own currency switch (desktop) rewrites prices by selector: the new rows follow it too
    p = WORK / "assets/currency-converter.js"; s = rd(p)
    s = once(s, "  '.ais-hit--price-striked span',\n  ];", "  '.ais-hit--price-striked span',\n  '.obi-money',\n  '.obi-family__now',\n  '.obi-family__price s',\n  '.obi-upsell__amount',\n  ];", "currency selectors")
    wr(p, s)

    # the line above the header: what delivery costs and how long it takes
    p = WORK / "sections/header-group.json"; head, d = jload(p)
    a = d["sections"]["announcement-bar"]
    a["blocks"] = {"obi_ship": {"type": "announcement", "settings": {"text": "Flat $20 FedEx shipping · delivery 2–4 weeks", "link": "shopify://policies/shipping-policy"}}}; a["block_order"] = ["obi_ship"]
    jsave(p, head, d)

def design_20261221():
    """Design pass of 21.12.2026 («доработай еще дизайн сайта на шопифай»): string patches to Dawn's own files and settings.
    The styles are in assets/obiimy-design.css (loaded from layout/theme.liquid, see build())."""
    curly = "| replace: ' \"', ' “' | replace: '\"', '”' "
    # product page: the title with typographic quotes; a square frame on phones when the first photo is square
    p = WORK / "sections/main-product.liquid"; s = rd(p)
    s = once(s, "<h1>{{ product.title | escape }}</h1>", "<h1>{{ product.title " + curly + "| escape }}</h1>", "product title quotes")
    s = once(s, '<div class="grid__item product__media-wrapper">', '<div class="grid__item product__media-wrapper{% if product.featured_media.aspect_ratio >= 0.95 %} obi-gal-sq{% endif %}">', "product gallery frame")
    wr(p, s)
    # product cards: the same quotes
    p = WORK / "snippets/card-product.liquid"; s = rd(p)
    n = s.count("{{ card_product.title | escape }}")
    if not n: raise SystemExit("patch card titles: anchor not found")
    s = s.replace("{{ card_product.title | escape }}", "{{ card_product.title " + curly + "| escape }}")
    wr(p, s)
    # cart rows (drawer and /cart): the same quotes
    p = WORK / "snippets/cart-drawer.liquid"; s = rd(p)
    s = once(s, "{{- item.product.title | escape -}}", "{{- item.product.title " + curly + "| escape -}}", "drawer title quotes")
    wr(p, s)
    p = WORK / "sections/main-cart-items.liquid"; s = rd(p)
    s = once(s, 'class="cart-item__name h4 break">{{ item.product.title | escape }}</a>', 'class="cart-item__name h4 break">{{ item.product.title ' + curly + '| escape }}</a>', "cart title quotes")
    wr(p, s)
    # one word for the count: «30 pieces» on the /collections tile and on the collection page (was «30 products»)
    p = WORK / "locales/en.default.json"; head, d = jload(p); f = d["products"]["facets"]
    f["product_count_simple"] = {"one": "{{ count }} piece", "other": "{{ count }} pieces"}
    f["product_count"] = {"one": "{{ product_count }} of {{ count }} piece", "other": "{{ product_count }} of {{ count }} pieces"}
    jsave(p, head, d)
    # the search box's product suggestions: the same quotes
    p = WORK / "sections/predictive-search.liquid"; s = rd(p)
    s = once(s, '<p class="predictive-search__item-heading h5">{{ product.title | escape }}</p>', '<p class="predictive-search__item-heading h5">{{ product.title ' + curly + '| escape }}</p>', "predictive quotes")
    wr(p, s)
    # blog cards: whole titles (were cut at 50 characters, mid-word); CSS clamps them to two lines
    p = WORK / "snippets/article-card.liquid"; s = rd(p)
    if s.count("{{ article.title | truncate: 50 | escape }}") != 2: raise SystemExit("patch article titles: anchors")
    s = s.replace("{{ article.title | truncate: 50 | escape }}", "{{ article.title | escape }}")
    wr(p, s)
    p = WORK / "templates/blog.json"; head, d = jload(p)
    d["sections"]["main"]["settings"]["image_height"] = "medium"
    jsave(p, head, d)
    # footer: ink (scheme-4), the yellow logo shows as it does on the box; the announcement bar above is ink too
    p = WORK / "sections/footer-group.json"; head, d = jload(p)
    d["sections"]["footer"]["settings"]["color_scheme"] = "scheme-4"
    jsave(p, head, d)
    # inputs (quantity, search, e-mail) get the same 8 px corners as the buttons
    p = WORK / "config/settings_data.json"; head, d = jload(p)
    d["current"]["inputs_radius"] = 8
    d["current"]["badge_position"] = "top left"            # «Sale» was under the quick-add button that appears on hover
    d["current"]["predictive_search_show_price"] = True
    jsave(p, head, d)
    # search: the results page was empty — the theme's own results section was switched off and the Algolia app block
    # that replaced it points to an app that no longer exists («Failed to render app block … does not exist»).
    p = WORK / "templates/search.json"; head, d = jload(p)
    d["sections"]["main"].pop("disabled", None)
    d["sections"]["main"]["settings"].update(image_ratio="square", show_secondary_image=True)   # one grid, like the collections
    for k in [k for k, v in d["sections"].items() if v.get("type") == "apps" and any("algolia" in b.get("type", "") for b in v.get("blocks", {}).values())]:
        d["sections"].pop(k); d["order"] = [x for x in d["order"] if x != k]
    jsave(p, head, d)
    # the search box under the header: ask for products, collections and suggestions, a few of each (it asked for
    # everything at once, and pages/articles used up the list — «scarf» showed no products)
    p = WORK / "assets/predictive-search.js"; s = rd(p)
    s = once(s, "?q=${encodeURIComponent(searchTerm)}&section_id=predictive-search`", "?q=${encodeURIComponent(searchTerm)}&section_id=predictive-search&resources[type]=product,collection,query&resources[limit]=6&resources[limit_scope]=each`", "predictive search")
    wr(p, s)
    # the brand serif: @font-face with asset_url + a preload of the same URL
    p = WORK / "layout/theme.liquid"; s = rd(p)
    s = once(s, "    {{ 'obiimy-design.css' | asset_url | stylesheet_tag }}", "    {{ 'obiimy-design.css' | asset_url | stylesheet_tag }}\n    <link rel=\"preload\" href=\"{{ 'obiimy-playfair.woff2' | asset_url }}\" as=\"font\" type=\"font/woff2\" crossorigin>\n    <style>@font-face{font-family:'OBIIMY Playfair';font-style:normal;font-weight:400;font-display:swap;src:url({{ 'obiimy-playfair.woff2' | asset_url }}) format('woff2')}@font-face{font-family:'OBIIMY Playfair';font-style:italic;font-weight:400;font-display:swap;src:url({{ 'obiimy-playfair-italic.woff2' | asset_url }}) format('woff2')}</style>", "layout font")
    wr(p, s)

def changed():
    out = []
    for f in sorted(WORK.rglob("*")):
        if not f.is_file(): continue
        rel = f.relative_to(WORK); b = BASE / rel
        if not b.exists() or b.read_bytes() != f.read_bytes(): out.append(str(rel))
    return out

def changed_against(snap):
    """Files of the build that differ from a download of the target theme (only what this push really changes)."""
    out = []
    for f in sorted(WORK.rglob("*")):
        if not f.is_file(): continue
        rel = f.relative_to(WORK); b = snap / rel
        if not b.exists(): out.append(str(rel)); continue
        if b.read_bytes() == f.read_bytes(): continue
        if rel.suffix == ".json":
            try:
                if jload(b)[1] == jload(f)[1]: continue          # same data, other key order (Shopify re-serialises)
            except ValueError: pass
        out.append(str(rel))
    return out

def push(theme, allow_main=False, against=None):
    sys.path.insert(0, str(ROOT / "shopify")); import shop
    t = shop.gql("query($id: ID!) { theme(id: $id) { id name role } }", {"id": theme})["theme"]
    if t["role"] == "MAIN" and not allow_main: raise SystemExit("that is the live theme; pass --main to push to it")
    names = changed_against(pathlib.Path(against)) if against else changed()
    files = [{"filename": f, "body": {"type": "TEXT", "value": rd(WORK / f)}} for f in names]
    for i in range(0, len(files), 20):
        r = shop.gql("mutation($id: ID!, $f: [OnlineStoreThemeFilesUpsertFileInput!]!) { themeFilesUpsert(themeId: $id, files: $f) { upsertedThemeFiles { filename } userErrors { filename code message } } }", {"id": theme, "f": files[i:i + 20]})["themeFilesUpsert"]
        if r["userErrors"]: raise SystemExit("\n".join("%s: %s" % (e.get("filename"), e["message"]) for e in r["userErrors"]))
        print("written:", ", ".join(x["filename"] for x in r["upsertedThemeFiles"]))
    print(t["name"], "(%s)" % t["role"], "—", len(files), "files")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["build"]: build(); print("\n".join(changed()))
    elif a[:1] == ["diff"]: print("\n".join(changed()))
    elif a[:1] == ["push"]:
        build(); ag = a[a.index("--against") + 1] if "--against" in a else None
        push(a[1], "--main" in a, ag)
    elif a[:1] == ["changes"]: build(); print("\n".join(changed_against(pathlib.Path(a[1]))))
    else: raise SystemExit(__doc__)
