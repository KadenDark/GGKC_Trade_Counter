"""Build the GGKC trade counter price lists from TCGCSV. Usage: python3 tools/refresh_prices.py OUT_DIR
Safe to run again: finished sets are cached in OUT_DIR_cache, so a stopped run picks up where it left off.
Rows: [productId, name, set index, number, printing, market, market 30 days ago, market 90 days ago,
       days the market price changed, TCG Direct low, TCG low,
       days since the market price last moved, market price before that move]. index.json "days" is how many day to day comparisons that count is out of.
Past price files are kept in OUT_DIR_history. TCGCSV limits how many can be downloaded at once, so each run
adds a few missing days and stops politely when told to wait.
Needs: pip install py7zr requests --break-system-packages"""
import datetime, glob, json, os, sys, tempfile, time
import py7zr, requests
API = os.environ.get('TCGCSV_BASE', 'https://tcgcsv.com/tcgplayer')
ARCHIVE = os.environ.get('TCGCSV_ARCHIVE', 'https://tcgcsv.com/archive/tcgplayer')
PAUSE = float(os.environ.get('PAUSE', '0.1'))
GAP = float(os.environ.get('GAP', '6'))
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

def fetch(d):
    """Price file for one date, from the history folder or TCGCSV. Returns None if it is not available."""
    global budget
    f = f'{hist}/{d}.7z'
    if os.path.exists(f): return f
    if budget <= 0: return None
    budget -= 1
    time.sleep(GAP)
    r = web.get(f'{ARCHIVE}/prices-{d}.ppmd.7z', timeout=300)
    if r.status_code == 429: budget = 0
    if r.status_code != 200 or r.content[:2] != b'7z':
        print('no price file for', d, r.status_code, flush=True); return None
    open(f + '.tmp', 'wb').write(r.content); os.replace(f + '.tmp', f)
    return f

def read(f, cids, key='marketPrice'):
    m = {}
    with tempfile.TemporaryDirectory() as t:
        with py7zr.SevenZipFile(f) as z:
            z.extract(t, targets=[n for n in z.getnames() if n.endswith('/prices') and n.split('/')[1] in cids])
        for n in glob.glob(f'{t}/*/*/*/prices'):
            for p in json.load(open(n))['results']:
                m.setdefault(p['productId'], {})[p.get('subTypeName') or ''] = p.get(key)
    return m

def ago(days): return (today - datetime.timedelta(days=days)).isoformat()

def archive(days, cids):
    """All market prices from about `days` ago, trying up to 3 days earlier."""
    for back in range(4):
        f = fetch(ago(days + back))
        if f:
            m = read(f, cids)
            if m: print('prices from', ago(days + back), len(m), 'products', flush=True); return ago(days + back), m
    sys.exit(f'No price file found for {days} days ago. Nothing was written.')

out = sys.argv[1].rstrip('/'); cache = out + '_cache'; hist = out + '_history'
os.makedirs(out, exist_ok=True); os.makedirs(cache, exist_ok=True); os.makedirs(hist, exist_ok=True)
today = datetime.datetime.now(datetime.timezone.utc).date(); budget = 12; WINDOW = 30
cats = {c['name']: c['categoryId'] for c in get('categories')}
ids = {str(cats[c]) for c in GAMES}
day, now = archive(0, ids); _, ago30 = archive(30, ids); _, ago90 = archive(90, ids)
direct = read(fetch(day), ids, 'directLowPrice'); low = read(fetch(day), ids, 'lowPrice')
# Count the days each price changed, comparing only back to back days
for n in range(1, WINDOW + 1): fetch(ago(n))
moves, seen, last, days, before = {}, {}, {}, 0, None
newest = datetime.date.fromisoformat(day)
for n in range(WINDOW + 1, -1, -1):
    f = f'{hist}/{ago(n)}.7z'
    after = read(f, ids) if os.path.exists(f) else None
    if before is not None and after is not None:
        days += 1
        for pid, subs in after.items():
            old = before.get(pid, {})
            for sub, m in subs.items():
                if m is None or old.get(sub) is None: continue
                k = pid, sub; seen[k] = seen.get(k, 0) + 1
                if m != old[sub]: moves[k] = moves.get(k, 0) + 1; last[k] = (newest - datetime.date.fromisoformat(ago(n))).days, old[sub]
    before = after
print('price activity over', days, 'days', flush=True)
for f in glob.glob(f'{hist}/*.7z'):
    if os.path.basename(f)[:10] < ago(WINDOW + 4): os.remove(f)
asof = int(datetime.datetime.fromisoformat(day + 'T20:00:00+00:00').timestamp() * 1000)
index = {'asof': asof, 'source': 'tcgcsv.com', 'days': days, 'games': {}}; files = {}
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
                rows.append([pid, name, i, num, sub, m, ago30.get(pid, {}).get(sub), ago90.get(pid, {}).get(sub),
                             moves.get((pid, sub), 0) if days and seen.get((pid, sub)) == days else None, direct.get(pid, {}).get(sub), low.get(pid, {}).get(sub),
                             *last.get((pid, sub), (None, None))])
    if len(rows) < (0 if 'TCGCSV_BASE' in os.environ else least): sys.exit(f'{label}: only {len(rows)} printings, which looks wrong. Nothing was written.')
    files[slug] = rows; index['games'][label] = {'file': f'prices/{slug}.json', 'sets': sets, 'codes': codes, 'count': len(rows)}
    print(label, len(sets), 'sets,', len(rows), 'printings,', sum(r[5] is not None for r in rows), 'priced,', sum(r[5] is not None and r[6] is not None for r in rows), 'with a trend', flush=True)
for slug, rows in files.items():
    with open(f'{out}/{slug}.json', 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows) + '\n]')
json.dump(index, open(f'{out}/index.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('DONE', day, flush=True)
