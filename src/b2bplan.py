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
.todo{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px;margin:10px 0}.todo div{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px;font-size:14.5px}.todo b{display:block;font-weight:600;margin-bottom:3px}.todo em{font-style:normal;color:var(--muted);font-size:12.5px;display:block;margin-top:6px}
.rec{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 22px 16px;margin:0 0 14px}
.rec .hd{display:flex;gap:12px;align-items:flex-start;margin:0 0 10px}.rec .no{flex:none;width:30px;height:30px;border-radius:50%;background:var(--ink);color:#fff;display:flex;align-items:center;justify-content:center;font-size:14px;font-weight:500;margin-top:-2px}
.rec .tag{display:inline-block;font-size:12.5px;color:var(--ink);border:1px solid var(--line);border-radius:999px;padding:2px 9px;margin:4px 6px 0 0}.rec .tag.now{background:var(--mark);border-color:#ecd98a;color:var(--ink)}
.rec .why{background:#fbf9f5;border-radius:10px;padding:10px 14px;margin:0 0 10px;font-size:14.5px}.rec .why b{font-weight:500}
.rec ul{margin:0 0 8px;padding-left:20px}.rec li{margin:0 0 6px}.rec .kpi{font-size:14.5px;color:var(--ink);margin:8px 0 0;padding-top:8px;border-top:1px solid var(--line)}.rec .kpi b{font-weight:600}.rec .tag b{font-weight:400;color:var(--muted)}.chip{display:inline-block;font-size:12.5px;border-radius:999px;padding:1px 9px;border:1px solid var(--line);white-space:nowrap}.chip.c4{background:#fdf1ef;border-color:#efc2bd;color:#b3261e}.chip.c5{background:#fff3c4;border-color:#ecd98a;color:#141110}.chip.cn{background:#fbf9f5;color:var(--muted)}.chip.c3{background:#fff8e1;border-color:#ecd98a;color:#7a5a00}.chip.c2,.chip.c1{background:#fbf9f5;color:var(--ink)}.chip.c0{background:#effaf2;border-color:#b9dcc3;color:#1f7a3a}.chart .ct{font-size:14.5px;font-weight:500;margin:0 0 6px}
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
.swipe{font-size:12px;color:var(--muted);margin:10px 0 -4px}
@media(max-width:760px){.card td:first-child,.card th:first-child{position:sticky;left:0;z-index:1;background:#fff;box-shadow:1px 0 0 var(--line)}.card tr.hot td:first-child{background:#fff8e1}.card tr.tot td:first-child{background:#fbf9f5}.card td.name{min-width:120px;max-width:150px}
.chart{overflow-x:auto;-webkit-overflow-scrolling:touch}.chart svg{min-width:600px}.kp{grid-template-columns:1fr 1fr}.kp b{font-size:19px;white-space:normal}main{padding:18px 14px 50px}h1{font-size:25px}h2{font-size:20px;margin-top:32px}.rec{padding:16px 16px 14px}.sum{padding:14px 16px}.two{grid-template-columns:1fr}.lead{font-size:16px}}
@media print{.more{display:none}.rec,.box,.chart{break-inside:avoid}}
</style></head><body><main id="app"><p class="empty">Завантажую дані…</p></main>
<script>
const KEY=new URLSearchParams(location.search).get('key')||'';const api=u=>fetch(u+(KEY?(u.includes('?')?'&':'?')+'key='+encodeURIComponent(KEY):''),{cache:'no-store'});
const esc=s=>String(s??'').replace(/[<>&"]/g,m=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[m]));
const NB='\u00a0',n0=v=>Math.round(v).toLocaleString('uk-UA').replace(/\s/g,NB),pc=v=>Math.round(v*100)+'%';
const fd=s=>s?s.slice(8,10)+'.'+s.slice(5,7)+'.'+s.slice(0,4):'';
const cap=w=>{const m=w.match(/^([«"']*)(.*)$/);const b=m[2];return b.length>3&&b===b.toUpperCase()&&/[А-ЯІЇЄҐ]/.test(b)?m[1]+b[0]+b.slice(1).toLowerCase():w};
// a short name for a CRM client: no person in brackets, no Latin double of a Cyrillic name, no legal tail; the full name stays in the tooltip
const nm=s=>{let t=String(s).replace(/Товариство з обмеженою відповідальністю/i,'ТОВ').replace(/"([^"]+)"/g,'«$1»').replace(/\s*\([^)]*\)/g,'').trim();{const f=t.split(/\s+/);if(f[0]==='ФОП'&&f.length>=5)return cap(f[f.length-1])+' (ФОП '+cap(f[1])+')'}if(t.includes(' / ')){const z=t.split(' / ').pop().trim();if(z.split(/\s+/).length<=3)t=z}t=t.split(' - ')[0].trim();let w=t.split(/\s+/);if(w.some(x=>/[а-яіїєґ]/i.test(x))&&!/^(ТОВ|ФОП)$/.test(w[0])){const k=w.filter(x=>/[а-яіїєґ0-9]/i.test(x));if(k.length)w=k;const j=w.findIndex((x,i)=>i>0&&/^(ТОВ|ФОП)$/.test(x));if(j>0)w=w.slice(0,j)}return w.map(cap).join(' ').replace(/,(\S)/g,', $1')};
const who=s=>'<span title="'+esc(s)+'">'+esc(nm(s))+'</span>';
const money=v=>{const a=Math.abs(v);return a>=1e6?(Math.round(v/1e4)/100).toLocaleString('uk-UA')+NB+'млн'+NB+'грн':a>=1e4?Math.round(v/1e3).toLocaleString('uk-UA').replace(/\s/g,NB)+NB+'тис.'+NB+'грн':a>=1e3?'≈'+(Math.round(v/100)/10).toLocaleString('uk-UA')+NB+'тис.'+NB+'грн':n0(v)+NB+'грн'};
const rng=(a,b)=>Math.round(a/1e3)+'–'+Math.round(b/1e3)+NB+'тис.'+NB+'грн';
const times=r=>{const v=Math.round(r*10)/10;return v===2?'удвічі':Number.isInteger(v)?'у '+v+' рази'.replace(/рази$/,v>=5?'разів':'рази'):'у '+v.toLocaleString('uk-UA')+' раза'};
const sum=(a,f)=>a.reduce((s,r)=>s+(typeof f==='function'?f(r):(r[f]||0)),0);
const MON=['січень','лютий','березень','квітень','травень','червень','липень','серпень','вересень','жовтень','листопад','грудень'];
const MONL=['січні','лютому','березні','квітні','травні','червні','липні','серпні','вересні','жовтні','листопаді','грудні'];
const ml=m=>MON[+m.slice(5)-1]+' '+m.slice(0,4);
const plural=(n,a,b,c)=>{const t=n%10,h=n%100;return n+NB+(t===1&&h!==11?a:t>=2&&t<=4&&(h<10||h>=20)?b:c)};
// non-breaking spaces between a number and its unit or the next group of digits, in text only (never inside tags)
const tidy=h=>h.split(/(<[^>]+>)/).map(x=>x.startsWith('<')?x:x.replace(/(\d) (?=\d{3}\b|грн|тис\.|млн|%|днів|дні|день|місяц|штук|партнер|рахун|раз|з\s\d)/g,'$1'+NB).replace(/(≈|№) (?=\d)/g,'$1'+NB).replace(/(тис\.|млн) грн/g,'$1'+NB+'грн').replace(/ — /g,NB+'— ').replace(/(\d) × (\d)/g,'$1'+NB+'×'+NB+'$2').replace(/\b(I{1,3}|IV) кв\./g,'$1'+NB+'кв.')).join('');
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
  const lossOf=r=>Math.max(0,r.sold_retail*(1-X.baseK)-r.sold),buy=r=>r.given>0&&r.sold_retail>r.given;X.hiLoss=sum(hi,lossOf);X.hiLossBuy=sum(hi.filter(buy),lossOf);
  X.costNet=X.pa12?(dm([PA],X.L12,'mat')+dm([PA],X.L12,'sew'))/X.pa12:0;X.costRetail=X.costNet*X.share;
  X.mBase=(1-X.baseK)-X.costRetail;X.mMax=(1-X.maxK)-X.costRetail;
  X.retail12=X.share?X.pa12/X.share:0;X.cover=X.retail12?X.wh/(X.retail12/12):0;
  // partners by client: sales windows, first and last month
  const CM=[];D.client_months.forEach(r=>{if(!String(r.src).includes('+')){CM.push(r);return}
    const same=D.client_months.filter(x=>x.month===r.month&&String(x.src).includes('+')).length;
    const co=dm([CO],[r.month])-sum(D.client_months.filter(x=>x.src===CO&&x.month===r.month),'sales');
    if(same===1&&co>=0&&co<=r.sales){CM.push({...r,src:CO,sales:co});CM.push({...r,src:PA,sales:r.sales-co})}else CM.push(r)});X.CM=CM;
  const corp=new Set(CM.filter(r=>String(r.src).includes(CO)).map(r=>r.client));X.corp=corp;
  const C={};CM.forEach(r=>{if(r.src!==PA)return;const c=C[r.client]||(C[r.client]={name:r.client,l6:0,l12:0,l2:0,ms:new Set(),last:'',first:'',mixed:corp.has(r.client)});
    if(X.L6.includes(r.month))c.l6+=r.sales;if(X.L12.includes(r.month)){c.l12+=r.sales;if(r.sales>0)c.ms.add(r.month)}if(X.L2.includes(r.month))c.l2+=r.sales;
    if(r.sales>0&&r.month>c.last)c.last=r.month;if(r.sales>0&&(!c.first||r.month<c.first))c.first=r.month});
  X.C=C;const cl=Object.values(C);
  X.active12=cl.filter(c=>c.l12>0);X.active2=cl.filter(c=>c.l2>0);
  X.top=[...X.active12].sort((a,b)=>b.l12-a.l12);X.top5=X.pa12?sum(X.top.slice(0,5),'l12')/X.pa12:0;
  const lastGiven=n=>((R.find(r=>r.client===n)||{}).last||'').slice(0,7),mAgo=(m,k)=>{const d=new Date(m+'-01');d.setMonth(d.getMonth()-k);return d.toISOString().slice(0,7)};
  X.fresh=X.active12.filter(c=>c.first>=X.L12[0]&&c.first>FM[0]&&c.l12>=1000&&!(lastGiven(c.name)&&lastGiven(c.name)<mAgo(c.first,6)));X.freshSales=sum(X.fresh,'l12');X.freshOld=X.fresh.filter(c=>c.first<=X.L12[X.L12.length-5]);X.freshOldActive=X.freshOld.filter(c=>c.l2>0);
  // stock on partners' shelves, partner by partner
  // two views of what a partner holds: the partner's warehouse in БІмп, and the CRM documents since the period start (handed over − returned − sold at retail);
  // where they disagree by more than 30 %, nothing is decided before a count on the shelf. A single recent transfer with nothing sold is a new partner.
  const atD=new Date(D.at);
  X.stock=R.filter(r=>r.wh_sum>0||r.left>0).map(r=>{const c=C[r.client]||{l6:0,last:'',mixed:corp.has(r.client)};const sh=r.sold_retail>0?r.sold/r.sold_retail:X.share;const s6=sh?c.l6/sh:0;
    const wh=r.wh_sum,mv=Math.max(0,r.left),agree=wh>0&&mv>0&&Math.abs(wh-mv)<=.3*Math.max(wh,mv);
    const fresh=r.given_n===1&&!r.back_n&&!r.sold_retail&&!!r.last&&(atD-new Date(r.last))/864e5<90;
    const cov=agree&&s6>0?wh/(s6/6):Infinity,cr=Math.round(cov);
    const lvl=fresh?0:!agree?5:s6<=0?4:cr>24?3:cr>12?2:cr>6?1:0;
    const act=fresh?'Новий: перевірка через 90 днів':['Поповнювати','Не довозити','Не довозити, замінити повільні','Повернути частину','Забрати або замінити','Спершу звірити'][lvl];
    return {name:r.client,wh,mv,agree,fresh,s6,cov:agree?cov:null,lvl,act,excess:agree&&!fresh?Math.max(0,wh-s6):0,last:c.last,given:r.last,mixed:c.mixed}}).sort((a,b)=>Math.max(b.wh,b.mv)-Math.max(a.wh,a.mv));
  X.dead=X.stock.filter(s=>s.lvl===4);X.check=X.stock.filter(s=>s.lvl===5);X.agreeN=X.stock.filter(s=>s.agree).length;X.agree5=X.stock.filter(s=>s.wh>0&&Math.abs(s.wh-s.mv)<=.05*Math.max(s.wh,s.mv)).length;X.excess=sum(X.stock,'excess');
  X.big5=X.stock.filter(s=>!s.fresh&&s.wh>0).sort((a,b)=>b.wh-a.wh).slice(0,5);X.big40=X.stock.filter(s=>!s.fresh&&Math.max(s.wh,s.mv)>=40000).length;X.noWh=X.stock.filter(s=>!s.wh).length;
  const whSet=new Set(R.map(r=>r.wh).filter(Boolean));
  X.orphan=(D.stock||[]).filter(w=>w.sum>0&&!whSet.has(w.name)&&!/швея|склад|реклам|сша|фулфілмент|авто|виставк|пошит|резинк/i.test(w.name));
  X.orphan.forEach(w=>X.stock.push({name:w.name,wh:w.sum,mv:0,agree:false,fresh:false,s6:0,cov:null,lvl:5,act:'Спершу звірити',excess:0,last:'',orphan:true}));
  X.stock.sort((a,b)=>Math.max(b.wh,b.mv)-Math.max(a.wh,a.mv));X.wh+=sum(X.orphan,'sum');X.check=X.stock.filter(s=>s.lvl===5);X.noWh=X.stock.filter(s=>!s.wh).length;
  X.neg=R.filter(r=>r.left<-.5);X.negSum=-sum(X.neg,'left');X.posN=R.filter(r=>r.left>.5).length;X.zeroN=R.length-X.posN-X.neg.length;
  X.mov=sum(R,r=>Math.max(0,r.left));X.net=sum(R,'left');X.given=sum(R,'given');X.back=sum(R,'back');X.soldR=sr;X.coverMv=X.retail12?X.mov/(X.retail12/12):0;X.cover=X.retail12?X.wh/(X.retail12/12):0;
  // handed over, never sold, and no partner warehouse in БІмп to see it on
  X.lost=R.filter(r=>!r.wh_sum&&r.left>=10000&&!r.sold_retail);
  // money owed
  const U=D.unpaid||[];X.od=U.filter(u=>!u.flag&&u.days>30).sort((a,b)=>b.debt-a.debt);X.fl=U.filter(u=>u.flag);X.odSum=sum(X.od,'debt');X.flSum=sum(X.fl,'debt');X.odMax=X.od.length?Math.max(...X.od.map(u=>u.days)):0;
  // corporate: calendar months
  X.coTop=D.dir_months.filter(r=>r.src===CO&&X.L12.includes(r.month)&&r.sales>0).sort((a,b)=>b.sales-a.sales).slice(0,3).map(r=>{const cs=CM.filter(x=>x.month===r.month&&String(x.src).includes(CO));
    const mx=cs.length?Math.max(...cs.map(x=>x.sales)):0;return {m:r.month,s:r.sales,o:r.orders,top:r.sales?Math.min(1,mx/r.sales):0}});
  X.coTopShare=X.co12?sum(X.coTop,'s')/X.co12:0;X.coOd=X.od.filter(u=>u.src===CO);
  // a month a year before a top month is either in the data (and then its corporate sum is known) or before the data starts
  X.coPrev=X.coTop.map(t=>{const pm=String(+t.m.slice(0,4)-1)+t.m.slice(4);return {m:pm,inData:D.months.includes(pm),s:dm([CO],[pm])}});
  const cc={};CM.filter(r=>r.src===CO&&X.L12.includes(r.month)).forEach(r=>cc[r.client]=(cc[r.client]||0)+r.sales);X.coClients=Object.entries(cc).sort((a,b)=>b[1]-a[1]);
  X.kinds=[...(D.by_kind||[])].sort((a,b)=>b.sales-a.sales);X.art=(D.by_kind||[]).find(k=>/штучн/.test(k.kind));
  // quarters for the chart
  const Q={};FM.forEach(m=>{const q=m.slice(0,4)+'-'+Math.ceil(+m.slice(5)/3);const o=Q[q]||(Q[q]={q,pa:0,co:0,n:0});o.pa+=dm([PA],[m]);o.co+=dm([CO],[m]);o.n++});
  X.Q=Object.values(Q).sort((a,b)=>a.q<b.q?-1:1);
  return X;
}

const ROMAN=['I','II','III','IV'];const MONG=['січня','лютого','березня','квітня','травня','червня','липня','серпня','вересня','жовтня','листопада','грудня'];const qlab=q=>ROMAN[+q.slice(5)-1]+' кв. '+q.slice(0,4);
function chart(X){
  const Q=X.Q,W=720,H=262,l=58,r=10,t=22,b=48,iw=W-l-r,ih=H-t-b,band=iw/Q.length,bw=Math.min(24,band*.5);
  const mx=Math.max(...Q.map(q=>q.pa+q.co),1),step=[5e4,1e5,2e5,25e4,5e5,1e6].find(s=>mx/s<=5)||1e6,top=Math.ceil(mx/step)*step,y=v=>t+ih-v/top*ih;
  let g='';for(let v=0;v<=top+1;v+=step){g+='<line x1="'+l+'" x2="'+(W-r)+'" y1="'+y(v)+'" y2="'+y(v)+'" stroke="#ece7de"/><text x="'+(l-8)+'" y="'+(y(v)+4)+'" text-anchor="end" font-size="11" fill="#6b645c">'+(v===0?'0':v>=1e6?(v/1e6).toLocaleString('uk-UA')+' млн':Math.round(v/1e3)+' тис.')+'</text>'}
  const rr=(x,y0,w,h,tl)=>{if(h<=0)return '';const R=Math.min(4,h);return tl?'<path d="M'+x+','+(y0+h)+'V'+(y0+R)+'Q'+x+','+y0+' '+(x+R)+','+y0+'H'+(x+w-R)+'Q'+(x+w)+','+y0+' '+(x+w)+','+(y0+R)+'V'+(y0+h)+'Z"':'<rect x="'+x+'" y="'+y0+'" width="'+w+'" height="'+h+'"'};
  let bars='';Q.forEach((q,i)=>{const cx=l+band*i+band/2,x=cx-bw/2,hp=q.pa/top*ih,hc=q.co/top*ih,gap=hc>0&&hp>0?2:0;
    bars+=rr(x,t+ih-hp,bw,hp,hc<=0)+' fill="var(--s1)"/>';if(hc>0)bars+=rr(x,t+ih-hp-gap-hc,bw,hc,true)+' fill="var(--s2)"/>';
    bars+='<text x="'+cx+'" y="'+(t+ih-hp-gap-hc-6)+'" text-anchor="middle" font-size="11.5" fill="#141110">'+Math.round((q.pa+q.co)/1e3)+'</text>';
    bars+='<text x="'+cx+'" y="'+(t+ih+16)+'" text-anchor="middle" font-size="11" fill="#6b645c">'+ROMAN[+q.q.slice(5)-1]+(q.n<3?'*':'')+'</text>';
    bars+='<rect class="hit" data-i="'+i+'" x="'+(l+band*i)+'" y="'+t+'" width="'+band+'" height="'+ih+'" fill="transparent"/>'});
  const yrs=[...new Set(Q.map(q=>q.q.slice(0,4)))];let yl='';yrs.forEach(yr=>{const idx=Q.map((q,i)=>q.q.startsWith(yr)?i:-1).filter(i=>i>=0);const a=l+band*idx[0]+6,z=l+band*(idx[idx.length-1]+1)-6;yl+='<line x1="'+a+'" x2="'+z+'" y1="'+(t+ih+25)+'" y2="'+(t+ih+25)+'" stroke="#d9d2c6"/><text x="'+((a+z)/2)+'" y="'+(t+ih+40)+'" text-anchor="middle" font-size="11.5" fill="#141110">'+yr+'</text>'});
  const part=Q.filter(q=>q.n<3);
  return '<div class="chart" id="chart"><div class="lg"><span><i style="background:var(--s1)"></i>Партнери: отримав бренд</span><span><i style="background:var(--s2)"></i>Корпоративні</span><span>Над стовпчиком — разом, тис. грн</span></div>'
   +'<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="B2B-надходження по кварталах: партнери й корпоративні">'+g+'<line x1="'+l+'" x2="'+(W-r)+'" y1="'+(t+ih)+'" y2="'+(t+ih)+'" stroke="#bdb5a8"/>'+bars+yl+'</svg><div class="tip" id="tip"></div></div>'
   +(part.length?'<p class="how">* Неповний квартал: '+part.map(q=>qlab(q.q)+' — '+plural(q.n,'місяць','місяці','місяців')).join(', ')+' (поточний місяць не показано: звіти партнерів за нього надійшли ще не всі).</p>':'');
}
function hookChart(X){const el=document.getElementById('chart');if(!el)return;const tip=document.getElementById('tip');
  el.querySelectorAll('.hit').forEach(h=>{h.addEventListener('mousemove',e=>{const q=X.Q[+h.dataset.i];tip.innerHTML='<b>'+qlab(q.q)+(q.n<3?' ('+plural(q.n,'місяць','місяці','місяців')+')':'')+'</b><br><i style="background:var(--s1)"></i>Партнери: '+n0(q.pa)+' грн<br><i style="background:var(--s2)"></i>Корпоративні: '+n0(q.co)+' грн<br>Разом: '+n0(q.pa+q.co)+' грн';
    tip.style.display='block';const b=el.getBoundingClientRect();let x=e.clientX-b.left+14;if(x+tip.offsetWidth>b.width)x=e.clientX-b.left-tip.offsetWidth-14;tip.style.left=x+'px';tip.style.top=(e.clientY-b.top-10)+'px'});
    h.addEventListener('mouseleave',()=>tip.style.display='none')})}

const tbl=(head,rows,tot)=>'<div class="card"><table><tr>'+head+'</tr>'+rows.join('')+(tot||'')+'</table></div>';
const th=(l,c)=>'<th'+(c?' class="'+c+'"':'')+'>'+l+'</th>',tdn=v=>'<td class="num">'+n0(v)+'</td>';
const mixNote='* Клієнт працює і як партнер (товар на реалізації, продажі з полиці), і як корпоративний покупець. Тут — лише його продажі як партнера; у місяцях, де було і те, і те, корпоративну частину визначено з місячного підсумку джерела «Корпоративні».';
function rec(no,title,when,owners,why,todo,kpi,extra,now,stake){const [lead,help,appr]=owners.split('|');const [sl,st]=Array.isArray(stake)?stake:['На кону',stake];return '<section class="rec" id="r'+no+'"><div class="hd"><span class="no">'+no+'</span><div><h3>'+title+'</h3><div><span class="tag'+(now?' now':'')+'"><b>Строк:</b> '+when+'</span> <span class="tag"><b>Відповідає:</b> '+lead+'</span>'+(help?' <span class="tag"><b>Разом із:</b> '+help+'</span>':'')+(appr?' <span class="tag"><b>Затверджує:</b> '+appr+'</span>':'')+(st?' <span class="tag"><b>'+sl+':</b> '+st+'</span>':'')+'</div></div></div>'
  +'<div class="why">'+why+'</div><ul>'+todo.filter(Boolean).map(x=>'<li>'+x+'</li>').join('')+'</ul>'+(extra||'')+'<p class="kpi"><b>Міряємо:</b> '+kpi+'</p></section>'}
const R_=n=>'<a href="#r'+n+'">№'+NB+n+'</a>';

// a table wider than the screen says so, once, above itself
function hint(){document.querySelectorAll('#app .chart').forEach(c=>{if(c.scrollWidth>c.clientWidth+4){c.scrollLeft=c.scrollWidth;const p=c.previousElementSibling;if(!(p&&p.classList.contains('swipe'))){const h=document.createElement('div');h.className='swipe';h.textContent='Графік ширший за екран — гортайте вбік ←';c.before(h)}}});document.querySelectorAll('#app .card').forEach(c=>{const p=c.previousElementSibling;if(c.scrollWidth>c.clientWidth+4&&!(p&&p.classList.contains('swipe'))){const h=document.createElement('div');h.className='swipe';h.textContent='Таблиця ширша за екран — гортайте вбік →';c.before(h)}})}
function draw(){
  const X=calc(),out=[];const bigger=X.rank.filter(e=>e[0]!==PA&&e[0]!==CO&&e[1]>X.b2b12).map(e=>e[0]);const place=!bigger.length?'найбільший напрям':bigger.length===1&&/сайт/i.test(bigger[0])?'другий напрям після сайту':(bigger.length+1)+'-й напрям за обсягом';
  const share12=X.all12?X.b2b12/X.all12:0,gP=X.hasPrev&&X.paP?X.paY/X.paP-1:null,gC=X.hasPrev&&X.coP?X.coY/X.coP:null,gAll=X.hasPrev&&X.paP+X.coP?(X.paY+X.coY)/(X.paP+X.coP):null;
  const ytdLab='січень–'+MON[+X.upto-1];
  const avgCo=X.coO?X.co12/X.coO:0;
  const fq=X.Q.filter(q=>q.n===3),q0=fq[0]||X.Q[0],qY=X.Q.filter(q=>q.q.startsWith(X.Y)),pm=q=>q.pa/q.n,lo=Math.min(...qY.map(pm)),hi=Math.max(...qY.map(pm));
  const coMon=t=>MONL[+t.m.slice(5)-1]+' '+t.m.slice(0,4)+' ('+plural(t.o,'рахунок','рахунки','рахунків')+(t.o>1&&t.top>=.5?', ≈'+pc(t.top)+' суми — один клієнт':'')+')';
  const coTopTxt=[...X.coTop].sort((a,b)=>a.m<b.m?-1:1).map(coMon).join(', ');
  const pIn=X.coPrev.filter(p=>p.inData),pOut=X.coPrev.filter(p=>!p.inData),monY=p=>MONL[+p.m.slice(5)-1]+' '+p.m.slice(0,4);
  const seasonTxt=pIn.length&&pIn.every(p=>!p.s)?'; роком раніше, у '+pIn.map(monY).join(' й ')+', корпоративних оплат не було'+(pOut.length?' ('+pOut.map(p=>MONG[+p.m.slice(5)-1]+' '+p.m.slice(0,4)).join(', ')+' в даних немає)':'')+' — за один рік сезонність ні підтвердити, ні спростувати':'; за один рік сезонність ні підтвердити, ні спростувати';
  const coWho=X.coClients.slice(0,2).map(e=>who(e[0])+((D.unpaid||[]).some(u=>u.client===e[0]&&!u.flag)?' — спершу закрити неоплачений рахунок':'')).join(' і ');
  const kindsTop=X.kinds.slice(0,3).map(k=>kname(k.kind)).join(', ');
  out.push('<h1>B2B і партнерські продажі: що робити далі</h1><p class="meta">Рекомендації складено 21.12.2026. Цифри рахуються щоразу заново з того самого знімка KeyCRM і БІмп, що й «<a href="/b2b">B2B: продажі й склади</a>» (знімок на '+fd(D.at)+'). Тут — останні 12 місяців обліку ('+ml(X.L12[0])+' – '+ml(X.last)+'); звіт B2B-менеджера охоплює 14 місяців за його таблицею, тому кількості партнерів, нових партнерів і замовлень тут і там різні. Розбір звіту — «<a href="/b2b-report">Звіт B2B: коментар</a>».</p>');
  out.push('<p class="lead">Партнери (отримав бренд — за вирахуванням знижки партнера) і корпоративні клієнти за останні 12 місяців дали <b>'+money(X.b2b12)+'</b> — '+pc(share12)+' усіх продажів, записаних у CRM (без Etsy і Shopify), '+place+(gAll?'; за '+ytdLab+' '+X.Y+' — '+(gAll>=1.95?times(gAll)+' більше':gAll>=1?'на '+pc(gAll-1)+' більше':'на '+pc(1-gAll)+' менше')+', ніж за ті самі місяці '+X.PY:'')+'. Перше, що варто зробити, — з’ясувати, скільки нашого товару насправді лежить у партнерів, і впорядкувати знижки, на яких вони працюють.</p>');
  out.push('<div class="sum"><ol>'
   +(X.hasPrev?'<li><b>Канал виріс у '+X.PY+' році й тримає новий рівень.</b> Партнерські продажі в середньому за місяць — '+money(pm(q0))+' у '+qlab(q0.q)+' і '+rng(lo,hi)+' у кварталах '+X.Y+' року; за '+ytdLab+' '+X.Y+' — на '+pc(gP)+' більше, ніж за ті самі місяці '+X.PY+'. Корпоративні — '+(gC>=1.5?times(gC)+' більше':'на '+pc(gC-1)+' більше')+' ('+money(X.coY)+' проти '+money(X.coP)+').</li>':'')
   +'<li><b>Скільки товару в партнерів, облік точно не знає.</b> Склади партнерів у БІмп — '+money(X.wh)+' за роздрібними цінами, документи CRM — ≈'+money(X.mov)+' (від ≈'+Math.round(X.coverMv)+' до ≈'+plural(Math.round(X.cover),'місяця','місяців','місяців')+' продажів); обидва джерела близькі (різниця до 30%) лише в '+X.agreeN+' партнерів із '+X.stock.length+'. Передача на реалізацію — не продаж: гроші бренд отримує, лише коли партнер продав і оплатив (рекомендація '+R_(1)+').</li>'
   +'<li><b>Знижки партнерів з’їдають дохід бренду.</b> Партнерам дістається в середньому '+pc(X.avgK)+' роздрібної ціни; за 2025–2026 '+pc(X.hiShare)+' партнерських продажів пройшли через партнерів зі знижкою від 40%, а в жовтні–листопаді 2026, за звітом B2B-менеджера, — більшість обсягу. З кожних 100'+NB+'грн роздрібної ціни після матеріалів і пошиття бренду лишається ≈'+Math.round(X.mBase*100)+NB+'грн за типової знижки ('+pc(X.baseK)+') і ≈'+Math.round(X.mMax*100)+NB+'грн за найбільшої ('+pc(X.maxK)+').</li>'
   +(X.coTop.length?'<li><b>Корпоративні — кілька великих замовлень на рік.</b> Найбільші оплати за 12 місяців — у '+coTopTxt+': '+pc(X.coTopShare)+' корпоративних надходжень'+seasonTxt+'. Продажі до 8'+NB+'Березня й Нового року починати за 6–8 тижнів.</li>':'')
   +(X.odSum+X.flSum>0?'<li><b>Неоплачені рахунки.</b> Прострочено понад 30 днів '+money(X.odSum)+(X.flSum?'; ще '+money(X.flSum)+' — рахунки, скасовані в CRM, хоча в БІмп продаж досі проведено':'')+'.</li>':'')
   +'</ol></div>');
  out.push('<h2>B2B по кварталах</h2>'+chart(X));
  out.push(tbl(th('Квартал')+th('Партнери (отримав бренд), грн','num')+th('Корпоративні, грн','num')+th('Разом, грн','num')+th('Партнери (отримав бренд) в середньому за місяць, грн','num'),X.Q.map(q=>'<tr><td>'+qlab(q.q)+(q.n<3?'*':'')+'</td>'+tdn(q.pa)+tdn(q.co)+tdn(q.pa+q.co)+tdn(pm(q))+'</tr>')));
  out.push('<p class="how">Партнерські — лише те, що партнери продали й оплатили, наша частка за вирахуванням знижки партнера (передане на реалізацію сюди не входить); корпоративні — повною сумою. Місяць — за датою накладної в БІмп (для партнера — місяць його звіту): партнер звітує й платить за попередній місяць, тому окремі місяці «стрибають»; висновки робимо за кварталами й роками.</p>');

  const big5=X.big5.map(x=>who(x.name)).join(', '),big5s=sum(X.big5,'wh');
  out.push('<h2>Що зробити в найближчі 30 днів</h2><div class="todo">'
   +'<div><b>Звірити залишки: спершу найбільші</b>До 15 січня — п’ять найбільших складів у БІмп: '+big5+' (разом '+money(big5s)+', '+pc(X.wh?big5s/X.wh:0)+' усього)'+', і '+plural(X.noWh,'партнер','партнери','партнерів')+' без складу в БІмп'+(X.lost.length?' (зокрема '+X.lost.map(r=>who(r.client)+' — '+money(r.left)+' без продажів').join(', ')+')':'')+'. Далі — усі, у кого від 40'+NB+'тис. грн, до 31 січня, решта — до 28 лютого. Партнер сам надсилає перелік і фото полиці за шаблоном.<em>Рекомендація '+R_(1)+'</em></div>'
   +'<div><b>Поставки — після звірки</b>Нова поставка партнеру — після його акта звірки, звіту про продажі й оплати проданого. Тим, хто продає, поставки відновлювати одразу після звірки; нових партнерів на перевірці це не стосується.<em>Рекомендація '+R_(2)+'</em></div>'
   +'<div><b>Зібрати прострочені оплати</b>'+(X.od.length?plural(X.od.length,'рахунок','рахунки','рахунків')+' на '+money(X.odSum)+'; рахунки, скасовані в CRM, за якими в БІмп продаж досі проведено, — розібрати з бухгалтерією.':'Прострочених оплат немає — тримати так.')+'<em>Рекомендація '+R_(3)+'</em></div>'
   +'<div><b>Подарунки до 8'+NB+'Березня: продавати з середини січня</b>Пропозиції й дзвінки корпоративним клієнтам, насамперед тим, хто вже замовляв'+(coWho?' ('+coWho+')':'')+'.<em>Рекомендація '+R_(5)+'</em></div></div>');

  out.push('<h2>Рекомендації</h2>');
  // 1 contract and stock check
  out.push(rec(1,'Звірка залишків і договір консигнації','15 січня — 28 лютого 2027','B2B-менеджер|бухгалтерія|власниця (договір)',
   'Скільки товару в партнерів, облік зараз не знає.<ul style="margin:6px 0 0">'
   +'<li><b>Що відомо.</b> Склади партнерів у БІмп — <b>'+money(X.wh)+'</b> за роздрібними цінами. За документами CRM з '+fd(String(D.consign.period||'').slice(0,10))+' передано на реалізацію '+money(X.given)+', повернуто '+money(X.back)+', партнери продали покупцям на '+money(X.soldR)+' (за роздрібними цінами). З '+X.R.length+' карток CRM із передачами у '+X.posN+' лишається ≈<b>'+money(X.mov)+'</b>, у '+X.neg.length+' продано більше, ніж передано з цієї дати (на '+money(X.negSum)+')'+(X.zeroN?', у '+X.zeroN+' — нуль':'')+'. Обидва джерела близькі (різниця до 30%) лише в '+X.agreeN+' партнерів із '+X.stock.length+'; у '+plural(X.noWh,'партнера','партнерів','партнерів')+' складу в БІмп немає зовсім'+(X.lost.length?', зокрема '+X.lost.map(r=>who(r.client)+' — '+money(r.left)).join(', ')+' передано й не продано нічого':'')+'.</li>'
   +'<li><b>Можливі причини.</b> '+(X.orphan.length?(X.orphan.length===1?'В одного партнера':'У '+plural(X.orphan.length,'партнера','партнерів','партнерів'))+' ('+X.orphan.map(w=>who(w.name)).join(', ')+') склад у БІмп є, а передач у CRM немає. ':'')
   +((D.consign.excluded||[]).some(x=>/скасов/.test(x.reason))||(D.consign.pending||{}).n?'У CRM є '+[(D.consign.excluded||[]).filter(x=>/скасов/.test(x.reason)).map(x=>plural(x.n,'скасована передача','скасовані передачі','скасованих передач')+' на '+money(x.sum)+' за цінами каталогу').join(''),(D.consign.pending||{}).n?plural(D.consign.pending.n,'передача','передачі','передач')+' «зібрано, але не відправлено» на '+money(D.consign.pending.sum):''].filter(Boolean).join(' і ')+': якщо БІмп їх провів, склад у БІмп більший, ніж у CRM. ':'')+'Ще — продажі, проведені не зі складу партнера, товар, переданий до 2025 року, або документи, яких немає в CRM; без звірки з полицею цього не з’ясувати.</li></ul>'
   +'Умови з партнерами різні й часто усні: знижка, строки звіту й оплати, повернення.',
   ['Акт звірки з кожним партнером поетапно: до 15 січня — п’ять найбільших складів'+(X.lost.length?' і партнери без складу в БІмп':'')+', до 31 січня — усі із залишком від 40'+NB+'тис. грн ('+plural(X.big40,'партнер','партнери','партнерів')+'), до 28 лютого — решта. Шаблон: партнер сам надсилає перелік і фото полиці, менеджер порівнює з БІмп. Розбіжність — виправити склад у БІмп, повернути в облік, списати або виставити рахунок.',
    'Після акта — один залишок на дату звірки в обох системах: склад партнера в БІмп виправити за полицею, а в CRM внести його як вхідний залишок; далі передачі, повернення й продажі проводити в обох. Тоді «різниця до 5%» стає досяжною: зараз CRM рахує лише з '+fd(String(D.consign.period||'').slice(0,10))+', і товар, переданий раніше, у ній не видно.',
    'В акті звірки Едему окреме питання: чи не відвантажено корпоративне замовлення з полиці, яку він тримає на реалізації (це може частково пояснити розбіжність складу).',
    'Розвести в обліку три різні речі: передача на реалізацію (джерело «ПАРТНЕРИ», не продаж), продаж партнером із його звіту («ПАРТНЕРИ продажі») і покупка партнером для себе чи на подарунки («Корпоративні»). Звіт партнера проводити з його складу в БІмп.',
    'Один договір консигнації (товар на реалізації, оплата лише за продане) для всіх: знижка партнера, строки звіту про продажі й оплати, відповідальність за пошкодження й втрату, повернення (строк, хто оплачує доставку й мито), мінімальна роздрібна ціна, валюта й курс для закордону. Знижку й мінімальну ціну затверджує власниця (рекомендація '+R_(4)+').',
    'Звірку повторювати раз на квартал (разом із розмовою з ключовими партнерами — рекомендація '+R_(6)+') і перед кожною новою поставкою.'],
   'кількість партнерів, у яких склад БІмп і документи CRM розходяться не більше ніж на 5% (зараз '+X.agree5+' з '+X.stock.length+'; ціль — усі), і частку партнерів із договором.','',true,
   'розбіжність між джерелами — '+money(Math.abs(X.wh-X.mov))));
  // 2 stock
  const stockHead=th('Партнер')+th('Що зробити')+th('Склад у БІмп, роздріб, грн','num')+th('За документами CRM, роздріб, грн','num')+th('Запас, місяців','num')+th('Продано за 6 міс., роздріб, грн (оцінка)','num')+th('Останній продаж');
  const R=X.R,isEdem=n=>/едем|edem/i.test(n);
  const stockRows=X.stock.map(s=>{const left=(R.find(r=>r.client===s.name)||{}).left||0;const act=s.lvl===4&&isEdem(s.name)?'Замінити — у плані Едему ('+R_(6)+')':s.act;
    return '<tr class="'+(s.lvl===3||s.lvl===4?'hot':'')+'"><td class="name">'+who(s.name)+(s.mixed?' *':'')+'</td><td><span class="chip '+(s.fresh?'cn':'c'+s.lvl)+'">'+act+'</span></td>'+(s.wh?tdn(s.wh):'<td class="num">немає складу</td>')+(s.orphan?'<td class="num">немає передач</td>':s.mv>=500?tdn(s.mv):'<td class="num">'+(left<=-500?'менше нуля':'0')+'</td>')+'<td class="num">'+(s.cov===null?'після звірки':s.cov===Infinity?'немає продажів':Math.round(s.cov))+'</td>'+tdn(s.s6)+'<td>'+(s.last?ml(s.last)+(s.last===D.partial?' (поточний)':''):'немає')+'</td></tr>'});
  const SHOW=10;window.__stockRows=stockRows;window.__stockHead=stockHead;
  out.push(rec(2,'Товар у партнерів: після звірки — туди, де він продається','лютий 2027','B2B-менеджер',
   'Там, де склад БІмп і документи CRM близькі ('+plural(X.agreeN,'партнер','партнери','партнерів')+'), понад 6 місяців продажів лежить <b>'+money(X.excess)+'</b>'+(X.dead.length?'; з них '+money(sum(X.dead,'wh'))+' — у '+plural(X.dead.length,'партнера','партнерів','партнерів')+' без жодного продажу за пів року':'')+'. Поки товар лежить там, де не продається, його немає ні на сайті, ні в корпоративних наборах, ні в партнерів, де він продається. Для решти партнерів рішення — після звірки (рекомендація '+R_(1)+').',
   ['Іти по таблиці зверху вниз (найбільші залишки — першими); «Спершу звірити» — рішення лише після акта звірки.',
    'Немає продажів за 6 місяців — забрати товар або повністю замінити асортимент тим, що найкраще продається в B2B ('+kindsTop+').',
    'Запас понад 2 роки продажів — повернути частину, щоб лишилося ≈6 місяців, але не менше мінімальної викладки, з якою полиця виглядає повною.',
    'Запас від року до двох — не довозити, повільні позиції замінити тим, що продається саме в цього партнера.',
    'Запас від 6 до 12 місяців — не довозити, доки не опуститься до 6.',
    'За кордоном спершу порахувати доставку й мито: дешевше може бути передати товар іншому партнеру в тій самій країні, розпродати на місці або запропонувати партнеру викуп зі знижкою.',
    'Новому партнеру — стартова партія на 2–3 місяці очікуваних продажів і перевірка через 90 днів: продається — поповнюємо, ні — забираємо.'],
   'запас у місяцях продажів після звірки (до кінця II кварталу 2027 — не більше 12, далі — 6) і зайвий запас у гривнях (зараз там, де джерела близькі, — '+money(X.excess)+').',
   '<div id="stockT">'+tbl(stockHead,stockRows.slice(0,SHOW))+'</div>'
   +(stockRows.length>SHOW?'<button class="more" id="stockMore">Показати всіх ('+stockRows.length+')</button>':'')
   +'<p class="how">Склад у БІмп — залишок на складі партнера за роздрібними цінами сайту, без наборів. За документами CRM — передано на реалізацію мінус повернуто мінус продано (у роздрібних цінах) з '+fd(String(D.consign.period||'').slice(0,10))+'; «менше нуля» — продано більше, ніж передано за цей час (товар, переданий раніше, або продаж не з товару на реалізації). «Спершу звірити» — джерела розходяться більш ніж на 30%. Запас у місяцях — лише там, де джерела близькі. Продано за 6 місяців — оплачені продажі партнера, переведені в роздрібні ціни за його знижкою. '+(X.stock.some(s=>s.mixed)?mixNote:'')+'</p>',false,
   'зайвий запас там, де джерела близькі, — '+money(X.excess)));
  // 3 payments
  const odRows=X.od.map(u=>'<tr><td class="name">'+who(u.client)+'</td>'+tdn(u.debt)+'<td class="num">'+u.days+'</td><td>'+fd(u.date)+'</td><td>'+(u.src===CO?'корпоративний':'партнер')+'</td></tr>');
  out.push(rec(3,'Оплата проданого — до 20-го числа; нова поставка — після звіту й оплати','січень 2027','B2B-менеджер|бухгалтерія',
   (X.od.length?'Прострочено понад 30 днів <b>'+money(X.odSum)+'</b> у '+plural(X.od.length,'рахунку','рахунках','рахунках')+', найстарішому — '+plural(X.odMax,'день','дні','днів')+(X.coOd.length?'; '+plural(X.coOd.length,'з них корпоративний','з них корпоративні','з них корпоративних'):'')+'.':'Прострочених оплат понад 30 днів зараз немає.')+(X.flSum?' Ще <b>'+money(X.flSum)+'</b> — рахунки, скасовані в CRM, хоча в БІмп продаж досі проведено: або товар у партнера без документа, або помилка обліку.':'')+' На консигнації за партію наперед не платять: партнер платить лише за продане, тому борг — це завжди продане (або корпоративне замовлення), а не передане на реалізацію.',
   ['Один ритм для всіх партнерів: звіт про продажі до 5-го числа, оплата до 20-го (запишемо в договір — рекомендація '+R_(1)+').',
    'Нову партію відвантажувати, лише коли партнер здав звіт і оплатив продане за попередній місяць.',
    'Корпоративні замовлення — за передоплатою.',
    'Рахунки, скасовані в CRM, за якими в БІмп продаж досі проведено, розібрати з бухгалтерією: повернути товар в облік або виставити рахунок знову.'],
   'борг понад 30 днів (зараз '+money(X.odSum)+'; ціль — нуль).',
   X.od.length?tbl(th('Клієнт')+th('Борг, грн','num')+th('Днів','num')+th('Дата рахунку')+th('Формат'),odRows)+'<p class="how">Дата рахунку — дата накладної в БІмп (для партнера — після його звіту).</p>':'',true,
   money(X.odSum+X.flSum)+' простроченого й спірного'));
  // 4 discounts
  const hiRows=[...X.hi].sort((a,b)=>b.sold_retail-a.sold_retail).map(r=>{const k=1-r.sold/r.sold_retail,c=X.C[r.client]||{};return '<tr><td class="name">'+who(r.client)+'</td><td class="num">'+pc(k)+'</td><td class="num">≈'+Math.round(((1-k)-X.costRetail)*100)+'</td>'+tdn(r.sold_retail)+tdn(r.sold)+'<td>'+(c.last?ml(c.last):'—')+'</td><td class="act">'+(r.given>0&&r.sold_retail>r.given?'продано більше, ніж передано на реалізацію: схоже на викуп або замовлення під продаж':'консигнація')+(!r.wh_sum&&r.back>0?'; товар повернуто':'')+'</td></tr>'});
  out.push(rec(4,'Знижки: одна базова для консигнації, більша — лише за викуп або під план','лютий 2027','власниця|B2B-менеджер (дані)',
   'Типова знижка партнера — <b>'+pc(X.baseK)+'</b> роздрібної ціни, середня по всіх продажах 2025–2026 — '+pc(X.avgK)+'; через партнерів зі знижкою від 40% пройшло <b>'+pc(X.hiShare)+'</b> партнерських продажів. За звітом B2B-менеджера, з жовтня 2026 базову знижку повернули до типової, але в жовтні–листопаді більшість обсягу все ще йшла через партнерів зі знижкою 40–50% (обліком не перевірено: у знімку немає роздрібних сум по місяцях), тож проблема поточна — тепер це індивідуальні підвищені знижки. Матеріали й пошиття забирають ≈'+Math.round(X.costRetail*100)+NB+'грн з кожних 100'+NB+'грн роздрібної ціни: за типової знижки бренду лишається ≈'+Math.round(X.mBase*100)+NB+'грн, за знижки '+pc(X.maxK)+' — ≈'+Math.round(X.mMax*100)+NB+'грн'+(X.mMax>0?', '+times(X.mBase/X.mMax).replace(/^у /,'у ')+' менше з тієї самої хустки':'')+'.',
   ['Розділити дві моделі. Консигнація (товар у партнера, оплата після продажу) — одна базова знижка для всіх: по суті це комісія партнера з проданого. Викуп із передоплатою (партнер купує й ризикує сам) — оптова знижка, більша; умови уточнимо з власницею. У договорі називати їх по-різному.',
    'Підвищена знижка на консигнації — лише письмово, на 3 місяці, з планом обсягу; план не виконано — повертаємося до базової.',
    'З кожним партнером зі списку нижче з’ясувати, яка в нього модель і що він дає за підвищену знижку (обсяг, вітрину, події, свою аудиторію). Першими перевірити поточну знижку в найбільших партнерів, яких у таблиці немає: '+X.top.filter(c=>!X.hi.some(r=>r.client===c.name)).slice(0,4).map(c=>who(c.name)).join(', ')+' — за звітом менеджера, восени підвищені знижки були й у великих партнерів.',
    'Не компенсувати слабкі продажі знижкою: спершу асортимент і підтримка в точці (рекомендації '+R_(2)+' і '+R_(8)+').',
    'Рішення про знижки ухвалювати з огляду на окупність каналу після всіх витрат, зокрема зарплат B2B-команди (дані — на сторінці «<a href="/b2b">B2B: продажі й склади</a>»).'],
   'середню знижку за останній квартал (для цього в кожному звіті партнера записувати роздрібну суму — рекомендація '+R_(12)+') і частку продажів зі знижкою від 40% (за 2025–2026 — '+pc(X.hiShare)+').',
   X.hi.length?tbl(th('Партнер')+th('Знижка','num')+th('Бренду з 100 грн після матеріалів і пошиття','num')+th('Продано, роздріб, грн','num')+th('Отримав бренд, грн','num')+th('Остання оплата')+th('Модель за даними'),hiRows)+'<p class="how">Знижка — середня за 2025–2026; поточні угоди можуть відрізнятися, і партнерів, у яких підвищена знижка з’явилася лише восени 2026, у таблиці може не бути. Модель — здогадка з документів передач, уточнити з менеджером.</p>':'',false,
   '≈'+money(X.hiLoss)+' за 2025–2026 проти типової знижки'+(X.hiLossBuy>0?', з них ≈'+money(X.hiLossBuy)+' — у схожих на викуп, де більша знижка допустима; на консигнації — ≈'+money(X.hiLoss-X.hiLossBuy):'')));
  // 5 corporate
  out.push(rec(5,'Корпоративні: продавати подарункові дати за 6–8 тижнів','з середини січня 2027','B2B-менеджер|маркетинг (матеріали)|власниця (строк принта)',
   'Корпоративних оплат за 12 місяців — '+money(X.co12)+' ('+plural(X.coO,'рахунок','рахунки','рахунків')+', у середньому '+money(avgCo)+'). '+(X.coTop.length?'Найбільші — у '+coTopTxt+': '+pc(X.coTopShare)+' корпоративних надходжень'+seasonTxt+'. ':'')+'За звітом B2B-менеджера, відмовляють найчастіше через ціну, далі — через терміни, і найбільший запит року втрачено саме через терміни; у звіті також зазначено, що компанії з переважно чоловічими командами обирають унісекс-подарунки.',
   ['Календар: у середині січня — пропозиції й дзвінки на 8'+NB+'Березня; у жовтні — на Новий рік; між ними — дні народження компаній, конференції, подарунки партнерам.',
    'Готові матеріали вже є: сторінка «<a href="https://obiimy-landing-production.up.railway.app/b2b-team-main">Подарунки для команди</a>», <a href="https://obiimy-landing-production.up.railway.app/obiimy-podarunky-dlia-komandy.pdf">PDF для HR</a>, генератор комерційної пропозиції <a href="https://obiimy-landing-production.up.railway.app/kp">/kp</a>. Надсилати їх у першому ж листі.',
    'На «терміни» — набори з наявного складу з готовим пакуванням. До 31 січня власниця затверджує строк і мінімальний тираж індивідуального принта; доки його немає, у пропозиції — «уточнимо в розрахунку».',
    'На «команда чоловіча» — '+(X.kinds[0]?kname(X.kinds[0].kind)+' (виріб № 1 у B2B за виручкою)':'маски для сну')+', паше, твіллі як аксесуар для сумки.',
    'На «дорого» — нижчі сходинки: резинки, твіллі, невеликі набори за цінами сайту; рахувати бюджет на людину, а не на подарунок.',
    'Кожен запит і відмову з причиною записувати в CRM — тоді видно, де губимо замовлення.',
    'Тим, хто вже замовляв'+(coWho?' (насамперед '+coWho+')':'')+', нагадати за 2 місяці до тієї самої дати.'],
   'кількість надісланих пропозицій і дзвінків до 8 Березня (ціль ставить власниця), конверсію «запит → оплата», кількість оплачених рахунків (за 12 міс. — '+X.coO+') і частку повторних клієнтів.','',true,
   ['Обсяг',money(X.co12)+' корпоративних оплат за 12 місяців']));
  // 6 key partners
  const topRows=X.top.slice(0,8).map(c=>'<tr><td class="name">'+who(c.name)+(c.mixed?' *':'')+'</td>'+tdn(c.l12)+'<td class="num">'+c.ms.size+' з 12</td><td class="num">'+pc(X.pa12?c.l12/X.pa12:0)+'</td></tr>');
  out.push(rec(6,'Ключові партнери — свій план на кожного','I кв. 2027','B2B-менеджер|маркетинг',
   'П’ять найбільших партнерів дали <b>'+pc(X.top5)+'</b> партнерських продажів за 12 місяців: втрата будь-кого з них помітна, але не критична. Найстабільніші продають майже щомісяця — вони тримають рівень каналу.',
   ['Раз на квартал — разом зі звіркою залишків — розмова з кожним: продажі, залишок, що замінити, що поставити до сезону.',
    'Ранній доступ до нових принтів і колекцій, лімітовані позиції для їхньої аудиторії.',
    'Навчання персоналу «як носити» і пакет фото й текстів для їхніх соцмереж.',
    'Хто купує і як партнер, і корпоративно, — один план і один менеджер на обидва формати. Приклад — Едем: Київ і Львів тримають наш товар на реалізації (це ще не продаж), Едем Львів майже щомісяця продає з полиці й оплачує, а восени 2026 Едем купував корпоративно (у звіті B2B-менеджера — замовлення «EDEM Трипілля»). Замовлення з лендингу KRAЇNA EDEM — роздріб, у B2B не входять. Товар із полиці Едем Київ — замінити тим, що продається в Едем Львів, або забрати.'],
   'продажі ключових партнерів за квартал і їхній запас у місяцях.',
   tbl(th('Партнер')+th('Отримав бренд за 12 міс., грн','num')+th('Місяців із продажами','num')+th('Частка партнерських','num'),topRows)+(X.top.slice(0,8).some(c=>c.mixed)?'<p class="how">'+mixNote+'</p>':'')));
  // 7 new partners
  out.push(rec(7,'Нові партнери — з тих типів, що вже продають, і з перевіркою через 90 днів','протягом 2027','B2B-менеджер',
   'Партнерів (карток CRM) із першою оплатою за останні 12 місяців — <b>'+X.fresh.length+'</b> (без разових оплат до 1 тис. грн і без тих, хто тримав наш товар задовго до першої оплати); вони дали '+pc(X.pa12?X.freshSales/X.pa12:0)+' партнерських продажів. З тих, хто почав щонайменше 4 місяці тому, в останні 2 місяці продавали '+X.freshOldActive.length+' з '+X.freshOld.length+'. Серед них можуть бути дублікати карток у CRM, тож справжніх нових партнерів трохи менше.',
   ['Шукати серед типів, що вже працюють: салони краси й нігтьові студії, готелі й курорти, концепт-стори й бутики, магазини за кордоном з українською аудиторією.',
    'Готові бази й пропозиції: компанії Києва й Львова — на сторінці «<a href="/partners">Партнери</a>»; для весільних салонів — сторінка й PDF «<a href="/wedding">Весільні салони</a>».',
    'Стандарт старту: договір і невелика партія з того, що найкраще продається в B2B, полична картка, коротке навчання персоналу, дата перевірки через 90 днів.',
    'Не брати партнера, якому нема кому продавати: без вітрини біля каси, без трафіку або без персоналу, що розповідає про товар.'],
   'скільки нових партнерів продають через 4 місяці після старту (зараз — '+X.freshOldActive.length+' з '+X.freshOld.length+').'));
  // 8 support at point of sale
  out.push(rec(8,'Підтримка продажів у точці — завдання маркетингу','II кв. 2027; набір до 8 Березня — у січні','маркетинг',
   'Звіт B2B-менеджера правильно називає головне обмеження — попит кінцевого покупця: партнер продає тим більше, чим краще покупці знають бренд і розуміють, як носити шовк. Це можна дати партнеру готовим.',
   ['Набір партнера: полична картка з історією принта й QR на нього, короткий посібник «як носити» з фото з презентації й лукбука.',
    'Щомісяця — пакет фото й текстів для соцмереж партнера під сезон (8'+NB+'Березня, весна, відпустки, Новий рік).',
    'Сезонні активації разом із партнером: вітрина, подія в салоні, подарунок до покупки — один календар для маркетингу й B2B.'],
   'продажі точки за 3 місяці до набору й після, а також партнерів із набором проти тих, хто ще без нього.'));
  // 9 abroad
  out.push(rec(9,'Закордонні партнери: одна ціна з онлайн-магазином','II кв. 2027','B2B-менеджер|маркетинг',
   'За звітом B2B-менеджера, закордонні партнери дають близько половини партнерських продажів, а міжнародний магазин <a href="https://shop.obiimy.world">shop.obiimy.world</a> продає ті самі принти в доларах. Покупець за кордоном бачить і полицю партнера, і сайт.',
   ['Звірити роздрібні ціни закордонних партнерів із цінами shop.obiimy.world, щоб не було двох цін на ту саму хустку; валюту й курс записати в договір.',
    'Дати кожному партнеру власний промокод (сторінка «<a href="/promo">Промокоди</a>») і QR на магазин для принтів і розмірів, яких немає на полиці; винагороду партнеру за такі продажі обговорити окремо.',
    'Позначити в CRM регіон партнера, щоб частку закордону рахувати автоматично (зараз у знімку її немає).',
    'Для закордону — окрема базова знижка або пункт у договорі, хто оплачує доставку й мито.',
    'З бухгалтерією перевірити валютний контроль: товар виїжджає на реалізацію, а гроші приходять лише після продажу.'],
   'продажі закордонних партнерів і замовлення в shop.obiimy.world за їхніми кодами.'));
  // 10 budget line
  out.push(rec(10,'Бюджетна лінійка — рішення власниці','до березня 2027','власниця',
   'Звіт B2B-менеджера пропонує закриту корпоративну лінійку зі штучного шовку. У корпоративних пропозиціях бренд обіцяє «лише 100% натуральний шовк» (лист власниці від 01.10.2026)'+(X.art?', але хустки зі штучного шовку вже продавались у B2B: '+plural(Math.round(X.art.qty),'штука','штуки','штук')+' на '+money(X.art.sales)+' за 2025–2026':'')+'.',
   ['Вирішити одне з двох: або лінійки немає взагалі, або вона окрема — з власною назвою, чесним складом на етикетці й лише за запитом, ніколи як «шовк OBIIMY».',
    'Поки рішення немає — на «дорого» відповідати нижчими сходинками з натурального шовку (рекомендація '+R_(5)+').'],
   'рішення записане й однакове в усіх пропозиціях.'));
  // 11 collaborations
  out.push(rec(11,'Колаборації — дві-три на рік, за одним шаблоном','протягом 2027','маркетинг||власниця (вибір партнера)',
   'Колаборація з KRAЇNA EDEM дала лімітовану хустку, окрему сторінку продажу з оплатою карткою й корпоративні замовлення партнера восени. Звіт B2B-менеджера пропонує наступні — з брендом весільних суконь і ювелірним брендом.',
   ['Обирати партнера, у якого є своя аудиторія й свій канал продажу, а не лише логотип.',
    'Шаблон: спільний принт або лімітований тираж → сторінка передзамовлення з оплатою → корпоративна пропозиція самому партнеру → пакет контенту для обох.',
    'Готувати за 3–4 місяці до сезону; маркетинг — з першого дня, як і пише звіт менеджера.'],
   'продажі кожної колаборації й нових клієнтів, які прийшли через неї.'));
  // 12 one ledger
  out.push(rec(12,'Один облік замість двох','I кв. 2027','B2B-менеджер||власниця',
   'Звіт B2B-менеджера складено за його окремою таблицею, а ця сторінка — з KeyCRM і БІмп. Підсумки за 14 місяців відрізняються на ≈2%, але в таблиці менеджера — місяць продажу, а в обліку — місяць, коли партнер прозвітував і оплатив. Для сезонності правильніший місяць продажу.',
   ['Єдине джерело — KeyCRM; у кожному звіті партнера — місяць продажу, роздрібна сума й знижка. Тоді середню знижку й сезонність видно щомісяця.',
    'Раз на місяць — коротка зустріч, на якій переглядаємо сторінки «B2B: продажі й склади» і цю: продажі, запас у партнерів, борги, план на місяць.',
    'Рахувати не лише надходження, а й те, що лишається після матеріалів, пошиття й знижок партнерів: надходження — це ще не прибуток.'],
   'обидва звіти дають однакову суму за місяць.'));

  const kpi=[['Надходження B2B за 12 місяців',money(X.b2b12),'план на 2027 ставить власниця'],
   ['Лишається після матеріалів і пошиття (без інших витрат і податків)',pc(X.gm12),'не нижче поточного'],
   ['Середня знижка партнерів',pc(X.avgK),'не вище базової'],
   ['Частка партнерських продажів зі знижкою від 40%',pc(X.hiShare),'лише за викупом або угодою з планом'],
   ['Товар у партнерів: склад БІмп / документи CRM',money(X.wh)+' / '+money(X.mov),'одна цифра після звірки'],
   ['Партнерів, у яких БІмп і CRM розходяться не більше ніж на 5%',X.agree5+' з '+X.stock.length,'усі'],
   ['Зайвий запас (понад 6 місяців продажів), де джерела близькі',money(X.excess),'зменшувати щокварталу'],
   ['Партнерів із договором консигнації','невідомо','усі'],
   ['Борг понад 30 днів',money(X.odSum),'нуль'],
   ['Партнерів, що продавали за останні 2 місяці (з тих, хто продавав за 12 місяців)',X.active2.length+' з '+X.active12.length,'більшість'],
   ['Оплачених корпоративних рахунків за 12 місяців',String(X.coO),'зростання; рахувати й конверсію запитів'],
   ['Партнерів із першою оплатою за 12 місяців, що продають через 4 місяці',X.freshOldActive.length+' з '+X.freshOld.length,'більше половини']];
  out.push('<h2>Показники, за якими стежити</h2>'+tbl(th('Показник')+th('Зараз','num')+th('Пропонована ціль'),kpi.map(k=>'<tr><td class="name">'+k[0]+'</td><td class="num">'+k[1]+'</td><td class="act">'+k[2]+'</td></tr>'))
   +'<p class="how">Цілі — пропозиція для обговорення, а не план. «Зараз» перераховується з кожним новим знімком даних.</p>');
  out.push('<h2>Звіт B2B-менеджера</h2><p>Розбір звіту «B2B продажі (жовтень 2025 – листопад 2026)» від 03.12.2026 — що в ньому точне, що варто доповнити і як його цифри сходяться з обліком — на окремій сторінці «<a href="/b2b-report">Звіт B2B: коментар</a>». Коротко: підсумки сходяться з обліком у межах ≈2%, найцінніше в ньому — знахідка про знижки партнерів і причини відмов корпоративних клієнтів; бракує собівартості, товару на полицях партнерів і боргів, а рекомендаціям — цілей і строків.</p>');
  const defs=[['Передача на реалізацію (і повернення)','«ПАРТНЕРИ»','Ні','не входить у продажі й надходження; лише залишок у партнера'],
   ['Продаж партнером','«ПАРТНЕРИ продажі»','Так','те, що партнер продав зі своєї полиці й оплатив нам: наша частка за вирахуванням знижки партнера'],
   ['Покупка компанією, зокрема партнером (наприклад, Едемом)','«Корпоративні»','Так','повною сумою'],
   ['Замовлення з лендингу KRAЇNA EDEM','«Лендинг Трипілля»','Так, роздріб','у B2B не входить']];
  out.push('<h2>Звідки цифри</h2><p><b>Продаж і передача — різні речі.</b></p>'+tbl(th('Що')+th('Джерело в CRM')+th('Чи це продаж')+th('Як рахуємо'),defs.map(d=>'<tr><td class="name">'+d[0]+'</td><td>'+d[1]+'</td><td>'+d[2]+'</td><td class="act">'+d[3]+'</td></tr>'))
   +'<p class="how">У продажах і надходженнях — лише відвантажене й оплачене. Матеріали й пошиття — оцінка з вкладки «Собівартість» на сторінці «B2B: продажі й склади»; інші витрати й податки тут не віднято. Товар у партнерів — залишки їхніх складів у БІмп за роздрібними цінами сайту, без наборів. Частка B2B — серед напрямів, записаних у KeyCRM (Etsy й Shopify не враховано: їхні суми в доларах). Ціни й умови для клієнтів — лише з сайту obiimy.world і листа власниці; чого там немає, уточнюємо в розрахунку. Назви партнерів скорочено; повна назва з CRM — у підказці при наведенні курсора (на комп’ютері).</p>');
  document.getElementById('app').innerHTML=tidy(out.join(''));hookChart(X);if(KEY)document.querySelectorAll('#app a[href^="/"]').forEach(a=>{const u=new URL(a.href);u.searchParams.set('key',KEY);a.href=u.href});hint();
  const mb=document.getElementById('stockMore');if(mb)mb.onclick=()=>{document.getElementById('stockT').innerHTML=tidy(tbl(window.__stockHead,window.__stockRows));mb.remove();hint()};
}
(async()=>{try{const r=await api('/api/b2b');D=await r.json();if(!D.ok||!D.months||!D.months.length){document.getElementById('app').innerHTML='<p class="empty">Даних ще немає: завантажте знімок на сторінці «<a href="/b2b">B2B: продажі й склади</a>».</p>';return}draw()}
  catch(e){document.getElementById('app').innerHTML='<p class="empty">Не вдалося завантажити дані: '+esc(e.message)+'</p>'}})();
</script></body></html>"""
