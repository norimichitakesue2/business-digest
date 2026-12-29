"""業界構造マップ(sectors.json)の統合・アーカイブ。
使い方: python3 sec_compact.py <groups.json> [--limit 45] [--cut-days 60] [--dry]
groups.json = {"<業界key>":[["代表ノードid","新しい見出し",["統合するノードid",...]], ...], "_keep":{"<key>":["残すid",...]}}
- 統合: メンバーを代表ノードにまとめる（エッジ付け替え・企業/別名の和集合・最新メンバーの補足とsentを採用）。
- アーカイブ: 統合後もノードが limit を超える業界だけ、日付付きノードのうち最終更新（id末尾MMDDかmeta.updated）が cut-days より古く、_keep に無いものを archive に移す。土台ノード（日付なしid）は残す。
- 列ごとにyを詰め直す。統合・アーカイブしたノードは各業界の archive に残る。"""
import json,re,sys,datetime
args=sys.argv[1:]; DRY='--dry' in args
def opt(n,d):
    return int(args[args.index(n)+1]) if n in args else d
LIMIT=opt('--limit',45); CUTD=opt('--cut-days',60)
gp=[a for a in args if a.endswith('.json')]
GR=json.load(open(gp[0])) if gp else {}
KEEP=GR.pop('_keep',{})
TODAY=datetime.date.today()
s=json.load(open('sectors.json'))
def did(nid):
    m=re.search(r'(\d{2})(\d{2})$',nid.replace('_',''))
    if not m: return None
    mo,da=int(m.group(1)),int(m.group(2))
    if not(1<=mo<=12 and 1<=da<=31): return None
    y=TODAY.year if (mo,da)<=(TODAY.month,TODAY.day) else TODAY.year-1
    return '%d-%02d-%02d'%(y,mo,da)
CUT=(TODAY-datetime.timedelta(days=CUTD)).isoformat()
tot0=tot1=0; errs=[]
for x in s['sectors']:
    k=x['key']; N=x['flow']['nodes']; E=x['flow']['edges']; M=x.setdefault('meta',{})
    tot0+=len(N); remap={}; arch={}
    def eff(i): return max([d for d in (did(i),M.get(i,{}).get('updated')) if d] or ['0000'])
    for rep,title,mem in GR.get(k,[]):
        if rep not in N: errs.append((k,rep)); continue
        ids=[i for i in [rep]+mem if i in N]; errs+=[(k,i) for i in mem if i not in N]
        newest=max(ids,key=eff); nv=N[newest]; rv=N[rep]
        rv[2]=nv[2]; rv[4]=nv[4]
        rm=M.setdefault(rep,{"companies":[],"aliases":[]}); rm.setdefault("companies",[]); rm.setdefault("aliases",[])
        if title and title!=rv[3]:
            if rv[3] not in rm['aliases']: rm['aliases'].append(rv[3])
            rv[3]=title
        have={(c[0] if isinstance(c,list) else c) for c in rm['companies']}
        for i in ids:
            if i==rep: continue
            mm=M.get(i,{})
            for c in mm.get('companies',[]):
                nm=c[0] if isinstance(c,list) else c
                if nm not in have and len(rm['companies'])<10: rm['companies'].append(c); have.add(nm)
            for a in mm.get('aliases',[])+[N[i][3]]:
                if a not in rm['aliases']: rm['aliases'].append(a)
            remap[i]=rep; arch[i]=(N[i],mm)
        for f in ('desc','why'):
            if M.get(newest,{}).get(f): rm[f]=M[newest][f]
        rm['updated']=max(eff(i) for i in ids)
        rm['merged']=sorted(set(rm.get('merged',[])+[i for i in ids if i!=rep]))
    left=len(N)-len(remap)
    if left>LIMIT:
        keep=set(KEEP.get(k,[]))|{g[0] for g in GR.get(k,[])}
        for nid in N:
            if nid in remap or nid in keep or did(nid) is None: continue
            if eff(nid)<CUT: remap[nid]=None; arch[nid]=(N[nid],M.get(nid,{}))
    for i in remap: N.pop(i,None); M.pop(i,None)
    newE=[]; seen=set(); archE=[]
    for e in E:
        a=remap.get(e[0],e[0]); b=remap.get(e[1],e[1])
        if a is None or b is None or a not in N or b not in N: archE.append(e); continue
        if a==b or N[a][0]>N[b][0] or (a,b) in seen: continue
        seen.add((a,b)); newE.append([a,b]+e[2:])
    x['flow']['edges']=newE
    for col in (1,2,3,4):
        ids=sorted([i for i,v in N.items() if v[0]==col],key=lambda i:N[i][1])
        for j,i in enumerate(ids): N[i][1]=40+84*j
    if arch:
        A=x.setdefault('archive',{"nodes":{},"meta":{},"edges":[]})
        for i,(v,mm) in arch.items():
            A['nodes'][i]=v; mm=dict(mm); mm['archived']=TODAY.isoformat()
            if remap.get(i): mm['merged_into']=remap[i]
            A['meta'][i]=mm
        A['edges']+=archE
    tot1+=len(N)
    flag=' ← 上限超' if len(N)>LIMIT else ''
    if arch or flag: print(f"{k:14s} {len(N):3d} nodes (統合・アーカイブ {len(arch)}){flag}")
print('total',tot0,'->',tot1,'| missing',errs)
if not DRY: json.dump(s,open('sectors.json','w'),ensure_ascii=False,indent=1); print('saved')
