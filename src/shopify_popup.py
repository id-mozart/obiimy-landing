#!/usr/bin/env python3
"""The newsletter popup of shop.obiimy.world (05.12.2026, «красивий попап — підпишись на розсилку, залиш e-mail і отримай промокод
на 15 % знижки»). One source for two outputs:

  python3 src/shopify_popup.py            → shopify/popup/obiimy-newsletter-popup.liquid (the theme snippet)
                                            shopify/popup/preview.html (the same card as a static page, for screenshots and review)
  python3 src/shopify_popup.py install    → uploads the snippet, the photo and the two font files to the live theme and adds one
                                            {% render %} line to layout/theme.liquid (a copy of the layout goes to shopify/backup/)
The page «Попап підписки» of the marketing service (src/popuppanel.py) calls install() and switches the popup on and off.

How it works in the store. The snippet is rendered on every storefront page but shows nothing unless the shop metafield
`obiimy.popup` (JSON: {"mode": "off" | "preview" | "on", "code": "WELCOME15", "percent": 15}) says so. «preview» shows the popup only
on an address with ?popup=1 (?popup=done — the «thank you» state), so the owner can look at it in the real store before customers do.
«on» shows it once to a visitor: after 12 seconds on a computer, 20 on a phone, or once 40 % of the page is scrolled (not sooner
than 7 seconds after the page opened); never while the
store's cookie banner is still unanswered, a field is being typed in, or the cart drawer, the menu or the search is open; not on the
cart or account pages, not to a customer who has ordered before. «No, thank you», the cross or Esc hide it for 14 days.

The form is Shopify's own customer form with the tag «newsletter» — the same one the footer of the Dawn theme uses, so the e-mail
lands in Customers as an e-mail subscriber (plus the tag «popup» to tell where it came from). Shopify reloads the page with
?customer_posted=true; the script then shows the code, «Copy» and a link /discount/<code> that applies the code to the cart.
The code is not lost when the window is closed: a small chip «Your code …» stays in the corner for 14 days (on the cart page too)
and opens the window again; its cross hides it only until the next visit.

Texts promise only what is true of the code chosen on the marketing page (a percentage, once per customer) and say plainly that the
visitor subscribes to marketing e-mails, with a link to the store's privacy policy. The title is set in Playfair Display, the brand's
own serif (brand/fonts), the rest in the theme's font. The photograph is the brand's own: photo/solo/krok-44-2 (collection SOLO)."""
import base64, html, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "shopify" / "popup"
PHOTO = ROOT / "photo" / "solo" / "krok-44-2-800.webp"
FONTS = {"obiimy-playfair.woff2": ROOT / "brand" / "fonts" / "playfair-latin-400-normal.woff2", "obiimy-playfair-italic.woff2": ROOT / "brand" / "fonts" / "playfair-latin-400-italic.woff2"}
ASSET = "obiimy-popup.webp"
SNIPPET = "obiimy-newsletter-popup"

CSS = """
.obp[hidden],.obp__chip[hidden],.obp__chip.is-under{display:none}.obp{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;padding:32px;font-family:var(--font-body-family,Assistant,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif);color:#121212;-webkit-font-smoothing:antialiased}
.obp *{box-sizing:border-box}.obp__bd{display:block!important;position:absolute;inset:0;background:rgba(18,18,18,.55);opacity:0;transition:opacity .25s ease}
.obp__card{position:relative;display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);width:min(860px,100%);max-height:calc(100vh - 64px);max-height:calc(100dvh - 64px);background:#fff;border-radius:6px;overflow:hidden;box-shadow:0 30px 80px rgba(18,18,18,.35);opacity:0;transform:translateY(14px);transition:opacity .25s ease,transform .25s ease;outline:0}
.obp.is-on .obp__bd{opacity:1}.obp.is-on .obp__card{opacity:1;transform:none}
.obp__img{position:relative;min-height:524px;background:#eee6dc}.obp__img img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:34% 30%;display:block}
.obp__body{display:flex;flex-direction:column;justify-content:flex-start;padding:48px 44px 30px;overflow:auto}
.obp__x{position:absolute;top:8px;right:8px;z-index:2;width:44px;height:44px;border:0;border-radius:50%;background:rgba(255,255,255,.92);color:#121212;font:400 26px/1 Arial,sans-serif;cursor:pointer;display:flex;align-items:center;justify-content:center}
.obp__x:hover{background:#f3f3f3}.obp__x:focus-visible,.obp__btn:focus-visible,.obp__no:focus-visible,.obp__code:focus-visible,.obp__fine a:focus-visible,.obp__chip:focus-visible{outline:2px solid #121212;outline-offset:2px}
.obp__eyebrow{margin:0 0 12px;font-size:13px;letter-spacing:.16em;text-transform:uppercase;color:#7a6a1c}
.obp__title{margin:0 0 12px;font-family:"OBIIMY Playfair","Playfair Display",Georgia,"Times New Roman",serif;font-weight:400;font-size:36px;line-height:1.14;letter-spacing:0;color:#121212}
.obp__title{text-wrap:balance;font-variant-numeric:lining-nums;font-feature-settings:'lnum' 1}.obp__done .obp__title{font-size:44px}.obp__fine span{display:block}.obp__title i{font-style:italic;white-space:nowrap}.obp__text{margin:0 0 22px;font-size:15.5px;line-height:1.5;color:#3d3d3d;text-wrap:balance}
.obp__big{display:flex;align-items:baseline;gap:16px;margin:0 0 22px;line-height:.86;white-space:nowrap}.obp__big b{font-weight:400;font-size:112px;letter-spacing:-.02em;font-variant-numeric:lining-nums;font-feature-settings:'lnum' 1}.obp__big i{font-size:62px}.obp__ask{margin-block:auto}
.obp__input{display:block;width:100%;height:50px;padding:0 14px;border:1px solid #8c8c8c;border-radius:4px;background:#fff;color:#121212;font:inherit;font-size:16px;-webkit-appearance:none;appearance:none}
.obp__input::placeholder{color:#6b6b6b}.obp__input:focus{outline:2px solid #121212;outline-offset:1px}.obp__input[aria-invalid=true]{border-color:#b3261e}
.obp__err{margin:6px 0 0;font-size:14px;line-height:18px;color:#b3261e}.obp__err:empty{display:none}
.obp__btn{display:flex;align-items:center;justify-content:center;width:100%;min-height:52px;margin:14px 0 0;padding:12px 18px;border:0;border-radius:4px;background:#121212;color:#fff;font:inherit;font-size:16px;font-weight:600;letter-spacing:.04em;text-decoration:none;text-align:center;cursor:pointer;transition:background .15s ease}
.obp__btn:hover{background:#3a3340;color:#fff}.obp__btn[disabled]{opacity:.6;cursor:default}
.obp__fine{margin:14px 0 0;font-size:13px;line-height:1.45;color:#4a4a4a}.obp__fine a{color:inherit;text-decoration:underline;text-underline-offset:3px}
.obp__no{align-self:flex-start;margin:6px 0 0 -8px;padding:10px 8px;min-height:44px;border:0;background:none;color:#4a4a4a;font:inherit;font-size:14px;text-decoration:underline;text-underline-offset:3px;cursor:pointer}.obp__no:hover{color:#121212}
.obp__code{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;min-height:74px;margin:10px 0 18px;padding:10px 18px;border:1px solid #d8cfc0;border-radius:4px;background:#faf7f2;color:#121212;font:inherit;font-size:29px;font-weight:600;letter-spacing:.14em;cursor:pointer;text-align:left}
.obp__code span{font-size:14px;font-weight:400;letter-spacing:0;color:#4a4a4a;text-decoration:underline;text-underline-offset:3px;white-space:nowrap}
.obp__done[hidden],.obp__ask[hidden]{display:none}.obp__done{margin-block:auto}.obp__done .obp__title{margin-bottom:20px}.obp__done .obp__btn{margin-top:0}.obp__sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.obp__chip{position:fixed;left:16px;bottom:16px;z-index:2147482000;display:inline-flex;align-items:stretch;border:1px solid #d8cfc0;border-radius:999px;background:#fff;color:#121212;font-family:var(--font-body-family,Assistant,Arial,sans-serif);font-size:14px;box-shadow:0 10px 30px rgba(18,18,18,.18);overflow:hidden}
.obp__chip button{border:0;background:none;color:inherit;font:inherit;cursor:pointer;min-height:46px}.obp__chip-open{padding:0 6px 0 18px}.obp__chip-open span{color:#7a6a1c;letter-spacing:.06em;text-transform:uppercase;font-size:12px;margin-right:8px}.obp__chip-open b{font-weight:600;letter-spacing:.1em}
.obp__chip-x{width:46px;font:400 20px/1 Arial,sans-serif!important;color:#4a4a4a!important;border-left:1px solid #ebe5da!important}.obp__chip button:hover{background:#faf7f2}.obp__chip button:focus-visible{outline:2px solid #121212;outline-offset:-3px}
@media(max-width:749px){.obp{align-items:flex-end;padding:0}.obp__card{grid-template-columns:minmax(0,1fr);width:100%;max-height:94vh;max-height:94dvh;border-radius:14px 14px 0 0;transform:translateY(40px)}
 .obp__card{grid-template-rows:auto minmax(0,1fr)}.obp__img{min-height:0;height:232px;transition:height .2s ease}.obp__img img{object-position:50% 20%}.obp.is-typing .obp__img{height:0}.obp.is-typing .obp__card{max-height:100%}.obp.is-typing .obp__text{display:none}
 .obp__body{padding:22px 20px calc(16px + env(safe-area-inset-bottom))}.obp__done{margin-block:0}.obp__title,.obp__done .obp__title{font-size:31px}.obp__big{margin-bottom:18px;gap:12px}.obp__big b{font-size:84px}.obp__big i{font-size:48px}.obp__ask{margin-block:0}.obp__text{font-size:15.5px;margin-bottom:14px}.obp__eyebrow{margin-bottom:8px}.obp__chip{left:12px;bottom:12px}}
@media(max-width:749px) and (max-height:700px){.obp__img{height:150px}}
@media(max-width:749px) and (max-height:600px){.obp__img{display:none}}
@media(min-width:750px) and (max-width:1000px){.obp__card{width:min(720px,100%)}}
@media(min-width:750px) and (max-height:640px){.obp__img{min-height:0}.obp__body{padding-top:36px}}
@media(prefers-reduced-motion:reduce){.obp__bd,.obp__card,.obp__img{transition:none}}
"""

JS = r"""
(function(){
  var root=document.getElementById('ObPop');if(!root)return;
  var mode=root.getAttribute('data-mode'),auto=root.getAttribute('data-auto')!=='false',t0=Date.now(),code=root.getAttribute('data-code')||'',KEY='obiimy_popup',q=new URLSearchParams(location.search),prev=q.get('popup');
  var card=root.querySelector('.obp__card'),ask=root.querySelector('.obp__ask'),done=root.querySelector('.obp__done'),form=root.querySelector('form'),chip=document.getElementById('ObPopChip'),live=root.querySelector('.obp__sr'),last=null;
  var phone=function(){return matchMedia('(max-width:749px)').matches};
  function get(){try{return JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){return{}}}
  function set(o){try{localStorage.setItem(KEY,JSON.stringify(o))}catch(e){}}
  function others(on){var k=document.body.children;for(var i=0;i<k.length;i++)if(k[i]!==root&&k[i]!==chip&&k[i].tagName!=='SCRIPT'&&k[i].tagName!=='STYLE'){if(on)k[i].setAttribute('inert','');else k[i].removeAttribute('inert')}}
  var OVER='cart-drawer.active,cart-notification.active,details[open].menu-drawer-container,details[open]>.search-modal,details-modal details[open],.modal__content[open],quick-add-modal[open],product-modal[open],modal-dialog[open],dialog[open]';
  function overlay(){return !!document.querySelector(OVER)}
  if(chip)setInterval(function(){if(!chip.hidden)chip.classList.toggle('is-under',overlay())},500);
  function chipShow(){var s=get(),x=false;try{x=sessionStorage.getItem(KEY+'_chipx')==='1'}catch(e){}if(chip)chip.hidden=!(s.sub&&!x&&s.code===code&&Date.now()-s.sub<14*864e5)||!root.hidden}
  function fit(){var v=window.visualViewport;if(!v||root.hidden)return;if(phone()&&root.classList.contains('is-typing')){root.style.bottom='auto';root.style.top=v.offsetTop+'px';root.style.height=v.height+'px'}else{root.style.bottom='';root.style.top='';root.style.height=''}}
  if(window.visualViewport){visualViewport.addEventListener('resize',fit);visualViewport.addEventListener('scroll',fit)}
  function open(state){if(!root.hidden&&state!=='done')return;last=document.activeElement;ask.hidden=state==='done';done.hidden=state!=='done';
    card.setAttribute('aria-labelledby',state==='done'?'ObPopTitle2':'ObPopTitle');root.hidden=false;if(chip)chip.hidden=true;others(true);
    requestAnimationFrame(function(){root.classList.add('is-on')});document.documentElement.style.overflow='hidden';
    setTimeout(function(){var f=state==='done'?root.querySelector('.obp__code'):root.querySelector('.obp__input');if(state!=='done'&&phone()&&!root.querySelector('.obp__input[aria-invalid]'))f=card;if(f)f.focus({preventScroll:true})},260);}
  function close(remember){root.classList.remove('is-on','is-typing');root.style.bottom='';root.style.top='';root.style.height='';document.documentElement.style.overflow='';others(false);var back=last;setTimeout(function(){root.hidden=true;chipShow();if(back&&back.focus)try{back.focus()}catch(e){}},250);
    if(remember&&!prev){var s=get();if(!s.sub){s.no=Date.now();set(s)}}}
  root.addEventListener('click',function(e){var t=e.target.closest('[data-close],[data-copy]');if(!t)return;
    if(t.hasAttribute('data-close')){if(!done.hidden&&t.classList.contains('obp__bd'))return;close(done.hidden);return}
    var lab=t.querySelector('span'),ok=function(){if(lab){lab.textContent='Copied';setTimeout(function(){lab.textContent='Copy'},1800)}if(live)live.textContent='Code '+code+' copied'};
    if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(code).then(ok,function(){});else{var r=document.createRange();r.selectNodeContents(t.firstChild);var s=getSelection();s.removeAllRanges();s.addRange(r);try{document.execCommand('copy');ok()}catch(x){}}});
  if(chip)chip.addEventListener('click',function(e){if(e.target.closest('.obp__chip-x')){try{sessionStorage.setItem(KEY+'_chipx','1')}catch(x){}chip.hidden=true;return}if(e.target.closest('.obp__chip-open'))open('done')});
  document.addEventListener('keydown',function(e){if(root.hidden)return;if(e.key==='Escape'){close(done.hidden);return}
    if(e.key==='Tab'){var f=root.querySelectorAll('button,a[href],input:not([type=hidden])'),v=[];for(var i=0;i<f.length;i++)if(f[i].offsetParent!==null)v.push(f[i]);if(!v.length)return;
      if(e.shiftKey&&(document.activeElement===v[0]||document.activeElement===card)){e.preventDefault();v[v.length-1].focus()}else if(!e.shiftKey&&document.activeElement===v[v.length-1]){e.preventDefault();v[0].focus()}}});
  var inp=root.querySelector('.obp__input');if(inp){inp.addEventListener('focus',function(){if(phone()){root.classList.add('is-typing');setTimeout(fit,50);setTimeout(fit,350)}});inp.addEventListener('blur',function(){setTimeout(function(){if(document.activeElement!==inp){root.classList.remove('is-typing');fit()}},150)})}
  var apply=root.querySelector('[data-apply]');if(apply){var back=new URLSearchParams(location.search);back.delete('popup');back.delete('customer_posted');apply.href=apply.getAttribute('data-apply')+'?redirect='+encodeURIComponent(location.pathname+(back.toString()?'?'+back:''))}
  if(form)form.addEventListener('submit',function(){try{sessionStorage.setItem(KEY+'_sent','1')}catch(e){}var b=form.querySelector('.obp__btn');if(b){b.setAttribute('data-t',b.textContent);b.disabled=true;b.textContent='Sending…'}});
  addEventListener('pageshow',function(e){if(!e.persisted||!form)return;var b=form.querySelector('.obp__btn');if(b&&b.disabled){b.disabled=false;b.textContent=b.getAttribute('data-t')||b.textContent}});
  var sent=false;try{sent=sessionStorage.getItem(KEY+'_sent')==='1'}catch(e){}
  if(sent){try{sessionStorage.removeItem(KEY+'_sent')}catch(e){}
    if(q.get('customer_posted')==='true'){var s=get();s.sub=Date.now();s.code=code;set(s);try{sessionStorage.removeItem(KEY+'_chipx')}catch(e){}open('done');try{q.delete('customer_posted');history.replaceState(null,'',location.pathname+(q.toString()?'?'+q:'')+location.hash.replace(/^#(ObPopForm|contact_form|ContactFooter)$/,''))}catch(e){}return}
    if(root.querySelector('.obp__err').textContent.trim()){open('ask');return}}
  else{var er=root.querySelector('.obp__err');if(er&&er.textContent.trim()){er.textContent='';var ii=root.querySelector('.obp__input');if(ii){ii.removeAttribute('aria-invalid');ii.value=''}}}
  if(prev==='done'){open('done');return}
  if(prev==='1'||prev==='ask'){open('ask');return}
  chipShow();
  if(mode!=='on'||!auto)return;
  var st=get();if(st.sub||(st.no&&Date.now()-st.no<14*864e5))return;
  var fired=false,timer=setTimeout(tryFire,phone()?20000:12000);
  function busy(){var c=document.getElementById('shopify-pc__banner');if(c&&getComputedStyle(c).display!=='none'&&getComputedStyle(c).visibility!=='hidden'&&c.getBoundingClientRect().height>0)return true;
    var a=document.activeElement;if(a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))return true;
    return overlay()}
  function tryFire(){if(fired)return;if(busy()){clearTimeout(timer);timer=setTimeout(tryFire,3000);return}fired=true;clearTimeout(timer);removeEventListener('scroll',onScroll);open('ask')}
  function onScroll(){var h=document.documentElement;if(Date.now()-t0>7000&&(h.scrollTop+innerHeight)/h.scrollHeight>0.4&&h.scrollTop>300)tryFire()}
  addEventListener('scroll',onScroll,{passive:true});
})();
"""

def card(liquid, code="WELCOME15", pct="15", img="../../photo/solo/krok-44-2-800.webp"):
    """The markup: with Liquid tags for the theme, or with plain values (a code, a percentage, a picture address) for a static preview."""
    L = (lambda a, b: a) if liquid else (lambda a, b: b)
    pct = L("{{ obp_percent }}", html.escape(str(pct))); code = L("{{ obp_code | escape }}", html.escape(str(code)))
    form_open = L("{%- form 'customer', id: 'ObPopForm', class: 'obp__form' -%}", '<form id="ObPopForm" class="obp__form" onsubmit="return false">')
    form_close = L("{%- endform -%}", "</form>")
    err = L("""<p class="obp__err" role="alert" id="ObPopErr">{%- if form.errors -%}{%- if form.errors contains 'email' -%}Please enter a valid email address.{%- else -%}Something went wrong. Please try again in a moment.{%- endif -%}{%- endif -%}</p>""", """<p class="obp__err" role="alert" id="ObPopErr"></p>""")
    attrs = L("""value="{{ form.email | escape }}" {% if form.errors %}aria-invalid="true" aria-describedby="ObPopErr"{% endif %}""", "")
    img = L("{{ '%s' | asset_url }}" % ASSET, img)
    privacy = L("{{ shop.privacy_policy.url | default: '/policies/privacy-policy' }}", "#")
    apply = L("{{ routes.root_url }}discount/{{ obp_code | url_encode }}", "#")
    return f"""<div id="ObPop" class="obp" data-mode="{L('{{ obp_mode }}', 'on')}" data-auto="{L('{{ obp_auto }}', 'true')}" data-code="{code}" hidden>
  <div class="obp__bd" data-close></div>
  <div class="obp__card" role="dialog" aria-modal="true" aria-labelledby="ObPopTitle" tabindex="-1">
    <button class="obp__x" type="button" data-close aria-label="Close">&times;</button>
    <div class="obp__img"><img src="{img}" alt="Woman wearing an OBIIMY silk scarf from the SOLO collection, tied at the neck" width="800" height="800" loading="lazy" decoding="async"></div>
    <div class="obp__body">
      <div class="obp__ask">
        <p class="obp__eyebrow">A welcome gift</p>
        <h2 class="obp__title obp__big" id="ObPopTitle"><b>{pct}%</b> <i>off</i></h2>
        <p class="obp__text">Subscribe to our newsletter and get your code right away.</p>
        {form_open}
          <input type="hidden" name="contact[tags]" value="newsletter,popup">
          <label class="obp__sr" for="ObPopEmail">Email address</label>
          <input class="obp__input" id="ObPopEmail" type="email" inputmode="email" enterkeyhint="send" name="contact[email]" autocomplete="email" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="Email address" required {attrs}>
          {err}
          <button class="obp__btn" type="submit">Get my {pct}% off</button>
        {form_close}
        <p class="obp__fine">By subscribing, you agree to receive OBIIMY marketing emails. Unsubscribe anytime. <a href="{privacy}" target="_blank" rel="noopener">Privacy&nbsp;Policy</a>. <span>{pct}% off your entire order, once per customer.</span></p>
        <button class="obp__no" type="button" data-close>No, thank you</button>
      </div>
      <div class="obp__done" hidden>
        <p class="obp__eyebrow">Thank you for subscribing</p>
        <h2 class="obp__title" id="ObPopTitle2">Your <i>{pct}% off</i> code</h2>
        <button class="obp__code" type="button" data-copy aria-label="Copy the code {code}">{code}<span>Copy</span></button>
        <a class="obp__btn" href="{apply}" data-apply="{apply}">Apply code and keep shopping</a>
        <p class="obp__fine">You can also enter it at checkout. One use per customer.</p>
        <p class="obp__sr" aria-live="polite"></p>
      </div>
    </div>
  </div>
</div>
<div id="ObPopChip" class="obp__chip" hidden><button class="obp__chip-open" type="button" aria-label="Show your promo code {code}"><span>Your code</span><b>{code}</b></button><button class="obp__chip-x" type="button" aria-label="Hide your code for now">&times;</button></div>"""

def font_css(liquid):
    u = (lambda n: "{{ '%s' | asset_url }}" % n) if liquid else (lambda n: "../../brand/fonts/" + FONTS[n].name)
    return ("@font-face{font-family:'OBIIMY Playfair';font-style:normal;font-weight:400;font-display:swap;src:url(%s) format('woff2')}"
            "@font-face{font-family:'OBIIMY Playfair';font-style:italic;font-weight:400;font-display:swap;src:url(%s) format('woff2')}") % (u("obiimy-playfair.woff2"), u("obiimy-playfair-italic.woff2"))

def snippet():
    return ("""{%- comment -%}
  OBIIMY newsletter popup. Generated by src/shopify_popup.py in the obiimy repository — edit the generator, not this file.
  Shown only when the shop metafield obiimy.popup (JSON) has mode "on", or mode "preview" and the address carries ?popup=1.
{%- endcomment -%}
{%- assign obp = shop.metafields.obiimy.popup.value -%}
{%- assign obp_mode = obp.mode | default: 'off' -%}
{%- assign obp_code = obp.code | default: '' -%}
{%- assign obp_percent = obp.percent | default: 15 -%}
{%- assign obp_show = true -%}
{%- if obp_mode == 'off' or obp_code == blank -%}{%- assign obp_show = false -%}{%- endif -%}
{%- assign obp_auto = true -%}
{%- if request.page_type == 'cart' -%}{%- assign obp_auto = false -%}{%- endif -%}
{%- if request.page_type == 'password' or request.page_type contains 'customers' -%}{%- assign obp_show = false -%}{%- endif -%}
{%- if customer and customer.orders_count > 0 -%}{%- assign obp_show = false -%}{%- endif -%}
{%- if obp_show -%}
<style>""" + font_css(True) + CSS.strip() + """</style>
""" + card(True) + """
<script>""" + JS.strip() + """</script>
{%- endif -%}
""")

def preview():
    """A static page with the card over a stand-in storefront: ?state=ask | error | done | chip."""
    return ("""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>OBIIMY popup preview</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Assistant:wght@400;500;600&display=swap" rel="stylesheet">
<style>:root{--font-body-family:Assistant,sans-serif;--font-heading-family:Assistant,sans-serif}body{margin:0;font-family:Assistant,sans-serif;background:#fff}
.bg{min-height:100vh;background:#fff url(store.jpg) top center/100% auto no-repeat}""" + font_css(False) + CSS.strip() + """</style></head><body><div class="bg"></div>
""" + card(False) + """
<script>(function(){var s=new URLSearchParams(location.search).get('state')||'ask',r=document.getElementById('ObPop'),c=document.getElementById('ObPopChip');
if(s==='chip'){c.hidden=false;return}r.hidden=false;r.classList.add('is-on');
if(s==='done'){r.querySelector('.obp__ask').hidden=true;r.querySelector('.obp__done').hidden=false}
if(s==='error'){var i=r.querySelector('.obp__input');i.value='anna@';i.setAttribute('aria-invalid','true');r.querySelector('.obp__err').textContent='Please enter a valid email address.'}
r.addEventListener('click',function(e){var t=e.target.closest('[data-copy]');if(t){var l=t.querySelector('span');l.textContent='Copied'}});})();</script></body></html>""")

def embed(state="ask", code="WELCOME15", pct=15):
    """The card as one self-contained page for the frame on the marketing page «Попап підписки»: the same markup and styles as in the
    theme, the photo and the title font inlined, the chosen code and its percentage in the texts. state: ask | done | chip. Nothing in
    it is sent anywhere — the form does not submit."""
    uri = lambda p, mime: "data:%s;base64,%s" % (mime, base64.b64encode(p.read_bytes()).decode())
    fonts = ("@font-face{font-family:'OBIIMY Playfair';font-style:normal;font-weight:400;src:url(%s) format('woff2')}@font-face{font-family:'OBIIMY Playfair';font-style:italic;font-weight:400;src:url(%s) format('woff2')}"
             % (uri(FONTS["obiimy-playfair.woff2"], "font/woff2"), uri(FONTS["obiimy-playfair-italic.woff2"], "font/woff2")))
    state = state if state in ("ask", "done", "chip") else "ask"
    return ("""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>OBIIMY popup preview</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Assistant:wght@400;500;600&display=swap" rel="stylesheet">
<style>:root{--font-body-family:Assistant,sans-serif}html,body{height:100%}body{margin:0;font-family:Assistant,sans-serif;background:#fff;overflow:hidden}
.bg{position:absolute;inset:0;padding:22px 5%;color:#121212}.bg i{display:block;background:#ece7df;border-radius:3px}.bg .t{height:18px;width:140px;margin:0 auto 26px}.bg .h{height:46%;margin-bottom:22px}.bg .r{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.bg .r i{height:160px}
@media(max-width:749px){.bg .r{grid-template-columns:repeat(2,1fr)}}""" + fonts + CSS.strip() + """</style></head><body><div class="bg" aria-hidden="true"><i class="t"></i><i class="h"></i><div class="r"><i></i><i></i><i></i><i></i></div></div>
""" + card(False, code, pct, uri(PHOTO, "image/webp")) + """
<script>(function(){var s='""" + state + """',r=document.getElementById('ObPop'),c=document.getElementById('ObPopChip');
if(s==='chip'){c.hidden=false;return}r.hidden=false;r.classList.add('is-on');
if(s==='done'){r.querySelector('.obp__ask').hidden=true;r.querySelector('.obp__done').hidden=false}})();</script></body></html>""")

def build():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (SNIPPET + ".liquid")).write_text(snippet(), encoding="utf-8")
    (OUT / "preview.html").write_text(preview(), encoding="utf-8")
    print("built:", OUT / (SNIPPET + ".liquid"), len(snippet()), "bytes;", OUT / "preview.html")

def install():
    """Snippet, photo and fonts into the live theme; one render line before </body>. Idempotent. The popup stays invisible until the
    metafield says otherwise."""
    sys.path.insert(0, str(ROOT / "shopify")); import shop
    theme = next(t for t in shop.gql("{ themes(first: 20) { nodes { id name role } } }")["themes"]["nodes"] if t["role"] == "MAIN")
    lay = shop.gql('query($id: ID!) { theme(id: $id) { files(filenames: ["layout/theme.liquid"]) { nodes { body { ... on OnlineStoreThemeFileBodyText { content } } } } } }', {"id": theme["id"]})["theme"]["files"]["nodes"][0]["body"]["content"]
    line = "{%% render '%s' %%}" % SNIPPET
    b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
    files = [{"filename": "snippets/%s.liquid" % SNIPPET, "body": {"type": "TEXT", "value": snippet()}}, {"filename": "assets/" + ASSET, "body": {"type": "BASE64", "value": b64(PHOTO)}}]
    files += [{"filename": "assets/" + n, "body": {"type": "BASE64", "value": b64(p)}} for n, p in FONTS.items()]
    if line not in lay:
        try:
            bk = ROOT / "shopify" / "backup"; bk.mkdir(parents=True, exist_ok=True); (bk / ("theme.liquid-%s" % time.strftime("%Y%m%d-%H%M"))).write_text(lay, encoding="utf-8")
            (ROOT / "data" / "horoshop").mkdir(parents=True, exist_ok=True); (ROOT / "data" / "horoshop" / ("theme.liquid-%s" % time.strftime("%Y%m%d-%H%M"))).write_text(lay, encoding="utf-8")
        except OSError: pass
        i = lay.rindex("</body>"); files.append({"filename": "layout/theme.liquid", "body": {"type": "TEXT", "value": lay[:i] + "  " + line + "\n  " + lay[i:]}})
    r = shop.gql("mutation($id: ID!, $f: [OnlineStoreThemeFilesUpsertFileInput!]!) { themeFilesUpsert(themeId: $id, files: $f) { upsertedThemeFiles { filename } userErrors { field message } } }", {"id": theme["id"], "f": files})["themeFilesUpsert"]
    if r["userErrors"]: raise RuntimeError("; ".join(e["message"] for e in r["userErrors"]))
    return dict(theme=theme["name"], written=[f["filename"] for f in r["upsertedThemeFiles"]])

if __name__ == "__main__":
    if sys.argv[1:2] == ["install"]: print(install())
    else: build()
