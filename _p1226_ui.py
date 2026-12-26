import re
s=open('ui_polish.py',encoding='utf-8').read()
i=s.index('FLOW_JS = """'); j=s.index('"""',s.index('<script id="uip-flow">'))+3
NEW='''FLOW_JS = """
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
 function idxOf(g){ var m=(g.getAttribute('onclick')||'').match(/bnShowPop\\((\\d+)\\)/); return m?+m[1]:null; }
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
"""'''
s=s[:i]+NEW+s[j:]
CSSADD='''/* flow maps: tap to pin the highlight, details via the bottom bar */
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
/* dense flow diagrams'''
assert s.count('/* dense flow diagrams')==1
s=s.replace('/* dense flow diagrams',CSSADD,1)
s=s.replace("""    if 'class="bflow dense' in html:""","""    if 'class="bflow' in html:""",1)
open('ui_polish.py','w',encoding='utf-8').write(s)
b=open('build_digest.py',encoding='utf-8').read()
old='<b>各ノードをタップすると関連ニュースをポップアップ表示</b>します。'
assert old in b
b=b.replace(old,'<b>ノードをタップすると関係するつながりを光らせたまま固定し、下に出る「詳細を見る」で関連ニュースを表示</b>します。')
open('build_digest.py','w',encoding='utf-8').write(b)
print('ok')
