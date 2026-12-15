// Meta Pixel for shop.obiimy.world — a Shopify custom pixel (admin → Settings → Customer events → Add custom pixel «Meta Pixel»).
// The client, 15.12.2026: «нужно обновить на сайте код пиксель, вот айди 3215285732095069 … это только для шопифай пиксель, не трогай хорошоп».
// Permission: Marketing and Analytics required (the pixel runs only after the visitor's consent); data sale: «Data collected qualifies as data sale».
// The store's standard events are translated into Meta's standard events; ids are Shopify variant ids, prices in the order's currency.
!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};
if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;
s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');
fbq('init', '3215285732095069');

const money = m => (m && typeof m.amount === 'number') ? m.amount : Number(m && m.amount) || 0;
const lines = (items) => (items || []).map(l => ({ id: String(l.variant && l.variant.id || ''), quantity: l.quantity || 1, item_price: money(l.variant && l.variant.price) })).filter(x => x.id);

analytics.subscribe('page_viewed', (e) => { fbq('track', 'PageView', {}, { eventID: e.id }); });

analytics.subscribe('product_viewed', (e) => {
  const v = e.data.productVariant; if (!v) return;
  fbq('track', 'ViewContent', { content_ids: [String(v.id)], content_type: 'product', content_name: v.product && v.product.title, value: money(v.price), currency: v.price && v.price.currencyCode }, { eventID: e.id });
});

analytics.subscribe('search_submitted', (e) => {
  fbq('track', 'Search', { search_string: e.data.searchResult && e.data.searchResult.query }, { eventID: e.id });
});

analytics.subscribe('product_added_to_cart', (e) => {
  const l = e.data.cartLine; if (!l || !l.merchandise) return; const v = l.merchandise;
  fbq('track', 'AddToCart', { content_ids: [String(v.id)], content_type: 'product', content_name: v.product && v.product.title, contents: [{ id: String(v.id), quantity: l.quantity || 1 }],
    value: money(l.cost && l.cost.totalAmount), currency: l.cost && l.cost.totalAmount && l.cost.totalAmount.currencyCode }, { eventID: e.id });
});

analytics.subscribe('checkout_started', (e) => {
  const c = e.data.checkout; if (!c) return; const ls = lines(c.lineItems);
  fbq('track', 'InitiateCheckout', { content_ids: ls.map(x => x.id), content_type: 'product', contents: ls, num_items: ls.reduce((n, x) => n + x.quantity, 0), value: money(c.totalPrice), currency: c.currencyCode }, { eventID: e.id });
});

analytics.subscribe('payment_info_submitted', (e) => {
  const c = e.data.checkout; if (!c) return;
  fbq('track', 'AddPaymentInfo', { value: money(c.totalPrice), currency: c.currencyCode }, { eventID: e.id });
});

analytics.subscribe('checkout_completed', (e) => {
  const c = e.data.checkout; if (!c) return; const ls = lines(c.lineItems);
  fbq('track', 'Purchase', { content_ids: ls.map(x => x.id), content_type: 'product', contents: ls, num_items: ls.reduce((n, x) => n + x.quantity, 0), value: money(c.totalPrice), currency: c.currencyCode,
    order_id: c.order && c.order.id }, { eventID: (c.order && c.order.id) || e.id });
});
