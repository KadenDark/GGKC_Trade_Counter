"""Build the GGKC trade counter price lists from TCGCSV. Usage: python3 tools/refresh_prices.py OUT_DIR
Safe to run again: finished sets are cached in OUT_DIR_cache, so a stopped run picks up where it left off.
Rows: [productId, name, set index, number, printing, market, market 30 days ago, market 90 days ago].
Needs: pip install py7zr requests --break-system-packages"""
import datetime, glob, json, os, sys, tempfile, time
import py7zr, requests
API = os.environ.get('TCGCSV_BASE', 'https://tcgcsv.com/tcgplayer')
ARCHIVE = os.environ.get('TCGCSV_ARCHIVE', 'https://tcgcsv.com/archive/tcgplayer')
PAUSE = float(os.environ.get('PAUSE', '0.1'))
GAMES = {'Magic': ('Magic', 'magic', 50000), 'Pokemon': ('Pokémon', 'pokemon', 15000), 'One Piece Card Game': ('One Piece', 'onepiece', 2000)}
web = requests.Session(); web.headers['User-Agent'] = 'GGKCTradeCounter/1.0.0'

def get(path):
    for n in range(4):
        try:
            time.sleep(PAUSE)
            r = web.get(f'{API}/{path}', timeout=60); r.raise_for_status()
            return r.json()['results']
        except Exception:
            if n == 3: raise
            time.sleep(2 ** n)

def archive(days, cids):
    """All market prices from about `days` ago, trying up to 3 days earlier."""
    for back in range(4):
        d = (datetime.datetime.now(datetime.timezone.utc).date() - datetime.timedelta(days=days + back)).isoformat()
        try:
            r = web.get(f'{ARCHIVE}/prices-{d}.ppmd.7z', timeout=300); r.raise_for_status()
            with tempfile.TemporaryDirectory() as t:
                open(f'{t}/a.7z', 'wb').write(r.content)
                with py7zr.SevenZipFile(f'{t}/a.7z') as z:
                    z.extract(f'{t}/x', targets=[n for n in z.getnames() if n.endswith('/prices') and n.split('/')[1] in cids])
                m = {}
                for n in glob.glob(f'{t}/x/*/*/*/prices'):
                    for p in json.load(open(n))['results']:
                        m.setdefault(p['productId'], {})[p.get('subTypeName') or ''] = p.get('marketPrice')
            if not m: raise ValueError('empty')
            print('prices from', d, len(m), 'products', flush=True)
            return d, m
        except Exception as e:
            print('no archive for', d, repr(e)[:100], flush=True)
    sys.exit(f'No price archive found for {days} days ago. Nothing was written.')

out = sys.argv[1].rstrip('/'); cache = out + '_cache'
os.makedirs(out, exist_ok=True); os.makedirs(cache, exist_ok=True)
cats = {c['name']: c['categoryId'] for c in get('categories')}
ids = {str(cats[c]) for c in GAMES}
day, now = archive(0, ids); _, ago30 = archive(30, ids); _, ago90 = archive(90, ids)
asof = int(datetime.datetime.fromisoformat(day + 'T20:00:00+00:00').timestamp() * 1000)
index = {'asof': asof, 'source': 'tcgcsv.com', 'games': {}}; files = {}
for cat, (label, slug, least) in GAMES.items():
    cid, sets, codes, rows = cats[cat], [], [], []
    for g in get(f'{cid}/groups'):
        f = f"{cache}/{g['groupId']}.json"
        if os.path.exists(f): items = json.load(open(f))
        else:
            items = []
            for p in get(f"{cid}/{g['groupId']}/products"):
                ext = {e['name']: e['value'] for e in p.get('extendedData') or []}
                if ext.get('Number') or ext.get('Rarity'): items.append([p['productId'], p['name'], ext.get('Number', '')])
            json.dump(items, open(f + '.tmp', 'w')); os.replace(f + '.tmp', f)
        i = len(sets); sets.append(g['name']); codes.append(g.get('abbreviation') or '')
        for pid, name, num in items:
            for sub, m in (now.get(pid) or {'': None}).items():
                rows.append([pid, name, i, num, sub, m, ago30.get(pid, {}).get(sub), ago90.get(pid, {}).get(sub)])
    if len(rows) < (0 if 'TCGCSV_BASE' in os.environ else least): sys.exit(f'{label}: only {len(rows)} printings, which looks wrong. Nothing was written.')
    files[slug] = rows; index['games'][label] = {'file': f'prices/{slug}.json', 'sets': sets, 'codes': codes, 'count': len(rows)}
    print(label, len(sets), 'sets,', len(rows), 'printings,', sum(r[5] is not None for r in rows), 'priced,', sum(r[5] is not None and r[6] is not None for r in rows), 'with a trend', flush=True)
for slug, rows in files.items():
    with open(f'{out}/{slug}.json', 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows) + '\n]')
json.dump(index, open(f'{out}/index.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('DONE', day, flush=True)
