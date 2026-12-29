import json,re,sys
sys.path.insert(0,'.')
from _sec_groups import G,KEEP,KEEP_ALL
DRY='--dry' in sys.argv
s=json.load(open('sectors.json'))
def dt(nid):
    m=re.search(r'(\d{2})(\d{2})$',nid.replace('_',''))
    if not m: return None
    mo,da=int(m.group(1)),int(m.group(2))
    return '2026-%02d-%02d'%(mo,da) if 1<=mo<=12 and 1<=da<=31 else None
CUT='2026-12-01'; TODAY='2026-12-29'
tot0=tot1=0; errs=[]
for x in s['sectors']:
    k=x['key']; N=x['flow']['nodes']; E=x['flow']['edges']; M=x.setdefault('meta',{})
    tot0+=len(N)
    remap={}; arch_nodes={}; arch_meta={}
    for rep,title,mem in G.get(k,[]):
        ids=[i for i in [rep]+mem if i in N]
        miss=[i for i in [rep]+mem if i not in N]
        if miss: errs.append((k,miss))
        if rep not in N: continue
        newest=max(ids,key=lambda i:(dt(i) or '0000'))
        rv=list(N[rep]); nv=N[newest]
        rv[2]=nv[2]; rv[3]=title; rv[4]=nv[4]
        rm=M.setdefault(rep,{"companies":[],"aliases":[]}); rm.setdefault("companies",[]); rm.setdefault("aliases",[])
        have={(c[0] if isinstance(c,list) else c) for c in rm['companies']}
        for i in ids:
            if i==rep: continue
            mm=M.get(i,{})
            for c in mm.get('companies',[]):
                nm=c[0] if isinstance(c,list) else c
                if nm not in have and len(rm['companies'])<10: rm['companies'].append(c); have.add(nm)
            for a in mm.get('aliases',[])+[N[i][3]]:
                if a not in rm['aliases']: rm['aliases'].append(a)
            remap[i]=rep; arch_nodes[i]=N[i]+[]; 
            if i in M: arch_meta[i]=M[i]
        if N[rep][3] not in rm['aliases']: rm['aliases'].append(N[rep][3])
        nm=M.get(newest,{})
        for f in ('desc','why'):
            if nm.get(f): rm[f]=nm[f]
        rm['merged']=sorted(set(rm.get('merged',[])+[i for i in ids if i!=rep]))
        N[rep]=rv
    keep=set(KEEP.get(k,[]))
    for nid in list(N):
        if nid in remap: continue
        d=dt(nid)
        if k in KEEP_ALL or d is None or d>=CUT or nid in keep or nid in [g[0] for g in G.get(k,[])]: continue
        remap[nid]=None; arch_nodes[nid]=N[nid]
        if nid in M: arch_meta[nid]=M[nid]
    for i in remap:
        N.pop(i,None); M.pop(i,None)
    newE=[]; seen=set(); archE=[]
    for e in E:
        a=remap.get(e[0],e[0]) if e[0] in remap else e[0]; b=remap.get(e[1],e[1]) if e[1] in remap else e[1]
        if a is None or b is None or a not in N or b not in N: archE.append(e); continue
        if a==b or N[a][0]>N[b][0]: continue
        sig=(a,b)
        if sig in seen: continue
        seen.add(sig); newE.append([a,b]+e[2:])
    x['flow']['edges']=newE
    # 再配置: 列ごとに旧y順で詰める
    for col in (1,2,3,4):
        ids=sorted([i for i,v in N.items() if v[0]==col],key=lambda i:N[i][1])
        for j,i in enumerate(ids): N[i][1]=40+84*j
    if arch_nodes:
        A=x.setdefault('archive',{"nodes":{},"meta":{},"edges":[]})
        for i,v in arch_nodes.items(): A['nodes'][i]=v+[]; 
        for i,v in arch_nodes.items():
            A['meta'].setdefault(i,arch_meta.get(i,{}))
            A['meta'][i]['archived']=TODAY
            if remap.get(i): A['meta'][i]['merged_into']=remap[i]
        A['edges']+=archE
    tot1+=len(N)
    cols={c:sum(1 for v in N.values() if v[0]==c) for c in (1,2,3,4)}
    print(f"{k:14s} {len(N):3d} nodes {len(newE):3d} edges  cols {cols}  archived {len(arch_nodes)}")
print('total',tot0,'->',tot1); print('missing',errs)
if not DRY: json.dump(s,open('sectors.json','w'),ensure_ascii=False,indent=1); print('saved')
