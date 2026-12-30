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

CACHE_STAMP = "2026-12-22 1"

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
    # Shopify has no «purge cache» button: its page cache resets whenever a theme file changes. Bump the stamp and push
    # layout/theme.liquid alone to reset it (22.12.2026, the client: «попробуй почистить кеш сайта»).
    s = once(s, "  </head>", "    {%- comment -%} cache stamp " + CACHE_STAMP + " {%- endcomment -%}\n  </head>", "layout cache stamp")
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
    premium_20261221()
    luxe_20261222()
    faux_20261222()
    menu_20261228()
    etsy_20261229()
    pdp_20261229()
    pack_20261229()
    journal_20261229()
    slides_20261229()
    gallery_20261229()
    howto_20261229()
    brand_20261230()
    return WORK



def brand_20261230():
    """The store is named «OBIIMY - online store of silk accessories in Ukraine», and Dawn appends shop.name to every tab
    title («Gift sets – OBIIMY - online store of silk accessories in Ukraine»), og:site_name, the Organization/WebSite
    JSON-LD and the footer ©. The theme now uses the brand alone: the part of the store name before « - », so it stays
    right if the store is ever renamed to plain «OBIIMY» (30.12.2026, the client: «справь» the Gift sets title)."""
    B = "{%- assign obi_brand = shop.name | split: ' - ' | first | strip -%}"
    p = WORK / "layout/theme.liquid"; s = rd(p)
    s = once(s, "      {%- unless page_title contains shop.name %} &ndash; {{ shop.name }}{% endunless -%}",
             "      " + B + "\n      {%- unless page_title contains obi_brand %} &ndash; {{ obi_brand }}{% endunless -%}", "brand title")
    wr(p, s)
    p = WORK / "snippets/meta-tags.liquid"; s = rd(p)
    s = once(s, '<meta property="og:site_name" content="{{ shop.name }}">', B + '\n<meta property="og:site_name" content="{{ obi_brand }}">', "brand og")
    wr(p, s)
    p = WORK / "sections/header.liquid"; s = rd(p)
    s = once(s, '    "@type": "Organization",\n    "name": {{ shop.name | json }},', '    "@type": "Organization",\n    "name": {{ shop.name | split: \' - \' | first | strip | json }},', "brand org")
    s = once(s, '      "@type": "WebSite",\n      "name": {{ shop.name | json }},', '      "@type": "WebSite",\n      "name": {{ shop.name | split: \' - \' | first | strip | json }},', "brand site")
    s = s.replace("{%- assign logo_alt = settings.logo.alt | default: shop.name | escape -%}", "{%- assign logo_alt = settings.logo.alt | default: shop.name | split: ' - ' | first | strip | escape -%}")
    wr(p, s)
    p = WORK / "sections/footer.liquid"; s = rd(p)
    s = once(s, ">&copy; {{ 'now' | date: '%Y' }}, {{ shop.name | link_to: routes.root_url -}}", ">&copy; {{ 'now' | date: '%Y' }}, {{ shop.name | split: ' - ' | first | strip | link_to: routes.root_url -}}", "brand footer")
    wr(p, s)

def pdp_20261229():
    """The product page after the gallery (29.12.2026, the client: «и улучши дизайн карточки товара ещё»; the experts' round 1):
    sizes shown with inch marks (17″ × 17″, the value itself unchanged), the quantity buttons' hidden labels escaped once."""
    p = WORK / "snippets/product-variant-options.liquid"; s = rd(p)
    s = once(s, "    <label for=\"{{ input_id }}\">\n      {{ value -}}\n", "    <label for=\"{{ input_id }}\">\n      {{ value | replace: '\"x', '″ × ' | replace: '\"', '″' | escape -}}\n", "size pill label")
    wr(p, s)
    p = WORK / "sections/main-product.liquid"; s = rd(p)
    for k in ("decrease", "increase"):
        s = once(s, "{{- 'products.product.quantity.%s' | t: product: product.title | escape -}}" % k, "{{- 'products.product.quantity.%s' | t: product: product.title -}}" % k, "quantity label " + k)
    wr(p, s)
    # «You may also like» asks for 8: obiimy-shop.js (relatedOther) shows the first 4 of another print
    p = WORK / "templates/product.json"; head, d = jload(p)
    d["sections"]["related-products"]["settings"]["products_to_show"] = 8
    jsave(p, head, d)

def journal_20261229():
    """Home: three stories of the blog after the story of the artist (29.12.2026, the client: «статьи из блога тоже на главную
    давай выведем»), sections/obiimy-journal.liquid. Picked: Luminous Blue (with OBIIMY's own photo), the two SOLO stories
    (their covers cut on the photo side)."""
    p = WORK / "templates/index.json"; head, d = jload(p)
    d["sections"]["obi_journal"] = {"type": "obiimy-journal", "settings": {
        "blog": "blog", "eyebrow": "", "title": "From the journal", "all_label": "All stories",
        "article_1": "blog/luminous-blue-the-color-of-2027",
        "article_2": "blog/see-yourself-in-the-patterns-the-meaning-behind-solo",
        "article_3": "blog/solo-a-journey-to-yourself-beauty-in-wartime", "color_scheme": "scheme-1",
        # round 2 (the art director): Luminous Blue's own cover is WGSN × Coloro's press picture — the card shows OBIIMY's photo
        # of the Courage set worn; Cloud Dancer's cover is a generated picture of a model — not on the home page
        "image_1": "shopify://shop_images/obiimy-journal-luminous-blue.jpg", "focus_1": "50% 18%",
        "focus_2": "right center", "focus_3": "72% 50%"}}  # 3: the mirror and the head both in the frame
    # «и статьи из блога надо бы заметнее где-то выводить, на главной, может внизу товаров» (29.12.2026): right under the
    # bestsellers, the first product row, instead of near the end after the artist story
    o = [k for k in d["order"] if k != "obi_journal"]
    o.insert(o.index("featured_collection_QNLK4h") + 1 if "featured_collection_QNLK4h" in o else o.index("obi_story") + 1, "obi_journal")
    d["order"] = o
    jsave(p, head, d)

def pack_20261229():
    """The product page, 29.12.2026 (the client: «You may also like — повыше, перед секцией "где этот узор ещё"»; «давай также
    добавим про красивую упаковку где-то»): the order main → «You may also like» → the same print in other pieces → the
    packaging (sections/obiimy-packaging.liquid) → the reviews. The quotes: Etsy reviews, word for word, whole sentences
    (data/etsy/mapped.json: Nataliia 4491763276, Odette 5033251724, Wen 4610252767)."""
    p = WORK / "templates/product.json"; head, d = jload(p)
    # a box is quoted only where a box is a fact — sets and pajamas (the art director, 29.12.2026: the box quotes under «packaged
    # individually» still read as a promise); Ann 4508786495, Nery 4619524128, Kajsa 4281441312
    odette = "Beautifully crafted and tastefully packaged with a heartwarming note."
    ann = "Beautiful and packaged so nicely."
    quotes = [("box", "The packaging is nice, I got my purchase in a ready-to-gift thick box, it was a pleasure to open it.", "Nataliia"),
              ("box", odette, "Odette"), ("box", "They all came with beautiful boxes and cards.", "Wen"),
              ("plain", odette, "Odette"), ("plain", ann, "Ann"), ("plain", "Super fast shipping and very delicate packaging.", "Nery"),
              ("scrunchie", "Cute packaging too.", "Kajsa"), ("scrunchie", odette, "Odette"), ("scrunchie", ann, "Ann")]
    blocks = {f"quote_{i + 1}": {"type": "quote", "settings": {"group": g, "text": t, "name": n}} for i, (g, t, n) in enumerate(quotes)}
    d["sections"]["obi_pack"] = {"type": "obiimy-packaging", "blocks": blocks, "block_order": list(blocks),
                                 "settings": {"eyebrow": "Packaging", "title": "Packed with care", "say": "In our customers’ words",
                                              "image": "shopify://shop_images/obiimy-packaging-giftbox-set.jpg",
                                              "caption": "A silk twilly and scrunchie in the OBIIMY gift box", "color_scheme": "scheme-1"}}
    first = ["main", "related-products", "obi_family", "obi_pack", "obi_reviews"]
    d["order"] = first + [k for k in d["order"] if k not in first]
    jsave(p, head, d)

def etsy_20261229():
    """Etsy reviews and the worn photo on hover (29.12.2026, the client: «перенести все отзывы с Etsy — причём в карточки
    товара втч; и везде в товарах сделать так, чтобы при ховере было изображение товара на модели»).
    Reviews: sections/obiimy-reviews.liquid reads the shop metafield obiimy.etsy_reviews (src/etsy_reviews.py); the stars
    under the product title (snippets/obiimy-rating.liquid) show only for a piece that has reviews of its own; all reviews
    on /pages/reviews (templates/page.reviews.json). Hover: the product metafield obiimy.hover_media (src/shopify_hover.py)
    names the photo; without it the card keeps the second photo, as before."""
    p = WORK / "snippets/card-product.liquid"; s = rd(p)
    a = "              {%- if card_product.media[1] != null and show_secondary_image -%}"
    i = s.index(a); j = s.index("              {%- endif -%}", i)
    if s.count(a) != 1: raise SystemExit("patch card hover: anchor")
    block = s[i:j].replace("card_product.media[1]", "obi_h")
    pick = ("              {%- liquid\n                assign obi_h = card_product.media[1]\n                assign obi_want = card_product.metafields.obiimy.hover_media.value\n"
            "                if obi_want != blank\n                  for obi_m in card_product.media\n                    if obi_m.id == obi_want\n                      assign obi_h = obi_m\n                      break\n"
            "                    endif\n                  endfor\n                endif\n              -%}\n")
    s = s[:i] + pick + block + s[j:]
    # where the main photo is itself worn, the grid shows a flat photo of the piece (metafield obiimy.card_media, src/shopify_hover.py)
    a1 = '            <div class="media media--transparent media--hover-effect">\n'
    i = s.index(a1) + len(a1); j = s.index("              {%- liquid\n                assign obi_h", i)
    main = ("              {%- liquid\n                assign obi_main = card_product.featured_media\n                assign obi_cm = card_product.metafields.obiimy.card_media.value\n"
            "                if obi_cm != blank\n                  for obi_m in card_product.media\n                    if obi_m.id == obi_cm\n                      assign obi_main = obi_m\n                      break\n"
            "                    endif\n                  endfor\n                endif\n              -%}\n")
    s = s[:i] + main + s[i:j].replace("card_product.featured_media", "obi_main") + s[j:]
    # the experts (29.12.2026): a flat photo shown whole (obi-contain: 92 % wide, at the bottom of the cell) and the worn one filling the
    # cell made the picture jump on hover; the worn photo now takes the flat photo's footprint (obiimy-luxe.css, .obi-hover-fp)
    a2 = '                  class="motion-reduce"\n                  loading="lazy"\n                  width="{{ obi_h.width }}"'
    if s.count(a2) != 1: raise SystemExit("patch card hover: footprint anchor")
    s = s.replace(a2, '                  class="motion-reduce{% if obi_main.aspect_ratio > 0.9 and obi_main.aspect_ratio > ratio %} obi-hover-fp{% endif %}"\n'
                      '                  {% if obi_main.aspect_ratio > 0.9 and obi_main.aspect_ratio > ratio %}style="--obi-fp: {{ ratio | times: 92.0 | divided_by: obi_main.aspect_ratio | round: 2 }}%"{% endif %}\n'
                      '                  loading="lazy"\n                  width="{{ obi_h.width }}"')
    wr(p, s)
    p = WORK / "templates/product.json"; head, d = jload(p)
    m = d["sections"]["main"]; m["blocks"]["obi_rating"] = {"type": "custom_liquid", "settings": {"custom_liquid": "{% render 'obiimy-rating', product: product %}"}}
    o = m["block_order"]; o.insert(o.index("title") + 1, "obi_rating")
    jsave(p, head, d)


def gallery_20261229():
    """The product page after dar Grana (29.12.2026, the client: «давай сделаем карточку товара больше похоже как здесь
    (dargrana.com/products/heritage-silk-scarf-21x21), чтобы сразу несколько фоток можно было показывать»). Wide screens:
    the photos laid out, not a slider with thumbnails: the first one large across the gallery, then two in a row, the gallery
    from the left edge of the screen, the text in a column on the right that stays while the photos scroll. Phones keep
    the slider. Styles: obiimy-luxe.css, section 2d."""
    p = WORK / "templates/product.json"; head, d = jload(p)
    m = d["sections"]["main"]; m["settings"].update(gallery_layout="columns", constrain_to_viewport=False)
    # the section's own custom CSS rounded every photo 6 px with «!important»; the laid-out photos meet at square corners
    css = [x for x in m.get("custom_css", []) if "border-radius: 0.6rem" not in x]
    if len(css) != len(m.get("custom_css", [])) - 1: raise SystemExit("gallery: the rounded-corner rule in custom_css not found")
    m["custom_css"] = css
    jsave(p, head, d)
    p = WORK / "snippets/product-thumbnail.liquid"; s = rd(p)
    # a photo on the model (2:3) fills its frame; a flat piece on white (square) is shown whole
    s = once(s, "media-fit-{{ media_fit }} global-media-settings", "media-fit-{{ media_fit }}{% if media.aspect_ratio < 0.9 %} obi-tall{% endif %} global-media-settings", "thumbnail tall class")
    # the image sizes for a gallery wider than the page: the first photo (and a last one left alone in its row) about 64 % of the
    # screen, the others half of it
    i = s.index("{%- capture sizes -%}\n") + len("{%- capture sizes -%}\n"); j = s.index("{%- endcapture -%}", i)
    s = (s[:i] + "  {%- if desktop_layout == 'columns' -%}(min-width: 990px) {% assign obi_odd = media_count | modulo: 2 %}{% if position == 1 or position == media_count and obi_odd == 0 %}64vw{% else %}32vw{% endif %}, (min-width: 750px) calc(50vw - 4rem), 100vw{%- else -%}\n"
         + s[i:j] + "  {%- endif -%}\n" + s[j:])
    wr(p, s)
    # the experts: the photos of a row decide its frame — two flat photos make a square row; a flat one beside a photo on the model
    # fills the 4 : 5 frame. The class on the list item lets the CSS see the neighbour (obiimy-luxe.css, 2d)
    p = WORK / "snippets/product-media-gallery.liquid"; s = rd(p)
    s = once(s, "{% if featured_media.media_type != 'image' %} product__media-item--full{% endif %}",
             "{% if featured_media.media_type != 'image' %} product__media-item--full{% endif %}{% if featured_media.aspect_ratio < 0.9 %} obi-tall-li{% endif %}", "gallery featured tall")
    s = once(s, "{% if media.media_type != 'image' %} product__media-item--full{% endif %}",
             "{% if media.media_type != 'image' %} product__media-item--full{% endif %}{% if media.aspect_ratio < 0.9 %} obi-tall-li{% endif %}", "gallery item tall")
    wr(p, s)
    # round 2: a flat photo of a piece that is not a scarf (scrunchie, sleep mask, ring, packaging) may fill its frame — the
    # «never cut» rule protects a scarf's hem; scarves, sets and clothes stay whole
    p = WORK / "sections/main-product.liquid"; s = rd(p)
    s = once(s, '<div class="grid__item product__media-wrapper{% if product.featured_media.aspect_ratio >= 0.95 %} obi-gal-sq{% endif %}">',
             '<div class="grid__item product__media-wrapper{% if product.featured_media.aspect_ratio >= 0.95 %} obi-gal-sq{% endif %}'
             "{% case product.type %}{% when 'Scrunchie', 'Sleeping masks', 'Scarf rings', 'Packaging' %} obi-fill-flat{% endcase %}\""
             # where a square photo on the model is cropped: the face kept in the frame (src/shopify_focus.py, obiimy-shop.js galleryMats)
             "{% if product.metafields.obiimy.media_focus %} data-obi-focus='{{ product.metafields.obiimy.media_focus.value | json | escape }}'{% endif %}>", "gallery fill flat")
    wr(p, s)


def howto_20261229():
    """«Six ways to wear it» in the product gallery, after the third photo, as dar Grana shows its card (29.12.2026, the client:
    «для наших товаров надо сгенерировать вот такие же карточки и показывать в карточках товаров»). The card for the picked size:
    snippets/obiimy-howto-slide.liquid; the cards: ads/howto."""
    p = WORK / "snippets/product-media-gallery.liquid"; s = rd(p)
    s = once(s, """          </li>
        {%- endunless -%}
      {%- endfor -%}
    </ul>""", """          </li>
          {%- if media_position == 3 and obi_howto != true -%}
            {%- assign obi_howto = true -%}
            {% render 'obiimy-howto-slide', product: product, section_id: section.id %}
          {%- endif -%}
        {%- endunless -%}
      {%- endfor -%}
      {%- unless obi_howto -%}{% render 'obiimy-howto-slide', product: product, section_id: section.id %}{%- endunless -%}
    </ul>""", "gallery: the how-to card")
    # a piece with one photo still has two slides on a phone when the card follows it: Dawn hid the counter and arrows there, so the
    # card was found only by the strip of it at the edge (the UX expert, round 5)
    s = once(s, """  if media_count == 0 or single_media_visible_mobile or section.settings.mobile_thumbnails == 'show' or section.settings.mobile_thumbnails == 'columns' and media_count < 3
    assign hide_mobile_slider = true
  endif
""", """  if media_count == 0 or single_media_visible_mobile or section.settings.mobile_thumbnails == 'show' or section.settings.mobile_thumbnails == 'columns' and media_count < 3
    assign hide_mobile_slider = true
  endif
  if media_count == 1
    capture obi_probe
      render 'obiimy-howto-slide', product: product, section_id: section.id
    endcapture
    if obi_probe != blank
      assign hide_mobile_slider = false
    endif
  endif
""", "gallery: the counter with the card")
    wr(p, s)


def slides_20261229():
    """The three slides of ours in the proportions of the client's banners that now lead the slider (29.12.2026, «часть баннеров
    обрезается на части экранов»): 5 : 2 on computers, 10 : 9 on phones (ads/ny/build_home_shopify_premium.py, ads/solo/build_horoshop.py,
    ads/edem/build_home.py). The live templates/index.json also carries the client's own two slides (added in the theme editor), so it
    is patched in place, not pushed from here; this keeps the build in step."""
    new = {"slide_newyear": ("home-slide-newyear-2027-p52.jpg", "home-slide-newyear-2027-p109.jpg"),
           "slide_1": ("home-slide-solo-store3-52.jpg", "home-slide-solo-store2-109.jpg"),       # the tag and the button in the store's manner
           "slide_0": ("home-slide-edem-store2-52.jpg", "home-slide-edem-store2-109.jpg")}       # (the experts, 29.12.2026)
    p = WORK / "templates/index.json"; head, d = jload(p); sec = d["sections"]["slideshow_home"]; B = sec["blocks"]
    for k, (dsk, mob) in new.items():
        B[k]["settings"]["image"] = "shopify://shop_images/" + dsk; B[k]["settings"]["image_mobile"] = "shopify://shop_images/" + mob
    # The client's own two banners lead the slider (added in the theme editor before 29.12.2026, copied here as they were live).
    # The base theme of 19.12 has no such slides, so a push of index.json from this build once dropped them (30.12.2026,
    # «надо вернуть новые баннеры»): keep them in the build.
    common = {"image_overlay_opacity": 0, "heading": "", "subheading": "", "button_label": "", "show_text_box": True, "box_align": "middle-center",
              "text_alignment": "center", "text_alignment_mobile": "center", "color_scheme": "scheme-1"}
    client = {"slide_tQBG7j": dict(common, image="shopify://shop_images/Obiimy_Website_banner_light_3840-1526.png",
                                   image_mobile="shopify://shop_images/Obiimy_Website_banner_light_1920-1728.png", heading_size="h1",
                                   link="shopify://collections/obiimy-light", button_style_secondary=False),
              "slide_mBpcBP": dict(common, image="shopify://shop_images/Obiimy_Website_banner_3840-1526.png",
                                   image_mobile="shopify://shop_images/Obiimy_Website_banner_1920-1728.png", heading_size="h2",
                                   link="shopify://collections/jewelry", button_style_secondary=True)}
    for k, st in client.items(): B[k] = {"type": "slide", "settings": st}
    sec["block_order"] = list(client) + [k for k in sec["block_order"] if k not in client]
    jsave(p, head, d)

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
    # 21.12.2026 (later): «на главной про основательницу больше» — the band is about the founder now. Every line is from
    # review/SITE-FACTS.md («Світлана Сніжко — профайл від клієнта», may be quoted) and obiimy.world (the poppies and the
    # hydrangeas of two prints are her paintings: /en/poklyk-dushi/, /en/probudzhennia/). No quote of hers: none exists.
    S["obi_story"] = {"type": "obiimy-story", "settings": dict(image="shopify://shop_images/about-svit.jpg", image_alt="Svitlana Snizhko, artist and founder of Obiimy", reverse=False, mat=False,
                      eyebrow="The founder", title="Svitlana Snizhko",
                      text="Obiimy means \u201chugs\u201d in Ukrainian. Artist and entrepreneur Svitlana Snizhko founded the brand during the war and develops it as a cultural project that carries Ukrainian identity into the world. Natural silk, made in Ukraine, shipped from Kyiv.",
                      link_label="Meet the founder", link="/pages/about-us#founder"),
                      "blocks": {"f1": {"type": "fact", "settings": {"title": "Artist", "text": "Her paintings became the basis of the first Obiimy collections. The poppies of \u201cPoppy Flower\u201d and the hydrangeas of \u201cSincere Feelings\u201d come from her paintings too."}},
                                 "f2": {"type": "fact", "settings": {"title": "Entrepreneur", "text": "More than fifteen years in business; she built Obiimy from scratch into an international brand."}},
                                 "f3": {"type": "fact", "settings": {"title": "Patron", "text": "A patron of the Olos Foundation since 2019 and \u201cPatron of the Year 2024\u201d. She supports Ukrainian heritage, from the Trypillia culture museum in Lehedzyne to the mosaics of Saint Sophia Cathedral in Kyiv."}}},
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
    a["blocks"] = {"obi_ship": {"type": "announcement", "settings": {"text": "Flat $20 FedEx shipping · delivery 10 days", "link": "shopify://policies/shipping-policy"}}}; a["block_order"] = ["obi_ship"]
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

def premium_20261221():
    """Premium pass and the Christmas dress of 21.12.2026 («весь дизайн и особенно карточки товара — более премиальным»,
    «новогодние и рождественские мотивы повсюду»). Styles: assets/obiimy-premium.css (always) and assets/obiimy-holiday.css
    (from snippets/obiimy-holiday.liquid, which switches itself off on 15.01.2027)."""
    p = WORK / "layout/theme.liquid"; s = rd(p)
    s = once(s, "    {{ 'obiimy-design.css' | asset_url | stylesheet_tag }}\n", "    {{ 'obiimy-design.css' | asset_url | stylesheet_tag }}\n    {{ 'obiimy-premium.css' | asset_url | stylesheet_tag }}\n    {%- render 'obiimy-holiday', place: 'head' -%}\n", "layout premium css")
    s = once(s, "    {% sections 'header-group' %}\n", "    {% sections 'header-group' %}\n    {%- render 'obiimy-holiday', place: 'header' -%}\n", "layout garland")
    s = once(s, "    {% sections 'footer-group' %}\n", "    {%- render 'obiimy-holiday', place: 'footer' -%}\n    {% sections 'footer-group' %}\n", "layout greeting")
    wr(p, s)
    # product cards: the print's name in the serif, the kind of piece in small capitals (snippets/obiimy-title.liquid)
    p = WORK / "snippets/card-product.liquid"; s = rd(p); old = "{{ card_product.title | replace: ' \"', ' “' | replace: '\"', '”' | escape }}"
    s = once(s, "              " + old + "\n            </a>\n          </h3>\n          <div class=\"card-information\">", "              {%- render 'obiimy-title', t: card_product.title, mode: 'card' -%}\n            </a>\n          </h3>\n          <div class=\"card-information\">", "card title")
    s = once(s, "                " + old + "\n              </a>\n            </h3>\n          </div>\n          <div class=\"card__badge", "                {%- render 'obiimy-title', t: card_product.title, mode: 'card' -%}\n              </a>\n            </h3>\n          </div>\n          <div class=\"card__badge", "card title no media")
    wr(p, s)
    # product page: the print collection above the title (a link), the kind as an eyebrow inside the h1, the name large
    p = WORK / "sections/main-product.liquid"; s = rd(p)
    eyebrow = ("{%- liquid\n                    assign obi_prints = 'the-call-of-the-soul,awakening,solo-a-journey-within,wild-elements,the-singing-soul' | split: ','\n"
               "                    assign obi_pc = nil\n                    for c in product.collections\n                      if obi_prints contains c.handle\n                        assign obi_pc = c\n                        break\n                      endif\n                    endfor\n                  -%}\n"
               # 29.12.2026 (the experts): the collection joins the kind in one line above the name, and a size the buyer picks
               # below is not named in it (it read «17″ × 17″» while 26″ × 26″ was chosen)
               "                  {%- liquid\n                    assign obi_sized = false\n                    for o in product.options_with_values\n"
               "                      assign on = o.name | downcase\n                      if on == 'size' and o.values.size > 1\n                        assign obi_sized = true\n                      endif\n                    endfor\n                  -%}\n")
    s = once(s, "                  <h1>{{ product.title | replace: ' \"', ' “' | replace: '\"', '”' | escape }}</h1>", "                  " + eyebrow + "                  <h1 class=\"obi-h1\">{%- render 'obiimy-title', t: product.title, mode: 'h1', pc: obi_pc, sized: obi_sized -%}</h1>", "product h1")
    s = once(s, "                    <h2 class=\"h1\">\n                      {{ product.title | escape }}\n                    </h2>", "                    <h2 class=\"h1 obi-h1\">{%- render 'obiimy-title', t: product.title, mode: 'h1' -%}</h2>", "quick-add title")
    wr(p, s)
    # one crisp corner everywhere, more air between cards
    p = WORK / "config/settings_data.json"; head, d = jload(p); c = d["current"]
    c.update(buttons_radius=2, inputs_radius=2, variant_pills_radius=2, badge_corner_radius=2, card_corner_radius=2, collection_card_corner_radius=2, blog_card_corner_radius=2, spacing_grid_horizontal=40, spacing_grid_vertical=40)
    jsave(p, head, d)
    # the logo in the middle, the menu under it
    p = WORK / "sections/header-group.json"; head, d = jload(p)
    d["sections"]["header"]["settings"]["logo_position"] = "top-center"
    jsave(p, head, d)
    # prices read «$45» and «From $68» (the art director: «$45.00 USD» looks like a price tag). The code stays for the
    # other currencies of the selector, where «$» alone could be read as US dollars.
    p = WORK / "snippets/price.liquid"; s = rd(p)
    for v in ("price", "price_min", "price_max"):
        s = once(s, f"  assign money_{v} = {v} | money\n", f"  assign money_{v} = {v} | money_without_trailing_zeros\n", f"price {v}")
    s = once(s, "  if settings.currency_code_enabled\n    assign money_price = price | money_with_currency",
                "  if settings.currency_code_enabled and cart.currency.iso_code != 'USD'\n    assign money_price = price | money_with_currency", "price code")
    s = s.replace("{% if settings.currency_code_enabled %}\n                    {{ compare_at_price | money_with_currency }}", "{% if settings.currency_code_enabled and cart.currency.iso_code != 'USD' %}\n                    {{ compare_at_price | money_with_currency }}")
    s = s.replace("{% if settings.currency_code_enabled %}\n                {{ compare_at_price | money_with_currency }}", "{% if settings.currency_code_enabled and cart.currency.iso_code != 'USD' %}\n                {{ compare_at_price | money_with_currency }}")
    s = s.replace("{{ compare_at_price | money }}", "{{ compare_at_price | money_without_trailing_zeros }}")
    wr(p, s)
    # the cart (drawer and page) in the same dress (the art director, round 2): the two-part title, «$45», the total «$65 USD»
    money_re = re.compile(r"\| money(\s*-?\}\})")
    for f, old in (("snippets/cart-drawer.liquid", "{{- item.product.title | replace: ' \"', ' “' | replace: '\"', '”' | escape -}}"),
                   ("sections/main-cart-items.liquid", "{{ item.product.title | replace: ' \"', ' “' | replace: '\"', '”' | escape }}")):
        p = WORK / f; s = rd(p)
        s = once(s, old, "{%- render 'obiimy-title', t: item.product.title, mode: 'card' -%}", f"cart title {f}")
        s = money_re.sub(r"| money_without_trailing_zeros\1", s)
        s = s.replace("{{ cart.total_price | money_with_currency }}", "{% if cart.currency.iso_code == 'USD' %}{{ cart.total_price | money_without_trailing_zeros }} USD{% else %}{{ cart.total_price | money_with_currency }}{% endif %}")
        wr(p, s)
    # the New Year slide redrawn in the store's type (ads/ny/build_home_shopify_premium.py; the old files stay in Files)
    p = WORK / "templates/index.json"; head, d = jload(p); n = 0
    for sec in d["sections"].values():
        for b in (sec.get("blocks") or {}).values():
            st = b.get("settings", {})
            if st.get("image") == "shopify://shop_images/home-slide-newyear-2027-v2.jpg":
                st["image"] = "shopify://shop_images/home-slide-newyear-2027-premium.jpg"; n += 1
            if st.get("image_mobile") == "shopify://shop_images/home-slide-newyear-2027-mobile-tall.jpg":
                st["image_mobile"] = "shopify://shop_images/home-slide-newyear-2027-premium-mobile.jpg"; n += 1
    assert n == 2, f"new year slide: {n}"
    jsave(p, head, d)
    # footer: «Newsletter», no «Powered by Shopify»
    p = WORK / "sections/footer-group.json"; head, d = jload(p)
    for sec in d["sections"].values():
        if sec.get("settings", {}).get("newsletter_heading") == "Subscribe to our emails": sec["settings"]["newsletter_heading"] = "Newsletter"
    jsave(p, head, d)
    p = WORK / "sections/footer.liquid"; s = rd(p)
    s = once(s, "        <small class=\"copyright__content\">{{ powered_by_link }}</small>", "", "powered by")
    wr(p, s)

def luxe_20261222():
    """The boutique pass of 22.12.2026 (the client: «меню, карточки товара и сетку товаров сделаем подобно
    tsviteteren.com/collections/rings, и в целом всё премиальнее»). Styles: assets/obiimy-luxe.css; the menu:
    snippets/obiimy-mega-menu.liquid; hover-to-open: assets/obiimy-shop.js."""
    p = WORK / "layout/theme.liquid"; s = rd(p)
    s = once(s, "    {{ 'obiimy-premium.css' | asset_url | stylesheet_tag }}\n", "    {{ 'obiimy-premium.css' | asset_url | stylesheet_tag }}\n    {{ 'obiimy-luxe.css' | asset_url | stylesheet_tag }}\n", "layout luxe css")
    wr(p, s)
    # one header row: the menu on the left, the logo in the middle, the icons on the right; the menus as full-width panels
    p = WORK / "sections/header-group.json"; head, d = jload(p)
    d["sections"]["header"]["settings"].update(logo_position="middle-center", menu_type_desktop="mega", padding_top=8, padding_bottom=8)
    jsave(p, head, d)
    p = WORK / "sections/header.liquid"; s = rd(p)
    s = once(s, "          render 'header-mega-menu'\n", "          render 'obiimy-mega-menu'\n", "header menu snippet")
    wr(p, s)
    # «Search» as a word on the desktop (the magnifier stays on phones)
    p = WORK / "snippets/header-search.liquid"; s = rd(p)
    s = once(s, "      <span>\n        <span class=\"svg-wrapper\">\n          {{- 'icon-search.svg' | inline_asset_content -}}",
                "      <span>\n        <span class=\"obi-search-label\">{{ 'general.search.search' | t }}</span>\n        <span class=\"svg-wrapper\">\n          {{- 'icon-search.svg' | inline_asset_content -}}", "search label")
    wr(p, s)
    # cards: a 4:5 frame; a square or wide first picture (a piece laid flat on white) is shown whole, a tall one (worn) fills it
    p = WORK / "snippets/card-product.liquid"; s = rd(p)
    s = once(s, "alt=\"{{ card_product.featured_media.alt | escape }}\"\n                class=\"motion-reduce\"",
                "alt=\"{{ card_product.featured_media.alt | escape }}\"\n                class=\"motion-reduce{% if card_product.featured_media.aspect_ratio > 0.9 %} obi-contain{% endif %}\"", "card img 1")
    # (the hover picture — mostly the piece worn — always fills the frame: obiimy-luxe.css)
    old = 'sizes="(min-width: {{ settings.page_width }}px) {{ settings.page_width | minus: 130 | divided_by: 4 }}px, (min-width: 990px) calc((100vw - 130px) / 4), (min-width: 750px) calc((100vw - 120px) / 3), calc((100vw - 35px) / 2)"'
    if s.count(old) != 3: raise SystemExit("patch card sizes: %d" % s.count(old))
    s = s.replace(old, 'sizes="(min-width: 990px) calc((100vw - 9rem) / 3), (min-width: 750px) calc((100vw - 8rem) / 3), calc((100vw - 4rem) / 2)"')
    # the «+» of the phone layout inside both quick-add buttons
    s = once(s, "                  {{ 'products.product.choose_options' | t }}\n                  {%- if horizontal_quick_add -%}", "                  {{ 'products.product.choose_options' | t }}\n                  <span class=\"obi-qa-plus\" aria-hidden=\"true\"></span>\n                  {%- if horizontal_quick_add -%}", "card plus options")
    s = once(s, "                    <span class=\"sold-out-message hidden\">\n                      {{ 'products.product.sold_out' | t }}\n                    </span>\n                    {%- if horizontal_quick_add -%}\n                      <span class=\"icon-wrap\">\n                        {{- 'icon-plus.svg' | inline_asset_content -}}",
                "                    <span class=\"sold-out-message hidden\">\n                      {{ 'products.product.sold_out' | t }}\n                    </span>\n                    <span class=\"obi-qa-plus\" aria-hidden=\"true\"></span>\n                    {%- if horizontal_quick_add -%}\n                      <span class=\"icon-wrap\">\n                        {{- 'icon-plus.svg' | inline_asset_content -}}", "card plus add")
    # «Sale» / «Sold out» as a word beside the price (the picture badges are hidden in obiimy-luxe.css)
    s = once(s, "            {% render 'price', product: card_product, price_class: '', show_compare_at_price: true %}\n            {%- if card_product.quantity_price_breaks_configured? -%}",
                "            {% render 'price', product: card_product, price_class: '', show_compare_at_price: true %}\n            {%- if card_product.available == false -%}<span class=\"obi-flag\">{{ 'products.product.sold_out' | t }}</span>{%- elsif card_product.compare_at_price > card_product.price -%}<span class=\"obi-flag\">{{ 'products.product.on_sale' | t }}</span>{%- endif -%}\n            {%- if card_product.quantity_price_breaks_configured? -%}", "card flag")
    wr(p, s)
    # an older hover handler in global.js shut a panel the moment the pointer left the word (before it reached the panel)
    # and made the first tap on a touch laptop open-and-close it; the new menu has its own (obiimy-shop.js)
    p = WORK / "assets/global.js"; s = rd(p)
    s = once(s, "document.addEventListener('DOMContentLoaded', () => {\n  if (window.innerWidth >= 990) {\n    document.querySelectorAll('header-menu details')",
                "document.addEventListener('DOMContentLoaded', () => {\n  if (window.innerWidth >= 990 && !document.querySelector('.obi-nav')) {\n    document.querySelectorAll('header-menu details')", "old hover menus")
    wr(p, s)
    # a page of flat-laid pieces (≥ 60 % square first pictures, e.g. Scarf, Pocket square) gets square frames:
    # in a 4:5 frame they left a white band above the first row; print collections (models, 2:3) keep 4:5
    p = WORK / "sections/main-collection-product-grid.liquid"; s = rd(p)
    s = once(s, '            <ul\n              id="product-grid"\n              data-id="{{ section.id }}"\n              class="\n                grid product-grid grid--{{ section.settings.columns_mobile }}-col-tablet-down',
                '            {%- liquid\n              assign obi_n = 0\n              assign obi_sq = 0\n              for p in collection.products\n                assign obi_n = obi_n | plus: 1\n                if p.featured_media.aspect_ratio > 0.9\n                  assign obi_sq = obi_sq | plus: 1\n                endif\n              endfor\n              assign obi_sq10 = obi_sq | times: 10\n              assign obi_n6 = obi_n | times: 6\n            -%}\n'
                '            <ul\n              id="product-grid"\n              data-id="{{ section.id }}"\n              class="\n                grid product-grid{% if obi_n > 0 and obi_sq10 >= obi_n6 %} obi-grid--square{% endif %} grid--{{ section.settings.columns_mobile }}-col-tablet-down', "square grid")
    wr(p, s)
    # breadcrumbs above a collection's title
    p = WORK / "sections/main-collection-banner.liquid"; s = rd(p)
    crumbs = ("      {%- assign obi_prints = 'the-call-of-the-soul,awakening,solo-a-journey-within,wild-elements,the-singing-soul' | split: ',' -%}\n"
              "      <nav class=\"obi-crumbs\" aria-label=\"Breadcrumbs\">\n"
              "        <a href=\"{{ routes.root_url }}\">Home</a><span class=\"obi-crumbs__sep\" aria-hidden=\"true\">/</span>\n"
              "        {%- if obi_prints contains collection.handle -%}<a href=\"{{ routes.collections_url }}/collections\">Collections</a><span class=\"obi-crumbs__sep\" aria-hidden=\"true\">/</span>\n"
              "        {%- elsif collection.handle != 'all' and collection.handle != 'collections' -%}<a href=\"{{ routes.all_products_collection_url }}\">Catalog</a><span class=\"obi-crumbs__sep\" aria-hidden=\"true\">/</span>{%- endif -%}\n"
              "        <span aria-current=\"page\">{{ collection.title | escape }}</span>\n"
              "      </nav>\n")
    s = once(s, "      <h1 class=\"collection-hero__title\">", crumbs + "      <h1 class=\"collection-hero__title\">", "crumbs")
    wr(p, s)
    # three large pictures a row on collection pages and in search, the 4:5 frame everywhere a card is shown
    for f, cols in (("templates/collection.json", 3), ("templates/collection.newyear.json", 3), ("templates/search.json", 3), ("templates/product.json", None), ("templates/index.json", None)):
        p = WORK / f; head, d = jload(p); n = 0
        for sec in d["sections"].values():
            st = sec.get("settings", {})
            if sec.get("type") in ("main-collection-product-grid", "main-search", "related-products", "featured-collection") and "image_ratio" in st:
                st["image_ratio"] = "portrait"; n += 1
                if cols: st["columns_desktop"] = cols
        assert n, f
        jsave(p, head, d)

def menu_20261228():
    """The menu a little darker and easier to read (28.12.2026, the client: «чуть-чуть увеличь контрастность и читабельность
    меню»). The body font (Assistant) was loaded in 400 and 700 only, so a 500 or 600 rule fell back to one of those; the
    medium and semi-bold faces are added here (font_modify gives nothing where the library has no such weight, and then
    nothing is printed). The menu rules themselves are in assets/obiimy-luxe.css («2b. Menu legibility»)."""
    p = WORK / "layout/theme.liquid"; s = rd(p)
    s = once(s, "      {{ body_font_bold | font_face: font_display: 'swap' }}\n",
             "      {{ body_font_bold | font_face: font_display: 'swap' }}\n"
             "      {%- assign obi_font_500 = settings.type_body_font | font_modify: 'weight', '500' -%}{%- if obi_font_500 -%}{{ obi_font_500 | font_face: font_display: 'swap' }}{%- endif -%}\n"
             "      {%- assign obi_font_600 = settings.type_body_font | font_modify: 'weight', '600' -%}{%- if obi_font_600 -%}{{ obi_font_600 | font_face: font_display: 'swap' }}{%- endif -%}\n",
             "layout menu font weights")
    wr(p, s)

def faux_20261222():
    """22.12.2026 (the client: «у нас новая коллекция … её надо на шопифай везде вывести»): the collection «Faux Silk Scarves»
    (faux-silk-scarves, made by the client in the admin: products with A-codes, $18–45) gets a row of its own on the home page,
    right after the print collections, with the settings of Bestsellers. The menus — Catalog and Collections of the main menu,
    the footer catalog — are store data, not theme files: set through the Admin API (menuUpdate), see README.
    The client renamed the collection «Lightweight Scarves» the same evening (handle unchanged); menu items and this title
    keep their own text, so both were renamed by hand.
    28.12.2026 (the client: «поменяем и урл тоже на новый», the line is OBIIMY Light): the row shows obiimy-light; faux-silk-scarves
    (the same 16 products) is off the online store and /collections/faux-silk-scarves redirects to /collections/obiimy-light.
    Later the same day the catalog menu item went back to faux-silk-scarves (published again, redirect removed); this row stays on obiimy-light.
    The row and the menu items are titled «Obiimy Light», as the collection (the client, the same day)."""
    p = WORK / "templates/index.json"; head, d = jload(p); S = d["sections"]
    sec = json.loads(json.dumps(S["featured_collection_QNLK4h"])); sec.pop("name", None)
    sec["settings"].update(collection="obiimy-light", title="Obiimy Light", products_to_show=4, show_view_all=True,
                          image_ratio="square")   # flat packshots on white: a 4:5 frame left an empty band above them
    S["obi_faux"] = sec
    o = [k for k in d["order"] if k != "obi_faux"]; o.insert(o.index("collection_list_prints") + 1, "obi_faux"); d["order"] = o
    jsave(p, head, d)

def changed():
    out = []
    for f in sorted(WORK.rglob("*")):
        if not f.is_file(): continue
        rel = f.relative_to(WORK); b = BASE / rel
        if not b.exists() or b.read_bytes() != f.read_bytes(): out.append(str(rel))
    return out

def changed_against(snap):
    """Files of the build that differ from a download of the target theme (only what this push really changes)."""
    out = []; bl = snap / "_binary.txt"
    skip = set(rd(bl).split()) if bl.exists() else set()        # fonts and pictures a download did not fetch: never re-sent as text
    for f in sorted(WORK.rglob("*")):
        if not f.is_file(): continue
        rel = f.relative_to(WORK); b = snap / rel
        if str(rel) in skip: continue
        if not b.exists(): out.append(str(rel)); continue
        if b.read_bytes() == f.read_bytes(): continue
        if rel.suffix == ".json":
            try:
                if jload(b)[1] == jload(f)[1]: continue          # same data, other key order (Shopify re-serialises)
            except ValueError: pass
        out.append(str(rel))
    return out

def download(theme, dest):
    """Every text file of a theme into dest (binary assets — fonts, pictures — are listed in dest/_binary.txt, not fetched)."""
    sys.path.insert(0, str(ROOT / "shopify")); import shop
    dest = pathlib.Path(dest); after = None; n = 0; binary = []
    while True:
        r = shop.gql("query($id: ID!, $a: String) { theme(id: $id) { files(first: 250, after: $a) { nodes { filename body { __typename ... on OnlineStoreThemeFileBodyText { content } } } pageInfo { hasNextPage endCursor } } } }", {"id": theme, "a": after})["theme"]["files"]
        for f in r["nodes"]:
            if f["body"]["__typename"] == "OnlineStoreThemeFileBodyText": wr(dest / f["filename"], f["body"]["content"]); n += 1
            else: binary.append(f["filename"])
        if not r["pageInfo"]["hasNextPage"]: break
        after = r["pageInfo"]["endCursor"]
    wr(dest / "_binary.txt", "\n".join(binary) + "\n")
    print(dest, n, "text files,", len(binary), "binary")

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
    elif a[:1] == ["download"]: download(a[1], a[2])
    else: raise SystemExit(__doc__)
