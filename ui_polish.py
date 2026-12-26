# -*- coding: utf-8 -*-
"""UI polish post-processor for the BusinessDigest site.

Runs after all renderers (build_digest.py calls apply(outdir) at the end).
Idempotent: each injected block is wrapped in <!--uip:*--> markers and is
replaced, not duplicated, when a page is processed again.

What it does
- Shared sticky site navigation on every page (current page highlighted,
  horizontal scroll on phones).
- Mobile layout fixes (network page grid, wide tables).
- stocks.html: show only the most recent stock cards at first (search and
  "show all" reveal the rest) and fold long event lists.
- sectors.html: show one sector at a time (summary + the chosen sector)
  instead of rendering all 22 value chains at once.
"""
import os, re, glob

NAV = [
    ("index.html", "ダッシュボード"),
    ("latest.html", "日次ダイジェスト"),
    ("world.html", "世界の流れ"),
    ("stocks.html", "株価×ニュース"),
    ("network.html", "企業のつながり"),
    ("sectors.html", "業界構造マップ"),
    ("deepdives.html", "掘り下げ"),
    ("companies.html", "企業分析"),
    ("predictions.html", "今後の予測"),
    ("updates.html", "更新ログ"),
]

CSS = """
<style id="uip-css">
html{scroll-padding-top:56px;-webkit-text-size-adjust:100%}
.uipnav{position:sticky;top:0;z-index:50;background:rgba(15,23,42,.96);backdrop-filter:saturate(1.4) blur(6px);-webkit-backdrop-filter:saturate(1.4) blur(6px);border-bottom:1px solid rgba(255,255,255,.08)}
.uipnav .in{max-width:1240px;margin:0 auto;display:flex;align-items:center;gap:6px;padding:0 14px;height:44px}
.uipnav .brand{font:700 12px/1 -apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;letter-spacing:.08em;color:#fff;text-decoration:none;white-space:nowrap;margin-right:8px}
.uipnav .brand span{color:#93c5fd}
.uipnav .links{display:flex;gap:2px;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch;mask-image:linear-gradient(90deg,#000 92%,transparent);-webkit-mask-image:linear-gradient(90deg,#000 92%,transparent);padding-right:24px}
.uipnav .links::-webkit-scrollbar{display:none}
.uipnav .links a{flex:none;font:500 12.5px/1 -apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;color:#cbd5e1;text-decoration:none;padding:8px 10px;border-radius:7px;white-space:nowrap}
.uipnav .links a:hover{background:rgba(255,255,255,.08);color:#fff}
.uipnav .links a.on{background:#fff;color:#0f172a;font-weight:700}
@media(max-width:640px){.uipnav .brand{display:none}.uipnav .in{padding:0 8px}}
/* the old per-page "back to dashboard" links are replaced by the bar */
.home:has(> a[href="./index.html"]:only-child){display:none}
/* mobile fixes */
@media(max-width:860px){
 .row1,.row2{grid-template-columns:minmax(0,1fr)!important}
 header,.bar{padding-left:14px!important;padding-right:14px!important}
 .wrap{padding-left:12px;padding-right:12px}
 input[type=search]{max-width:100%}
}
table.mx{display:block;overflow-x:auto;max-width:100%}
.card{min-width:0}
/* 6-column "news x stock reaction" tables become cards on phones */
@media(max-width:640px){
 .sttab .tw,.tw:has(> table.uip-st){overflow:visible}
 .sttab thead,table.uip-st thead{display:none}
 .sttab table,.sttab tbody,table.uip-st,table.uip-st tbody{display:block;width:100%}
 .sttab tr,table.uip-st tr{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:3px 12px;padding:10px 0;border-bottom:1px solid #e5e7eb;align-items:start}
 .sttab td,table.uip-st td{border:0!important;padding:0!important}
 .sttab td:nth-child(1),table.uip-st td:nth-child(1){grid-column:1;grid-row:1}
 .sttab td:nth-child(3),table.uip-st td:nth-child(3){grid-column:2;grid-row:1}
 .sttab td:nth-child(4),table.uip-st td:nth-child(4){grid-column:3;grid-row:1}
 .sttab td:nth-child(3)::before,table.uip-st td:nth-child(3)::before{content:"当日 ";font-size:10px;color:#94a3b8}
 .sttab td:nth-child(4)::before,table.uip-st td:nth-child(4)::before{content:"対日経 ";font-size:10px;color:#94a3b8}
 .sttab td:nth-child(2),table.uip-st td:nth-child(2),.sttab td:nth-child(5),table.uip-st td:nth-child(5),.sttab td:nth-child(6),table.uip-st td:nth-child(6){grid-column:1/-1}
 .sttab td:nth-child(6),table.uip-st td:nth-child(6){font-size:12px;color:#64748b}
}
/* flow maps: tap to pin the highlight, details via the bottom bar */
svg.bflow .fe,svg.bflow .elab,svg.bflow .fnode{transition:opacity .12s}
svg.bflow.hl .fe{opacity:.06}
svg.bflow.hl .fe.on{opacity:1;stroke-width:2.6}
svg.bflow.hl .elab{opacity:.12}
svg.bflow.hl .elab.on{opacity:1}
svg.bflow.hl .fnode{opacity:.28}
svg.bflow.hl .fnode.on{opacity:1}
svg.bflow .fnode.sel rect:first-child{stroke:#2563eb;stroke-width:3}
.uip-selbar{position:fixed;left:50%;bottom:calc(14px + env(safe-area-inset-bottom));transform:translate(-50%,160%);display:flex;align-items:center;gap:10px;max-width:min(560px,94vw);background:#0f172a;color:#fff;border-radius:999px;padding:8px 8px 8px 18px;box-shadow:0 10px 30px rgba(15,23,42,.3);z-index:55;transition:transform .18s}
.uip-selbar.on{transform:translate(-50%,0)}
.uip-selbar .t{font-size:13px;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0;flex:1}
.uip-selbar .go{border:0;background:#2563eb;color:#fff;border-radius:999px;padding:8px 16px;font-size:13px;font-weight:700;cursor:pointer;white-space:nowrap}
.uip-selbar .x{border:0;background:rgba(255,255,255,.14);color:#fff;width:32px;height:32px;border-radius:50%;font-size:16px;line-height:1;cursor:pointer;flex:none}
/* dense flow diagrams (overall map, sector maps): faint lines, focus on hover */
svg.dense .fe{opacity:.16;stroke-width:1.3;transition:opacity .12s}
svg.dense .fe.fnew{opacity:.62;stroke-width:2}
svg.dense .elab{display:none}
svg.dense.hl .fe{opacity:.04}
svg.dense.hl .fe.on{opacity:1;stroke-width:2.6}
svg.dense.hl .elab.on{display:inline}
svg.dense .fnode{transition:opacity .12s}
svg.dense.hl .fnode{opacity:.28}
svg.dense.hl .fnode.on{opacity:1}
.uip-dnote{font-size:12px;color:#64748b;margin:6px 2px 0}
.uip-dnote b{font-weight:600;color:#334155}
/* stocks.html: first cards only + folded event lists */
body:not(.uip-all) #cards .sc.uip-lim{display:none!important}
.uip-more{display:block;margin:16px auto 0;border:1px solid #cbd5e1;background:#fff;color:#0f172a;border-radius:999px;padding:9px 22px;font-size:13px;font-weight:600;cursor:pointer}
.uip-more:hover{background:#f1f5f9}
.evl.uip-fold li.uip-x{display:none}
.evl .uip-evm{list-style:none;font-size:12px;color:#2563eb;cursor:pointer;padding:5px 0;border:0}
/* sectors.html: one sector at a time */
body.uip-one section[id^="sec-"]:not(.uip-show){display:none}
.uip-secbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:10px 0 0;font-size:12.5px;color:#64748b}
.uip-secbar button{border:1px solid #cbd5e1;background:#fff;border-radius:999px;padding:5px 12px;font-size:12px;cursor:pointer;color:#0f172a}
.uipnav .links a:focus-visible,.uip-more:focus-visible{outline:2px solid #93c5fd;outline-offset:2px}
@media (prefers-color-scheme:dark){.uip-more,.uip-secbar button{background:#1b1e24;color:#e8eaee;border-color:#2c313a}}
</style>
"""

STOCKS_JS = """
<script id="uip-stocks">
(function(){
 var LIM=24, cards=[].slice.call(document.querySelectorAll('#cards .sc'));
 if(!cards.length) return;
 cards.forEach(function(c,i){ if(i>=LIM) c.classList.add('uip-lim'); });
 var grid=document.getElementById('cards');
 if(cards.length>LIM && grid){
  var b=document.createElement('button'); b.className='uip-more'; b.type='button';
  b.textContent='ほかの銘柄も表示（残り'+(cards.length-LIM)+'銘柄）';
  b.onclick=function(){document.body.classList.add('uip-all'); b.remove();};
  grid.parentNode.insertBefore(b, grid.nextSibling);
  var q=document.getElementById('q');
  var sync=function(){ var t=q&&q.value.trim(); var mk=document.querySelector('#mk button.on');
    var filtered=!!t || (mk && mk.dataset.m && mk.dataset.m!=='all');
    document.body.classList.toggle('uip-all', filtered || !document.body.contains(b));
    b.style.display=filtered?'none':''; };
  if(q) q.addEventListener('input', sync);
  [].forEach.call(document.querySelectorAll('#mk button'), function(x){ x.addEventListener('click', function(){ setTimeout(sync,0); }); });
  if(location.hash && location.hash.indexOf('#s-')===0){ document.body.classList.add('uip-all'); var t=document.getElementById(location.hash.slice(1)); if(t) setTimeout(function(){t.scrollIntoView();},0); }
 }
 [].forEach.call(document.querySelectorAll('.evl'), function(ul){
  var li=[].slice.call(ul.children); if(li.length<=5) return;
  li.forEach(function(x,i){ if(i>=4) x.classList.add('uip-x'); });
  ul.classList.add('uip-fold');
  var m=document.createElement('li'); m.className='uip-evm'; m.textContent='＋ 過去のニュースをあと'+(li.length-4)+'件';
  m.onclick=function(){ ul.classList.remove('uip-fold'); m.remove(); };
  ul.appendChild(m);
 });
})();
</script>
"""

SECTORS_JS = """
<script id="uip-sectors">
(function(){
 var secs=[].slice.call(document.querySelectorAll('section[id^="sec-"]'));
 if(!secs.length) return;
 document.body.classList.add('uip-one');
 var ov=document.getElementById('overview');
 var bar=document.createElement('div'); bar.className='uip-secbar';
 bar.innerHTML='<span>カードか上の業界名を選ぶと、その業界の構造図を表示します。</span><button type="button">すべての業界を並べて表示</button>';
 bar.querySelector('button').onclick=function(){ document.body.classList.remove('uip-one'); bar.remove(); };
 if(ov){ var g=ov.querySelector('.ovgrid'); if(g) ov.insertBefore(bar,g); }
 function show(){
  var h=decodeURIComponent(location.hash||''), hit=null;
  if(h.indexOf('#sec-')===0){ hit=document.getElementById(h.slice(1)); }
  else if(h && h!=='#overview'){ var el=document.getElementById(h.slice(1)); if(el){ hit=el.closest('section[id^="sec-"]'); } }
  secs.forEach(function(s){ s.classList.toggle('uip-show', s===hit); });
  [].forEach.call(document.querySelectorAll('nav.toc a'), function(a){ a.classList.toggle('on', hit && a.getAttribute('href')==='#'+hit.id); });
  if(hit) setTimeout(function(){ var t=document.getElementById(h.slice(1)); (t||hit).scrollIntoView(); },0);
 }
 window.addEventListener('hashchange', show); show();
})();
</script>
"""

FLOW_JS = """
<script id="uip-flow">
(function(){
 var svgs=[].slice.call(document.querySelectorAll('svg.bflow'));
 if(!svgs.length) return;
 svgs.forEach(function(sv){
  var host=sv.parentNode; if(!host||!host.parentNode||host.parentNode.querySelector(':scope > .uip-dnote')) return;
  var n=document.createElement('div'); n.className='uip-dnote';
  n.innerHTML=(sv.classList.contains('dense')?'<b>濃い線</b>＝最近加わったつながり、<b>薄い線</b>＝それ以前。':'')+'ボックスを<b>タップ（クリック）</b>するとつながりを光らせたまま固定します。下に出る<b>「詳細を見る」</b>で解説と関連ニュースを開きます。同じボックスか図の余白をもう一度タップすると解除。';
  host.parentNode.insertBefore(n, host.nextSibling);
 });
 var bar=document.createElement('div'); bar.className='uip-selbar'; bar.setAttribute('role','status');
 bar.innerHTML='<span class="t"></span><button type="button" class="go">詳細を見る</button><button type="button" class="x" aria-label="選択を解除">×</button>';
 document.body.appendChild(bar);
 var sel=null;
 function clear(sv){ sv.classList.remove('hl'); [].forEach.call(sv.querySelectorAll('.on,.sel'),function(x){x.classList.remove('on');x.classList.remove('sel')}); }
 function focus(sv,id){
  clear(sv); sv.classList.add('hl');
  var keep={}; keep[id]=1;
  [].forEach.call(sv.querySelectorAll('.fe,.elab'),function(e){
   var f=e.getAttribute('data-f'),t=e.getAttribute('data-t');
   if(f===id||t===id){ e.classList.add('on'); keep[f]=1; keep[t]=1; }
  });
  [].forEach.call(sv.querySelectorAll('.fnode'),function(g){ if(keep[g.getAttribute('data-n')]) g.classList.add('on'); });
 }
 function idxOf(g){ var m=(g.getAttribute('onclick')||'').match(/bnShowPop\((\d+)\)/); return m?+m[1]:null; }
 function select(sv,g){
  if(sel&&sel.sv!==sv) clear(sel.sv);
  focus(sv,g.getAttribute('data-n')); g.classList.add('sel');
  var idx=idxOf(g), p=(window.__BNPOPS__||[])[idx]||{};
  sel={sv:sv,g:g,idx:idx};
  bar.querySelector('.t').textContent=p.t||'';
  bar.querySelector('.go').style.display=(idx===null)?'none':'';
  bar.classList.add('on');
 }
 function unselect(){ if(!sel) return; clear(sel.sv); sel=null; bar.classList.remove('on'); }
 bar.querySelector('.go').addEventListener('click',function(){ if(sel&&sel.idx!==null&&window.bnShowPop) bnShowPop(sel.idx); });
 bar.querySelector('.x').addEventListener('click',unselect);
 document.addEventListener('click',function(ev){
  var g=ev.target.closest&&ev.target.closest('svg.bflow .fnode');
  if(g){ ev.stopPropagation(); ev.preventDefault();
   if(sel&&sel.g===g){ unselect(); return; }
   select(g.ownerSVGElement||g.closest('svg'),g); return; }
  var sv=ev.target.closest&&ev.target.closest('svg.bflow');
  if(sv&&sel) unselect();
 },true);
 window.addEventListener('keydown',function(e){
  if(e.key!=='Escape') return;
  var pop=document.getElementById('bnpop');
  if(pop&&pop.classList.contains('on')) return;
  unselect();
 },true);
 document.addEventListener('mouseover',function(ev){
  if(sel) return;
  var g=ev.target.closest&&ev.target.closest('svg.bflow .fnode'); if(!g) return;
  focus(g.ownerSVGElement||g.closest('svg'), g.getAttribute('data-n'));
 });
 document.addEventListener('mouseout',function(ev){
  if(sel) return;
  var g=ev.target.closest&&ev.target.closest('svg.bflow .fnode'); if(!g) return;
  var to=ev.relatedTarget; if(to&&g.contains(to)) return;
  clear(g.ownerSVGElement||g.closest('svg'));
 });
})();
</script>
"""


def _nav_html(current, latest):
    links = []
    for href, label in NAV:
        h = href
        on = (h == current) or (h == "latest.html" and current.startswith("digest_"))
        attr = ' class="on" aria-current="page"' if on else ''
        links.append(f'<a href="./{h}"{attr}>{label}</a>')
    return ('<nav class="uipnav" aria-label="サイト内ナビゲーション"><div class="in">'
            '<a class="brand" href="./index.html">BUSINESS <span>DIGEST</span></a>'
            f'<div class="links">{"".join(links)}</div></div></nav>')


def _put(html, key, block, where):
    """Insert block wrapped in markers; replace an earlier copy if present."""
    a, b = f"<!--uip:{key}-->", f"<!--/uip:{key}-->"
    block = a + block + b
    if a in html and b in html:
        i, j = html.index(a), html.index(b) + len(b)
        return html[:i] + block + html[j:]
    if where == "head":
        return html.replace("</head>", block + "</head>", 1) if "</head>" in html else block + html
    if where == "body_start":
        m = re.search(r"<body[^>]*>", html)
        return html[:m.end()] + block + html[m.end():] if m else block + html
    if where == "body_end":
        k = html.rfind("</body>")
        return html[:k] + block + html[k:] if k >= 0 else html + block
    return html


def polish_file(path, latest):
    name = os.path.basename(path)
    try:
        html = open(path, encoding="utf-8").read()
    except Exception:
        return False
    html = _put(html, "css", CSS, "head")
    html = _put(html, "nav", _nav_html(name, latest), "body_start")
    if 'class="bflow' in html:
        html = _put(html, "flow", FLOW_JS, "body_end")
    if name == "stocks.html":
        if 'class="uip-st"' not in html:
            html = html.replace('<div class="tw"><table>', '<div class="tw"><table class="uip-st">', 1)
        html = _put(html, "stocks", STOCKS_JS, "body_end")
    if name == "sectors.html":
        html = _put(html, "sectors", SECTORS_JS, "body_end")
    open(path, "w", encoding="utf-8").write(html)
    return True


PAGES = ["index.html", "world.html", "stocks.html", "network.html", "sectors.html",
         "deepdives.html", "companies.html", "predictions.html", "updates.html"]


def apply(outdir=".", iso=None, all_digests=False):
    digs = sorted(glob.glob(os.path.join(outdir, "digest_*.html")))
    latest = os.path.basename(digs[-1]) if digs else None
    targets = [os.path.join(outdir, p) for p in PAGES]
    targets += sorted(glob.glob(os.path.join(outdir, "month-*.html")))
    if all_digests:
        targets += digs
    else:
        targets += digs[-1:]  # only the newest digest is (re)written each run
    if latest:  # stable link to the newest digest, used by the nav bar
        open(os.path.join(outdir, "latest.html"), "w", encoding="utf-8").write(
            '<!DOCTYPE html><meta charset="utf-8"><title>最新のダイジェスト</title>'
            f'<meta http-equiv="refresh" content="0;url=./{latest}">'
            f'<link rel="canonical" href="./{latest}"><a href="./{latest}">最新のダイジェストへ</a>')
    n = sum(1 for p in targets if os.path.exists(p) and polish_file(p, latest))
    return n


if __name__ == "__main__":
    import sys
    od = sys.argv[1] if len(sys.argv) > 1 else "."
    print("ui_polish:", apply(od, all_digests="--all" in sys.argv), "pages")
