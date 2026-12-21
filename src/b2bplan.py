#!/usr/bin/env python3
"""«B2B: рекомендації» — what to do with the partner and corporate channel (21.12.2026; request: «сделать на marketing.obiimy.world страницу
с рекомендациями по b2b и партнерским продажам на основе всего, что знаешь»).

The page holds the recommendations as text and computes every figure and every partner name in the browser from /api/b2b — the same
snapshot (KeyCRM + БІмп on the volume) as «B2B: продажі й склади» (src/b2bpanel.py). The repository is public, so nothing here
carries a sum, a rate or a partner's name: the text says what to do, the snapshot says how much and who. Mounted by src/deck-editor.py
as GET /b2b-plan behind the manager's key (the API it reads is behind the same key)."""

PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>B2B: рекомендації</title>
<style>
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--yel:#f4c430;--bad:#b3261e;--ok:#1f7a3a;--mark:#fff3c4;--s1:#257de0;--s2:#f47230}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15.5px/1.55 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1120px;margin:0 auto;padding:30px 20px 70px}
h1{font-weight:500;font-size:30px;line-height:1.2;margin:0 0 6px;letter-spacing:-.01em}h2{font-weight:500;font-size:22px;margin:40px 0 12px;letter-spacing:-.005em}h3{font-weight:500;font-size:18px;margin:0;line-height:1.3}
p{margin:0 0 10px}.lead{font-size:17px;max-width:860px}.how{font-size:13.5px;color:var(--muted);max-width:900px}.how b{color:var(--ink);font-weight:500}
.meta{color:var(--muted);font-size:13.5px;margin:0 0 18px}
.sum{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 22px;margin:18px 0 10px}.sum ol{margin:0;padding-left:22px}.sum li{margin:0 0 9px;max-width:960px}.sum li:last-child{margin:0}
.kp{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin:14px 0}.kp div{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px}.kp span{display:block;color:var(--muted);font-size:12.5px;line-height:1.35}.kp b{display:block;font-weight:500;font-size:22px;margin-top:4px;white-space:nowrap}.kp i{display:block;font-style:normal;color:var(--muted);font-size:12px;margin-top:2px}
.todo{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px;margin:10px 0}.todo div{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px;font-size:14.5px}.todo b{display:block;font-weight:500;margin-bottom:2px}.todo em{font-style:normal;color:var(--muted);font-size:12.5px;display:block;margin-top:6px}
.rec{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 22px 16px;margin:0 0 14px}
.rec .hd{display:flex;gap:12px;align-items:flex-start;margin:0 0 10px}.rec .no{flex:none;width:30px;height:30px;border-radius:50%;background:var(--ink);color:#fff;display:flex;align-items:center;justify-content:center;font-size:14px;font-weight:500;margin-top:-2px}
.rec .tag{display:inline-block;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:2px 9px;margin:4px 6px 0 0}.rec .tag.now{background:var(--mark);border-color:#ecd98a;color:var(--ink)}
.rec .why{background:#fbf9f5;border-radius:10px;padding:10px 14px;margin:0 0 10px;font-size:14.5px}.rec .why b{font-weight:500}
.rec ul{margin:0 0 8px;padding-left:20px}.rec li{margin:0 0 6px}.rec .kpi{font-size:13.5px;color:var(--muted);margin:6px 0 0}.rec .kpi b{color:var(--ink);font-weight:500}
.rec a,.sum a,.how a,.todo a{color:var(--ink);text-underline-offset:3px}
.card{border:1px solid var(--line);border-radius:12px;overflow:auto;margin:10px 0 6px;background:#fff;-webkit-overflow-scrolling:touch}table{width:100%;border-collapse:collapse}
th,td{padding:7px 10px;border-top:1px solid var(--line);text-align:left;font-size:13.5px;white-space:nowrap;vertical-align:top}th{border-top:0;color:var(--muted);font-weight:500;font-size:11.5px;text-transform:uppercase;letter-spacing:.04em;white-space:normal;vertical-align:bottom}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}td.name{white-space:normal;min-width:180px}td.act{white-space:normal;min-width:220px;color:var(--muted)}tr.hot td{background:#fff8e1}tr.tot td{font-weight:500;background:#fbf9f5}td.neg{color:var(--bad)}
.more{appearance:none;border:1px solid var(--line);background:#fff;border-radius:999px;padding:7px 14px;font:inherit;font-size:13.5px;cursor:pointer;margin:4px 0 0}
.chart{background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px 18px 10px;margin:14px 0 6px;position:relative}.chart .lg{display:flex;gap:18px;flex-wrap:wrap;font-size:13.5px;color:var(--muted);margin:0 0 6px}.chart .lg span{display:inline-flex;align-items:center;gap:7px}.chart .lg i{width:12px;height:12px;border-radius:3px;display:inline-block}
.chart svg{display:block;width:100%;height:auto}.chart .tip{position:absolute;pointer-events:none;background:#fff;border:1px solid var(--line);border-radius:10px;box-shadow:0 8px 24px -10px rgba(20,17,16,.35);padding:8px 11px;font-size:13px;line-height:1.45;white-space:nowrap;display:none;z-index:2}.chart .tip b{font-weight:500}.chart .tip i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px}.box{background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px 20px}.box h3{margin:0 0 8px}.box ul{margin:0;padding-left:20px}.box li{margin:0 0 7px;font-size:14.5px}
.warn{background:var(--mark);border:1px solid #ecd98a;border-radius:12px;padding:10px 14px;font-size:14px;margin:0 0 14px}
.empty{padding:40px;text-align:center;color:var(--muted)}
@media(max-width:760px){.kp{grid-template-columns:1fr 1fr}.kp b{font-size:19px;white-space:normal}main{padding:18px 14px 50px}h1{font-size:25px}h2{font-size:20px;margin-top:32px}.rec{padding:16px 16px 14px}.sum{padding:14px 16px}.two{grid-template-columns:1fr}.lead{font-size:16px}}
@media print{.more{display:none}.rec,.box,.chart{break-inside:avoid}}
</style></head><body><main id="app"><p class="empty">Завантажую дані…</p></main>
<script>
const KEY=new URLSearchParams(location.search).get('key')||'';const api=u=>fetch(u+(KEY?(u.includes('?')?'&':'?')+'key='+encodeURIComponent(KEY):''),{cache:'no-store'});
const esc=s=>String(s??'').replace(/[<>&"]/g,m=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[m]));
const n0=v=>Math.round(v).toLocaleString('uk-UA'),pc=v=>Math.round(v*100)+'%';
const money=v=>{const a=Math.abs(v);return a>=1e6?(Math.round(v/1e4)/100).toLocaleString('uk-UA')+' млн грн':a>=1e4?Math.round(v/1e3).toLocaleString('uk-UA')+' тис. грн':n0(v)+' грн'};
const sum=(a,f)=>a.reduce((s,r)=>s+(typeof f==='function'?f(r):(r[f]||0)),0);
const MON=['січень','лютий','березень','квітень','травень','червень','липень','серпень','вересень','жовтень','листопад','грудень'];
const MONL=['січні','лютому','березні','квітні','травні','червні','липні','серпні','вересні','жовтні','листопаді','грудні'];
const ml=m=>MON[+m.slice(5)-1]+' '+m.slice(0,4);
const plural=(n,a,b,c)=>{const t=n%10,h=n%100;return n+' '+(t===1&&h!==11?a:t>=2&&t<=4&&(h<10||h>=20)?b:c)};
const KIND={'маска':'маски для сну','хустка 65':'хустки 65 × 65','хустка 88 двостороння':'хустки 88 × 88 з двостороннім друком','хустка 65 двостороння':'хустки 65 × 65 з двостороннім друком','хустка 44 двостороння':'хустки 44 × 44 з двостороннім друком','хустка 88':'хустки 88 × 88','хустка 44':'хустки 44 × 44','твіллі 84':'твіллі 84 × 5','твіллі 140':'твіллі 140 × 5','тюрбан':'тюрбани','резинка':'резинки','резинка тонка':'тонкі резинки','наволочка':'наволочки','закладка':'закладки','інше':'інше'};
const kname=k=>KIND[k]||k;
const PA='ПАРТНЕРИ продажі',CO='Корпоративні';
let D=null;

function calc(){
  const X={};
  const FM=D.months.filter(m=>m!==D.partial),last=FM[FM.length-1],L=n=>FM.slice(-n);
  X.FM=FM;X.last=last;X.L12=L(12);X.L6=L(6);X.L2=L(2);
  const dm=(srcs,ms,k='sales')=>sum(D.dir_months.filter(r=>srcs.includes(r.src)&&ms.includes(r.month)),k);
  const allSrc=[...new Set(D.dir_months.map(r=>r.src))];
  X.pa12=dm([PA],X.L12);X.co12=dm([CO],X.L12);X.b2b12=X.pa12+X.co12;X.all12=dm(allSrc,X.L12);
  X.mat12=dm([PA,CO],X.L12,'mat')+dm([PA,CO],X.L12,'sew');X.gm12=X.b2b12?(X.b2b12-X.mat12)/X.b2b12:0;
  X.paO=dm([PA],X.L12,'orders');X.coO=dm([CO],X.L12,'orders');
  const site=D.dir_months.filter(r=>X.L12.includes(r.month));const bySrc={};site.forEach(r=>bySrc[r.src]=(bySrc[r.src]||0)+r.sales);
  X.rank=Object.entries(bySrc).sort((a,b)=>b[1]-a[1]);
  const Y=last.slice(0,4),PY=String(+Y-1),upto=last.slice(5),ytd=y=>FM.filter(m=>m.startsWith(y)&&m.slice(5)<=upto);
  X.Y=Y;X.PY=PY;X.upto=upto;X.paY=dm([PA],ytd(Y));X.paP=dm([PA],ytd(PY));X.coY=dm([CO],ytd(Y));X.coP=dm([CO],ytd(PY));
  X.hasPrev=ytd(PY).length===ytd(Y).length&&X.paP>0;
  // consignment: what partners hold and what they keep
  const R=(D.consign&&D.consign.rows)||[];X.R=R;
  const sr=sum(R,'sold_retail'),sd=sum(R,'sold');X.share=sr?sd/sr:0;X.avgK=sr?1-X.share:0;X.wh=sum(R,'wh_sum');
  const ks=R.filter(r=>r.sold_retail>=20000).map(r=>1-r.sold/r.sold_retail).sort((a,b)=>a-b);
  X.baseK=ks.length?ks[Math.floor(ks.length/2)]:0;X.maxK=ks.length?ks[ks.length-1]:0;
  const hi=R.filter(r=>r.sold_retail>0&&1-r.sold/r.sold_retail>=.395);X.hi=hi;X.hiShare=sr?sum(hi,'sold_retail')/sr:0;
  X.costNet=X.pa12?(dm([PA],X.L12,'mat')+dm([PA],X.L12,'sew'))/X.pa12:0;X.costRetail=X.costNet*X.share;
  X.mBase=(1-X.baseK)-X.costRetail;X.mMax=(1-X.maxK)-X.costRetail;
  X.retail12=X.share?X.pa12/X.share:0;X.cover=X.retail12?X.wh/(X.retail12/12):0;
  // partners by client: sales windows, first and last month
  const corp=new Set(D.client_months.filter(r=>String(r.src).includes(CO)).map(r=>r.client));X.corp=corp;
  const C={};D.client_months.forEach(r=>{if(r.src!==PA)return;const c=C[r.client]||(C[r.client]={name:r.client,l6:0,l12:0,l2:0,ms:new Set(),last:'',first:'',mixed:corp.has(r.client)});
    if(X.L6.includes(r.month))c.l6+=r.sales;if(X.L12.includes(r.month)){c.l12+=r.sales;if(r.sales>0)c.ms.add(r.month)}if(X.L2.includes(r.month))c.l2+=r.sales;
    if(r.sales>0&&r.month>c.last)c.last=r.month;if(r.sales>0&&(!c.first||r.month<c.first))c.first=r.month});
  X.C=C;const cl=Object.values(C);
  X.active12=cl.filter(c=>c.l12>0);X.active2=cl.filter(c=>c.l2>0);
  X.top=[...X.active12].sort((a,b)=>b.l12-a.l12);X.top5=X.pa12?sum(X.top.slice(0,5),'l12')/X.pa12:0;
  X.fresh=X.active12.filter(c=>c.first>=X.L12[0]&&c.first>FM[0]);X.freshSales=sum(X.fresh,'l12');X.freshActive=X.fresh.filter(c=>c.l2>0);
  // stock on partners' shelves, partner by partner
  X.stock=R.filter(r=>r.wh_sum>0).map(r=>{const c=C[r.client]||{l6:0,last:'',mixed:corp.has(r.client)};const sh=r.sold_retail>0?r.sold/r.sold_retail:X.share;const s6=sh?c.l6/sh:0;
    const cov=s6>0?r.wh_sum/(s6/6):Infinity;const lvl=s6<=0?3:cov>12?2:cov>6?1:0;
    const act=['Поповнювати за продажами','Не довозити, доки запас не впаде нижче 6 місяців','Запас понад рік: не довозити, повільні позиції замінити тим, що продається','За 6 місяців продажів немає: забрати товар або повністю замінити асортимент'][lvl];
    return {name:r.client,wh:r.wh_sum,qty:r.wh_qty,s6,cov,lvl,act,last:c.last,mixed:c.mixed}}).sort((a,b)=>b.lvl-a.lvl||b.wh-a.wh);
  X.dead=X.stock.filter(s=>s.lvl===3);X.slow=X.stock.filter(s=>s.lvl>=2);
  // money owed
  const U=D.unpaid||[];X.od=U.filter(u=>!u.flag&&u.days>30).sort((a,b)=>b.debt-a.debt);X.fl=U.filter(u=>u.flag);X.odSum=sum(X.od,'debt');X.flSum=sum(X.fl,'debt');X.odMax=X.od.length?Math.max(...X.od.map(u=>u.days)):0;
  // corporate: calendar months
  const cm={};D.dir_months.filter(r=>r.src===CO&&FM.includes(r.month)).forEach(r=>{const k=r.month.slice(5);cm[k]=(cm[k]||0)+r.sales});
  const coAll=Object.values(cm).reduce((s,v)=>s+v,0);X.coPeaks=Object.entries(cm).sort((a,b)=>b[1]-a[1]).slice(0,3);X.coPeakShare=coAll?sum(X.coPeaks,e=>e[1])/coAll:0;
  X.kinds=[...(D.by_kind||[])].sort((a,b)=>b.sales-a.sales);X.art=(D.by_kind||[]).find(k=>/штучн/.test(k.kind));
  // quarters for the chart
  const Q={};FM.forEach(m=>{const q=m.slice(0,4)+'-'+Math.ceil(+m.slice(5)/3);const o=Q[q]||(Q[q]={q,pa:0,co:0,n:0});o.pa+=dm([PA],[m]);o.co+=dm([CO],[m]);o.n++});
  X.Q=Object.values(Q).sort((a,b)=>a.q<b.q?-1:1);
  return X;
}

const ROMAN=['I','II','III','IV'];const qlab=q=>ROMAN[+q.slice(5)-1]+' кв. '+q.slice(0,4);
function chart(X){
  const Q=X.Q,W=720,H=262,l=58,r=10,t=22,b=48,iw=W-l-r,ih=H-t-b,band=iw/Q.length,bw=Math.min(24,band*.5);
  const mx=Math.max(...Q.map(q=>q.pa+q.co),1),step=[5e4,1e5,2e5,25e4,5e5,1e6].find(s=>mx/s<=5)||1e6,top=Math.ceil(mx/step)*step,y=v=>t+ih-v/top*ih;
  let g='';for(let v=0;v<=top+1;v+=step){g+='<line x1="'+l+'" x2="'+(W-r)+'" y1="'+y(v)+'" y2="'+y(v)+'" stroke="#ece7de"/><text x="'+(l-8)+'" y="'+(y(v)+4)+'" text-anchor="end" font-size="11" fill="#6b645c">'+(v>=1e6?(v/1e6).toLocaleString('uk-UA')+' млн':Math.round(v/1e3)+' тис.')+'</text>'}
  const rr=(x,y0,w,h,tl)=>{if(h<=0)return '';const R=Math.min(4,h);return tl?'<path d="M'+x+','+(y0+h)+'V'+(y0+R)+'Q'+x+','+y0+' '+(x+R)+','+y0+'H'+(x+w-R)+'Q'+(x+w)+','+y0+' '+(x+w)+','+(y0+R)+'V'+(y0+h)+'Z"':'<rect x="'+x+'" y="'+y0+'" width="'+w+'" height="'+h+'"'};
  let bars='';Q.forEach((q,i)=>{const cx=l+band*i+band/2,x=cx-bw/2,hp=q.pa/top*ih,hc=q.co/top*ih,gap=hc>0&&hp>0?2:0;
    bars+=rr(x,t+ih-hp,bw,hp,hc<=0)+' fill="var(--s1)"/>';if(hc>0)bars+=rr(x,t+ih-hp-gap-hc,bw,hc,true)+' fill="var(--s2)"/>';
    bars+='<text x="'+cx+'" y="'+(t+ih-hp-gap-hc-6)+'" text-anchor="middle" font-size="11.5" fill="#141110">'+Math.round((q.pa+q.co)/1e3)+'</text>';
    bars+='<text x="'+cx+'" y="'+(t+ih+16)+'" text-anchor="middle" font-size="11" fill="#6b645c">'+ROMAN[+q.q.slice(5)-1]+(q.n<3?'*':'')+'</text>';
    bars+='<rect class="hit" data-i="'+i+'" x="'+(l+band*i)+'" y="'+t+'" width="'+band+'" height="'+ih+'" fill="transparent"/>'});
  const yrs=[...new Set(Q.map(q=>q.q.slice(0,4)))];let yl='';yrs.forEach(yr=>{const idx=Q.map((q,i)=>q.q.startsWith(yr)?i:-1).filter(i=>i>=0);const a=l+band*idx[0]+6,z=l+band*(idx[idx.length-1]+1)-6;yl+='<line x1="'+a+'" x2="'+z+'" y1="'+(t+ih+25)+'" y2="'+(t+ih+25)+'" stroke="#d9d2c6"/><text x="'+((a+z)/2)+'" y="'+(t+ih+40)+'" text-anchor="middle" font-size="11.5" fill="#141110">'+yr+'</text>'});
  const part=Q.filter(q=>q.n<3);
  return '<div class="chart" id="chart"><div class="lg"><span><i style="background:var(--s1)"></i>Партнери (продажі)</span><span><i style="background:var(--s2)"></i>Корпоративні</span><span>Над стовпчиком — разом, тис. грн</span></div>'
   +'<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="B2B-надходження по кварталах: партнери й корпоративні">'+g+'<line x1="'+l+'" x2="'+(W-r)+'" y1="'+(t+ih)+'" y2="'+(t+ih)+'" stroke="#bdb5a8"/>'+bars+yl+'</svg><div class="tip" id="tip"></div></div>'
   +(part.length?'<p class="how">* Неповний квартал: '+part.map(q=>qlab(q.q)+' — '+plural(q.n,'місяць','місяці','місяців')).join(', ')+' (поточний місяць не показано: звіти партнерів за нього ще не надійшли).</p>':'');
}
function hookChart(X){const el=document.getElementById('chart');if(!el)return;const tip=document.getElementById('tip');
  el.querySelectorAll('.hit').forEach(h=>{h.addEventListener('mousemove',e=>{const q=X.Q[+h.dataset.i];tip.innerHTML='<b>'+qlab(q.q)+(q.n<3?' ('+plural(q.n,'місяць','місяці','місяців')+')':'')+'</b><br><i style="background:var(--s1)"></i>Партнери: '+n0(q.pa)+' грн<br><i style="background:var(--s2)"></i>Корпоративні: '+n0(q.co)+' грн<br>Разом: '+n0(q.pa+q.co)+' грн';
    tip.style.display='block';const b=el.getBoundingClientRect();let x=e.clientX-b.left+14;if(x+tip.offsetWidth>b.width)x=e.clientX-b.left-tip.offsetWidth-14;tip.style.left=x+'px';tip.style.top=(e.clientY-b.top-10)+'px'});
    h.addEventListener('mouseleave',()=>tip.style.display='none')})}

const tbl=(head,rows,tot)=>'<div class="card"><table><tr>'+head+'</tr>'+rows.join('')+(tot||'')+'</table></div>';
const th=(l,c)=>'<th'+(c?' class="'+c+'"':'')+'>'+l+'</th>',tdn=v=>'<td class="num">'+n0(v)+'</td>';
const mixNote='* Клієнт ще й замовляє корпоративно; тут — лише його партнерські продажі, корпоративні замовлення — у рекомендації 4.';
function rec(no,title,tags,why,todo,kpi,extra){return '<section class="rec"><div class="hd"><span class="no">'+no+'</span><div><h3>'+title+'</h3><div>'+tags.map(t=>'<span class="tag'+(t[1]?' now':'')+'">'+t[0]+'</span>').join('')+'</div></div></div>'
  +'<div class="why">'+why+'</div><ul>'+todo.map(x=>'<li>'+x+'</li>').join('')+'</ul>'+(extra||'')+'<p class="kpi"><b>Міряємо:</b> '+kpi+'</p></section>'}

function draw(){
  const X=calc(),out=[];const bigger=X.rank.filter(e=>e[0]!==PA&&e[0]!==CO&&e[1]>X.b2b12).map(e=>e[0]);const place=!bigger.length?'найбільший напрям':bigger.length===1&&/сайт/i.test(bigger[0])?'другий напрям після сайту':(bigger.length+1)+'-й напрям за обсягом';
  const share12=X.all12?X.b2b12/X.all12:0,gP=X.hasPrev&&X.paP?X.paY/X.paP-1:null,gC=X.hasPrev&&X.coP?X.coY/X.coP:null;
  const ytdLab='січень–'+MON[+X.upto-1];
  const avgPa=X.paO?X.pa12/X.paO:0,avgCo=X.coO?X.co12/X.coO:0;
  const top=X.kinds[0],peaks=X.coPeaks.map(e=>MON[+e[0]-1]);const fq=X.Q.filter(q=>q.n===3),q0=fq[0]||X.Q[0],l4=fq.slice(-4),qlo=Math.min(...l4.map(q=>q.pa)),qhi=Math.max(...l4.map(q=>q.pa));
  out.push('<h1>B2B і партнерські продажі: що робити далі</h1><p class="meta">Рекомендації складено 21.12.2026. Цифри рахуються щоразу заново з того самого знімка KeyCRM і БІмп, що й «<a href="/b2b">B2B: продажі й склади</a>» (знімок на '+esc(D.at)+'). «Останні 12 місяців» — '+ml(X.L12[0])+' – '+ml(X.last)+'.</p>');
  out.push('<p class="lead">B2B вже не допоміжний канал: партнери й корпоративні клієнти за останні 12 місяців дали <b>'+money(X.b2b12)+'</b> — '+pc(share12)+' усіх продажів, записаних у CRM (без Etsy і Shopify)'+(X.hasPrev&&X.paP+X.coP>0?'; за '+ytdLab+' '+X.Y+' — '+(X.paY+X.coY>=1.95*(X.paP+X.coP)?(Math.round((X.paY+X.coY)/(X.paP+X.coP)*10)/10===2?'удвічі більше':'у '+(Math.round((X.paY+X.coY)/(X.paP+X.coP)*10)/10).toLocaleString('uk-UA')+' раза більше'):X.paY+X.coY>=X.paP+X.coP?'на '+pc((X.paY+X.coY)/(X.paP+X.coP)-1)+' більше':'на '+pc(1-(X.paY+X.coY)/(X.paP+X.coP))+' менше')+', ніж за ті самі місяці '+X.PY:'')+'. Найбільший резерв зараз — не нові партнери, а товар, що вже лежить на їхніх полицях, і умови, на яких вони працюють.</p>');
  out.push('<div class="sum"><ol>'
   +(X.hasPrev?'<li><b>Канал виріс за 2025 рік і тепер тримає рівень.</b> Партнерські продажі за квартал — від '+money(q0.pa)+' у '+qlab(q0.q)+' до '+money(qlo)+'–'+money(qhi)+' в останніх чотирьох повних кварталах; за '+ytdLab+' '+X.Y+' — на '+pc(Math.abs(gP))+' '+(gP>=0?'більше':'менше')+', ніж за ті самі місяці '+X.PY+'. Корпоративні — '+(gC>=1.5?'у '+(Math.round(gC*10)/10).toLocaleString('uk-UA')+' раза більше':'на '+pc(gC-1)+' більше')+' ('+money(X.coY)+' проти '+money(X.coP)+'). Усередині '+X.Y+' росту партнерських продажів немає — це й фіксує звіт B2B-менеджера.</li>':'')
   +'<li><b>На полицях партнерів лежить товару на '+money(X.wh)+'</b> за роздрібними цінами — приблизно '+plural(Math.round(X.cover),'місяць','місяці','місяців')+' їхніх продажів. У '+plural(X.dead.length,'партнера','партнерів','партнерів')+' товар на '+money(sum(X.dead,'wh'))+' не продавався жодного разу за пів року.</li>'
   +'<li><b>Умови з’їдають маржу.</b> Партнерам дістається в середньому '+pc(X.avgK)+' роздрібної ціни; '+pc(X.hiShare)+' партнерських продажів ідуть через партнерів зі знижкою від 40%. З кожних 100 грн роздрібу після матеріалів і пошиття бренду лишається ≈'+Math.round(X.mBase*100)+' грн за типової ставки ('+pc(X.baseK)+') і лише ≈'+Math.round(X.mMax*100)+' грн за найвищої ('+pc(X.maxK)+').</li>'
   +'<li><b>Корпоративне замовлення — найбільший чек.</b> У середньому '+money(avgCo)+' проти '+money(avgPa)+' у партнерському; '+peaks.slice(0,2).join(' і ')+' дають основні надходження — продавати їх треба за 6–8 тижнів.</li>'
   +(X.odSum+X.flSum>0?'<li><b>Гроші в дорозі.</b> Прострочено понад 30 днів '+money(X.odSum)+(X.flSum?'; ще '+money(X.flSum)+' — скасовані в CRM рахунки, за якими товар не повернуто в облік':'')+'.</li>':'')
   +'</ol></div>');
  out.push('<div class="kp"><div><span>B2B за 12 місяців</span><b>'+money(X.b2b12)+'</b><i>партнери '+money(X.pa12)+' · корпоративні '+money(X.co12)+'</i></div>'
   +'<div><span>Частка B2B у продажах CRM</span><b>'+pc(share12)+'</b><i>'+place+'; без Etsy і Shopify</i></div>'
   +'<div><span>Лишається після матеріалів і пошиття</span><b>'+pc(X.gm12)+'</b><i>від надходжень B2B, до зарплат</i></div>'
   +'<div><span>Товар у партнерів, роздріб</span><b>'+money(X.wh)+'</b><i>≈ '+plural(Math.round(X.cover),'місяць','місяці','місяців')+' продажів</i></div>'
   +'<div><span>Партнерів з продажами</span><b>'+X.active12.length+'</b><i>за 12 міс.; продавали за останні 2 міс. — '+X.active2.length+'</i></div></div>');
  out.push('<h2>B2B по кварталах</h2>'+chart(X));
  out.push(tbl(th('Квартал')+th('Партнери, грн','num')+th('Корпоративні, грн','num')+th('Разом, грн','num'),X.Q.map(q=>'<tr><td>'+qlab(q.q)+(q.n<3?'*':'')+'</td>'+tdn(q.pa)+tdn(q.co)+tdn(q.pa+q.co)+'</tr>')));
  out.push('<p class="how">Партнерські — лише те, що партнери продали й оплатили (без % партнера); корпоративні — повною сумою. Місяць — за датою реалізації в БІмп: партнер звітує й платить за попередній місяць, тому окремі місяці «стрибають»; висновки робимо за кварталами й роками.</p>');

  out.push('<h2>Що зробити в найближчі 30 днів</h2><div class="todo">'
   +'<div><b>Переглянути товар у партнерів</b>Почати з '+plural(X.dead.length,'партнера','партнерів','партнерів')+' без продажів за пів року: забрати або замінити асортимент.<em>Рекомендація 1</em></div>'
   +'<div><b>Зібрати прострочені оплати</b>'+(X.od.length?plural(X.od.length,'рахунок','рахунки','рахунків')+' на '+money(X.odSum)+'; скасовані рахунки з товаром — розібрати з бухгалтерією.':'Прострочених оплат немає — тримати так.')+'<em>Рекомендація 2</em></div>'
   +'<div><b>Переглянути підвищені ставки</b>'+plural(X.hi.length,'партнер','партнери','партнерів')+' працюють зі знижкою від 40%: продовжувати лише під план обсягу.<em>Рекомендація 3</em></div>'
   +'<div><b>Почати продаж до 8 березня</b>Корпоративні пропозиції й дзвінки — з середини січня: березень — один із найсильніших корпоративних місяців.<em>Рекомендація 4</em></div></div>');

  out.push('<h2>Рекомендації</h2>');
  // 1 stock
  const stockRows=X.stock.map(s=>'<tr class="'+(s.lvl>=2?'hot':'')+'"><td class="name">'+esc(s.name)+(s.mixed?' *':'')+'</td>'+tdn(s.wh)+tdn(s.s6)+'<td class="num">'+(s.cov===Infinity?'—':Math.round(s.cov))+'</td><td>'+(s.last?ml(s.last):'—')+'</td><td class="act">'+s.act+'</td></tr>');
  const SHOW=10;
  out.push(rec(1,'Спершу — товар, що вже лежить у партнерів',[['січень',1],['B2B-менеджер']],
   'У партнерів зараз товару на <b>'+money(X.wh)+'</b> за роздрібними цінами (склади партнерів у БІмп) — це ≈'+plural(Math.round(X.cover),'місяць','місяці','місяців')+' їхніх продажів. '+(X.dead.length?'<b>'+plural(X.dead.length,'партнер тримає','партнери тримають','партнерів тримають')+' '+money(sum(X.dead,'wh'))+'</b> без жодного продажу за останні 6 місяців.':'')+' Поки товар лежить там, де не продається, його немає ні на сайті, ні в корпоративних наборах, ні в тих точках, де він іде.',
   ['Пройти таблицю нижче зверху вниз: де продажів за 6 місяців немає — забрати товар або повністю замінити асортимент тим, що продається в каналі ('+X.kinds.slice(0,3).map(k=>kname(k.kind)).join(', ')+').',
    'Не довозити партнеру, у якого запас більший за 6 місяців його продажів; повільні позиції міняти на ті, що продаються саме в нього.',
    'Новому партнеру — стартова партія на 2–3 місяці очікуваних продажів і перевірка через 90 днів: продається — поповнюємо, ні — забираємо.',
    'Щомісяця дивитися вкладку «Передано партнерам» на сторінці «B2B: продажі й склади».'],
   'товар у партнерів у місяцях продажів (зараз ≈'+Math.round(X.cover)+'; ціль — не більше 6) і суму товару без продажів за пів року (зараз '+money(sum(X.dead,'wh'))+'; ціль — нуль).',
   '<div id="stockT">'+tbl(th('Партнер')+th('На полиці, роздріб','num')+th('Продано за 6 міс., роздріб (оцінка)','num')+th('Запас, місяців','num')+th('Останній продаж')+th('Що зробити'),stockRows.slice(0,SHOW))+'</div>'
   +(stockRows.length>SHOW?'<button class="more" id="stockMore">Показати всіх ('+stockRows.length+')</button>':'')
   +'<p class="how">Склад — залишок на складі партнера в БІмп за роздрібними цінами сайту, без наборів. Продажі за 6 місяців переведено в роздріб за знижкою цього партнера. '+(X.stock.some(s=>s.mixed)?mixNote:'')+'</p>'));
  window.__stockRows=stockRows;
  // 2 money
  const odRows=X.od.map(u=>'<tr><td class="name">'+esc(u.client)+'</td><td>'+esc(u.src===CO?'корпоративний':'партнер')+'</td><td>'+esc(u.date)+'</td>'+tdn(u.debt)+'<td class="num">'+u.days+'</td></tr>');
  out.push(rec(2,'Оплата — до 30 днів, нова поставка — після оплати попередньої',[['січень',1],['B2B-менеджер'],['бухгалтерія']],
   (X.od.length?'Прострочено понад 30 днів <b>'+money(X.odSum)+'</b> у '+plural(X.od.length,'рахунку','рахунках','рахунках')+', найстарішому — '+plural(X.odMax,'день','дні','днів')+'.':'Прострочених оплат понад 30 днів зараз немає.')+(X.flSum?' Ще <b>'+money(X.flSum)+'</b> — рахунки, скасовані в CRM, хоча реалізацію в БІмп не знято: або товар у партнера без документа, або помилка обліку.':''),
   ['Домовитися з кожним партнером про один ритм: звіт про продажі до 5-го числа, оплата — до 20-го.',
    'Нову партію відвантажувати, лише коли закрито оплату попередньої.',
    'Скасовані рахунки з незнятою реалізацією розібрати з бухгалтерією: повернути товар в облік або виставити рахунок знову.'],
   'борг понад 30 днів (зараз '+money(X.odSum)+'; ціль — нуль).',
   X.od.length?tbl(th('Клієнт')+th('Формат')+th('Відвантажено')+th('Борг, грн','num')+th('Днів','num'),odRows):''));
  // 3 commission
  const hiRows=[...X.hi].sort((a,b)=>b.sold_retail-a.sold_retail).map(r=>{const k=1-r.sold/r.sold_retail;return '<tr><td class="name">'+esc(r.client)+'</td>'+tdn(r.sold_retail)+tdn(r.sold)+'<td class="num">'+pc(k)+'</td><td class="num">≈'+Math.round(((1-k)-X.costRetail)*100)+'</td></tr>'});
  out.push(rec(3,'Знижка партнера: одна базова ставка, більша — лише під план',[['січень',1],['власниця'],['B2B-менеджер']],
   'Типова знижка партнера — <b>'+pc(X.baseK)+'</b> роздрібної ціни, середня по всіх продажах — '+pc(X.avgK)+'. Через партнерів зі знижкою від 40% пройшло <b>'+pc(X.hiShare)+'</b> партнерських продажів 2025–2026. Матеріали й пошиття забирають ≈'+Math.round(X.costRetail*100)+' грн з кожних 100 грн роздрібу, тому за типової ставки бренду лишається ≈'+Math.round(X.mBase*100)+' грн, а за знижки '+pc(X.maxK)+' — ≈'+Math.round(X.mMax*100)+' грн'+(X.mMax>0?', у '+(Math.round(X.mBase/X.mMax*10)/10).toLocaleString('uk-UA')+' раза менше з тієї самої хустки':'')+'.',
   ['Записати базову ставку для всіх партнерів і умови, за яких вона більша: письмово, на 3 місяці, з планом обсягу; план не виконано — повертаємося до базової.',
    'Переглянути з кожним партнером зі списку нижче: що він дає за підвищену ставку (обсяг, вітрину, події, свою аудиторію).',
    'Не компенсувати слабкі продажі знижкою: спершу асортимент і підтримка в точці (рекомендації 1 і 7).'],
   'середню знижку партнерів (зараз '+pc(X.avgK)+') і частку продажів зі знижкою від 40% (зараз '+pc(X.hiShare)+').',
   X.hi.length?tbl(th('Партнер')+th('Продано, роздріб','num')+th('Бренду після знижки','num')+th('Знижка','num')+th('Лишається бренду з 100 грн після матеріалів і пошиття','num'),hiRows):''));
  // 4 corporate
  out.push(rec(4,'Корпоративні: продавати сезон за 6–8 тижнів',[['з середини січня',1],['B2B-менеджер'],['маркетинг']],
   'Корпоративне замовлення в середньому <b>'+money(avgCo)+'</b> — '+(avgPa?'у '+plural(Math.round(avgCo/avgPa),'раз','рази','разів')+' більше за партнерське ('+money(avgPa)+')':'')+'. '+(peaks.length?'Найбільше приходить у '+X.coPeaks.map(e=>MONL[+e[0]-1]).join(', ')+' — '+pc(X.coPeakShare)+' корпоративних надходжень.':'')+' Відмови, за звітом B2B-менеджера, — найчастіше через ціну, далі — через терміни й через те, що команда переважно чоловіча.',
   ['Календар: у середині січня — пропозиції й дзвінки на 8 березня; у жовтні — на Новий рік; між ними — дні народження компаній, конференції, подарунки партнерам.',
    'Готові матеріали вже є: сторінка «<a href="https://obiimy-landing-production.up.railway.app/b2b-team-main">Подарунки для команди</a>», <a href="https://obiimy-landing-production.up.railway.app/obiimy-podarunky-dlia-komandy.pdf">PDF для HR</a>, генератор комерційної пропозиції <a href="https://obiimy-landing-production.up.railway.app/kp">/kp</a>. Надсилати їх одразу в першому листі.',
    'На «терміни» — пропонувати набори з наявного складу з готовим пакуванням і наліпкою з логотипом (вона безкоштовна), індивідуальний принт — лише коли є час.',
    'На «команда чоловіча» — '+(top?kname(top.kind)+' (найбільший виріб B2B за виручкою)':'маски для сну')+', паше, твіллі як аксесуар для сумки.',
    'На «дорого» — нижчі сходинки: резинки, твіллі, невеликі набори за цінами сайту; рахувати бюджет на людину, а не на подарунок.',
    'Повторні клієнти — найкращий ресурс каналу: кожному, хто вже замовляв, нагадати за 2 місяці до тієї самої дати.'],
   'кількість корпоративних замовлень (за 12 міс. — '+X.coO+'), середнє замовлення ('+money(avgCo)+') і частку повторних клієнтів.'));
  // 5 key partners
  const topRows=X.top.slice(0,8).map(c=>'<tr><td class="name">'+esc(c.name)+(c.mixed?' *':'')+'</td>'+tdn(c.l12)+'<td class="num">'+c.ms.size+' з 12</td><td class="num">'+pc(X.pa12?c.l12/X.pa12:0)+'</td></tr>');
  out.push(rec(5,'Ключові партнери — свій план на кожного',[['I квартал'],['B2B-менеджер'],['маркетинг']],
   'П’ятеро найбільших партнерів дали <b>'+pc(X.top5)+'</b> партнерських продажів за 12 місяців; втрата будь-кого з них помітна, але не критична. Найстабільніші продають майже щомісяця — саме вони тримають рівень каналу.',
   ['Раз на квартал — розмова з кожним: продажі, залишок, що замінити, що поставити до сезону.',
    'Ранній доступ до нових принтів і колекцій, лімітовані позиції для їхньої аудиторії.',
    'Навчання персоналу «як носити» (одна хустка — шість образів, твіллі — чотири) і пакет фото й текстів для їхніх соцмереж.',
    'Хто купує і як партнер, і корпоративно, — один план і один менеджер на обидва формати.'],
   'продажі ключових партнерів за квартал і їхній запас у місяцях.',
   tbl(th('Партнер')+th('Продажі за 12 міс., грн','num')+th('Місяців із продажами','num')+th('Частка партнерських','num'),topRows)+(X.top.slice(0,8).some(c=>c.mixed)?'<p class="how">'+mixNote+'</p>':'')));
  // 6 new partners
  out.push(rec(6,'Нові партнери — з тих типів, що вже продають, і з перевіркою через 90 днів',[['протягом року'],['B2B-менеджер']],
   'Нових партнерів, що почали продавати за останні 12 місяців, — <b>'+X.fresh.length+'</b>; вони дали '+pc(X.pa12?X.freshSales/X.pa12:0)+' партнерських продажів. Але за останні 2 місяці продавали лише '+X.freshActive.length+' з них: нових багато, утримується менше половини.',
   ['Шукати серед типів, що вже працюють: салони краси й нігтьові студії, готелі й курорти, концепт-стори й бутики, магазини за кордоном з українською аудиторією.',
    'Готові бази й пропозиції: компанії Києва й Львова — на сторінці «<a href="/partners">Партнери</a>»; для весільних салонів — сторінка й PDF «<a href="/wedding">Весільні салони</a>».',
    'Стандарт старту: невелика партія з того, що продається в каналі, полична картка, коротке навчання персоналу, дата перевірки через 90 днів.',
    'Не брати партнера, якому нема кому продавати: без вітрини біля каси, без трафіку або без персоналу, що розповідає про товар.'],
   'скільки нових партнерів продають на четвертий місяць після старту (зараз продають '+X.freshActive.length+' з '+X.fresh.length+').'));
  // 7 support at point of sale
  out.push(rec(7,'Підтримка продажів у точці — завдання маркетингу',[['I квартал'],['маркетинг']],
   'Звіт B2B-менеджера правильно називає головне обмеження: партнер продає стільки, скільки покупці знають бренд і розуміють, як носити шовк. Це можна дати партнеру готовим.',
   ['Набір партнера: полична картка з історією принта й QR на нього, короткий посібник «як носити» з фото з деки й лукбука.',
    'Щомісяця — пакет фото й текстів для соцмереж партнера під сезон (8 березня, весна, відпустки, Новий рік).',
    'Сезонні активації разом із партнером: вітрина, подія в салоні, подарунок до покупки — один календар для маркетингу й B2B.',
    'Міряти до й після: продажі точки за 3 місяці до набору й після.'],
   'продажі партнерів, які отримали набір, проти тих, хто ще ні.'));
  // 8 abroad
  out.push(rec(8,'Закордонні партнери: одна ціна з онлайн-магазином і «полиця без меж»',[['I квартал'],['B2B-менеджер'],['маркетинг']],
   'За звітом B2B-менеджера, закордонні партнери дають близько половини партнерських продажів, а міжнародний магазин <a href="https://shop.obiimy.world">shop.obiimy.world</a> продає ті самі принти в доларах. Покупець за кордоном бачить і полицю партнера, і сайт.',
   ['Звірити роздрібні ціни закордонних партнерів із цінами shop.obiimy.world, щоб не було двох цін на ту саму хустку.',
    'Дати кожному партнеру власний промокод на сторінці «<a href="/promo">Промокоди</a>» і QR на магазин для принтів і розмірів, яких немає на полиці; продажі за кодом видно, винагороду партнеру обговорити окремо.',
    'Позначити в CRM регіон партнера, щоб частку закордону рахувати автоматично (зараз її немає в знімку).'],
   'продажі закордонних партнерів і замовлення в shop.obiimy.world за їхніми кодами.'));
  // 9 budget line
  out.push(rec(9,'Бюджетна лінійка — рішення власниці, а не менеджера',[['до березня'],['власниця']],
   'Звіт B2B-менеджера пропонує закриту корпоративну лінійку зі штучного шовку. У корпоративних пропозиціях бренд обіцяє «лише 100% натуральний шовк» (лист власниці від 01.10.2026)'+(X.art?', але хустки зі штучного шовку вже продавались у B2B: '+plural(Math.round(X.art.qty),'штука','штуки','штук')+' на '+money(X.art.sales)+' за 2025–2026':'')+'.',
   ['Вирішити одне з двох: або лінійки немає взагалі, або вона окрема — з власною назвою, чесним складом на етикетці й лише за запитом, ніколи як «шовк OBIIMY».',
    'Поки рішення немає — на «дорого» відповідати нижчими сходинками з натурального шовку (рекомендація 4).'],
   'рішення записане й однакове в усіх пропозиціях.'));
  // 10 collaborations
  out.push(rec(10,'Колаборації — дві-три на рік, за одним шаблоном',[['протягом року'],['маркетинг'],['власниця']],
   'Колаборація з KRAЇNA EDEM дала лімітовану хустку, окрему сторінку продажу з оплатою карткою й корпоративні замовлення партнера восени. Звіт B2B-менеджера пропонує наступні — з брендом весільних суконь і ювелірним брендом.',
   ['Обирати партнера, у якого є своя аудиторія й свій канал продажу, а не лише логотип.',
    'Шаблон: спільний принт або лімітований тираж → сторінка передзамовлення з оплатою → корпоративна пропозиція самому партнеру → пакет контенту для обох.',
    'Готувати за 3–4 місяці до сезону; маркетинг — з першого дня, як і пише звіт менеджера.'],
   'продажі кожної колаборації та нових клієнтів, які прийшли через неї.'));
  // 11 one ledger
  out.push(rec(11,'Один облік замість двох',[['січень',1],['B2B-менеджер'],['власниця']],
   'Звіт B2B-менеджера рахується з окремої таблиці, а ця сторінка — з KeyCRM і БІмп. Підсумки за 14 місяців відрізняються не більше ніж на 2–3%, але місяці зсунуті, тому «найкращий» і «найгірший» місяць у двох джерелах різні.',
   ['Єдине джерело — KeyCRM: звіт партнера заноситься тим місяцем, за який він складений; окрема таблиця — лише робоча.',
    'Раз на місяць — коротка зустріч за сторінками «B2B: продажі й склади» і цією: продажі, запас у партнерів, борги, план на місяць.',
    'Рахувати не лише надходження, а й те, що лишається після матеріалів, пошиття й комісій: «чисті надходження» — це ще не прибуток.'],
   'одна цифра місяця в обох звітах.'));

  // KPI table
  const kpi=[['Надходження B2B за 12 місяців',money(X.b2b12),'план на 2027 ставить власниця'],
   ['Лишається після матеріалів і пошиття',pc(X.gm12),'не нижче поточного'],
   ['Середня знижка партнерів',pc(X.avgK),'не вище базової'],
   ['Частка партнерських продажів зі знижкою від 40%',pc(X.hiShare),'лише за угодами з планом'],
   ['Товар у партнерів, місяців продажів','≈'+Math.round(X.cover),'не більше 6'],
   ['Товар без продажів за 6 місяців',money(sum(X.dead,'wh')),'нуль'],
   ['Борг понад 30 днів',money(X.odSum),'нуль'],
   ['Партнерів, що продавали за останні 2 місяці',X.active2.length+' з '+X.active12.length,'більшість'],
   ['Корпоративних замовлень за 12 місяців',String(X.coO),'зростання'],
   ['Нових партнерів, що продають на 4-й місяць',X.freshActive.length+' з '+X.fresh.length,'більше половини']];
  out.push('<h2>Показники, за якими стежити</h2>'+tbl(th('Показник')+th('Зараз','num')+th('Пропонована ціль'),kpi.map(k=>'<tr><td class="name">'+k[0]+'</td><td class="num">'+k[1]+'</td><td class="act">'+k[2]+'</td></tr>'))
   +'<p class="how">Цілі — пропозиція для обговорення, а не план. «Зараз» перераховується з кожним новим знімком даних.</p>');

  // the manager's report
  out.push('<h2>Звіт B2B-менеджера</h2><p>Розбір звіту «B2B продажі (жовтень 2025 – листопад 2026)» від 03.12.2026 — що в ньому точне, де висновки не тримаються і як його цифри сходяться з обліком — на окремій сторінці «<a href="/b2b-report">Звіт B2B: коментар</a>». Коротко: підсумки збігаються з обліком у межах 2–3%, але звіт не бачить собівартості, товару на полицях партнерів і боргів, а рекомендації не мають цілей і строків.</p>');
  out.push('<h2>Звідки цифри</h2><p class="how">Продажі партнерів — джерело CRM «ПАРТНЕРИ продажі» (те, що партнери продали й оплатили, без % партнера); корпоративні — джерело «Корпоративні», повною сумою; лише відвантажене й оплачене. Матеріали й пошиття — з вкладки «Собівартість» на сторінці «B2B: продажі й склади»; зарплати й податки тут не віднято. Товар у партнерів — залишки їхніх складів у БІмп за роздрібними цінами сайту, без наборів. Частка B2B — серед напрямів, записаних у KeyCRM (Etsy й Shopify не враховано: їхні суми в доларах). Звіт B2B-менеджера — PDF «B2B продажі (жовтень 2025 – листопад 2026)» від 03.12.2026. Ціни й умови для клієнтів — лише з сайту obiimy.world і листа власниці; чого там немає, уточнюємо в розрахунку.</p>');
  document.getElementById('app').innerHTML=out.join('');hookChart(X);if(KEY)document.querySelectorAll('#app a[href^="/"]').forEach(a=>{a.href+=(a.href.includes('?')?'&':'?')+'key='+encodeURIComponent(KEY)});
  const mb=document.getElementById('stockMore');if(mb)mb.onclick=()=>{document.getElementById('stockT').innerHTML=tbl(th('Партнер')+th('На полиці, роздріб','num')+th('Продано за 6 міс., роздріб (оцінка)','num')+th('Запас, місяців','num')+th('Останній продаж')+th('Що зробити'),window.__stockRows);mb.remove()};
}
(async()=>{try{const r=await api('/api/b2b');D=await r.json();if(!D.ok||!D.months||!D.months.length){document.getElementById('app').innerHTML='<p class="empty">Даних ще немає: завантажте знімок на сторінці «<a href="/b2b">B2B: продажі й склади</a>».</p>';return}draw()}
  catch(e){document.getElementById('app').innerHTML='<p class="empty">Не вдалося завантажити дані: '+esc(e.message)+'</p>'}})();
</script></body></html>"""
