#!/usr/bin/env python3
"""«B2B: продажі й склади» — a page of the editor service (17.12.2026): partner and corporate sales by month and client, shipped
but unpaid orders, a report on the second manager's client, the warehouses priced by the site, and a tab where costs are edited.

The repo is public and the numbers are the client's books, so none of them live in git — not the sales and not the rates either. The
page reads a snapshot uploaded behind the manager's key into data/b2b/snapshot.json (the volume): every order with its payment, its
shipments and its items by kind, and the stock of every warehouse. Costs live in data/b2b/costs.json: material and sewing per kind,
the share for other goods and the managers' pay; a snapshot may bring a first set of them (`costs`), used only while nothing was saved
on the «Собівартість» tab. The report is computed here from both files on every request.
Mounted by src/deck-editor.py: GET /b2b, GET /api/b2b, POST /api/b2b/costs, POST /api/b2b/snapshot — all behind the key."""
import collections, datetime, json, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "b2b"
SNAP, COSTS = DIR / "snapshot.json", DIR / "costs.json"

KINDS = ["твіллі 84", "твіллі 140", "хустка 44", "хустка 44 двостороння", "хустка 65", "хустка 65 двостороння", "хустка 88", "хустка 88 двостороння",
         "хустка 75 штучний шовк", "маска", "резинка", "резинка тонка", "закладка", "тюрбан", "наволочка"]
# No figure ships with the code: every rate comes from the volume (see the docstring)
DEFAULTS = dict(estimate=True, sewing={k: 0 for k in KINDS}, material={k: 0 for k in KINDS}, other_pct=0,
                m1_base=0, m1_pct=0, m2_pay=0, m2_from="2026-01", m2_client="")


class Problem(Exception):
    def __init__(self, msg, status=400): super().__init__(msg); self.status = status


def _read(path, default):
    try: return json.loads(path.read_text(encoding="utf-8"))
    except Exception: return default


def _write(path, obj):
    DIR.mkdir(parents=True, exist_ok=True); tmp = path.with_suffix(".tmp"); tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8"); tmp.replace(path)


def costs():
    saved = _read(COSTS, None)
    if saved is None: saved = (_read(SNAP, None) or {}).get("costs") or {}   # the snapshot's first set, until something is saved here
    c = json.loads(json.dumps(DEFAULTS))
    for k, v in saved.items():
        if isinstance(c.get(k), dict) and isinstance(v, dict): c[k].update(v)
        else: c[k] = v
    return c


def _num(v, lo=0, hi=10_000_000):
    try: v = float(v)
    except (TypeError, ValueError): raise Problem("Числа мають бути числами.")
    if not lo <= v <= hi: raise Problem("Значення поза межами.")
    return v


def save_costs(body):
    if not isinstance(body, dict): raise Problem("Невірний запит.")
    if body.get("reset"):
        if COSTS.exists(): COSTS.unlink()
        return report()
    c = costs()
    for part in ("sewing", "material"):
        for k, v in (body.get(part) or {}).items():
            if k in KINDS: c[part][k] = _num(v, 0, 100000)
    for k, hi in (("other_pct", 100), ("m1_pct", 100), ("m1_base", 1_000_000), ("m2_pay", 1_000_000)):
        if k in body: c[k] = _num(body[k], 0, hi)
    if "m2_from" in body:
        m = str(body["m2_from"])[:7]
        if len(m) != 7 or m[4] != "-" or not (m[:4] + m[5:]).isdigit(): raise Problem("Місяць — у вигляді РРРР-ММ.")
        c["m2_from"] = m
    if "estimate" in body: c["estimate"] = bool(body["estimate"])
    if "m2_client" in body: c["m2_client"] = str(body["m2_client"]).strip()[:80]
    c["saved_at"] = time.strftime("%Y-%m-%d %H:%M")
    _write(COSTS, c); return report()


def save_snapshot(raw):
    try: s = json.loads(raw.decode("utf-8"))
    except Exception: raise Problem("Файл не читається як JSON.")
    if not isinstance(s, dict) or not isinstance(s.get("orders"), list) or not isinstance(s.get("stock"), list): raise Problem("Це не файл знімка: бракує замовлень або складів.")
    for o in s["orders"]:
        if not isinstance(o, dict) or not {"id", "client", "paid", "reals", "items"} <= set(o): raise Problem("Це не файл знімка: замовлення без потрібних полів.")
    s["uploaded_at"] = time.strftime("%Y-%m-%d %H:%M")
    _write(SNAP, s); return report()


CANCELLED = ("canceled", "did_not_arrange_price")


def report():
    s, c = _read(SNAP, None), costs()
    if not s: return dict(ok=True, empty=True, costs=c, kinds=KINDS)
    unit = {k: c["sewing"].get(k, 0) + c["material"].get(k, 0) for k in KINDS}
    rows, unpaid, prepaid, sold = [], [], [], collections.Counter()
    by_kind = collections.defaultdict(lambda: dict(qty=0.0, sales=0.0, sew=0.0, mat=0.0))
    skipped = collections.Counter()
    for o in s["orders"]:
        shipped = sum(a for _, a in o["reals"]); paid = float(o.get("paid") or 0)
        sew = sum(c["sewing"].get(k, 0) * q for k, q, _ in o["items"])
        mat = sum(c["material"].get(k, 0) * q if k in unit else line * c["other_pct"] / 100 for k, q, line in o["items"])
        if o.get("bimp") is None: skipped["немає в БІмп"] += 1; continue
        if o["bimp"] == "Refusal" or o.get("crm") in CANCELLED:
            if shipped > 0.5:   # cancelled in the CRM while the shipment still stands in БІмп: money that may or may not come back
                unpaid.append(dict(order=o["id"], client=o["client"], src=o["src"], date=max(d for d, _ in o["reals"]), shipped=shipped, paid=paid, debt=shipped - paid, crm=o.get("crm"), flag=True))
            skipped["відмова або скасовано"] += 1; continue
        if shipped <= 0.5:
            if paid > 0.5: prepaid.append(dict(order=o["id"], client=o["client"], src=o["src"], date=o["date"], sum=o["sum"], paid=paid, crm=o.get("crm")))
            else: skipped["не відвантажено й не оплачено"] += 1
            continue
        part = 1.0
        if paid + 0.5 < shipped:
            unpaid.append(dict(order=o["id"], client=o["client"], src=o["src"], date=max(d for d, _ in o["reals"]), shipped=shipped, paid=paid, debt=shipped - paid, crm=o.get("crm"), flag=False))
            if paid <= 0.5: continue
            part = paid / shipped            # a partly paid order counts by its paid share
        for k, q, line in o["items"]:
            sold[k] += q * part; y = by_kind[k if k in unit else "інше"]; y["qty"] += q * part; y["sales"] += line * part
            y["sew"] += c["sewing"].get(k, 0) * q * part; y["mat"] += (c["material"].get(k, 0) * q if k in unit else line * c["other_pct"] / 100) * part
        for d, a in o["reals"]:
            w = a / shipped * part
            rows.append(dict(month=d[:7], client=o["client"], src=o["src"], order=o["id"], sales=a * part, sew=sew * w, mat=mat * w))
    months = sorted({r["month"] for r in rows} | {f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)})
    by_m = {m: dict(sales=0.0, sew=0.0, mat=0.0, clients=set()) for m in months}
    by_cm, by_c, by_src = {}, {}, {}
    for r in rows:
        x = by_m[r["month"]]; x["sales"] += r["sales"]; x["sew"] += r["sew"]; x["mat"] += r["mat"]; x["clients"].add(r["client"])
        for key, store in (((r["client"], r["month"]), by_cm), (r["client"], by_c)):
            y = store.setdefault(key, dict(sales=0.0, sew=0.0, mat=0.0, orders=set(), src=r["src"])); y["sales"] += r["sales"]; y["sew"] += r["sew"]; y["mat"] += r["mat"]; y["orders"].add(r["order"]); y.setdefault("srcs", set()).add(r["src"])
        z = by_src.setdefault(r["src"], dict(sales=0.0, sew=0.0, mat=0.0, orders=set(), clients=set())); z["sales"] += r["sales"]; z["sew"] += r["sew"]; z["mat"] += r["mat"]; z["orders"].add(r["order"]); z["clients"].add(r["client"])
    def pay1(m): return c["m1_base"] + c["m1_pct"] / 100 * by_m[m]["sales"]
    def pay2(m): return c["m2_pay"] if m >= c["m2_from"] else 0
    monthly = []
    for m in months:
        x = by_m[m]; a, b = pay1(m), pay2(m)
        monthly.append(dict(month=m, sales=x["sales"], sew=x["sew"], mat=x["mat"], pay1=a, pay2=b, profit=x["sales"] - x["sew"] - x["mat"] - a - b, clients=len(x["clients"])))
    key = str(c["m2_client"]).lower()
    def is_own(cl): return bool(key) and key in cl.lower()
    def divisor(m):   # clients that share manager №1's pay in a month; manager №2's client is among them from his first month, with or without sales
        n = len(by_m[m]["clients"])
        if key and m >= c["m2_from"] and not any(is_own(cl) for cl in by_m[m]["clients"]): n += 1
        return max(n, 1)
    def pays(cl, m): return pay1(m) / divisor(m) + (pay2(m) if is_own(cl) else 0)   # the pay a client carries in a month
    client_months = [dict(client=k[0], month=k[1], src=" + ".join(sorted(v["srcs"])), sales=v["sales"], sew=v["sew"], mat=v["mat"], profit=v["sales"] - v["sew"] - v["mat"], pay=pays(*k),
                          net=v["sales"] - v["sew"] - v["mat"] - pays(*k), orders=len(v["orders"])) for k, v in sorted(by_cm.items())]
    own = []
    for m in months:
        if m < c["m2_from"] or not key: continue
        mine = [v for (cl, mm), v in by_cm.items() if mm == m and is_own(cl)]
        sales, sew, mat = (sum(v[f] for v in mine) for f in ("sales", "sew", "mat"))
        share = pay1(m) / divisor(m)
        own.append(dict(month=m, sales=sales, sew=sew, mat=mat, pay2=c["m2_pay"], share=share, n=divisor(m), profit=sales - sew - mat - c["m2_pay"] - share))
    idle = sum(o["pay2"] + o["share"] for o in own if not o["sales"])   # his months without a sale still cost his pay and the share
    clients = []
    for k, v in by_c.items():
        pay = sum(r["pay"] for r in client_months if r["client"] == k) + (idle if is_own(k) else 0)
        clients.append(dict(client=k, src=" + ".join(sorted(v["srcs"])), sales=v["sales"], sew=v["sew"], mat=v["mat"], profit=v["sales"] - v["sew"] - v["mat"], pay=pay, net=v["sales"] - v["sew"] - v["mat"] - pay,
                            orders=len(v["orders"]), months={m: by_cm[(k, m)]["sales"] for m in months if (k, m) in by_cm}))
    clients.sort(key=lambda r: -r["sales"])
    try: at = datetime.date.fromisoformat(str(s.get("at"))[:10])
    except ValueError: at = None
    for u in unpaid: u["days"] = (at - datetime.date.fromisoformat(u["date"])).days if at else None
    partial = at.strftime("%Y-%m") if at and (at + datetime.timedelta(days=1)).month == at.month else None   # the snapshot's month is not over yet
    sources = [dict(src=k, sales=v["sales"], sew=v["sew"], mat=v["mat"], orders=len(v["orders"]), clients=len(v["clients"])) for k, v in sorted(by_src.items(), key=lambda kv: -kv[1]["sales"])]
    kinds_sold = [dict(kind=k, **v) for k, v in sorted(by_kind.items(), key=lambda kv: -kv[1]["sales"])]
    unpaid.sort(key=lambda u: -u["debt"])
    stock = sorted(s["stock"], key=lambda w: -w["sum"])
    # every direction of sales by month, for the filter of the summary: the two B2B sources from the rows above (shipped and paid by БІмп),
    # the others from the snapshot's «others» (KeyCRM alone: completed and paid orders); the source of consignment transfers is never among them
    dm = {}
    for r in rows:
        x = dm.setdefault((r["src"], r["month"]), dict(src=r["src"], month=r["month"], sales=0.0, sew=0.0, mat=0.0, orders=set())); x["sales"] += r["sales"]; x["sew"] += r["sew"]; x["mat"] += r["mat"]; x["orders"].add(r["order"])
    for x in dm.values(): x["orders"] = len(x["orders"])
    for o in s.get("others") or []:
        items = o.get("items") or []
        dm[(o["src"], o["month"])] = dict(src=o["src"], month=o["month"], sales=o["sales"], orders=o.get("orders", 0), sew=sum(c["sewing"].get(k, 0) * q for k, q, _ in items),
                                          mat=sum(c["material"].get(k, 0) * q if k in unit else line * c["other_pct"] / 100 for k, q, line in items))
    B2B = ("ПАРТНЕРИ продажі", "Корпоративні")
    tot = collections.Counter()
    for x in dm.values(): tot[x["src"]] += x["sales"]
    dirs = [dict(src=k, b2b=k in B2B, sales=tot[k]) for k in sorted(tot, key=lambda k: (k not in B2B, -tot[k]))]
    # what was handed to partners (KeyCRM source «ПАРТНЕРИ») against what they sold (the sales of this report) and what lies in their warehouses now
    psold, wh, cons = collections.Counter(), {w["name"]: w for w in stock}, None
    if isinstance(s.get("consign"), dict):
        cs = s["consign"]; alias = cs.get("alias") or {}
        for r in rows:
            if r["src"] == "ПАРТНЕРИ продажі": psold[alias.get(r["client"], r["client"])] += r["sales"]
        seen, crows = set(), []
        for r in cs.get("rows", []):
            w = wh.get(r.get("wh")) or {}; seen.add(r["client"]); sr = r.get("sold_retail", 0.0)
            crows.append(dict(client=r["client"], given=r["given"], given_n=r["given_n"], back=r["back"], back_n=r["back_n"], sold_retail=sr, sold=psold.get(r["client"], 0.0), left=r["given"] - r["back"] - sr,
                              last=r.get("last") or "", wh=r.get("wh") or "", wh_qty=w.get("qty", 0), wh_sum=w.get("sum", 0)))
        crows.sort(key=lambda r: -r["given"])
        cons = dict(period=cs.get("period"), rows=crows, direct=sum(v for k, v in psold.items() if k not in seen), wrong=cs.get("sales_in_wrong_source") or [],
                    excluded=cs.get("excluded") or [], pending=cs.get("pending") or {})
    return dict(ok=True, at=s.get("at"), uploaded_at=s.get("uploaded_at"), sources=s.get("sources"), costs=c, kinds=KINDS, months=months, monthly=monthly, clients=clients,
                client_months=client_months, unpaid=unpaid, prepaid=prepaid, own=own, stock=stock, sold={k: round(v, 1) for k, v in sold.items()}, skipped=dict(skipped),
                partial=partial, by_src=sources, by_kind=kinds_sold, consign=cons, sets_at=s.get("sets_at"), stock_at=s.get("stock_at"), sets_real=s.get("sets_real"), dirs=dirs, dir_months=sorted(dm.values(), key=lambda x: (x["month"], x["src"])), others_note=s.get("others_note"))


PAGE = r"""<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>B2B: продажі й склади</title>
<style>
:root{--ink:#141110;--muted:#6b645c;--line:#e6e0d6;--paper:#f7f3ec;--yel:#f4c430;--ok:#1f7a3a;--bad:#b3261e;--mark:#fff3c4}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1320px;margin:0 auto;padding:28px 20px 60px}h1{font-weight:500;font-size:26px;margin:0}h2{font-weight:500;font-size:18px;margin:22px 0 8px}
.hd{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:10px}.hd .sp{flex:1}.hid{color:var(--muted);font-size:12.5px}
button.ghost,label.ghost{appearance:none;border:1px solid var(--line);border-radius:999px;background:#fff;color:var(--ink);font:inherit;padding:7px 14px;cursor:pointer;font-size:13.5px}
button.go{appearance:none;border:0;border-radius:999px;background:var(--yel);color:var(--ink);font:inherit;font-weight:500;padding:9px 18px;cursor:pointer;font-size:14px}button:disabled{opacity:.5;cursor:default}
.how{font-size:13.5px;color:var(--muted);margin:0 0 12px;max-width:980px}
.warn{background:var(--mark);border:1px solid #ecd98a;border-radius:12px;padding:10px 14px;font-size:14px;margin:0 0 14px}
.dirs{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:0 0 14px}.dirs .lab{color:var(--muted);font-size:13px;margin-right:4px}.dirs button{border:1px solid var(--line);border-radius:10px;padding:6px 11px;font:inherit;font-size:13.5px;background:#fff;cursor:pointer;color:var(--muted)}.dirs button i{font-style:normal;opacity:.6;font-size:12px;margin-left:4px}.dirs button.on{background:#fff7d6;border-color:#e2c044;color:var(--ink)}.dirs button.lnk{border:0;background:none;text-decoration:underline;padding:6px 4px}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 14px}.tabs button{border:1px solid var(--line);border-radius:999px;padding:8px 14px;font:inherit;font-size:14px;background:#fff;cursor:pointer;color:var(--muted)}.tabs button.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.kp{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:0 0 14px}.kp div{background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px}.kp span{display:block;color:var(--muted);font-size:12.5px}.kp b{display:block;font-weight:500;font-size:21px;margin-top:2px;white-space:nowrap}.kp b.neg{color:var(--bad)}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;overflow:auto;margin:0 0 14px}table{width:100%;border-collapse:collapse}
th,td{padding:7px 10px;border-top:1px solid var(--line);text-align:left;font-size:13.5px;white-space:nowrap}th{color:var(--muted);font-weight:500;font-size:11.5px;text-transform:uppercase;letter-spacing:.04em;background:#fff;white-space:normal;vertical-align:bottom}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}td.name{white-space:normal;min-width:200px;position:sticky;left:0;background:#fff}tr.flag td.name{background:#fff8e1}tr.tot td{font-weight:500;background:#fbf9f5}td.neg{color:var(--bad)}td.est{color:#8a6a00}tr.flag td{background:#fff8e1}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:14px}.box{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px}.box h3{margin:0 0 8px;font-weight:500;font-size:16px}
.f{display:grid;grid-template-columns:minmax(0,1fr) 96px 96px;gap:6px 10px;align-items:center;font-size:14px}.f .h{color:var(--muted);font-size:11.5px;text-transform:uppercase;letter-spacing:.04em}.f .n{color:var(--muted);font-size:12px}
input.v{width:100%;border:1px solid var(--line);border-radius:8px;padding:7px 8px;font:inherit;font-size:14px;text-align:right;background:#fbf9f5}input.v:focus{outline:2px solid var(--yel);border-color:transparent;background:#fff}
.f2{display:grid;grid-template-columns:minmax(0,1fr) 130px;gap:8px 10px;align-items:center;font-size:14px}
.bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:14px 0 0}.msg{font-size:13.5px}.msg.ok{color:var(--ok)}.msg.bad{color:var(--bad)}
.ins{margin:0;padding-left:20px}.ins li{margin:0 0 8px;font-size:14.5px;max-width:980px}
.empty{padding:28px;text-align:center;color:var(--muted)}
@media(max-width:700px){main{padding:16px 12px 40px}}
</style></head><body><main>
<div class="hd"><h1>B2B: продажі й склади</h1><span class="hid" id="at"></span><span class="sp"></span><label class="ghost">Оновити дані (файл знімка)<input type="file" id="file" accept="application/json,.json" hidden></label><button class="ghost" id="csv">Зберегти таблиці (CSV)</button></div>
<p class="how">Партнери (продажі) й корпоративні клієнти, 2025–2026. У продажі входить лише відвантажене й оплачене; місяць — за датою документа реалізації в БІмп (у партнерів це зазвичай звіт про продажі попереднього місяця). Коли надходить оплата за старе відвантаження, сума того місяця зростає. Чистий прибуток тут — після матеріалів, пошиття й зарплат менеджерів; податки, пакування й доставка не враховані. Усі суми — в гривнях. Замовлення й клієнти — з KeyCRM, відвантаження, оплати й залишки складів — з БІмп, ціни складів — із сайту без знижок і без наборів. Shopify не враховано. Дані службові: сторінка за ключем.</p>
<div class="warn" id="warn" hidden></div>
<div class="tabs" id="tabs"></div><div id="view"></div>
<script>
const KEY=new URLSearchParams(location.search).get('key')||'';const api=(u,o={})=>fetch(u+(KEY?(u.includes('?')?'&':'?')+'key='+encodeURIComponent(KEY):''),o);const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[<>&"]/g,m=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[m]));const n0=v=>Math.round(v).toLocaleString('uk-UA');
let D=null,TAB='sum',SEL=null;const TABS=[['sum','Зведення'],['ana','Аналіз'],['cli','Клієнти'],['cm','Клієнти по місяцях'],['cons','Передано партнерам'],['debt','Не оплачено'],['own','Клієнт менеджера №2'],['stock','Склади'],['cost','Собівартість']];
const td=(v,c)=>'<td class="num'+(v<0?' neg':'')+(c?' '+c:'')+'">'+n0(v)+'</td>';const th=(l,c)=>'<th'+(c?' class="'+c+'"':'')+'>'+l+'</th>';
const est=()=>D.costs.estimate?' est':'';const sum=(a,k)=>a.reduce((s,r)=>s+(r[k]||0),0);
const table=(head,rows,tot)=>'<div class="card"><table><tr>'+head+'</tr>'+rows.join('')+(tot||'')+'</table></div>';
const V={
 sum(){const all=D.dirs||[],b2b=all.filter(d=>d.b2b).map(d=>d.src);if(!SEL)SEL=new Set(b2b);const on=d=>SEL.has(d),full=b2b.length>0&&b2b.every(on),anyB=b2b.some(on),pm=D.partial;
  const pick=D.dir_months.filter(r=>on(r.src)),M=D.monthly.map(x=>{const r=pick.filter(y=>y.month===x.month),o={month:x.month,sales:sum(r,'sales'),mat:sum(r,'mat'),sew:sum(r,'sew'),orders:sum(r,'orders'),pay1:full?x.pay1:0,pay2:full?x.pay2:0};o.profit=o.sales-o.mat-o.sew-o.pay1-o.pay2;return o});
  const t={s:sum(M,'sales'),w:sum(M,'sew'),mt:sum(M,'mat'),a:sum(M,'pay1'),b:sum(M,'pay2'),p:sum(M,'profit')},oth=all.some(d=>!d.b2b&&on(d.src)),pl=oth?(full?'Після матеріалів, пошиття й зарплат B2B':'Після матеріалів і пошиття'):(full?'Чистий прибуток':'Прибуток до зарплат'),ps=oth?'після собівартості':(full?'прибуток':'до зарплат');
  const live=D.unpaid.filter(u=>!u.flag&&on(u.src)),fresh=sum(live.filter(u=>u.days!=null&&u.days<=30),'debt'),late=sum(live,'debt')-fresh,flag=sum(D.unpaid.filter(u=>u.flag&&on(u.src)),'debt');
  const y=yr=>{const r=M.filter(x=>x.month.startsWith(yr));return '<div><span>'+yr+': '+ps+' · продажі '+n0(sum(r,'sales'))+'</span><b class="'+(sum(r,'profit')<0?'neg':'')+'">'+n0(sum(r,'profit'))+'</b></div>'};
  const chips='<div class="dirs"><span class="lab">Напрями продажів:</span>'+all.map(d=>'<button data-dir="'+esc(d.src)+'"'+(on(d.src)?' class="on"':'')+'>'+esc(d.src)+' <i>'+n0(d.sales)+'</i></button>').join('')+'<button data-dir="*" class="lnk">усі</button><button data-dir="b2b" class="lnk">лише B2B</button></div>';
  if(!SEL.size)return chips+'<p class="how">Оберіть хоча б один напрям.</p>';
  return chips+'<div class="kp"><div><span>Продажі, грн</span><b>'+n0(t.s)+'</b></div><div><span>Собівартість: матеріали + пошиття</span><b>'+n0(t.mt+t.w)+'</b></div>'+(full?'<div><span>Зарплати менеджерів B2B</span><b>'+n0(t.a+t.b)+'</b></div>':'')+'<div><span>'+pl+(D.costs.estimate?' (оцінка)':'')+'</span><b class="'+(t.p<0?'neg':'')+'">'+n0(t.p)+'</b></div>'+y('2025')+y('2026')
   +(anyB?'<div><span>Очікує оплати: до 30 днів</span><b>'+n0(fresh)+'</b></div><div><span>Прострочено: понад 30 днів</span><b class="'+(late>0?'neg':'')+'">'+n0(late)+'</b></div><div><span>Скасовані рахунки з неснятою реалізацією</span><b>'+n0(flag)+'</b></div>':'')+'</div>'
  +table(th('Місяць')+th('Продажі','num')+th('Матеріали','num')+th('Пошиття','num')+(full?th('ЗП менеджера №1','num')+th('ЗП менеджера №2','num'):'')+th(pl,'num')+th('Замовлень','num'),
   M.map(r=>'<tr><td>'+r.month+(r.month===pm?' *':'')+'</td>'+td(r.sales)+td(r.mat,est().trim())+td(r.sew)+(full?td(r.pay1)+td(r.pay2):'')+td(r.profit)+'<td class="num">'+r.orders+'</td></tr>'),
   '<tr class="tot"><td>Разом</td>'+td(t.s)+td(t.mt)+td(t.w)+(full?td(t.a)+td(t.b):'')+td(t.p)+'<td class="num">'+sum(M,'orders')+'</td></tr>')
  +'<p class="how"><b>Партнерські продажі</b> — лише те, що партнери продали й оплатили (джерело CRM «ПАРТНЕРИ продажі»). Товар, переданий партнерам під реалізацію (джерело «ПАРТНЕРИ»), сюди не входить за жодного вибору — він на вкладці «Передано партнерам». '
   +(full?'Зарплати менеджерів стосуються напряму B2B (партнери й корпоративні разом), тому враховані, коли обрано обидва.':'Зарплати менеджерів B2B не віднято: вони рахуються на партнерів і корпоративних разом — оберіть обидва напрями, щоб побачити чистий прибуток.')
   +(oth?' Для інших напрямів тут тільки продажі мінус матеріали й пошиття: реклама, зарплати, доставка й комісії не враховані, тому це не чистий прибуток. '+esc(D.others_note||''):'')+'</p>'
  +(pm?'<p class="how">* '+pm+' — неповний місяць: дані до '+esc(D.at)+(anyB?', звіти партнерів за цей місяць надійдуть пізніше'+(full?', а зарплати нараховано за повний місяць':''):'')+'. Без нього: продажі '+n0(t.s-sum(M.filter(x=>x.month===pm),'sales'))+', '+pl.toLowerCase()+' '+n0(t.p-sum(M.filter(x=>x.month===pm),'profit'))+'.</p>':'')
  +(anyB?'<p class="how">B2B — не враховано: '+Object.entries(D.skipped).map(([k,v])=>v+' — '+k).join('; ')+'. Частково оплачене замовлення враховано в оплаченій частці.</p>':'')},
 ana(){const m=D.monthly,c=D.costs,C=D.clients,S=sum(m,'sales'),W=sum(m,'sew'),M=sum(m,'mat'),A=sum(m,'pay1'),B=sum(m,'pay2'),P=sum(m,'profit');if(!S)return '<p class="how">Продажів у знімку немає.</p>';
  const pc=v=>(Math.round(v*1000)/10).toLocaleString('uk-UA')+'%',gm=(S-W-M)/S,cm=gm-c.m1_pct/100,be1=cm>0?c.m1_base/cm:0,be2=cm>0?(c.m1_base+c.m2_pay)/cm:0;
  const act=m.filter(x=>x.sales>0||x.pay1>0),neg=act.filter(x=>x.profit<0),two=m.filter(x=>x.pay2>0),twoOk=two.filter(x=>x.sales>=be2);
  const top=n=>sum(C.slice(0,n),'sales')/S,loss=C.filter(x=>x.net<0),one=C.filter(x=>x.orders===1),ord=sum(C,'orders');
  const debt=sum(D.unpaid.filter(u=>!u.flag),'debt'),flag=sum(D.unpaid.filter(u=>u.flag),'debt'),old=D.unpaid.map(u=>u.date).sort()[0];
  const own=D.own,oS=sum(own,'sales'),oP=sum(own,'profit'),oG=oS-sum(own,'sew')-sum(own,'mat'),oCost=sum(own,'pay2')+sum(own,'share');
  const age=[[0,30,'до 30 днів'],[31,90,'31–90 днів'],[91,180,'91–180 днів'],[181,1e9,'понад 180 днів']].map(([a,b,l])=>[l,sum(D.unpaid.filter(u=>!u.flag&&u.days>=a&&u.days<=b),'debt')]);
  const had=y=>C.filter(x=>Object.keys(x.months).some(k=>k.startsWith(y))),c5=had('2025'),c6=had('2026'),kept=c5.filter(x=>c6.includes(x)),fresh6=c6.filter(x=>!c5.includes(x)),steady=C.filter(x=>Object.keys(x.months).length>=6);
  const yr=y=>{const r=m.filter(x=>x.month.startsWith(y));return {s:sum(r,'sales'),p:sum(r,'profit'),pay:sum(r,'pay1')+sum(r,'pay2')}},y5=yr('2025'),y6=yr('2026');
  const best=[...m].sort((a,b)=>b.sales-a.sales).slice(0,3),bestShare=sum(best,'sales')/S;
  const li=[];
  li.push('<b>Напрям '+(P>0?'прибутковий':'збитковий')+':</b> чистий прибуток '+n0(P)+' грн, це '+pc(P/S)+' від продажів. Сам товар заробляє добре — після матеріалів і пошиття лишається '+pc(gm)+' від продажів; майже все інше забирають зарплати ('+pc((A+B)/S)+' від продажів).');
  if(y5.s&&y6.s)li.push('<b>Рік до року:</b> продажі '+n0(y5.s)+' → '+n0(y6.s)+' ('+(y6.s>=y5.s?'+':'')+pc(y6.s/y5.s-1)+'), прибуток '+n0(y5.p)+' → '+n0(y6.p)+', зарплати '+n0(y5.pay)+' → '+n0(y6.pay)+'.');
  li.push('<b>Точка беззбитковості:</b> '+n0(be1)+' грн продажів на місяць з одним менеджером'+(c.m2_pay?' і '+n0(be2)+' грн — із двома':'')+'. Збиткових місяців: '+neg.length+' із '+act.length+'.'+(two.length?' З двома менеджерами поріг пройдено: '+twoOk.length+' міс. із '+two.length+'.':''));
  if(own.length)li.push('<b>Менеджер №2 і його клієнт:</b> за '+own.length+' міс. витрати '+n0(oCost)+' грн, продажі клієнту '+n0(oS)+' грн, заробіток на товарі '+n0(oG)+' грн — результат '+n0(oP)+' грн. Щоб він окупався, клієнт має купувати на '+n0(gm>0?(c.m2_pay+sum(own,'share')/own.length)/gm:0)+' грн на місяць.');
  li.push('<b>Залежність від великих клієнтів:</b> найбільший клієнт дає '+pc(top(1))+' продажів, 5 найбільших — '+pc(top(5))+', 10 найбільших — '+pc(top(10))+'. Три найсильніші місяці ('+best.map(x=>x.month).join(', ')+') — це '+pc(bestShare)+' усіх продажів: прибуток роблять великі разові замовлення.');
  li.push('<b>Клієнти, що не покривають свою частку зарплат:</b> '+loss.length+' із '+C.length+', разом '+n0(sum(loss,'net'))+' грн. Це не означає, що їх треба прибрати, — але менеджер витрачає на них час, який не окупається.');
  li.push('<b>Постійні й разові:</b> постійних клієнтів (купували в шести й більше місяцях) — '+steady.length+', вони дали '+pc(sum(steady,'sales')/S)+' продажів; разових (одне замовлення) — '+one.length+', це '+pc(sum(one,'sales')/S)+' продажів.'+(c5.length&&c6.length?' Із '+c5.length+' клієнтів 2025 року у 2026 купували '+kept.length+'; нових у 2026 — '+fresh6.length+' (вони дали '+n0(sum(fresh6,'sales'))+' грн).':''));
  if(debt+flag>0)li.push('<b>Гроші в дорозі:</b> відвантажено й не оплачено '+n0(debt)+' грн ('+pc(debt/S)+' від продажів), ще '+n0(flag)+' грн — замовлення, скасовані в CRM без повернення в БІмп. Найстаріше відвантаження без оплати — '+old+'.');
  return '<div class="kp"><div><span>Заробіток на товарі до зарплат</span><b>'+pc(gm)+'</b></div><div><span>Зарплати від продажів</span><b>'+pc((A+B)/S)+'</b></div><div><span>Чистий прибуток від продажів</span><b class="'+(P<0?'neg':'')+'">'+pc(P/S)+'</b></div><div><span>Беззбитковість, грн на місяць</span><b>'+n0(c.m2_pay?be2:be1)+'</b></div><div><span>Збиткових місяців</span><b>'+neg.length+' із '+act.length+'</b></div><div><span>Частка 5 найбільших клієнтів</span><b>'+pc(top(5))+'</b></div></div>'
  +'<div class="box" style="margin:0 0 14px"><h3>Висновки</h3><ul class="ins">'+li.map(x=>'<li>'+x+'</li>').join('')+'</ul></div>'
  +'<h2>Куди йде кожна гривня продажів</h2>'+table(th('Стаття')+th('Сума, грн','num')+th('Частка продажів','num'),[['Продажі',S],['Матеріали',-M],['Пошиття',-W],['Зарплата менеджера №1',-A],['Зарплата менеджера №2',-B],['Чистий прибуток',P]].map(([l,v],i)=>'<tr'+(i===5?' class="tot"':'')+'><td>'+l+'</td>'+td(v)+'<td class="num">'+pc(v/S)+'</td></tr>'))
  +'<h2>За джерелом</h2>'+table(th('Джерело')+th('Клієнтів','num')+th('Замовлень','num')+th('Продажі, грн','num')+th('Середнє замовлення, грн','num')+th('Прибуток до зарплат, грн','num')+th('Заробіток на товарі','num'),
   D.by_src.map(v=>'<tr><td>'+esc(v.src)+'</td><td class="num">'+v.clients+'</td><td class="num">'+v.orders+'</td>'+td(v.sales)+td(v.sales/Math.max(v.orders,1))+td(v.sales-v.mat-v.sew)+'<td class="num">'+pc((v.sales-v.mat-v.sew)/v.sales)+'</td></tr>'))
  +'<h2>За видом товару</h2>'+table(th('Вид')+th('Продано, шт','num')+th('Продажі, грн','num')+th('Матеріали, грн','num')+th('Пошиття, грн','num')+th('Заробіток на товарі, грн','num')+th('Заробіток на товарі','num'),D.by_kind.map(v=>'<tr><td>'+esc(v.kind)+'</td>'+td(v.qty)+td(v.sales)+td(v.mat)+td(v.sew)+td(v.sales-v.mat-v.sew)+'<td class="num">'+(v.sales?pc((v.sales-v.mat-v.sew)/v.sales):'')+'</td></tr>'))
  +'<p class="how">Продажі за видом — за цінами замовлень у CRM, тому сума може трохи відрізнятися від відвантаженого.</p>'
  +'<h2>Неоплачені відвантаження за віком</h2>'+table(th('Вік')+th('Сума, грн','num'),age.map(([l,v])=>'<tr><td>'+l+'</td>'+td(v)+'</tr>').concat(['<tr><td>Скасовані рахунки з незнятою реалізацією</td>'+td(flag)+'</tr>']))
  +'<h2>Клієнти за чистим прибутком</h2>'+table(th('Клієнт')+th('Джерело')+th('Продажі, грн','num')+th('Частка продажів','num')+th('Замовлень','num')+th('Прибуток до зарплат, грн','num')+th('Частка зарплат, грн','num')+th('Чистий прибуток, грн','num'),
   [...C].sort((a,b)=>b.net-a.net).map(r=>'<tr><td class="name">'+esc(r.client)+'</td><td>'+esc(r.src)+'</td>'+td(r.sales)+'<td class="num">'+pc(r.sales/S)+'</td><td class="num">'+r.orders+'</td>'+td(r.profit)+td(r.pay)+td(r.net)+'</tr>'))
  +'<p class="how">Частка зарплат клієнта: зарплата менеджера №1 за місяць ділиться порівну між клієнтами з продажами в цьому місяці; зарплата менеджера №2 повністю лягає на його клієнта. Сума чистого прибутку клієнтів дорівнює чистому прибутку напряму.</p>'},
 cli(){const c=D.clients;return table(th('Клієнт')+th('Джерело')+th('Продажі','num')+th('Матеріали','num')+th('Пошиття','num')+th('Прибуток до зарплат','num')+th('Частка зарплат','num')+th('Чистий прибуток','num')+th('Замовлень','num')+D.months.map(m=>th(m.slice(5)+'.'+m.slice(2,4),'num')).join(''),
   c.map(r=>'<tr><td class="name">'+esc(r.client)+'</td><td>'+esc(r.src)+'</td>'+td(r.sales)+td(r.mat,est().trim())+td(r.sew)+td(r.profit)+td(r.pay)+td(r.net)+'<td class="num">'+r.orders+'</td>'+D.months.map(m=>'<td class="num">'+(r.months[m]?n0(r.months[m]):'')+'</td>').join('')+'</tr>'),
   '<tr class="tot"><td>Разом</td><td></td>'+td(sum(c,'sales'))+td(sum(c,'mat'))+td(sum(c,'sew'))+td(sum(c,'profit'))+td(sum(c,'pay'))+td(sum(c,'net'))+'<td class="num">'+sum(c,'orders')+'</td>'+D.months.map(m=>td(sum(D.monthly.filter(x=>x.month===m),'sales'))).join('')+'</tr>')},
 cm(){const c=D.client_months;return table(th('Клієнт')+th('Місяць')+th('Джерело')+th('Продаж за місяць','num')+th('Матеріали','num')+th('Пошиття','num')+th('Прибуток до зарплат','num')+th('Частка зарплат','num')+th('Чистий прибуток','num')+th('Замовлень','num'),
   c.map(r=>'<tr><td class="name">'+esc(r.client)+'</td><td>'+r.month+'</td><td>'+esc(r.src)+'</td>'+td(r.sales)+td(r.mat,est().trim())+td(r.sew)+td(r.profit)+td(r.pay)+td(r.net)+'<td class="num">'+r.orders+'</td></tr>'),'<tr class="tot"><td>Разом</td><td></td><td></td>'+td(sum(c,'sales'))+td(sum(c,'mat'))+td(sum(c,'sew'))+td(sum(c,'profit'))+td(sum(c,'pay'))+td(sum(c,'net'))+'<td></td></tr>')+(sum(D.clients,'pay')-sum(c,'pay')>1?'<p class="how">У таблиці немає місяців, коли клієнт менеджера №2 нічого не купив. Витрати на нього за ці місяці — '+n0(sum(D.clients,'pay')-sum(c,'pay'))+' грн — враховано у вкладках «Клієнти» та «Клієнт менеджера №2».</p>':'')},
 debt(){const u=D.unpaid,p=D.prepaid,ST={canceled:'Скасовано',completed:'Виконано',did_not_arrange_price:'Не влаштувала ціна'},st=v=>esc(ST[v]||v);return '<h2>Відвантажено, але не оплачено</h2>'+table(th('Клієнт')+th('Джерело')+th('Замовлення')+th('Дата відвантаження')+th('Днів без оплати','num')+th('Відвантажено, грн','num')+th('Оплачено, грн','num')+th('Заморожено, грн','num')+th('Статус у CRM')+th('Примітка'),
   u.map(r=>'<tr'+(r.flag?' class="flag"':'')+'><td class="name">'+esc(r.client)+'</td><td>'+esc(r.src)+'</td><td>№ '+r.order+'</td><td>'+r.date+'</td><td class="num">'+(r.days??'')+'</td>'+td(r.shipped)+td(r.paid)+td(r.debt)+'<td>'+st(r.crm)+'</td><td>'+(r.flag?'Рахунок скасовано в CRM, а реалізація в БІмп не знята — виправити в обліку':'')+'</td></tr>'),
   '<tr class="tot"><td>Разом</td><td></td><td></td><td></td><td></td>'+td(sum(u,'shipped'))+td(sum(u,'paid'))+td(sum(u,'debt'))+'<td></td><td></td></tr>')
  +'<p class="how">Оплати беруться з БІмп за кожним замовленням окремо. Якщо клієнт заплатив одним платежем за кілька рахунків і оплату рознесено на інше замовлення, рахунок потрапить сюди, хоча боргу немає — такі рядки варто звірити.</p><h2>Оплачено без документа реалізації</h2>'+(p.length?table(th('Клієнт')+th('Джерело')+th('Замовлення')+th('Дата')+th('Сума, грн','num')+th('Оплачено, грн','num')+th('Статус у CRM'),p.map(r=>'<tr><td class="name">'+esc(r.client)+'</td><td>'+esc(r.src)+'</td><td>№ '+r.order+'</td><td>'+r.date+'</td>'+td(r.sum)+td(r.paid)+'<td>'+st(r.crm)+'</td></tr>')):'<p class="how">Таких замовлень немає.</p>')},
 own(){const o=D.own;if(!D.costs.m2_client)return '<p class="how">Клієнта менеджера №2 не вказано — додайте його назву на вкладці «Собівартість».</p>';return '<p class="how">Клієнт менеджера №2: «'+esc(D.costs.m2_client)+'» (пошук за назвою). У витрати входить його зарплата з '+D.costs.m2_from+' і рівна частка зарплати менеджера №1: зарплата місяця, поділена на кількість клієнтів із продажами в цьому місяці.</p>'
  +table(th('Місяць')+th('Продажі клієнту','num')+th('Матеріали','num')+th('Пошиття','num')+th('ЗП менеджера №2','num')+th('Частка ЗП №1','num')+th('На скільки клієнтів ділиться ЗП №1','num')+th('Результат клієнта після зарплат','num'),
   o.map(r=>'<tr><td>'+r.month+'</td>'+td(r.sales)+td(r.mat,est().trim())+td(r.sew)+td(r.pay2)+td(r.share)+'<td class="num">'+r.n+'</td>'+td(r.profit)+'</tr>'),
   '<tr class="tot"><td>Разом</td>'+td(sum(o,'sales'))+td(sum(o,'mat'))+td(sum(o,'sew'))+td(sum(o,'pay2'))+td(sum(o,'share'))+'<td></td>'+td(sum(o,'profit'))+'</tr>')},
 cons(){const c=D.consign;if(!c)return '<p class="how">У знімку немає даних про передачі партнерам. Зберіть знімок заново (consign.py).</p>';const r=c.rows,g=sum(r,'given'),b=sum(r,'back'),sr=sum(r,'sold_retail'),sd=sum(r,'sold'),pos=sum(r.filter(x=>x.left>0),'left'),ws=sum(r,'wh_sum'),pe=c.pending||{};
  const share=x=>{const d=x.given-x.back;if(d<=0)return '—';const v=x.sold_retail/d;return v>1?'понад 100%':Math.round(v*100)+'%'};
  return '<p class="how">У CRM є два джерела. <b>«ПАРТНЕРИ»</b> — товар, переданий партнерам під реалізацію, і повернення від них: це не продаж. <b>«ПАРТНЕРИ продажі»</b> — те, що партнери продали (або викупили) й оплатили. У продажі й прибуток цього звіту входить тільки друге. Тут зведено обидва за '+esc(c.period||'')+'. Усі суми, крім останньої колонки продажів, — за цінами каталогу до знижки партнера: документи оформлені з різними знижками, тож інакше їх не порівняти.</p>'
  +'<div class="kp"><div><span>Передано партнерам, за каталогом</span><b>'+n0(g)+'</b></div><div><span>Повернули</span><b>'+n0(b)+'</b></div><div><span>Продали й оплатили, за каталогом</span><b>'+n0(sr)+'</b></div><div><span>Ті самі продажі після знижок партнерів</span><b>'+n0(sd)+'</b></div><div><span>Лишилось у партнерів — сума додатних різниць</span><b>'+n0(pos)+'</b></div><div><span>Зараз на складах партнерів за БІмп, роздріб</span><b>'+n0(ws)+'</b></div></div>'
  +table(th('Партнер')+th('Передано','num')+th('Передач','num')+th('Повернули','num')+th('Продали, за каталогом','num')+th('Продано з того, що лишилось у партнера','num')+th('Різниця','num')+th('Остання передача')+th('На складі за БІмп, шт','num')+th('На складі, роздріб','num')+th('Продали, після знижки','num'),
   r.map(x=>'<tr><td class="name">'+esc(x.client)+'</td>'+td(x.given)+'<td class="num">'+x.given_n+'</td>'+td(x.back)+td(x.sold_retail)+'<td class="num">'+share(x)+'</td>'+td(x.left)+'<td>'+esc(x.last)+'</td>'+td(x.wh_qty)+td(x.wh_sum)+td(x.sold)+'</tr>'),
   '<tr class="tot"><td>Разом</td>'+td(g)+'<td class="num">'+sum(r,'given_n')+'</td>'+td(b)+td(sr)+'<td></td>'+td(g-b-sr)+'<td></td>'+td(sum(r,'wh_qty'))+td(ws)+td(sd)+'</tr>')
  +'<p class="how"><b>Як читати.</b> «Різниця» = передано − повернули − продали; це орієнтир, а не точний залишок. Від’ємна різниця й «понад 100%» означають, що партнер продавав товар, переданий до 2025 року (ті передачі сюди не завантажено), або викуповує товар одразу, без передачі під реалізацію. Фактичний залишок — у колонках складу БІмп (роздрібні ціни сайту, без наборів); у частини партнерів складу в БІмп немає. Повернення визначено за коментарем менеджера й статусом документа. Дві «накладні на звірку» (2025) пораховано як передачі.</p>'
  +(c.excluded.length?'<h2>Документи джерела «ПАРТНЕРИ», які не є передачею під реалізацію</h2>'+table(th('Що це')+th('Документів','num')+th('Сума за каталогом, грн','num'),c.excluded.map(e=>'<tr><td class="name">'+esc(e.reason)+'</td><td class="num">'+e.n+'</td>'+td(e.sum)+'</tr>'))+'<p class="how">Їх не враховано ні в «передано», ні в «повернули».'+(pe.n?' Ще '+pe.n+' передач на '+n0(pe.sum)+' грн зібрано, але не відправлено (статуси «ЗІБРАТИ В2В», «ВСЕ Є!») — теж не враховано.':'')
   +(c.direct>0.5?' Продажі клієнтам джерела «ПАРТНЕРИ продажі», яким у цей період нічого не передавали: '+n0(c.direct)+' грн.':'')
   +(c.wrong.length?' Продаж, записаний у джерело передач і тому не врахований у звіті: '+c.wrong.map(w=>'№ '+w.order+' — '+esc(w.client)+', '+n0(w.sum)+' грн').join('; ')+'.':'')+'</p>':'')},
 stock(){const s=D.stock.filter(w=>w.qty||w.sets||w.other),q=sum(s,'qty'),v=sum(s,'sum');return '<div class="kp"><div><span>Товару, шт</span><b>'+n0(q)+'</b></div><div><span>За цінами сайту, грн</span><b>'+n0(v)+'</b></div><div><span>Зі знижкою 30%</span><b>'+n0(v*.7)+'</b></div><div><span>Зі знижкою 40%</span><b>'+n0(v*.6)+'</b></div><div><span>Зі знижкою 50%</span><b>'+n0(v*.5)+'</b></div></div>'
  +table(th('Склад')+th('Товару, шт','num')+th('За цінами сайту, грн','num')+th('Зі знижкою 30%','num')+th('Зі знижкою 40%','num')+th('Зі знижкою 50%','num')+th('Набори (комплекти), шт','num')+th('Набори за складом, грн — довідково, не додається','num')+th('Без ціни на сайті, шт або м','num'),
   s.map(w=>'<tr><td class="name">'+esc(w.name)+'</td>'+td(w.qty)+td(w.sum)+td(w.sum*.7)+td(w.sum*.6)+td(w.sum*.5)+td(w.sets)+td(w.sets_val||0)+td(w.other)+'</tr>'),
   '<tr class="tot"><td>Разом</td>'+td(q)+td(v)+td(v*.7)+td(v*.6)+td(v*.5)+td(sum(s,'sets'))+td(sum(s.map(w=>({v:w.sets_val||0})),'v'))+td(sum(s,'other'))+'</tr>')
  +'<p class="how">'+(D.stock_at?'Залишки складів — БІмп станом на '+esc(D.stock_at)+'. ':'')+'Це оцінка за роздрібними цінами сайту, не собівартість. <b>Набори</b> оцінено за складом (твіллі + резинка, твіллі + хустка чи паше, маска + резинка) за цінами сайту, але в суму складу їх не додано й додавати не можна: у БІмп набір — це комплект, а не окремий товар на полиці. Його кількість рахується з наявних складових на тому ж складі, і одна твіллі входить одразу в кілька наборів (з резинкою, з паше, з хусткою 65 і 88)'+(D.sets_real?': за '+n0(sum(s,'sets'))+' наборами стоїть '+n0(D.sets_real)+' твіллі й масок':'')+'. Ці твіллі, маски й резинки вже пораховані поштучно. У частини наборів другої складової (хустки) на складі немає, тож оцінка наборів — це стеля того, що можна було б зібрати, а не вартість наявного товару. «Без ціни на сайті» — пакування, коробки, тканина, чохли, штучний шовк тощо: у суму не входять.</p>'},
 cost(){const c=D.costs;return '<p class="how">Від цих чисел рахується весь звіт. <b>Матеріали</b> — собівартість одиниці без пошиття: '+(c.estimate?'зараз це оцінка на око.':'середня собівартість виду за БІмп (за залишками на дату знімка). Оцінками лишаються: хустка 75 зі штучного шовку (собівартості в БІмп і ставки пошиття немає) та відсоток для кілець, пакування й дизайну.')+' <b>Пошиття</b> — ставки за одиницю. Після «Зберегти» всі таблиці перераховуються.</p>'
  +'<div class="grid"><div class="box"><h3>Собівартість одиниці, грн</h3><div class="f"><span class="h">Вид товару</span><span class="h" style="text-align:right">Матеріали</span><span class="h" style="text-align:right">Пошиття</span>'
  +D.kinds.map(k=>'<span>'+esc(k)+' <span class="n">· продано '+n0(D.sold[k]||0)+' шт</span></span><input class="v" inputmode="decimal" data-p="material" data-k="'+esc(k)+'" value="'+c.material[k]+'"><input class="v" inputmode="decimal" data-p="sewing" data-k="'+esc(k)+'" value="'+c.sewing[k]+'">').join('')+'</div></div>'
  +'<div class="box"><h3>Інше й зарплати</h3><div class="f2"><span>Кільця, коробки, пакування, дизайн: собівартість, % від ціни продажу</span><input class="v" inputmode="decimal" data-s="other_pct" value="'+c.other_pct+'">'
  +'<span>Менеджер №1: ставка на місяць, грн</span><input class="v" inputmode="decimal" data-s="m1_base" value="'+c.m1_base+'"><span>Менеджер №1: % від продажів місяця</span><input class="v" inputmode="decimal" data-s="m1_pct" value="'+c.m1_pct+'">'
  +'<span>Менеджер №2: зарплата на місяць, грн</span><input class="v" inputmode="decimal" data-s="m2_pay" value="'+c.m2_pay+'"><span>Менеджер №2: працює з місяця (РРРР-ММ)</span><input class="v" data-s="m2_from" value="'+esc(c.m2_from)+'"><span>Менеджер №2: його клієнт (частина назви)</span><input class="v" style="text-align:left" data-s="m2_client" value="'+esc(c.m2_client)+'"></div>'
  +'<label style="display:flex;gap:8px;align-items:center;margin-top:14px;font-size:14px"><input type="checkbox" id="estim"'+(c.estimate?' checked':'')+'> Матеріали — це оцінка (показувати попередження у звіті)</label>'
  +'<div class="bar"><button class="go" id="save">Зберегти й перерахувати</button><button class="ghost" id="reset">Повернути початкові</button><span class="msg" id="msg"></span></div>'
  +(c.saved_at?'<p class="hid" style="margin:10px 0 0">Останнє збереження: '+esc(c.saved_at)+'</p>':'')+'</div></div>'}};
function draw(){$('tabs').innerHTML=TABS.map(([k,l])=>'<button data-t="'+k+'"'+(k===TAB?' class="on"':'')+'>'+l+'</button>').join('');
 if(!D||D.empty){$('view').innerHTML='<div class="card"><div class="empty">Даних ще немає. Натисніть «Оновити дані (файл знімка)» і виберіть файл знімка.</div></div>';$('warn').hidden=true;return}
 $('at').textContent='Дані станом на '+(D.at||'—')+(D.uploaded_at?' · завантажено '+D.uploaded_at:'');
 $('warn').hidden=!D.costs.estimate;$('warn').innerHTML='<b>Собівартість матеріалів — оцінка на око.</b> Прибуток у таблицях приблизний. Числа правляться на вкладці «Собівартість».';
 $('view').innerHTML=V[TAB]()}
async function load(){const r=await api('/api/b2b',{cache:'no-store'});D=await r.json();draw()}
$('tabs').onclick=e=>{const t=e.target.dataset.t;if(t){TAB=t;draw()}};
$('view').addEventListener('click',e=>{const b=e.target.closest('[data-dir]');if(!b||!D||!D.dirs)return;const d=b.dataset.dir;if(d==='*')SEL=new Set(D.dirs.map(x=>x.src));else if(d==='b2b')SEL=new Set(D.dirs.filter(x=>x.b2b).map(x=>x.src));else SEL.has(d)?SEL.delete(d):SEL.add(d);draw()});
$('view').onclick=async e=>{if(e.target.id!=='save'&&e.target.id!=='reset')return;const body=e.target.id==='reset'?{reset:true}:{material:{},sewing:{},estimate:$('estim').checked};
 if(e.target.id==='reset'&&!confirm('Повернути початкові числа собівартості й зарплат?'))return;
 if(!body.reset){document.querySelectorAll('input[data-p]').forEach(i=>body[i.dataset.p][i.dataset.k]=i.value.replace(',','.').trim());document.querySelectorAll('input[data-s]').forEach(i=>body[i.dataset.s]=i.dataset.s==='m2_client'?i.value.trim():i.value.replace(',','.').trim())}
 e.target.disabled=true;const r=await api('/api/b2b/costs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const d=await r.json();
 if(!d.ok){e.target.disabled=false;$('msg').textContent=d.error||'Помилка';$('msg').className='msg bad';return}D=d;draw();const m=$('msg');if(m){m.textContent='Збережено, звіт перераховано.';m.className='msg ok'}};
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;const r=await api('/api/b2b/snapshot',{method:'POST',headers:{'Content-Type':'application/json'},body:await f.text()});const d=await r.json();e.target.value='';if(!d.ok){alert(d.error||'Помилка');return}D=d;draw()};
$('csv').onclick=()=>{if(!D||D.empty)return;const ts=[...document.querySelectorAll('#view table')];if(!ts.length)return;const rows=ts.flatMap((t,i)=>(i?['']:[]).concat([...t.rows].map(r=>[...r.cells].map(c=>'"'+c.textContent.replace(/ | /g,'').replace(/"/g,'""')+'"').join(';'))));
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['﻿'+rows.join('\r\n')],{type:'text/csv'}));a.download='obiimy-b2b-'+TAB+'.csv';a.click()};
load();
</script></main></body></html>"""

if __name__ == "__main__":
    r = report()
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in r.items() if k not in ("costs", "sold", "months")}, ensure_ascii=False)[:600])
