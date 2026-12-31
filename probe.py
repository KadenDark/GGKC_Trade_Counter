import requests,json,os,time,gzip
os.makedirs('out',exist_ok=True);w=requests.Session();w.headers.update({'User-Agent':'GGKCTradeCounter/1.0.0','Accept':'application/json'})
o={}
def g(u,**p):
    time.sleep(.7);r=w.get(u,params=p,timeout=120);o.setdefault('calls',[]).append([r.url,r.status_code,{k:v for k,v in r.headers.items() if 'rate' in k.lower() or 'retry' in k.lower()}]);
    try:return r.json()
    except Exception:return r.text[:500]

import re
try:
    b=g('https://api.scryfall.com/bulk-data');x=next(x for x in b['data'] if x['type']=='oracle_cards');o['x']=x
    u=x.get('download_uri') or next(v for k,v in x.items() if isinstance(v,str) and 'download' in k and v.startswith('http'))
    r=w.get(u,timeout=300);d=r.content;o['dl']=[u,r.status_code,dict(r.headers),len(d)]
    if d[:2]==b'\x1f\x8b':d=gzip.decompress(d)
    C=json.loads(d) if d[:1]==b'[' else [json.loads(l) for l in d.splitlines() if l.strip()]
    R=sorted((c for c in C if c.get('edhrec_rank')),key=lambda c:c['edhrec_rank']);o['n']=[len(C),len(R)]
    o['top']=[[c['edhrec_rank'],c['name'],c.get('type_line'),c['legalities'].get('commander'),c.get('layout'),c.get('game_changer')] for c in R[:5000]];o['keys']=list(R[0])
except Exception as e:o['sf_err']=repr(e)
try:
    T=[t for t in g('https://play.limitlesstcg.com/api/tournaments',game='OP',limit=300) if t['players']>=16]
    for t in T[:36]:
        s=g(f"https://play.limitlesstcg.com/api/tournaments/{t['id']}/standings");k=[x for x in s if x.get('decklist')]
        o.setdefault('op',[]).append([t['name'],t['date'][:10],t['players'],len(s),len(k),sorted(s[0]) if s else None,k[0]['decklist'] if k else (s[0].get('deck') if s else None)])
except Exception as e:o['lt_err']=repr(e)
json.dump(o,open('out/probe.json','w'))
