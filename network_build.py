"""企業のつながり（国内）ページ network.html の生成。
  render_network(outdir) -> 描画した動きの件数
  入力: moves.json / world_cos.json（grp=企業グループ）/ stocks.json / co_alias.json（{"別名":"正式名"}）
  名寄せ: co_alias.json で表記ゆれを統一。重複除去: 同じ組み合わせ・同じ種類の動きが3日以内に重なれば新しい方を残す。
  build_digest.py から毎回呼ばれる（ストアは変更しない＝表示時の処理）。
"""
import json, os, datetime

GROUPS = [
    ("semi", "半導体・電子", ["半導体", "電子部品", "電子機器", "精密", "データセンター", "光学", "ディスプレー", "有機EL"]),
    ("it", "IT・AI・通信", ["IT", "AI", "通信", "クラウド", "ネット", "EC", "HR", "リーガルテック", "施設管理"]),
    ("elec", "電機・機械", ["電機", "機械", "重電", "ロボット", "建機", "農機", "空調", "楽器", "装置", "化工機", "メーカー", "建材", "金属加工", "養殖設備"]),
    ("heavy", "重工・防衛・宇宙", ["重工", "宇宙", "防衛", "造船", "原子力"]),
    ("auto", "自動車・運輸", ["自動車", "商用車", "配車", "EV", "カーケア", "モビリティ", "航空", "鉄道", "物流", "海運"]),
    ("ene", "エネルギー・素材", ["電力", "ガス", "石油", "化学", "素材", "鉄鋼", "資源", "非鉄", "エネルギー", "鉱", "タングステン", "燃料電池", "製紙", "プラント"]),
    ("trade", "商社", ["商社"]),
    ("fin", "金融・投資", ["銀行", "保険", "証券", "金融", "投資", "ファンド", "PE", "資産運用", "取引所", "リース", "決済", "運用会社", "VC", "損保", "M&A仲介", "地銀"]),
    ("re", "不動産・建設", ["不動産", "建設", "住宅", "REIT", "郵政"]),
    ("cons", "小売・食品・消費", ["家電量販", "小売", "食品", "外食", "アパレル", "たばこ", "飲料", "化粧品", "玩具", "ベビー", "日用品", "百貨店", "コンビニ", "呉服", "眼鏡", "美容"]),
    ("med", "医薬・ヘルスケア", ["医薬", "医療", "製薬", "バイオ", "ヘルスケア", "介護"]),
    ("ent", "エンタメ・メディア", ["エンタメ", "メディア", "放送", "ゲーム", "アニメ", "映像", "IP流通", "アミューズメント"]),
    ("etc", "教育・その他", ["大学", "教育"]),
]
PRIORITY = ["投資ファンド", "家電量販", "エンタメ", "鉄道", "郵政"]


def group_of(ind):
    ind = ind or ""
    for p in PRIORITY:
        if p in ind:
            for g in GROUPS:
                if p in g[2]:
                    return g[0]
    for g in GROUPS:
        if any(k in ind for k in g[2]):
            return g[0]
    return "etc"



def _load(outdir, n, default):
    p = os.path.join(outdir, n)
    if not os.path.exists(p): return default
    with open(p, encoding="utf-8") as f: return json.load(f)


def _collect(outdir):
    M = _load(outdir, "moves.json", [])
    C = _load(outdir, "world_cos.json", {})
    S = _load(outdir, "stocks.json", {"px": {}})
    A = _load(outdir, "co_alias.json", {})
    canon = lambda n: A.get(n, n)
    # 名寄せ＋日本企業が関わる動き
    rows = []
    for m in M:
        if "jp" not in m.get("path", []): continue
        if not (m.get("a_co", True) and m.get("b_co", True)): continue
        a, b = canon(m["a"]), canon(m["b"])
        if a == b: continue
        rows.append(dict(m, a=a, b=b))
    # 重複除去（3日以内・同じ組・同じ種類 → 新しい方）
    rows.sort(key=lambda x: x.get("date", ""), reverse=True)
    kept, last = [], {}
    for m in rows:
        key = (tuple(sorted((m["a"], m["b"]))), m["k"])
        d = datetime.date.fromisoformat(m["date"])
        if key in last and (last[key] - d).days <= 3: continue
        last[key] = d; kept.append(m)
    def meta(n):
        x = C.get(n) or next((C[k] for k, v in A.items() if v == n and k in C), {})
        return x
    nodes, links = {}, []
    for m in kept:
        path = m.get("path") or ["?"]
        for n, guess in ((m["a"], path[0]), (m["b"], path[-1])):
            if n in nodes: continue
            x = meta(n); code = x.get("code", "—")
            px = sorted(S.get("px", {}).get(code, {}).items())[-40:] if code in S.get("px", {}) else None
            nodes[n] = {"id": n, "c": x.get("c") or guess, "ind": x.get("ind", ""), "g": group_of(x.get("ind")),
                        "code": code, "lens": x.get("lens", ""), "px": px, "grp": x.get("grp", "")}
        links.append({"a": m["a"], "b": m["b"], "k": m["k"], "t": m["t"], "amt": m.get("amt", "—"), "d": m["date"], "s": m.get("s")})
    return nodes, links, S


def link_index(outdir):
    """他ページからのリンク用: {"names":set(企業名), "codes":{コード:企業名}, "alias":{別名:正式名}}"""
    try:
        nodes, links, _ = _collect(outdir)
    except Exception:
        return {"names": set(), "codes": {}, "alias": {}}
    codes = {}
    for n in nodes.values():
        c = n.get("code") or "—"
        if c != "—" and n["c"] == "jp" or (c != "—" and c.isalpha()):
            codes.setdefault(c, n["id"])
    return {"names": set(nodes), "codes": codes, "alias": _load(outdir, "co_alias.json", {})}


def link_for(idx, name, code=None):
    """企業名（またはコード）が network.html にあれば、その企業を中心に開くURLを返す。無ければ None。"""
    if not idx: return None
    from urllib.parse import quote
    n = idx["alias"].get(name, name)
    if n not in idx["names"]:
        n = idx["codes"].get(code or "")
    return "./network.html#c=" + quote(n) if n else None


def render_network(outdir):
    nodes, links, S = _collect(outdir)
    if not links: return 0
    deg = {}
    for l in links:
        for e in (l["a"], l["b"]): deg[e] = deg.get(e, 0) + 1
    for k in nodes: nodes[k]["deg"] = deg.get(k, 0)
    # 最初に開く企業：直近7日で相手の多い日本企業
    asof = max(l["d"] for l in links)
    ad = datetime.date.fromisoformat(asof)
    rec = {}
    for l in links:
        if (ad - datetime.date.fromisoformat(l["d"])).days < 7:
            for x in (l["a"], l["b"]):
                if nodes[x]["c"] == "jp": rec[x] = rec.get(x, 0) + 1
    start = max(rec, key=lambda k: (rec[k], deg[k])) if rec else max((n for n in nodes if nodes[n]["c"] == "jp"), key=lambda k: deg[k])
    stk = [c for c, v in S.get("names", {}).items() if c in S.get("px", {}) or v.get("mkt") == "us"]
    # 企業分析ライブラリ（companies.json）の要約：名前→[時価総額,PER,PBR,ROE,今後の期待]
    A = _load(outdir, "co_alias.json", {})
    lib = {}
    for r in _load(outdir, "companies.json", []):
        nm = A.get(r.get("name", ""), r.get("name", ""))
        key = nm if nm in nodes else next((n for n in nodes if r.get("code") not in (None, "", "—") and nodes[n].get("code") == r.get("code")), None)
        if key:
            lib[key] = [r.get("name", ""), r.get("cap", "—"), r.get("per", "—"), r.get("pbr", "—"), r.get("roe", "—"), (r.get("outlook") or "")[:160]]
    data = {"groups": [[g[0], g[1]] for g in GROUPS], "nodes": list(nodes.values()), "links": links, "asof": asof, "start": start, "stk": stk, "lib": lib}
    first = min(l["d"] for l in links)
    html = (TPL.replace("__DATA__", json.dumps(data, ensure_ascii=False))
            .replace("__RANGE__", first[5:].replace("-", "/") + "〜" + asof[5:].replace("-", "/"))
            .replace("__NM__", str(len(links))).replace("__UPD__", asof))
    with open(os.path.join(outdir, "network.html"), "w", encoding="utf-8") as f: f.write(html)
    return len(links)


TPL = r'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>企業のつながり（国内）</title>
<style>
:root{--ink:#1f2937;--sub:#6b7280;--line:#e5e7eb;--bg:#f8fafc}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;color:var(--ink);background:var(--bg)}
header{padding:18px 24px 10px;border-bottom:1px solid var(--line);background:#fff}
h1{font-size:20px;margin:0 0 4px}.lead{color:var(--sub);font-size:13px;margin:0}
.proto{display:inline-block;font-size:11px;background:#fef3c7;color:#92400e;border-radius:4px;padding:1px 6px;margin-left:8px;vertical-align:2px}
.bar{display:flex;flex-wrap:wrap;gap:14px;align-items:center;padding:10px 24px;background:#fff;border-bottom:1px solid var(--line);font-size:13px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:8px;overflow:hidden}.seg button{border:0;background:#fff;padding:5px 11px;font-size:12.5px;cursor:pointer}
.seg button.on{background:#1f2937;color:#fff}
input[type=search]{border:1px solid var(--line);border-radius:8px;padding:5px 10px;font-size:13px;width:200px}
.stats{margin-left:auto;color:var(--sub);font-size:12px}
.wrap{padding:16px 24px;display:grid;gap:16px}
.row1{display:grid;grid-template-columns:minmax(0,1fr) 380px;gap:16px}
.row2{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:16px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.ct{font-size:14px;font-weight:700;margin:0 0 2px}.cs{font-size:12px;color:var(--sub);margin:0 0 10px}
#ego{width:100%;height:auto;display:block}
.pn{font-size:18px;font-weight:700;margin:0}.pm{color:var(--sub);font-size:12px;margin:3px 0 8px}
.lens{font-size:13px;background:#f1f5f9;border-radius:8px;padding:8px 10px;margin:8px 0 10px}
.sec{font-size:12px;font-weight:700;color:var(--sub);margin:12px 0 6px}
.mv{border-left:3px solid #ccc;padding:3px 0 5px 9px;margin:0 0 8px;font-size:13px;line-height:1.5}
.mv .h{font-size:12px;color:var(--sub)}.co{cursor:pointer;font-weight:700}.co:hover{text-decoration:underline}
.badge{display:inline-block;font-size:11px;color:#fff;border-radius:4px;padding:0 5px;margin-right:4px}
table.mx{border-collapse:separate;border-spacing:2px;font-size:11.5px}
.mx th{font-weight:600;color:#475569;padding:2px 4px;white-space:nowrap}
.mx th.v{writing-mode:vertical-rl;text-orientation:upright;height:110px;vertical-align:bottom;letter-spacing:-1px}
.mx td{width:34px;height:26px;text-align:center;border-radius:4px;cursor:pointer;color:#0f172a}
.mx td.z{cursor:default;color:transparent}.mx td.sel{outline:2px solid #111}
.rk{display:grid;grid-template-columns:22px 1fr auto;gap:4px 8px;font-size:13px;align-items:center}
.rk .n{color:var(--sub);text-align:right}.bar2{height:6px;border-radius:3px;background:#334155;display:inline-block;vertical-align:middle;margin-right:6px}
.cell-list{margin-top:10px;max-height:260px;overflow:auto}
.legend{display:flex;gap:12px;flex-wrap:wrap;font-size:12px;color:var(--sub);margin-top:6px}
.legend i{display:inline-block;width:14px;height:3px;vertical-align:middle;margin-right:4px}
.spark{width:100%;height:70px}
.note{font-size:12px;color:var(--sub);padding:0 24px 24px;line-height:1.7}
svg text{font-family:inherit}
@media(max-width:980px){.row1,.row2{grid-template-columns:1fr}}
</style></head><body>
<header><div style="font-size:12px;margin-bottom:6px"><a href="./index.html">← ダッシュボード</a>　<a href="./world.html">🌐 世界の流れ</a>　<a href="./stocks.html">📈 株価×ニュース</a></div><h1>🏢 企業のつながり（国内）</h1>
<p class="lead">1社を選んで、その会社を中心に「直接の相手」と「相手の相手」を広げて見るページです。下の表で、どの業界とどの業界が結びついているかを見て、気になるマスから企業へ入れます。</p></header>
<div class="bar">
 <span>期間</span><div class="seg" id="per"><button data-v="7">7日</button><button data-v="30">30日</button><button data-v="999" class="on">全期間</button></div>
 <span>相手</span><div class="seg" id="scope"><button data-v="all" class="on">海外も含む</button><button data-v="dom">国内どうしのみ</button></div>
 <input type="search" id="q" placeholder="企業名で探す（例：キオクシア）" list="names"><datalist id="names"></datalist>
 <span class="stats" id="stats"></span>
</div>
<div class="wrap">
 <div class="row1">
  <div class="card"><p class="ct" id="egot"></p><p class="cs">中央＝選んだ企業、内側＝直接の相手、外側＝相手の相手。点をクリックするとその企業を中心に切り替わります。</p>
   <svg id="ego" viewBox="-520 -330 1040 660"></svg><div class="legend" id="lg"></div></div>
  <div class="card" id="panel"></div>
 </div>
 <div class="row2">
  <div class="card"><p class="ct">業界 × 業界：どこがつながっているか</p><p class="cs">行＝日本企業の業界、列＝相手の業界（海外は右端にまとめて表示）。数字＝動きの件数。マスをクリックすると中身が出ます。</p>
   <div id="mx"></div><div class="cell-list" id="cl"></div></div>
  <div class="card"><p class="ct">つながりの多い日本企業</p><p class="cs">期間内に動きのあった相手の数。クリックで上の図の中心に。</p><div class="rk" id="rk"></div></div>
 </div>
</div>
<div class="note">データ：moves.json（__RANGE__、日本企業が関わる動き __NM__件）。業界は world_cos.json の業種を13分類に寄せたもの。企業名は co_alias.json で名寄せし、同じ組み合わせ・同じ種類の動きが3日以内に重なるものは新しい方だけを残しています。企業グループは world_cos.json の grp。更新：__UPD__</div>
<script>
const D=__DATA__;
const KIND={inv:["出資・買収","#2563eb"],ally:["提携","#16a34a"],ord:["受注","#ea580c"],fund:["資金調達","#7c3aed"],exp:["進出・増産","#0891b2"],conf:["対立・拒否","#dc2626"]};
const GCOL=["#7c3aed","#4f46e5","#0369a1","#0f766e","#0891b2","#ea580c","#a16207","#2563eb","#92400e","#16a34a","#db2777","#c026d3","#64748b"];
const GN={};D.groups.forEach(([k,n],i)=>GN[k]={n,i});
const byId={};D.nodes.forEach(n=>byId[n.id]=n);
const H0=(()=>{try{const m=location.hash.match(/^#c=(.+)$/);return m?decodeURIComponent(m[1]):null}catch(e){return null}})();
const st={per:999,scope:"all",sel:(H0&&D.nodes.some(n=>n.id==H0))?H0:D.start,cell:null};
const STK=new Set(D.stk||[]);
const asof=new Date(D.asof),days=d=>(asof-new Date(d))/864e5;
const $=s=>document.querySelector(s);const NS="http://www.w3.org/2000/svg";
const el=(t,a,p)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);p.appendChild(e);return e};
const co=id=>`<span class="co" data-id="${id}">${id}</span>`;
function L(){return D.links.filter(l=>days(l.d)<st.per&&(st.scope=="all"||(byId[l.a].c=="jp"&&byId[l.b].c=="jp")))}
function nbr(id,ls){const m=new Map();ls.forEach(l=>{if(l.a==id)(m.get(l.b)||m.set(l.b,[]).get(l.b)).push(l);if(l.b==id)(m.get(l.a)||m.set(l.a,[]).get(l.a)).push(l)});return m}
const short=s=>s.length>12?s.slice(0,11)+"…":s;
function ego(){
 const svg=$("#ego");svg.innerHTML="";const ls=L();const id=st.sel;const n=byId[id];
 $("#egot").textContent=`${id} を中心に見る`;
 const nb=nbr(id,ls);const first=[...nb.keys()];
 // sort first ring by group so same industry sits together
 first.sort((a,b)=>GN[byId[a].g].i-GN[byId[b].g].i);
 const R1=175,R2=295;const pos={};pos[id]=[0,0];
 const second=[];const seen=new Set([id,...first]);
 first.forEach((f,i)=>{const ang=-Math.PI/2+2*Math.PI*i/Math.max(first.length,1);pos[f]=[Math.cos(ang)*R1*1.45,Math.sin(ang)*R1];
  const kids=[...nbr(f,ls).keys()].filter(k=>!seen.has(k));kids.forEach(k=>seen.add(k));
  kids.forEach((k,j)=>{const spread=Math.min(0.5,2.4/Math.max(first.length,1));const a2=ang+(kids.length>1?(j/(kids.length-1)-.5)*spread:0);
   pos[k]=[Math.cos(a2)*R2*1.55,Math.sin(a2)*R2*.98];second.push([f,k,nbr(f,ls).get(k)])})});
 const line=(a,b,ls2,w,op)=>{ls2.forEach((l,i)=>{const [x1,y1]=pos[a],[x2,y2]=pos[b];const off=(i-(ls2.length-1)/2)*6;
  const dx=x2-x1,dy=y2-y1,len=Math.hypot(dx,dy)||1,ox=-dy/len*off,oy=dx/len*off;
  const p=el("line",{x1:x1+ox,y1:y1+oy,x2:x2+ox,y2:y2+oy,stroke:KIND[l.k][1],"stroke-width":w,opacity:op},svg);
  const t=document.createElementNS(NS,"title");t.textContent=`${l.d.slice(5)} ${KIND[l.k][0]}：${l.a}→${l.b}\n${l.t}`;p.appendChild(t)})};
 second.forEach(([f,k,ls2])=>line(f,k,ls2,1.6,.55));
 first.forEach(f=>line(id,f,nb.get(f),2.6,.9));
 const node=(k,lv)=>{const nn=byId[k];const [x,y]=pos[k];const jp=nn.c=="jp";
  const col=jp?GCOL[GN[nn.g].i]:"#94a3b8";const r=lv==0?16:lv==1?9:6;
  const g=el("g",{style:"cursor:pointer"},svg);g.onclick=()=>select(k);
  el("circle",{cx:x,cy:y,r,fill:lv==0?"#111827":col,stroke:"#fff","stroke-width":2},g);
  const right=x>=0;const tx=lv==0?0:x+(right?r+5:-r-5),ty=lv==0?y+34:y;
  const t=el("text",{x:tx,y:ty,"font-size":lv==0?17:lv==1?13.5:11.5,"font-weight":lv<2?700:400,fill:lv==2?"#475569":"#111827","text-anchor":lv==0?"middle":(right?"start":"end"),"dominant-baseline":"middle",stroke:"#fff","stroke-width":4,"paint-order":"stroke"},g);
  t.textContent=(lv==0?k:short(k))+(jp?"":"（"+nn.c.toUpperCase()+"）")};
 second.forEach(([f,k])=>node(k,2));first.forEach(f=>node(f,1));node(id,0);
 if(!first.length){el("text",{x:0,y:80,"text-anchor":"middle","font-size":14,fill:"#6b7280"},svg).textContent="この期間・条件では動きがありません"}
 const used=new Set(ls.map(l=>l.k));$("#lg").innerHTML=Object.entries(KIND).filter(([k])=>used.has(k)).map(([k,[n,c]])=>`<span><i style="background:${c}"></i>${n}</span>`).join("")+`<span>灰色の点＝海外企業</span>`;
}
function spark(n,dates){if(!n.px||n.px.length<3)return"";const P=n.px.map(p=>p[1]),mn=Math.min(...P),mx=Math.max(...P),W=340,H=60;
 const X=i=>i/(P.length-1)*W,Y=v=>H-4-(v-mn)/((mx-mn)||1)*(H-10);
 let s=`<svg class="spark" viewBox="0 -2 ${W} ${H+14}"><path d="${P.map((v,i)=>(i?"L":"M")+X(i)+","+Y(v)).join("")}" stroke="#334155" fill="none" stroke-width="1.6"/>`;
 n.px.forEach((p,i)=>{if(dates.has(p[0]))s+=`<circle cx="${X(i)}" cy="${Y(p[1])}" r="4" fill="#f59e0b" stroke="#fff"/>`});
 return s+`<text x="0" y="${H+12}" font-size="10" fill="#6b7280">${n.px[0][0].slice(5)}</text><text x="${W}" y="${H+12}" font-size="10" fill="#6b7280" text-anchor="end">${n.px.at(-1)[0].slice(5)}　終値 ${P.at(-1).toLocaleString()}</text></svg>`}
function panel(){const id=st.sel,n=byId[id];const mine=L().filter(l=>l.a==id||l.b==id).sort((a,b)=>b.d.localeCompare(a.d));
 $("#panel").innerHTML=`<p class="pn">${id}</p><p class="pm">${n.ind||"—"}${n.grp?"　"+n.grp:""}　${n.code&&n.code!="—"?"コード "+n.code:"非上場・海外"}</p>${n.lens?`<div class="lens">見方：${n.lens}</div>`:""}${n.grp?`<div class="sec">グループ：${n.grp}</div><div style="font-size:13px;line-height:1.8">${D.nodes.filter(x=>x.grp==n.grp&&x.id!=id).map(x=>co(x.id)).join("　")||"（記録中の他社なし）"}</div>`:""}
 ${n.px?`<div class="sec">株価（●＝動きがあった日）</div>${spark(n,new Set(mine.map(l=>l.d)))}`:""}${STK.has(n.code)?`<div style="font-size:12.5px;margin:2px 0 4px"><a href="./stocks.html#s-${encodeURIComponent(n.code)}">📈 株価×ニュースでこの銘柄を見る →</a></div>`:""}${(D.lib||{})[id]?(()=>{const L=D.lib[id];return `<div class="sec">企業分析</div><div style="font-size:12.5px;line-height:1.7;background:#f8fafc;border-radius:8px;padding:7px 9px">時価総額 ${L[1]}　PER ${L[2]}　PBR ${L[3]}　ROE ${L[4]}${L[5]?`<div style="color:#475569;margin-top:3px">今後の期待：${L[5]}</div>`:""}<div style="margin-top:4px"><a href="./companies.html#c-${encodeURIComponent(L[0])}">📋 企業分析ライブラリで見る →</a></div></div>`})():""}
 <div class="sec">動きの履歴（${mine.length}件）</div>${mine.map(l=>{const o=l.a==id?l.b:l.a;return`<div class="mv" style="border-color:${KIND[l.k][1]}"><div class="h">${l.d.slice(5).replace("-","/")}　<span class="badge" style="background:${KIND[l.k][1]}">${KIND[l.k][0]}</span>${l.a==id?"→":"←"} ${co(o)}${l.amt&&l.amt!="—"?"　"+l.amt:""}</div>${l.t}</div>`}).join("")||"<div class='cs'>この期間はなし</div>"}`;}
function matrix(){const ls=L();const rows=D.groups.map(g=>g[0]);const cols=[...rows,"ov"];const M={};
 const add=(r,c,l)=>{const k=r+"|"+c;(M[k]=M[k]||[]).push(l)};
 ls.forEach(l=>{const A=byId[l.a],B=byId[l.b];
  if(A.c=="jp")add(A.g,B.c=="jp"?B.g:"ov",l);
  if(B.c=="jp"&&!(A.c=="jp"&&A.g==B.g))add(B.g,A.c=="jp"?A.g:"ov",l)});
 const mx=Math.max(1,...Object.values(M).map(v=>v.length));
 const used=rows.filter(r=>cols.some(c=>M[r+"|"+c]));const ucols=cols.filter(c=>used.some(r=>M[r+"|"+c]));
 const nm=c=>c=="ov"?"海外":GN[c].n;
 let h=`<table class="mx"><tr><th></th>${ucols.map(c=>`<th class="v" style="color:${c=="ov"?"#64748b":GCOL[GN[c].i]}">${nm(c)}</th>`).join("")}</tr>`;
 used.forEach(r=>{h+=`<tr><th style="text-align:right;color:${GCOL[GN[r].i]}">${GN[r].n}</th>`+ucols.map(c=>{const v=(M[r+"|"+c]||[]).length;const a=v/mx;
  return v?`<td data-k="${r}|${c}" class="${st.cell==r+"|"+c?"sel":""}" style="background:rgba(37,99,235,${.1+a*.75});color:${a>.55?"#fff":"#0f172a"}">${v}</td>`:`<td class="z" style="background:#f8fafc">·</td>`}).join("")+"</tr>"});
 $("#mx").innerHTML=h+"</table>";
 $("#mx").querySelectorAll("td[data-k]").forEach(td=>td.onclick=()=>{st.cell=td.dataset.k;matrix()});
 if(st.cell&&M[st.cell]){const [r,c]=st.cell.split("|");$("#cl").innerHTML=`<div class="sec">${GN[r].n} × ${nm(c)}（${M[st.cell].length}件）</div>`+M[st.cell].sort((a,b)=>b.d.localeCompare(a.d)).map(l=>`<div class="mv" style="border-color:${KIND[l.k][1]}"><div class="h">${l.d.slice(5).replace("-","/")}　<span class="badge" style="background:${KIND[l.k][1]}">${KIND[l.k][0]}</span>${co(l.a)} → ${co(l.b)}</div>${l.t}</div>`).join("")}else $("#cl").innerHTML="";
 bind();}
function rank(){const ls=L();const m={};ls.forEach(l=>{[[l.a,l.b],[l.b,l.a]].forEach(([x,y])=>{if(byId[x].c=="jp")(m[x]=m[x]||new Set()).add(y)})});
 const arr=Object.entries(m).map(([k,s])=>[k,s.size]).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0],"ja")).slice(0,15);const mx=arr[0]?arr[0][1]:1;
 $("#rk").innerHTML=arr.map(([k,v],i)=>`<span class="n">${i+1}</span><span>${co(k)} <span style="color:#94a3b8;font-size:11.5px">${byId[k].ind}</span></span><span><span class="bar2" style="width:${v/mx*70}px;background:${GCOL[GN[byId[k].g].i]}"></span>${v}</span>`).join("");
 $("#stats").textContent=`日本企業 ${Object.keys(m).length}社・動き ${ls.length}件（〜${D.asof.slice(5).replace("-","/")}）`;}
function bind(){document.querySelectorAll(".co[data-id]").forEach(e=>e.onclick=()=>select(e.dataset.id))}
function select(id){st.sel=id;$("#q").value="";try{history.replaceState(null,"","#c="+encodeURIComponent(id))}catch(e){}render();window.scrollTo({top:0,behavior:"smooth"})}
window.addEventListener("hashchange",()=>{const m=location.hash.match(/^#c=(.+)$/);if(m){const id=decodeURIComponent(m[1]);if(byId[id]&&id!=st.sel){st.sel=id;render()}}});
function render(){ego();panel();matrix();rank();bind()}
["per","scope"].forEach(id=>$("#"+id).querySelectorAll("button").forEach(b=>b.onclick=()=>{$("#"+id).querySelectorAll("button").forEach(x=>x.classList.remove("on"));b.classList.add("on");st[id]=id=="per"?+b.dataset.v:b.dataset.v;render()}));
$("#names").innerHTML=D.nodes.map(n=>`<option value="${n.id}">`).join("");
$("#q").addEventListener("change",e=>{if(byId[e.target.value])select(e.target.value)});
render();
</script></body></html>
'''

if __name__ == "__main__":
    import sys
    print("network links", render_network(sys.argv[1] if len(sys.argv) > 1 else "."))
