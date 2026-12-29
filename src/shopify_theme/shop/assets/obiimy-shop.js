/* OBIIMY — storefront additions for the advertisers' list of 19.12.2026. Source: src/shopify_theme/shop/assets/obiimy-shop.js.
   Nothing here adds to the cart or talks to checkout on its own path: the sticky bar presses the theme's own button, the
   cart suggestion uses the theme's own /cart/add endpoint and the drawer's own re-render. */
(function () {
  'use strict';
  var root = (window.Shopify && Shopify.routes && Shopify.routes.root) || '/';
  /* a print's name for comparing: lower case, straight quotes, no leading article — «The Awakening» and «Awakening» are one print */
  var norm = function (s) { return String(s || '').toLowerCase().replace(/[“”«»„]/g, '"').replace(/[’‘]/g, "'").replace(/\s+/g, ' ').trim(); };
  var bare = function (s) { return norm(s).replace(/^the\s+/, ''); };
  var printOf = function (title) { var m = norm(title).match(/"([^"]+)"/); return m ? bare(m[1]) : ''; };
  /* typographic quotes for a title on screen (21.12.2026): «"The Awakening"» → «“The Awakening”» */
  var curly = function (s) { return String(s || '').replace(/(^|[\s(])"/g, '$1\u201c').replace(/"/g, '\u201d'); };
  // 21.12.2026: the same split as snippets/obiimy-title.liquid — the print's name (serif) and the kind of piece (small caps)
  var splitTitle = function (s) {
    s = String(s || '').replace(/[\u201c\u201d\u00ab\u00bb]/g, '"');
    var i = s.indexOf('"'), j = i < 0 ? -1 : s.indexOf('"', i + 1);
    if (i < 0 || j < 0 || j === i + 1 || /\d$/.test(s.slice(0, i))) return { name: curly(s), kind: '' };   // 55"x2": an inch mark
    var kind = s.slice(0, i).trim(), name = s.slice(i + 1, j).trim(), rest = s.slice(j + 1).trim();
    if (rest.charAt(0) === '"') rest = rest.slice(1).trim();
    if (rest.charAt(0) === ',') rest = rest.slice(1).trim();
    if (/^premium /i.test(kind)) { kind = kind.slice(8); kind = kind.charAt(0).toUpperCase() + kind.slice(1); }
    if (rest) {
      rest = rest.replace(/ \(/g, ' \u00b7 ').replace(/[()]/g, '').trim();
      var w = rest.split(' ')[0].toLowerCase(), kl = kind.split(' ').pop().toLowerCase(), joins = ['with', 'of', 'and', 'for'];
      kind += (joins.indexOf(w) > -1 || joins.indexOf(kl) > -1 ? ' ' : ' \u00b7 ') + rest;
    }
    kind = kind.replace(/"x/g, '\u2033\u00a0\u00d7\u00a0').replace(/"/g, '\u2033');
    return { name: name, kind: kind };
  };
  var cache = {};
  /* every product whose title carries this print's name in quotes (storefront search → sections/obiimy-print-results.liquid) */
  function samePrint(name) {
    var key = bare(name); if (!key) return Promise.resolve([]);
    if (!cache[key]) {
      var page = function (n, acc) {                                   // 50 results a page; a common word («Energy») can fill the first one
        return fetch(root + 'search?type=product&options[prefix]=last&q=' + encodeURIComponent(key) + '&page=' + n + '&section_id=obiimy-print-results', { headers: { Accept: 'text/html' } })
          .then(function (r) { if (!r.ok) throw new Error('search ' + r.status); return r.text(); })
          .then(function (html) {
            var doc = new DOMParser().parseFromString(html, 'text/html'); var el = doc.querySelector('[data-obi-print-results]');
            var list = el ? JSON.parse(el.textContent) : [];
            acc = acc.concat(list);
            return (list.length >= 50 && n < 3) ? page(n + 1, acc) : acc;
          });
      };
      cache[key] = page(1, []).then(function (list) { return list.filter(function (p) { return p && printOf(p.title) === key; }); });
      cache[key].catch(function () { delete cache[key]; });
    }
    return cache[key];
  }

  /* ---------- 1. Sticky "Add to cart" bar on product pages ---------- */
  function sticky() {
    var bar = document.querySelector('[data-obi-sticky]');
    if (!bar) return;
    var sid = bar.getAttribute('data-section');
    var main = document.getElementById('ProductSubmitButton-' + sid);
    if (!main) return;
    document.body.appendChild(bar);                                    // out of the product column: position:fixed must not be clipped
    var btn = bar.querySelector('[data-obi-sticky-btn]');
    var priceBox = bar.querySelector('[data-obi-sticky-price]');
    var wasBox = bar.querySelector('[data-obi-sticky-was]');
    var varBox = bar.querySelector('[data-obi-sticky-variant]');
    function sync() {
      main = document.getElementById('ProductSubmitButton-' + sid) || main;
      var label = main.querySelector('span');
      btn.textContent = (label ? label.textContent : main.textContent).trim();
      btn.setAttribute('aria-disabled', main.disabled ? 'true' : 'false');
      btn.classList.toggle('is-off', !!main.disabled);
      var box = document.getElementById('price-' + sid);
      var onSale = box && box.querySelector('.price--on-sale');
      var price = box && (onSale ? box.querySelector('.price__sale .price-item--sale') : box.querySelector('.price__regular .price-item--regular'));
      var was = box && onSale ? box.querySelector('.price__sale s.price-item--regular, .price__sale .price-item--regular') : null;
      priceBox.textContent = price ? price.textContent.trim() : '';
      wasBox.textContent = was ? was.textContent.trim() : ''; wasBox.hidden = !was;
      var picked = Array.prototype.map.call(document.querySelectorAll('#MainProduct-' + sid + ' variant-selects input[type=radio]:checked'), function (i) { return i.value; });
      var sel = Array.prototype.map.call(document.querySelectorAll('#MainProduct-' + sid + ' variant-selects select'), function (s) { return s.value; });
      var v = picked.concat(sel).join(' · ').replace(/"\s*x\s*/g, '″ × ').replace(/"/g, '″');   // 26"x26" → 26″ × 26″, as on the size buttons
      varBox.textContent = (v && document.querySelectorAll('#MainProduct-' + sid + ' variant-selects input[type=radio], #MainProduct-' + sid + ' variant-selects option').length > 1) ? v + ' · ' : '';
    }
    btn.addEventListener('click', function () {
      main = document.getElementById('ProductSubmitButton-' + sid) || main;
      if (main.disabled) {                                             // sold out or no such variant: take the visitor to the choice of size
        var pick = document.querySelector('#MainProduct-' + sid + ' variant-selects') || main;
        pick.scrollIntoView({ block: 'center', behavior: 'smooth' }); return;
      }
      main.click();
    });
    var shown = null;
    function toggle(show) {
      if (show === shown) return;
      shown = show; bar.hidden = false;
      bar.classList.toggle('is-on', show);
      if (show) bar.removeAttribute('inert'); else bar.setAttribute('inert', '');
      document.documentElement.classList.toggle('obi-sticky-on', show);
    }
    toggle(false);
    if ('IntersectionObserver' in window) {
      // the bar is ~72 px tall: the page's own button counts as visible only when it is fully clear of the bar
      new IntersectionObserver(function (es) { toggle(es[0].intersectionRatio < 1); }, { threshold: [0, 0.5, 1], rootMargin: '0px 0px -76px 0px' }).observe(main);
    } else { toggle(true); }
    sync();
    var info = document.getElementById('ProductInfo-' + sid) || document.querySelector('product-info');
    if (info && 'MutationObserver' in window) {
      var t; new MutationObserver(function () { clearTimeout(t); t = setTimeout(sync, 60); }).observe(info, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['disabled'] });
    }
  }

  /* ---------- 2. "The same print in other pieces" ---------- */
  function family() {
    var box = document.querySelector('[data-obi-family]');
    if (!box) return;
    var name = box.getAttribute('data-print'); var grid = box.querySelector('[data-obi-family-grid]');
    if (!name || !grid) return;
    var id = String(box.getAttribute('data-product-id')); var limit = parseInt(box.getAttribute('data-limit'), 10) || 8;
    var onlyLink = function () {                                       // nothing found or the search failed: keep the link to the collection
      var more = box.querySelector('.obi-family__more'); if (!more) return;
      ['.obi-family__title', '.obi-family__sub'].forEach(function (s) { var e = box.querySelector(s); if (e) e.remove(); });
      grid.remove(); more.classList.add('obi-family__more--solo'); box.hidden = false;
    };
    samePrint(name).then(function (all) {
      var list = all.filter(function (p) { return String(p.id) !== id && p.available; }).slice(0, limit);
      if (!list.length) return onlyLink();
      list.forEach(function (p) {
        var li = document.createElement('li'); li.className = 'obi-family__item';
        var a = document.createElement('a'); a.href = p.url; a.className = 'obi-family__link';
        var w = document.createElement('span'); w.className = 'obi-family__img';
        if (p.image) {
          var img = document.createElement('img'); img.src = p.image; img.alt = p.alt || p.title; img.loading = 'lazy'; img.width = 480; img.height = 480; w.appendChild(img);
          (function (img, w) { var mark = function () { if (img.naturalWidth / img.naturalHeight > 0.9 || onSweep(img)) w.classList.add('obi-family__img--flat'); familyRows(); };
            if (img.complete && img.naturalWidth) mark(); else img.addEventListener('load', mark, { once: true }); })(img, w);
        }
        if (p.image && p.hover) { var hv = document.createElement('img'); hv.src = p.hover; hv.alt = ''; hv.loading = 'lazy'; hv.width = 480; hv.height = 480; hv.className = 'obi-family__hover'; w.appendChild(hv); w.classList.add('obi-family__img--hover'); }
        // 29.12.2026 (the experts): the heading names the print, so a card leads with the kind of piece, as the store's grid cards do
        var t = document.createElement('span'); t.className = 'obi-family__name'; var tt = splitTitle(p.title);
        var tn = document.createElement('span'); tn.className = 'obi-t__name'; tn.textContent = tt.kind || tt.name; t.appendChild(tn);
        if (tt.kind) { var hid = document.createElement('span'); hid.className = 'visually-hidden'; hid.textContent = ' — ' + tt.name; t.appendChild(hid); }
        var pr = document.createElement('span'); pr.className = 'obi-family__price';
        if (p.varies) pr.appendChild(document.createTextNode('From ')); var now = document.createElement('span'); now.className = 'obi-family__now'; now.textContent = p.price_text; pr.appendChild(now);
        if (p.compare > p.price && !p.varies) { var s = document.createElement('s'); s.textContent = p.compare_text; pr.appendChild(document.createTextNode(' ')); pr.appendChild(s); }
        a.appendChild(w); a.appendChild(t); a.appendChild(pr); li.appendChild(a); grid.appendChild(li);
      });
      grid.style.setProperty('--obi-n', String(list.length <= 6 ? list.length : Math.ceil(list.length / Math.ceil(list.length / 6))));
      box.hidden = false;
    }).catch(onlyLink);
  }

  /* ---------- 3. One suggested product in the cart drawer ---------- */
  /* piece kinds by the words of a title: a set that holds a twilly and a scrunchie is not offered a scrunchie */
  var KINDS = [['scrunchie'], ['twilly', 'twill'], ['pocket square', 'pache'], ['scarf', 'shawl'], ['mask'], ['turban'], ['pillowcase'], ['ring', 'hoop'], ['shirt'], ['pajama']];
  var kindsOf = function (title) { var t = norm(title); return KINDS.map(function (g, i) { return g.some(function (w) { return t.indexOf(w) !== -1; }) ? i : -1; }).filter(function (i) { return i >= 0; }); };
  if (!customElements.get('obi-cart-upsell')) {
    customElements.define('obi-cart-upsell', class extends HTMLElement {
      connectedCallback() {
        var self = this; if (this.dataset.done) return;
        try { if (sessionStorage.getItem('obi-upsell-used')) return; } catch (e) {}
        var drawer = this.closest('cart-drawer'); if (!drawer) return;
        var go = function () { if (self.dataset.done) return; self.dataset.done = '1'; self.load(); };
        if (drawer.classList.contains('active')) return go();           // the drawer was re-rendered while open
        var mo = new MutationObserver(function () { if (drawer.classList.contains('active')) { mo.disconnect(); go(); } });
        mo.observe(drawer, { attributes: true, attributeFilter: ['class'] });
      }
      load() {
        var self = this; var pid = this.getAttribute('data-product-id'); if (!pid) return;
        var inCart = (this.getAttribute('data-in-cart') || '').split(',');
        var titles = []; try { titles = JSON.parse(this.getAttribute('data-titles') || '[]'); } catch (e) {}
        var have = {}; titles.forEach(function (t) { kindsOf(t).forEach(function (k) { have[k] = 1; }); });
        var name = printOf(titles[0] || '');
        var related = function () {
          fetch(root + 'recommendations/products.json?product_id=' + pid + '&limit=6&intent=related').then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
            var p = ((d && d.products) || []).filter(function (x) { return x.available && inCart.indexOf(String(x.id)) === -1; })[0]; if (!p) return;
            var v = (p.variants || []).filter(function (x) { return x.available; })[0]; if (!v) return;
            var money = function (c) { return String(window.obiMoneyFormat || '${{amount}}').replace(/\{\{\s*amount[a-z_]*\s*\}\}/, c % 100 ? (c / 100).toFixed(2) : String(c / 100)); };
            self.show({ title: p.title, url: p.url, image: p.featured_image ? p.featured_image + (String(p.featured_image).indexOf('?') === -1 ? '?' : '&') + 'width=200' : '', variant: v.id, variant_title: v.title, variant_price_text: money(v.price), variants: (p.variants || []).length });
          }).catch(function () {});
        };
        if (!name) return related();
        samePrint(name).then(function (all) {
          var list = all.filter(function (p) { return p.available && p.variant && inCart.indexOf(String(p.id)) === -1 && !kindsOf(p.title).some(function (k) { return have[k]; }); });
          list.sort(function (x, y) { return x.price - y.price; });
          if (!list.length) return related();
          self.show(list[0]);
        }).catch(related);
      }
      show(p) {
        var self = this;
        this.innerHTML = '<p class="obi-upsell__eyebrow">Add a piece — shipping stays the same</p><div class="obi-upsell__row"><a class="obi-upsell__img"><img alt="" loading="lazy" width="80" height="80"></a><div class="obi-upsell__body"><a class="obi-upsell__name"></a><span class="obi-upsell__price"><span class="obi-upsell__vt"></span><span class="obi-upsell__amount"></span></span></div><button type="button" class="obi-upsell__btn button button--secondary">Add</button></div><p class="obi-upsell__err" role="alert" hidden></p>';
        var href = String(p.url || '').split('?')[0];
        var a = this.querySelector('.obi-upsell__img'); if (p.image) { var im = a.querySelector('img'); im.src = p.image; im.alt = p.title; a.href = href; } else { a.remove(); }
        var n = this.querySelector('.obi-upsell__name'), ut = splitTitle(p.title); n.textContent = ''; n.href = href;
        var un = document.createElement('span'); un.className = 'obi-t__name'; un.textContent = ut.name; n.appendChild(un);
        if (ut.kind) { var uk = document.createElement('span'); uk.className = 'obi-t__kind'; uk.textContent = ut.kind; n.appendChild(document.createTextNode(' ')); n.appendChild(uk); }
        this.querySelector('.obi-upsell__vt').textContent = p.variants > 1 ? p.variant_title + ' · ' : '';
        this.querySelector('.obi-upsell__amount').textContent = p.variant_price_text;
        var b = this.querySelector('.obi-upsell__btn'); b.setAttribute('aria-label', 'Add ' + p.title + ' to cart');
        b.addEventListener('click', function () { if (!b.disabled) self.add(p.variant, b); });
        this.hidden = false;
      }
      add(variantId, b) {
        var self = this; var drawer = document.querySelector('cart-drawer');
        var sections = drawer && drawer.getSectionsToRender ? drawer.getSectionsToRender().map(function (s) { return s.id; }) : [];
        var fail = function (msg) { var e = self.querySelector('.obi-upsell__err'); e.textContent = msg || 'Could not add this item. Please try again.'; e.hidden = false; b.disabled = false; b.classList.remove('loading'); };
        b.disabled = true; b.classList.add('loading');
        fetch((window.routes && window.routes.cart_add_url ? window.routes.cart_add_url : '/cart/add') + '.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest' }, body: JSON.stringify({ items: [{ id: variantId, quantity: 1 }], sections: sections, sections_url: window.location.pathname }) })
          .then(function (r) { return r.json(); }).then(function (d) {
            if (d.status) return fail(d.description || d.message);
            try { sessionStorage.setItem('obi-upsell-used', '1'); } catch (e) {}     // one suggestion per visit: after it is taken, no new one replaces it
            if (drawer && d.sections && drawer.renderContents) { drawer.renderContents(d); }
            else { window.location.href = (window.routes && window.routes.cart_url) || '/cart'; }
          }).catch(function () { fail(); });
      }
    });
  }

  /* ---------- 4. "Continue shopping" in the cart drawer ---------- */
  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target.closest('[data-obi-drawer-close]') : null; if (!t) return;
    var d = t.closest('cart-drawer'); if (d && d.close) { e.preventDefault(); d.close(); }
  });

  /* ---------- 5. The desktop menu panels open on hover, as in a boutique (22.12.2026) ----------
     Dawn opens them on click (details/summary); with a mouse they now open when the pointer rests on the word and close
     a moment after it leaves the word and the panel. The keyboard and touch keep Dawn's click behaviour. */
  function hoverMenus() {
    if (!window.matchMedia || !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    var menus = Array.prototype.slice.call(document.querySelectorAll('.obi-nav header-menu'));
    menus.forEach(function (m) {
      var d = m.querySelector('details'), sum = d && d.querySelector('summary'), t = null, w = null; if (!d || !sum) return;
      function open() {
        clearTimeout(t);
        menus.forEach(function (o) { var od = o.querySelector('details'); if (od && od !== d && od.hasAttribute('open')) { od.removeAttribute('open'); var os = od.querySelector('summary'); if (os) os.setAttribute('aria-expanded', 'false'); } });
        if (!d.hasAttribute('open')) { d.setAttribute('open', ''); sum.setAttribute('aria-expanded', 'true'); }
      }
      function shut() { clearTimeout(t); t = setTimeout(function () { d.removeAttribute('open'); sum.setAttribute('aria-expanded', 'false'); }, 220); }
      /* while another panel is open, a word opens its own only after the pointer rests on it for 150 ms:
         a diagonal move from «Collections» to its far tiles crosses «Catalog» without switching panels */
      function another() { return menus.some(function (o) { var od = o.querySelector('details'); return od && od !== d && od.hasAttribute('open'); }); }
      m.addEventListener('mouseenter', function () { if (window.innerWidth < 1200) return; clearTimeout(w); if (another() && !d.hasAttribute('open')) w = setTimeout(open, 150); else open(); });
      m.addEventListener('mouseleave', function () { if (window.innerWidth < 1200) return; clearTimeout(w); shut(); });
      /* a mouse click on the word keeps the panel open (it is already open from the hover); Enter/Space still toggle */
      sum.addEventListener('click', function (e) { if (e.detail > 0 && window.innerWidth >= 1200 && d.hasAttribute('open')) { e.preventDefault(); clearTimeout(t); setTimeout(function () { sum.setAttribute('aria-expanded', 'true'); }); } });
    });
  }

  /* the product gallery laid out on wide screens (29.12.2026, obiimy-luxe.css 2d): the first photo spans the gallery, the others
     take half of it. A size switch moves that size's photo to the top; the image sizes follow, so the new first photo loads large
     (it kept the half-size file and was soft). Two photos are one pair; a photo left alone at the end spans the gallery too. */
  function gallerySizes() {
    var list = document.querySelector('.product--columns .product__media-list');
    if (!list) return;
    var fix = function () {
      var items = Array.prototype.filter.call(list.children, function (li) { return li.classList.contains('product__media-item'); });
      var n = items.length;
      items.forEach(function (li, i) {
        var img = li.querySelector('img'); if (!img || !img.sizes) return;
        var wide = n !== 2 && (i === 0 || (i === n - 1 && i % 2 === 1));
        var next = img.sizes.replace(/\(min-width: 990px\) \d+vw/, '(min-width: 990px) ' + (wide ? '64vw' : '32vw'));
        if (next !== img.sizes) img.sizes = next;
      });
    };
    fix();
    new MutationObserver(fix).observe(list, { childList: true });
  }

  /* a square photo shown whole in a taller frame (29.12.2026, the UX expert): the band above or below it takes the colour of the
     photo's own edge, so the frame reads as the photo's background, not a box on the page; a square photo without a plain backdrop at
     its edges is not a flat piece on a sweep, and fills the frame instead. The photos come from this shop's own /cdn path (same
     origin), so a canvas may read them; anything else is left as it was. */
  function galleryMats() {
    var list = document.querySelector('.product__media-wrapper .product__media-list');
    if (!list) return;
    var cv = document.createElement('canvas'), cx = cv.getContext('2d', { willReadFrequently: true });
    if (!cx) return;
    var focus = {};   // media id → horizontal crop that keeps the face in frame (metafield obiimy.media_focus, src/shopify_focus.py)
    try { focus = JSON.parse(list.closest('.product__media-wrapper').getAttribute('data-obi-focus') || '{}') || {}; } catch (e) { focus = {}; }
    /* a region of the photo squeezed into cols x rows samples: its average colour, and whether it is one light colour (a backdrop)
       or not (a model, a print, a scarf's hem) */
    var region = function (img, x, y, w, h, cols, rows, tol) {
      cv.width = cols; cv.height = rows; cx.clearRect(0, 0, cols, rows);
      cx.drawImage(img, x, y, w, h, 0, 0, cols, rows);
      var d = cx.getImageData(0, 0, cols, rows).data, n = cols * rows, lo = [255, 255, 255], hi = [0, 0, 0], sum = [0, 0, 0];
      for (var k = 0; k < n; k++) for (var c = 0; c < 3; c++) { var v = d[k * 4 + c]; sum[c] += v; if (v < lo[c]) lo[c] = v; if (v > hi[c]) hi[c] = v; }
      var avg = sum.map(function (v) { return Math.round(v / n); });
      return { rgb: 'rgb(' + avg.join(',') + ')', plain: [0, 1, 2].every(function (c) { return hi[c] - lo[c] <= tol && avg[c] >= 185; }) };
    };
    var paint = function (img) {
      var box = img.closest('.product-media-container'), media = img.closest('.media');
      if (!box || !media || box.classList.contains('obi-tall') || !img.naturalWidth) return;
      try {
        var w = img.naturalWidth, h = img.naturalHeight, ar = w / h;
        var top = region(img, 0, 0, w, 4, 16, 1, 18), bottom = region(img, 0, h - 4, w, 4, 16, 1, 18);
        if (ar >= 0.9 && ar <= 1.1) {
          /* a square photo in a 4 : 5 frame: filling the frame takes a strip off each side. If those strips are plain backdrop,
             nothing is lost — fill (no band at all). If the photo has no plain backdrop at its top and bottom, it is a model or a
             print photographed square — fill too, weighted to the top. Otherwise (a flat piece reaching the sides) it stays whole. */
          var cut = Math.round(w * (1 - 0.8 / ar) / 2);
          var left = region(img, 0, 0, cut, h, 2, 16, 24), right = region(img, w - cut, 0, cut, h, 2, 16, 24);
          if (left.plain && right.plain) { box.classList.add('obi-safe'); return; }
          if (!top.plain || !bottom.plain) {
            box.classList.add('obi-photo');
            var li = img.closest('.product__media-item'), id = li ? (li.getAttribute('data-media-id') || '').split('-').pop() : '';
            if (focus[id] != null) img.style.setProperty('object-position', focus[id] + '% 30%', 'important');
            return;
          }
        }
        // whole in its frame: the band above or below it takes the colour of the photo's own edge
        media.style.background = 'linear-gradient(' + top.rgb + ' 0 50%, ' + bottom.rgb + ' 50% 100%)';
      } catch (e) { /* a photo from another origin */ }
    };
    Array.prototype.forEach.call(list.querySelectorAll('.product-media-container:not(.obi-tall) .media > img'), function (img) {
      if (img.complete && img.naturalWidth) paint(img); else img.addEventListener('load', function () { paint(img); }, { once: true });
    });
  }

  /* «You may also like» without the pieces of this print — the block after it shows them (29.12.2026, the art director; since the
     client moved «You may also like» up, it stands right under the product).
     The section asks for 8 and shows the first 4 of another print. */
  function relatedOther() {
    var box = document.querySelector('product-recommendations'); var fam = document.querySelector('[data-obi-family]');
    if (!box) return;
    var own = fam ? bare(fam.getAttribute('data-print') || '') : '';
    var tidy = function () {
      var items = box.querySelectorAll('ul.grid > li, .product-grid > li');
      if (!items.length) return false;
      var shown = 0;
      Array.prototype.forEach.call(items, function (li) {
        var a = li.querySelector('a[href*="/products/"]'), name = li.querySelector('.card__heading');
        var same = own && name && printOf('"' + ((name.querySelector('.obi-t__name') || name).textContent || '').trim() + '"') === own;
        li.hidden = !!same || shown >= 4; if (!li.hidden) shown++;
      });
      return true;
    };
    if (!tidy()) { var mo = new MutationObserver(function () { if (tidy()) mo.disconnect(); }); mo.observe(box, { childList: true, subtree: true }); }
  }

  /* A row of the same-print grid where every photo is a flat piece gets square cells, so it does not open with a band of white
     above the pieces (29.12.2026, the UX review); rows with a portrait photo keep 4 : 5. Desktop grid only (phones scroll a row). */
  /* A piece laid on a plain light sweep: all four edges of the photo one even light colour (a twill on white, a shirt on pale grey).
     Such a photo stays whole whatever its shape; a portrait photo with a scene to its edges (a lily stem, a box on lilac) fills its
     cell (29.12.2026, the art director: decide by what the photo is, not by its shape). Same-origin /cdn photos, so a canvas reads them. */
  var sweepCv;
  function onSweep(img) {
    try {
      sweepCv = sweepCv || document.createElement('canvas'); var cx = sweepCv.getContext('2d', { willReadFrequently: true }); if (!cx) return false;
      var w = img.naturalWidth, h = img.naturalHeight;
      return [[0, 0, w, 4], [0, h - 4, w, 4], [0, 0, 4, h], [w - 4, 0, 4, h]].every(function (r) {
        sweepCv.width = 16; sweepCv.height = 4; cx.drawImage(img, r[0], r[1], r[2], r[3], 0, 0, 16, 4);
        var d = cx.getImageData(0, 0, 16, 4).data, lo = 255, hi = 0, sum = 0;
        for (var k = 0; k < 64; k++) for (var c = 0; c < 3; c++) { var v = d[k * 4 + c]; sum += v; if (v < lo) lo = v; if (v > hi) hi = v; }
        return hi - lo <= 4 && sum / 192 >= 240;
      });
    } catch (e) { return false; }
  }

  function familyRows() {
    var grid = document.querySelector('[data-obi-family-grid]'); if (!grid) return;
    var items = Array.prototype.slice.call(grid.children);
    items.forEach(function (li) { li.classList.remove('obi-family__item--sq'); });
    var tpl = getComputedStyle(grid).gridTemplateColumns; if (!tpl || tpl === 'none') return;
    var cols = tpl.split(' ').filter(Boolean).length;
    for (var i = 0; i < items.length; i += cols) {
      var row = items.slice(i, i + cols);
      if (row.every(function (li) { return li.querySelector('.obi-family__img--flat'); })) row.forEach(function (li) { li.classList.add('obi-family__item--sq'); });
    }
  }
  var familyRowsT; window.addEventListener('resize', function () { clearTimeout(familyRowsT); familyRowsT = setTimeout(familyRows, 150); });

  /* «Six ways to wear it» follows the picked size (29.12.2026, snippets/obiimy-howto-slide.liquid). Dawn's own variant switch swaps
     the card when the new variant has a photo of its own (its data-media-id carries the size); otherwise it leaves the gallery as it
     was, and the card is swapped here from the section the switch fetched. */
  function howtoSwap() {
    if (typeof subscribe !== 'function' || typeof PUB_SUB_EVENTS === 'undefined') return;
    subscribe(PUB_SUB_EVENTS.variantChange, function (e) {
      var html = e && e.data && e.data.html; if (!html || !html.querySelector) return;
      var list = document.querySelector('.product__media-list'); if (!list) return;
      // when Dawn has swapped it, it moved the new card out of the fetched section: nothing is left to do
      var nw = html.querySelector('li.obi-howto-li'), old = list.querySelector('li.obi-howto-li');
      if (!nw) return;
      nw = document.importNode(nw, true);
      if (old) { if (nw.getAttribute('data-media-id') !== old.getAttribute('data-media-id')) old.replaceWith(nw); return; }
      var items = list.querySelectorAll(':scope > li'); list.insertBefore(nw, items[3] || null);
    });
  }

  /* a tap on the «Six ways to wear it» card opens it larger over the page, as a tap on a photo opens the zoom (the UX expert); the
     same dialog as the review photos (.obi-lightbox, obiimy-luxe.css) */
  function howtoZoom() {
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a.obi-howto__zoom'); if (!a || !window.HTMLDialogElement) return;
      e.preventDefault();
      var d = document.getElementById('obi-lightbox');
      if (!d) {
        d = document.createElement('dialog'); d.id = 'obi-lightbox'; d.className = 'obi-lightbox';
        d.innerHTML = '<img alt=""><button type="button">Close</button>';
        d.addEventListener('click', function (ev) { if (ev.target === d || ev.target.tagName === 'BUTTON' || ev.target.tagName === 'IMG') d.close(); });
        d.addEventListener('close', function () { document.documentElement.style.overflow = ''; if (d._from) d._from.focus(); });
        document.body.appendChild(d);
      }
      var img = d.querySelector('img'), pic = a.querySelector('img');
      // the card is 4 : 5: its box is set before the file arrives, so the dialog does not grow under the finger
      img.style.aspectRatio = '4 / 5'; img.style.width = 'min(96vw, calc(86vh * .8))';
      d.addEventListener('close', function () { img.removeAttribute('style'); }, { once: true });
      img.src = a.getAttribute('href'); img.alt = (pic && pic.alt) || '';
      d.setAttribute('aria-label', img.alt || 'Six ways to wear it'); d._from = a;
      document.documentElement.style.overflow = 'hidden';
      d.showModal(); d.querySelector('button').focus();
    });
  }

  function init() { sticky(); family(); hoverMenus(); gallerySizes(); galleryMats(); relatedOther(); howtoSwap(); howtoZoom(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
