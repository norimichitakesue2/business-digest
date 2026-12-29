import json,re
from collections import Counter
s=json.load(open('sectors.json'));news=json.load(open('news.json'))
print('news range',news[-1].get('date'),news[0].get('date'))
rec=[n for n in news if n.get('date','')>='2026-11-15']
def dt(nid):
    m=re.search(r'(\d{2})(\d{2})$',nid.replace('_',''))
    return ('2026-%s-%s'%m.groups()) if m else None
st=Counter()
for x in s['sectors']:
    for nid,v in x['flow']['nodes'].items():
        d=dt(nid)
        if not d: st['base']+=1; continue
        m=x.get('meta',{}).get(nid,{})
        keys=[a for a in m.get('aliases',[])+[c[0] if isinstance(c,list) else c for c in m.get('companies',[])] if len(a)>=3]
        hit=sum(1 for n in rec if any(k in n['head']+n.get('summ','') for k in keys))
        band='recent' if d>='2026-11-28' else ('mid' if d>='2026-10-29' else 'old')
        st[band]+=1; st[band+('_hit' if hit else '_nohit')]+=1
print(st)
