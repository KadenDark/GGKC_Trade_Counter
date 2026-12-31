import requests,json,os,time,gzip
os.makedirs('out',exist_ok=True);w=requests.Session();w.headers.update({'User-Agent':'GGKCTradeCounter/1.0.0','Accept':'application/json'})
o={}
def g(u,**p):
    time.sleep(.7);r=w.get(u,params=p,timeout=120);o.setdefault('calls',[]).append([r.url,r.status_code,{k:v for k,v in r.headers.items() if 'rate' in k.lower() or 'retry' in k.lower()}]);
    try:return r.json()
    except Exception:return r.text[:500]
try:
    b=g('https://api.scryfall.com/bulk-data');o['bulk']=b['data']
    u=next(x for x in b['data'] if x['type']=='oracle_cards')['download_uri'];r=w.get(u,timeout=300);C=r.json()
    o['n']=len(C);R=sorted((c for c in C if c.get('edhrec_rank')),key=lambda c:c['edhrec_rank']);o['ranked']=len(R)
    o['top']=[[c['edhrec_rank'],c['name'],c.get('game_changer'),c.get('type_line'),c['legalities'].get('commander'),c.get('layout')] for c in R[:3000]];o['keys']=list(R[0])
except Exception as e:o['sf_err']=repr(e)
try:
    G=g('https://play.limitlesstcg.com/api/games');o['games']=G
    for q in('PTCG','OP','OPTCG'):
        T=g('https://play.limitlesstcg.com/api/tournaments',game=q,limit=300);o['t_'+q]=T
        if isinstance(T,list) and T:
            for t in sorted(T,key=lambda t:-t['players'])[:4]:
                d=g(f"https://play.limitlesstcg.com/api/tournaments/{t['id']}/details");s=g(f"https://play.limitlesstcg.com/api/tournaments/{t['id']}/standings")
                L=[x for x in s if isinstance(x,dict) and x.get('decklist')] if isinstance(s,list) else s
                o.setdefault('s_'+q,[]).append({'t':t,'dl':d.get('decklists') if isinstance(d,dict) else d,'rows':len(s),'with':len(L),'sample':[{'placing':x['placing'],'decklist':x['decklist'],'deck':x.get('deck')} for x in L[:2]] if isinstance(L,list) else L})
except Exception as e:o['lt_err']=repr(e)
json.dump(o,open('out/probe.json','w'))
