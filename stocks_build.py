# -*- coding: utf-8 -*-
"""株価×ニュース：ニュースと株価の動きを結びつけて蓄積・描画する。
build_digest.py から呼ばれる:
  merge_stocks(day_data, outdir) -> stocks.json を更新（終値の蓄積・見立ての履歴）
  render_stocks(outdir)          -> stocks.html を生成
  digest_block(day_data, outdir) -> 日次HTMLに差し込む「株価の反応」セクション
  index_teaser(outdir)           -> index.html 用の短いブロック
day_data.json の追加フィールド（任意）:
  stocks = {
    "px":    {"7203": [["2026-11-11", 3435], ...], "1321": [...]},     # 国内：日経会社情報の時系列（終値）。1321=日経平均連動ETF（比較の基準）
    "us":    {"NVDA": [["2026-11-11", 173.73, 2.86]]},                   # 海外：終値と前日比%
    "views": [{"code":"6989","name":"北陸電気工業","tone":"pos|neg|mix","news":"関連ニュース（短く）",
               "drivers":"株価を動かしている要因","outlook":"今後の見立て","up":"上振れシナリオ（トリガー）",
               "down":"下振れシナリオ（トリガー）","watch":"次の注目イベント（日付）"}],
    "market":{"view":"相場全体の見立て","watch":["注目イベント", ...],"jgb10":2.69},   # jgb10=長期金利(10年国債, %)
    "kpi":   {"7011":{"per":24.1,"pbr":3.3,"roe":13.7,"dy":0.91,"ey":4.13,"mcap":10667474,   # mcap: 国内=百万円, 海外=百万ドル
                      "hi":5208,"lo":2602.5,"hi10":5208,"lo10":218.1}, ...}                  # hi/lo: 国内=年初来, 海外=52週
  }
"""
import json, os, html, datetime, re

esc = lambda s: html.escape(str(s))
BENCH = "1321"
JP = re.compile(r"^\d{3}[0-9A-Z]$")



try:
    import network_build as _NB
except Exception:
    _NB = None
_NET = {"out": ".", "idx": None}
def _netlink(name, code=None):
    """network.html にその企業があれば「🏢 つながり」チップを返す。"""
    if not _NB: return ""
    try:
        if _NET["idx"] is None: _NET["idx"] = _NB.link_index(_NET["out"])
        u = _NB.link_for(_NET["idx"], name, code)
    except Exception:
        return ""
    return (f' <a class="netl" href="{html.escape(u)}" title="企業のつながり（network.html）で見る" style="font-size:11px;font-weight:400;text-decoration:none;'
            f'border:1px solid var(--line);border-radius:9px;padding:0 6px;color:var(--sub);white-space:nowrap;vertical-align:1px">🏢 つながり</a>') if u else ""

def _p(o, n): return os.path.join(o, n)
def _load(o, n, d):
    p = _p(o, n)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f: return json.load(f)
    return d
def _save(o, n, obj):
    with open(_p(o, n), "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False, indent=1)


def merge_stocks(d, outdir):
    st = _load(outdir, "stocks.json", {"bench": BENCH, "names": {}, "px": {}, "chg": {}, "views": {}, "market": []})
    S = d.get("stocks") or {}
    date = d["date_iso"]
    npx = 0
    for code, rows in (S.get("px") or {}).items():
        m = st["px"].setdefault(code, {})
        for r in rows:
            if r[1] is None: continue
            m[r[0]] = float(r[1]); npx += 1
    for code, rows in (S.get("us") or {}).items():
        m = st["px"].setdefault(code, {}); c = st["chg"].setdefault(code, {})
        for r in rows:
            m[r[0]] = float(r[1])
            if len(r) > 2 and r[2] is not None: c[r[0]] = float(r[2])
        st["names"].setdefault(code, {}).setdefault("mkt", "us")
    cos = _load(outdir, "world_cos.json", {})
    for name, meta in cos.items():
        cd = str(meta.get("code", ""))
        if cd in st["px"]:
            e = st["names"].setdefault(cd, {})
            e.setdefault("name", name); e.setdefault("ind", meta.get("ind", ""))
    for row in d.get("companies", []):
        cd = str(row[1])
        if cd in st["px"]:
            e = st["names"].setdefault(cd, {}); e["name"] = row[0]; e.setdefault("ind", row[2])
    nv = 0
    for v in S.get("views", []) or []:
        cd = str(v.get("code", ""))
        if not cd: continue
        e = st["names"].setdefault(cd, {})
        if v.get("name"): e["name"] = v["name"]
        if v.get("ind"): e["ind"] = v["ind"]
        L = st["views"].setdefault(cd, [])
        L[:] = [x for x in L if x["date"] != date]
        x = {k: v.get(k, "") for k in ("tone", "news", "drivers", "outlook", "up", "down", "watch")}
        x["date"] = date; L.append(x); L.sort(key=lambda z: z["date"]); nv += 1
    for code, b in (S.get("biz") or {}).items():
        if b: st["names"].setdefault(str(code), {})["biz"] = b
    nk = 0
    for code, k in (S.get("kpi") or {}).items():
        if not isinstance(k, dict): continue
        m = st.setdefault("kpi", {}).setdefault(str(code), {})
        m[date] = {kk: k.get(kk) for kk in ("per", "pbr", "roe", "dy", "ey", "mcap", "hi", "lo", "hi10", "lo10")}
        nk += 1
    if (S.get("market") or {}).get("jgb10") is not None:
        st.setdefault("jgb10", {})[date] = float(S["market"]["jgb10"])
    if S.get("market"):
        st["market"] = [x for x in st.get("market", []) if x["date"] != date] + [dict(S["market"], date=date)]
    st["names"].setdefault(BENCH, {"name": "日経平均連動ETF（1321）", "ind": "指数"})
    _save(outdir, "stocks.json", st)
    return npx, nv


# ---------- 計算 ----------
def _series(st, code):
    m = st["px"].get(code, {})
    return sorted(m.items())


def _ret(ser, i, k):
    if i - k < 0 or i >= len(ser): return None
    a, b = ser[i - k][1], ser[i][1]
    return (b / a - 1) * 100 if a else None


def _react(st, code, date):
    """date（紙面の日付）以降の最初の取引日の反応。戻り値: dict or None"""
    ser = _series(st, code)
    if len(ser) < 2: return None
    idx = next((i for i, (dt, _) in enumerate(ser) if dt >= date), None)
    us = st["names"].get(code, {}).get("mkt") == "us"
    if idx is None: return None
    t0 = ser[idx][0]
    if (datetime.date.fromisoformat(t0) - datetime.date.fromisoformat(date)).days > 5: return None
    r1 = _ret(ser, idx, 1)
    if r1 is None and us: r1 = st["chg"].get(code, {}).get(t0)
    if r1 is None: return None
    b1 = None; ex = None
    if not us:
        bs = _series(st, BENCH); bi = next((i for i, (dt, _) in enumerate(bs) if dt == t0), None)
        if bi is not None and bi > 0:
            b1 = _ret(bs, bi, 1); ex = r1 - b1 if b1 is not None else None
    r5 = None
    if idx + 4 < len(ser) and idx >= 1: r5 = (ser[idx + 4][1] / ser[idx - 1][1] - 1) * 100
    return {"t0": t0, "r1": r1, "b1": b1, "ex": ex, "r5": r5}


def _label(tone, rr):
    if not rr: return ("データなし", "#94a3b8")
    x = rr["ex"] if rr["ex"] is not None else rr["r1"]
    if abs(x) < 1.0: return ("反応薄", "#94a3b8")
    if tone == "pos": return ("好感", "#16a34a") if x > 0 else ("材料出尽くし・逆行安", "#d97706")
    if tone == "neg": return ("失望・売り", "#dc2626") if x < 0 else ("悪材料でも逆行高", "#7c3aed")
    return ("買われる", "#16a34a") if x > 0 else ("売られる", "#dc2626")


def _events(st, cos):
    """code -> [(date, text, tone)]"""
    ev = {}
    for name, meta in cos.items():
        cd = str(meta.get("code", ""))
        if cd not in st["px"]: continue
        for dt, txt in (meta.get("kk") or {}).items():
            ev.setdefault(cd, {})[dt] = [txt, "mix"]
    for cd, L in st.get("views", {}).items():
        for v in L:
            e = ev.setdefault(cd, {}).setdefault(v["date"], [v.get("news") or "", v.get("tone") or "mix"])
            if v.get("news"): e[0] = v["news"]
            e[1] = v.get("tone") or e[1]
    return {cd: sorted((dt, t, tn) for dt, (t, tn) in m.items()) for cd, m in ev.items()}


def _fmt(x, d=1):
    if x is None: return "—"
    if abs(x) < 0.05: return "±0.0%"
    return f'{"+" if x > 0 else ""}{x:.{d}f}%'


def _cls(x): return "" if x is None else ("up" if x > 0 else ("dn" if x < 0 else ""))


def _chart(st, code, evs, w=320, h=96, n=30):
    ser = _series(st, code)[-n:]
    if len(ser) < 2: return '<div class="nochart">株価データの蓄積待ち</div>'
    bs = dict(_series(st, BENCH)) if st["names"].get(code, {}).get("mkt") != "us" else {}
    vals = [v for _, v in ser]
    base = vals[0]; bb = bs.get(ser[0][0])
    rel = [(v / base - 1) * 100 for v in vals]
    brel = [((bs[d] / bb - 1) * 100) if (bb and d in bs) else None for d, _ in ser]
    allv = rel + [x for x in brel if x is not None]
    lo, hi = min(allv), max(allv)
    if hi - lo < 2: hi += 1; lo -= 1
    X = lambda i: 6 + i * (w - 12) / (len(ser) - 1)
    Y = lambda v: 6 + (hi - v) * (h - 18) / (hi - lo)
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(rel))
    bpts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(brel) if v is not None)
    col = "#16a34a" if rel[-1] >= 0 else "#dc2626"
    dots = []
    dates = [d for d, _ in ser]
    for dt, txt, tone in evs:
        idx = next((i for i, d in enumerate(dates) if d >= dt), None)
        if idx is None: continue
        rr = _react(st, code, dt); lab, lc = _label(tone, rr)
        dots.append(f'<circle cx="{X(idx):.1f}" cy="{Y(rel[idx]):.1f}" r="4.5" fill="{lc}" stroke="var(--card)" stroke-width="1.5"><title>{esc(dt[5:])} {esc(txt[:80])}｜{lab} {_fmt(rr["r1"]) if rr else ""}</title></circle>')
    zero = Y(0)
    return (f'<svg class="spark" viewBox="0 0 {w} {h}" role="img" aria-label="株価の推移">'
            f'<line x1="0" x2="{w}" y1="{zero:.1f}" y2="{zero:.1f}" stroke="var(--line)" stroke-dasharray="2 3"/>'
            + (f'<polyline points="{bpts}" fill="none" stroke="var(--sub)" stroke-width="1" stroke-dasharray="3 3" opacity=".7"/>' if bpts else "")
            + f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"/>' + "".join(dots)
            + f'<text x="4" y="{h-2}" class="ax">{esc(dates[0][5:])}</text><text x="{w-4}" y="{h-2}" class="ax" text-anchor="end">{esc(dates[-1][5:])}</text></svg>')


CSS = r'''
:root{--bg:#f6f7f9;--card:#fff;--ink:#1a1d23;--sub:#5b6270;--line:#e3e6eb;--up:#15803d;--dn:#dc2626;--chip:#f1f5f9}
@media (prefers-color-scheme:dark){:root{--bg:#121418;--card:#1b1e24;--ink:#e8eaee;--sub:#9aa1ad;--line:#2c313a;--up:#4ade80;--dn:#f87171;--chip:#242932}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;line-height:1.6}
a{color:#2563eb}.wrap{max-width:1180px;margin:0 auto;padding:18px 16px 60px}.home{font-size:13px;margin-bottom:6px}
h1{font-size:22px;margin:0 0 2px}h2{font-size:17px;margin:28px 0 10px}.lead{color:var(--sub);font-size:13px;margin:0 0 14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}
.mkt{display:grid;grid-template-columns:340px 1fr;gap:16px;align-items:center}@media(max-width:760px){.mkt{grid-template-columns:1fr}}
.kpis{display:flex;gap:14px;flex-wrap:wrap;font-size:13px}.kpis b{font-size:16px;display:block}
.up{color:var(--up)}.dn{color:var(--dn)}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{border-bottom:1px solid var(--line);padding:7px 6px;text-align:left;vertical-align:top}th{font-size:11.5px;color:var(--sub);font-weight:600;white-space:nowrap}
td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.lab{display:inline-block;font-size:11px;color:#fff;border-radius:9px;padding:0 8px;white-space:nowrap}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:14px}@media(max-width:400px){.grid{grid-template-columns:1fr}}
.sc h3{margin:0;font-size:15px;display:flex;justify-content:space-between;gap:8px;align-items:baseline}.sc .cd{font-size:11.5px;color:var(--sub);font-weight:400}
.px{font-size:12.5px;display:flex;gap:10px;flex-wrap:wrap;margin:2px 0 4px;font-variant-numeric:tabular-nums}
.spark{width:100%;height:auto;display:block;margin:4px 0}.spark .ax{font-size:9px;fill:var(--sub)}.nochart{font-size:12px;color:var(--sub);padding:18px 0;text-align:center}
.prof{font-size:12.5px;margin:6px 0 4px;padding:8px 10px;background:var(--chip);color:var(--ink);border:1px solid var(--line);border-radius:8px;line-height:1.6}.prof div{margin:2px 0}.prof .k{display:inline-block;font-size:11px;color:#fff;background:#64748b;border-radius:4px;padding:0 6px;margin-right:6px;font-weight:600}.vw{font-size:12.5px;margin-top:6px}.vw div{margin:3px 0}.vw .k{font-size:11px;color:var(--sub);font-weight:600;margin-right:4px}
.kpi{margin:6px 0}.kpirow{display:grid;grid-template-columns:repeat(5,1fr);gap:4px;font-size:11px}.kpirow div{background:var(--chip);border-radius:8px;padding:4px 6px}.kpirow span{display:block;color:#64748b}.kpirow b{font-size:13px}
.valu{margin-top:6px;font-size:12px}.valu summary{cursor:pointer;color:#1d4ed8;font-weight:600}@media (prefers-color-scheme:dark){.valu summary{color:#93c5fd}}.vrow{margin-top:6px}.vrow .k{display:block;font-weight:700;font-size:11px;color:var(--sub)}.vs{font-size:12px;margin-top:2px}
.gauge{margin-top:4px}.gbar{position:relative;height:8px;border-radius:4px;background:linear-gradient(90deg,#bfdbfe,#e2e8f0,#fecaca)}.gbar i{position:absolute;top:-3px;width:4px;height:14px;margin-left:-2px;background:#0f172a;border-radius:2px}.gl{display:flex;justify-content:space-between;font-size:10.5px;color:#64748b}
.chips{margin-top:6px;display:flex;flex-wrap:wrap;gap:4px}.vchip{font-size:11px;border-radius:9px;padding:1px 8px}#kt th[data-s]{cursor:pointer;text-decoration:underline dotted}#kt .cd{color:#94a3b8;font-size:11px}
.sce{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:6px}.sce div{background:var(--chip);border-radius:8px;padding:6px 8px;font-size:12px}.sce .t{font-weight:700;font-size:11px}
.evl{list-style:none;margin:8px 0 0;padding:0;border-top:1px solid var(--line)}.evl li{font-size:12px;padding:5px 0;border-bottom:1px dashed var(--line);display:flex;gap:6px;align-items:flex-start}.evl .dt{color:var(--sub);white-space:nowrap}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}.search{border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:13px;background:var(--card);color:var(--ink);min-width:200px}
.seg button{border:1px solid var(--line);background:var(--card);color:var(--ink);padding:5px 11px;font-size:12.5px;cursor:pointer;border-radius:8px}.seg button.on{background:#334155;color:#fff}
.watch{margin:6px 0 0;padding-left:18px;font-size:13px}.note{font-size:12px;color:var(--sub);margin-top:24px}
.legend{font-size:11.5px;color:var(--sub);display:flex;gap:10px;flex-wrap:wrap;margin-top:4px}.legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:3px}
'''


def _today_rows(st, cos, date, codes=None):
    rows = []
    views = {cd: next((v for v in L if v["date"] == date), None) for cd, L in st.get("views", {}).items()}
    evs = _events(st, cos)
    for cd, L in evs.items():
        if cd == BENCH: continue
        e = next((x for x in L if x[0] == date), None)
        if not e: continue
        if codes is not None and cd not in codes: continue
        rr = _react(st, cd, date); v = views.get(cd)
        lab = _label(e[2], rr)
        rows.append((cd, st["names"].get(cd, {}).get("name", cd), e[1], rr, lab, v))
    rows.sort(key=lambda r: -abs((r[3] or {}).get("ex") if (r[3] or {}).get("ex") is not None else (r[3] or {}).get("r1") or 0))
    return rows


def _table(rows, link=True):
    if not rows: return '<p class="lead">きょうは株価と結びつけられる銘柄がありませんでした。</p>'
    tr = []
    for cd, name, txt, rr, (lab, lc), v in rows:
        nm = f'<a href="./stocks.html#s-{esc(cd)}">{esc(name)}</a>' if link else esc(name)
        nm += _netlink(name, cd)
        tr.append(f'<tr><td>{nm}<div class="cd" style="font-size:11px;color:var(--sub)">{esc(cd)}</div></td><td>{esc(txt[:90])}</td>'
                  f'<td class="n {_cls(rr and rr["r1"])}">{_fmt(rr and rr["r1"])}</td><td class="n {_cls(rr and rr["ex"])}">{_fmt(rr and rr["ex"])}</td>'
                  f'<td><span class="lab" style="background:{lc}">{esc(lab)}</span></td><td>{esc((v or {}).get("outlook", ""))}</td></tr>')
    return ('<div class="tw"><table><thead><tr><th>銘柄</th><th>ニュース</th><th>当日</th><th>対日経</th><th>株価の受け止め</th><th>今後の見立て</th></tr></thead><tbody>'
            + "".join(tr) + '</tbody></table></div>')


# ---------- 指標（KPI）と割安・割高の位置 ----------
def _kpi_last(st, code):
    m = (st.get("kpi") or {}).get(code) or {}
    if not m: return None, None
    d = max(m); return d, m[d]

def _jgb(st):
    m = st.get("jgb10") or {}
    return (max(m), m[max(m)]) if m else (None, None)

def _n(x, d=1, suf=""):
    return "—" if x is None else f"{x:,.{d}f}{suf}"

def _mcap(x, us):
    if x is None: return "—"
    if us: return f"{x/1e6:,.2f}兆ドル" if x >= 1e6 else f"{x/1e3:,.0f}億ドル"
    return f"{x/1e6:,.1f}兆円" if x >= 1e6 else f"{x/100:,.0f}億円"

def _pctl(vals, x):
    vals = [v for v in vals if v is not None]
    if x is None or len(vals) < 2: return None
    return 100.0 * sum(1 for v in vals if v < x) / (len(vals) - 1) if len(vals) > 1 else None

def _val(st, code, price, us):
    """カード用の数値。判断材料の整理のみで、売買の推奨はしない。"""
    d, k = _kpi_last(st, code)
    if not k: return None
    _, jg = _jgb(st)
    hist = st["kpi"][code]
    out = {"date": d, "k": k, "jgb": jg, "n": len(hist)}
    hi, lo = k.get("hi"), k.get("lo")
    if hi and lo and hi > lo and price is not None:
        out["pos"] = (price - lo) / (hi - lo) * 100 if lo <= price * 1.001 and price <= hi * 1.001 else None
        out["from_hi"] = (price / hi - 1) * 100
        out["range_ok"] = out["pos"] is not None
    out["per_p"] = _pctl([v.get("per") for v in hist.values()], k.get("per")) if len(hist) >= 20 else None
    out["pbr_p"] = _pctl([v.get("pbr") for v in hist.values()], k.get("pbr")) if len(hist) >= 20 else None
    out["spread"] = (k["ey"] - jg) if (k.get("ey") is not None and jg is not None and not us) else None
    # 同業（同じ業種ラベルで、直近30日に指標がある銘柄）
    ind = st["names"].get(code, {}).get("ind", "")
    peers = []
    for c2 in (st.get("kpi") or {}):
        if c2 == code or st["names"].get(c2, {}).get("ind", "") != ind or not ind: continue
        _, k2 = _kpi_last(st, c2)
        if k2 and k2.get("per") is not None: peers.append((c2, k2["per"], k2.get("pbr")))
    out["peers"] = peers
    if peers:
        ps = sorted(p[1] for p in peers); out["peer_per"] = ps[len(ps)//2]
    chk = []
    if k.get("per") is None: chk.append(("gray", "予想PERなし（赤字予想・未開示など）"))
    if k.get("pbr") is not None and k["pbr"] < 1: chk.append(("blue", "PBR1倍割れ"))
    if k.get("roe") is not None:
        chk.append(("green", "ROE10%以上") if k["roe"] >= 10 else (("amber", "ROE8%未満") if k["roe"] < 8 else ("gray", "ROE8〜10%")))
    if k.get("dy") is not None and jg is not None and not us and k["dy"] > jg: chk.append(("blue", "配当利回り＞長期金利"))
    if k.get("per") is not None and k["per"] >= 30: chk.append(("amber", "PER30倍以上（成長期待を織り込む）"))
    out["chk"] = chk
    return out

_CHIP = {"green": "#dcfce7;color:#166534", "blue": "#dbeafe;color:#1e40af", "amber": "#fef3c7;color:#92400e", "gray": "#f1f5f9;color:#475569"}

def _gauge(p, left, right):
    if p is None: return ""
    p = max(0, min(100, p))
    return (f'<div class="gauge"><div class="gbar"><i style="left:{p:.0f}%"></i></div>'
            f'<div class="gl"><span>{esc(left)}</span><span>{esc(right)}</span></div></div>')

def _kpi_block(st, code, price, us):
    v = _val(st, code, price, us)
    if not v: return ""
    k = v["k"]; u = "$" if us else "円"
    rng = "52週" if us else "年初来"
    row = (f'<div class="kpirow"><div><span>PER(予想)</span><b>{_n(k.get("per"),1,"倍")}</b></div><div><span>PBR</span><b>{_n(k.get("pbr"),2,"倍")}</b></div>'
           f'<div><span>ROE(予想)</span><b>{_n(k.get("roe"),1,"%")}</b></div><div><span>配当利回り</span><b>{_n(k.get("dy"),2,"%")}</b></div>'
           f'<div><span>時価総額</span><b>{_mcap(k.get("mcap"), us)}</b></div></div>')
    parts = []
    if v.get("range_ok"):
        lt = "安値 " + f"{k['lo']:,.1f}" + u; rt = "高値 " + f"{k['hi']:,.1f}" + u
        parts.append(f'<div class="vrow"><span class="k">株価の位置（{rng}レンジ）</span>{_gauge(v["pos"], lt, rt)}'
                     f'<div class="vs">レンジの{v["pos"]:.0f}%の位置。高値から{v["from_hi"]:+.1f}%。</div></div>')
    elif v.get("from_hi") is not None:
        parts.append(f'<div class="vrow"><span class="k">株価の位置（{rng}レンジ）</span><div class="vs">現在値がレンジ外（株式分割などで比較できない可能性）。</div></div>')
    if v["per_p"] is not None:
        parts.append(f'<div class="vrow"><span class="k">PERの過去比較（蓄積{v["n"]}日）</span>{_gauge(v["per_p"], "過去の低い水準", "過去の高い水準")}</div>')
    else:
        parts.append(f'<div class="vrow"><span class="k">PER・PBRの過去比較</span><div class="vs">履歴を蓄積中（{v["n"]}日分。20日分たまると表示）。</div></div>')
    if v.get("peer_per") is not None and k.get("per") is not None:
        nm = "・".join(st["names"].get(c, {}).get("name", c) for c, _, _ in v["peers"][:4])
        parts.append(f'<div class="vrow"><span class="k">同業との比較</span><div class="vs">PER {k["per"]:.1f}倍 ／ 同業の中央値 {v["peer_per"]:.1f}倍（{esc(nm)}）</div></div>')
    if v.get("spread") is not None:
        parts.append(f'<div class="vrow"><span class="k">株式益回り − 長期金利</span><div class="vs">{k["ey"]:.2f}% − {v["jgb"]:.2f}% ＝ <b>{v["spread"]:+.2f}ポイント</b>（プラスが大きいほど債券に比べ株の利回りが高い）</div></div>')
    chips = "".join(f'<span class="vchip" style="background:{_CHIP[c]}">{esc(t)}</span>' for c, t in v["chk"])
    return (f'<div class="kpi">{row}<details class="valu"><summary>割安・割高の位置を見る（{esc(v["date"][5:])}時点）</summary>'
            f'{"".join(parts)}<div class="chips">{chips}</div>'
            f'<div class="vs" style="color:#64748b">判断の材料を並べたもので、売買の推奨ではありません。予想PER・ROEは会社予想ベース。</div></details></div>')

def _kpi_table(st):
    rows = []
    _, jg = _jgb(st)
    for cd in (st.get("kpi") or {}):
        d, k = _kpi_last(st, cd)
        nm = st["names"].get(cd, {}); us = nm.get("mkt") == "us"
        ser = _series(st, cd); price = ser[-1][1] if ser else None
        v = _val(st, cd, price, us) or {}
        pos = v.get("pos")
        rows.append((nm.get("name", cd), cd, nm.get("ind", ""), price, us, k, v.get("spread"), pos, d))
    if not rows: return ""
    rows.sort(key=lambda r: r[8], reverse=True)
    f = lambda x, dd=1: "" if x is None else f"{x:.{dd}f}"
    tr = "".join(
        f'<tr><td><a href="#s-{esc(cd)}">{esc(n)}</a> <span class="cd">{esc(cd)}</span></td><td>{esc(ind)}</td>'
        f'<td class="n" data-v="{f(k.get("per"))}">{_n(k.get("per"),1)}</td><td class="n" data-v="{f(k.get("pbr"),2)}">{_n(k.get("pbr"),2)}</td>'
        f'<td class="n" data-v="{f(k.get("roe"))}">{_n(k.get("roe"),1)}</td><td class="n" data-v="{f(k.get("dy"),2)}">{_n(k.get("dy"),2)}</td>'
        f'<td class="n" data-v="{f(sp,2)}">{"—" if sp is None else f"{sp:+.2f}"}</td><td class="n" data-v="{f(pos,0)}">{"—" if pos is None else f"{pos:.0f}%"}</td>'
        f'<td class="n">{esc(d[5:])}</td></tr>'
        for n, cd, ind, price, us, k, sp, pos, d in rows)
    jgs = f"長期金利 {jg:.2f}%（{max(st['jgb10'])[5:]}）を基準。" if jg is not None else ""
    return ('<h2>指標で並べる（PER・PBR・ROE・配当）</h2>'
            f'<p class="lead">ダイジェストに登場した企業の最新の指標。列の見出しを押すと並べ替えられます。{esc(jgs)}「年初来位置」は年初来の安値〜高値の中での現在値の位置（海外は52週）。</p>'
            '<div class="card tw"><table id="kt"><thead><tr><th>銘柄</th><th>業種</th><th data-s>PER</th><th data-s>PBR</th><th data-s>ROE%</th><th data-s>配当%</th><th data-s>益回り−長期金利</th><th data-s>年初来位置</th><th>取得日</th></tr></thead>'
            f'<tbody>{tr}</tbody></table></div>')


def _profile(st, cd, nm, L, cos):
    biz = nm.get("biz", "")
    lens = ""
    for name, meta in cos.items():
        if str(meta.get("code", "")) == cd and meta.get("lens"):
            lens = meta["lens"]; break
    parts = []
    if lens: parts.append(esc(lens.rstrip("。")) + "。")
    if L:
        parts.append(f'ダイジェストに{len(L)}回登場（初出{esc(L[0][0][5:].replace("-", "/"))}・直近{esc(L[-1][0][5:].replace("-", "/"))}）。')
        last = L[-1][1]
        if last: parts.append("直近の話題：" + esc(last[:90]))
    if not biz and not parts: return ""
    o = '<div class="prof">'
    if biz: o += f'<div><span class="k">事業内容</span>{esc(biz)}</div>'
    if parts: o += f'<div><span class="k">サマリ</span>{"".join(parts)}</div>'
    return o + '</div>'


def render_stocks(outdir):
    _NET["out"] = outdir; _NET["idx"] = None
    st = _load(outdir, "stocks.json", None)
    if not st: return 0
    cos = _load(outdir, "world_cos.json", {})
    evs = _events(st, cos)
    bser = _series(st, BENCH)
    today = bser[-1][0] if bser else datetime.date.today().isoformat()
    lastnews = max((L[-1][0] for L in evs.values() if L), default=today)
    # 地合い
    bi = len(bser) - 1
    kb = min(20, bi) if bser else 0
    k1, k5, k20 = (_ret(bser, bi, 1), _ret(bser, bi, 5), _ret(bser, bi, kb)) if bser else (None, None, None)
    mk = (st.get("market") or [{}])[-1]
    watch = "".join(f"<li>{esc(w)}</li>" for w in mk.get("watch", []))
    mkt = (f'<div class="card mkt"><div>{_chart(st, BENCH, [], 340, 110, 40)}<div class="legend">日経平均連動ETF（1321）の推移</div></div>'
           f'<div><div class="kpis"><div>前日比<b class="{_cls(k1)}">{_fmt(k1)}</b></div><div>5営業日<b class="{_cls(k5)}">{_fmt(k5)}</b></div><div>{kb}営業日<b class="{_cls(k20)}">{_fmt(k20)}</b></div></div>'
           f'<div class="vw"><div><span class="k">相場の見立て（{esc(mk.get("date", "")[5:])}）</span>{esc(mk.get("view", "—"))}</div></div>'
           + (f'<div class="vw"><span class="k">今後の注目イベント</span><ul class="watch">{watch}</ul></div>' if watch else "") + '</div></div>')
    # きょうの反応
    rows = _today_rows(st, cos, lastnews)
    # 反応ランキング（直近7日）
    t = datetime.date.fromisoformat(lastnews); big = []
    for cd, L in evs.items():
        if cd == BENCH: continue
        for dt, txt, tone in L:
            if (t - datetime.date.fromisoformat(dt)).days >= 7: continue
            rr = _react(st, cd, dt)
            if not rr: continue
            x = rr["ex"] if rr["ex"] is not None else rr["r1"]
            big.append((abs(x), dt, cd, txt, rr, _label(tone, rr)))
    big.sort(reverse=True)
    rk = "".join(f'<tr><td class="n">{esc(dt[5:])}</td><td><a href="#s-{esc(cd)}">{esc(st["names"].get(cd, {}).get("name", cd))}</a>{_netlink(st["names"].get(cd, {}).get("name", ""), cd)}</td><td>{esc(txt[:80])}</td>'
                 f'<td class="n {_cls(rr["r1"])}">{_fmt(rr["r1"])}</td><td class="n {_cls(rr["ex"])}">{_fmt(rr["ex"])}</td><td class="n {_cls(rr["r5"])}">{_fmt(rr["r5"])}</td>'
                 f'<td><span class="lab" style="background:{lc}">{esc(lab)}</span></td></tr>' for _, dt, cd, txt, rr, (lab, lc) in big[:15])
    rank = ('<div class="card tw"><table><thead><tr><th>日付</th><th>銘柄</th><th>ニュース</th><th>当日</th><th>対日経</th><th>5日後</th><th>受け止め</th></tr></thead><tbody>' + rk + '</tbody></table></div>') if rk else '<p class="lead">データの蓄積待ちです。</p>'
    # 銘柄カード
    cards = []
    order = sorted([cd for cd in st["px"] if cd != BENCH and (cd in evs or cd in st.get("views", {}))],
                   key=lambda c: (evs.get(c, [("",)])[-1][0], c), reverse=True)
    for cd in order:
        nm = st["names"].get(cd, {}); ser = _series(st, cd); us = nm.get("mkt") == "us"
        if not ser: continue
        i = len(ser) - 1
        r1 = _ret(ser, i, 1) if not us else st["chg"].get(cd, {}).get(ser[-1][0])
        r5 = _ret(ser, i, 5); kn = min(20, i); r20 = _ret(ser, i, kn) if i >= 6 else None
        v = (st.get("views", {}).get(cd) or [None])[-1]
        L = evs.get(cd, [])
        evl = []
        for dt, txt, tone in reversed(L[-8:]):
            rr = _react(st, cd, dt); lab, lc = _label(tone, rr)
            evl.append(f'<li><span class="dt">{esc(dt[5:])}</span><span style="flex:1">{esc(txt[:110])}</span><span class="n {_cls(rr and (rr["ex"] if rr["ex"] is not None else rr["r1"]))}" style="white-space:nowrap">{_fmt(rr and (rr["ex"] if rr["ex"] is not None else rr["r1"]))}</span><span class="lab" style="background:{lc}">{esc(lab)}</span></li>')
        vw = ""
        if v:
            vw = (f'<div class="vw"><div><span class="k">動かしている要因</span>{esc(v.get("drivers", ""))}</div><div><span class="k">今後の見立て（{esc(v["date"][5:])}）</span>{esc(v.get("outlook", ""))}</div></div>'
                  f'<div class="sce"><div><div class="t up">▲ 上振れシナリオ</div>{esc(v.get("up", ""))}</div><div><div class="t dn">▼ 下振れシナリオ</div>{esc(v.get("down", ""))}</div></div>'
                  + (f'<div class="vw"><span class="k">次の注目</span>{esc(v.get("watch", ""))}</div>' if v.get("watch") else ""))
        unit = "$" if us else "円"
        cards.append(f'<div class="card sc" id="s-{esc(cd)}" data-q="{esc(nm.get("name", ""))} {esc(cd)} {esc(nm.get("ind", ""))} {esc(nm.get("biz", ""))}" data-m="{"us" if us else "jp"}">'
                     f'<h3><span>{esc(nm.get("name", cd))} <span class="cd">{esc(cd)}・{esc(nm.get("ind", ""))}</span>{_netlink(nm.get("name", ""), cd)}</span></h3>'
                     f'<div class="px"><span>{ser[-1][1]:,.1f}{unit}（{esc(ser[-1][0][5:])}）</span><span class="{_cls(r1)}">前日比 {_fmt(r1)}</span><span class="{_cls(r5)}">5日 {_fmt(r5)}</span><span class="{_cls(r20)}">{kn}日 {_fmt(r20)}</span></div>'
                     f'{_profile(st, cd, nm, L, cos)}{_kpi_block(st, cd, ser[-1][1], us)}{_chart(st, cd, L)}{vw}<ul class="evl">{"".join(evl)}</ul></div>')
    body = f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>株価×ニュース</title><style>{CSS}</style></head><body><div class="wrap">
<div class="home"><a href="./index.html">← ダッシュボードへ戻る</a></div>
<h1>📈 株価×ニュース</h1>
<p class="lead">ダイジェストに登場した企業について、ニュースが出た日の株価の反応（当日の騰落率と、日経平均連動ETFに対する超過分）と、その後の値動きを追います。今後の見立ては上振れ・下振れのシナリオとトリガーで示します。株価は日経会社情報の終値（最新：{esc(today)}）。</p>
<h2>相場の地合い</h2>{mkt}
<h2>きょうのニュースと株価の反応（{esc(lastnews)}付）</h2><div class="card">{_table(rows)}</div>
<h2>反応が大きかったニュース（直近7日）</h2>{rank}
{_kpi_table(st)}
<h2>銘柄ごとの値動きとニュース</h2>
<div class="bar"><input class="search" id="q" placeholder="企業名・コード・業種で絞り込み"><div class="seg" id="mk"><button data-m="all" class="on">すべて</button><button data-m="jp">国内</button><button data-m="us">海外</button></div></div>
<div class="legend"><span>グラフ：実線＝株価（期間の初日を0%）、点線＝日経平均連動ETF。点＝ニュースが出た日（色は株価の受け止め）</span><span><i style="background:#16a34a"></i>好感・買われる</span><span><i style="background:#dc2626"></i>失望・売られる</span><span><i style="background:#d97706"></i>材料出尽くし</span><span><i style="background:#7c3aed"></i>逆行高</span><span><i style="background:#94a3b8"></i>反応薄（±1%未満）</span></div>
<div class="grid" id="cards" style="margin-top:10px">{"".join(cards)}</div>
<p class="note">「当日」はニュースが紙面に載った日（またはその後の最初の取引日）の終値ベースの騰落率、「対日経」はそこから日経平均連動ETF（1321）の騰落率を引いた超過分。ニュース以外の要因（地合い・需給）も含むため、因果関係を断定するものではありません。PER・PBR・ROE・配当利回り・時価総額は日経会社情報の表示値（予想は会社予想ベース、海外のPERは日経の表示時点の株価による）。指標と「割安・割高の位置」は判断の材料を並べたもので、売買の推奨や投資判断の助言ではありません。</p>
</div><script>
const q=document.getElementById('q'),cs=[...document.querySelectorAll('#cards .sc')];let m='all';
function f(){{const t=q.value.trim();cs.forEach(c=>{{c.style.display=((!t||c.dataset.q.includes(t))&&(m==='all'||c.dataset.m===m))?'':'none'}})}}
q.addEventListener('input',f);
document.querySelectorAll('#kt th[data-s]').forEach((th,i)=>th.onclick=()=>{{const tb=document.querySelector('#kt tbody'),idx=[...th.parentNode.children].indexOf(th),asc=th.dataset.o!=='a';th.dataset.o=asc?'a':'d';[...tb.rows].sort((a,b)=>{{const x=parseFloat(a.cells[idx].dataset.v),y=parseFloat(b.cells[idx].dataset.v);if(isNaN(x))return 1;if(isNaN(y))return -1;return asc?x-y:y-x}}).forEach(r=>tb.appendChild(r))}});document.querySelectorAll('#mk button').forEach(b=>b.onclick=()=>{{m=b.dataset.m;document.querySelectorAll('#mk button').forEach(x=>x.classList.toggle('on',x===b));f()}});
</script></body></html>'''
    with open(_p(outdir, "stocks.html"), "w", encoding="utf-8") as f: f.write(body)
    return len(cards)


def digest_block(d, outdir):
    _NET["out"] = outdir; _NET["idx"] = None
    st = _load(outdir, "stocks.json", None)
    if not st: return ""
    cos = _load(outdir, "world_cos.json", {})
    rows = _today_rows(st, cos, d["date_iso"])
    if not rows: return ""
    mk = (d.get("stocks") or {}).get("market") or {}
    head = f'<p class="lead">{esc(mk.get("view", ""))}</p>' if mk.get("view") else ""
    return (f'<section id="stock"><h2><span class="num">📈</span>株価の反応（ニュース×株価）</h2>{head}'
            f'<p class="lead">きょう登場した企業の株価の受け止め。「対日経」は日経平均連動ETFに対する超過分。詳しい値動きとシナリオは<a href="./stocks.html">株価×ニュース</a>へ。</p>'
            f'<style>.sttab table{{border-collapse:collapse;width:100%;font-size:13px}}.sttab th,.sttab td{{border-bottom:1px solid #e5e7eb;padding:6px;text-align:left;vertical-align:top}}.sttab td.n{{text-align:right;white-space:nowrap}}.sttab .up{{color:#15803d}}.sttab .dn{{color:#dc2626}}.sttab .lab{{display:inline-block;font-size:11px;color:#fff;border-radius:9px;padding:0 8px;white-space:nowrap}}</style>'
            f'<div class="sttab">{_table(rows)}</div></section>')


def index_teaser(outdir):
    st = _load(outdir, "stocks.json", None)
    if not st: return ""
    cos = _load(outdir, "world_cos.json", {})
    evs = _events(st, cos)
    lastnews = max((L[-1][0] for L in evs.values() if L), default="")
    rows = _today_rows(st, cos, lastnews)[:5]
    items = "".join(f'<li><a href="./stocks.html#s-{esc(cd)}">{esc(name)}</a> <span class="{_cls(rr and (rr["ex"] if rr["ex"] is not None else rr["r1"]))}">{_fmt(rr and (rr["ex"] if rr["ex"] is not None else rr["r1"]))}</span> <span class="lab" style="background:{lc}">{esc(lab)}</span> <span style="color:#64748b">{esc(txt[:40])}</span></li>' for cd, name, txt, rr, (lab, lc), v in rows)
    return (f'<section id="stocks"><style>#stocks ul{{list-style:none;padding:0;margin:0}}#stocks li{{padding:6px 0;border-bottom:1px solid #e5e7eb;font-size:13.5px}}#stocks .up{{color:#15803d;font-weight:700}}#stocks .dn{{color:#dc2626;font-weight:700}}#stocks .lab{{font-size:11px;color:#fff;border-radius:9px;padding:0 7px}}</style>'
            f'<h2><span class="num">📈</span>株価×ニュース</h2><p class="lead">きょうのニュースに株価はどう反応したか（対日経の超過分が大きい順）。値動きの推移と今後のシナリオは専用ページで。</p>'
            f'<ul>{items}</ul><a class="wt-cta" href="./stocks.html" style="display:inline-block;margin-top:10px;font-weight:700">→ 株価×ニュースを見る</a></section>')
