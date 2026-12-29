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
      var v = picked.concat(sel).join(' · ');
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
        if (p.image) { var img = document.createElement('img'); img.src = p.image; img.alt = p.alt || p.title; img.loading = 'lazy'; img.width = 480; img.height = 480; w.appendChild(img); }
        if (p.image && p.hover) { var hv = document.createElement('img'); hv.src = p.hover; hv.alt = ''; hv.loading = 'lazy'; hv.width = 480; hv.height = 480; hv.className = 'obi-family__hover'; w.appendChild(hv); w.classList.add('obi-family__img--hover'); }
        var t = document.createElement('span'); t.className = 'obi-family__name'; var tt = splitTitle(p.title);
        var tn = document.createElement('span'); tn.className = 'obi-t__name'; tn.textContent = tt.name; t.appendChild(tn);
        if (tt.kind) { var tk = document.createElement('span'); tk.className = 'obi-t__kind'; tk.textContent = tt.kind; t.appendChild(document.createTextNode(' ')); t.appendChild(tk); }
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

  function init() { sticky(); family(); hoverMenus(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
