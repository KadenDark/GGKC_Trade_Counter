"""Work out which printings are format staples. Usage: python3 tools/staples.py OUT_DIR
Run it after refresh_prices.py, which writes the price lists this reads. Writes OUT_DIR/staples.json.

Magic:     EDHREC popularity rank for Commander, from Scryfall's bulk data.
Pokémon:   share of Standard tournament decks that play the card, from Limitless.
One Piece: share of tournament decks that play the card, from Limitless.

Only card counts are kept from decklists, never player names. They are kept in OUT_DIR_play, because
Limitless hides some lists after a week or two. If a site is down, the last counts are used.
Set OFFLINE=1 to use only what is already kept."""
import collections, datetime, gzip, json, os, re, sys, time, unicodedata
import requests
SCRY = 'https://api.scryfall.com/bulk-data'
PLAY = 'https://play.limitlesstcg.com/api/tournaments'
KEEP = 30        # days of tournaments to count
MIN_DECKS = 100  # fewer than this and no percentages are given
CALLS = 22       # tournaments to read per game in one run. Limitless allows 50 requests in 5 minutes.
MAX_RANK, MIN_PCT = 2000, 5  # wider than the app's cutoffs, so the Rules tab can loosen them
out = sys.argv[1].rstrip('/'); keep = out + '_play'; os.makedirs(keep, exist_ok=True)
today = datetime.datetime.now(datetime.timezone.utc)
web = requests.Session(); web.headers.update({'User-Agent': 'GGKCTradeCounter/1.0.0', 'Accept': 'application/json'})

def norm(t):
    t = ''.join(c for c in unicodedata.normalize('NFD', str(t)) if not unicodedata.combining(c)).lower().replace('æ', 'ae')
    return re.sub(r'[^a-z0-9/]+', ' ', t).strip()
def base(n): return norm(re.sub(r'\s+-\s+\S*\d\S*$', '', re.sub(r'\s*[\[(].*$', '', n)))
def load(name, empty):
    try: return json.load(open(f'{keep}/{name}.json'))
    except Exception: return empty
def save(name, d):
    json.dump(d, open(f'{keep}/{name}.tmp', 'w')); os.replace(f'{keep}/{name}.tmp', f'{keep}/{name}.json')
def get(url, **q):
    time.sleep(.5); r = web.get(url, params=q, timeout=120); r.raise_for_status(); return r

def commander():
    had = load('commander', {})
    if had and (today - datetime.datetime.fromisoformat(had['at'])).days < 3: return had  # popularity moves slowly
    item = next(x for x in get(SCRY).json()['data'] if x['type'] == 'oracle_cards')
    raw = web.get(item['jsonl_download_uri'], timeout=300); raw.raise_for_status(); raw = raw.content
    if raw[:2] == b'\x1f\x8b': raw = gzip.decompress(raw)
    ranks = {}
    for l in raw.splitlines():
        if not l.strip(): continue
        c = json.loads(l); r = c.get('edhrec_rank')
        if not r or r > MAX_RANK or c['legalities'].get('commander') != 'legal' or c['type_line'].startswith('Basic'): continue
        for n in {c['name'], c['name'].split(' // ')[0]}: ranks[norm(n)] = min(r, ranks.get(norm(n), r))
    if len(ranks) < 500: raise ValueError(f'only {len(ranks)} ranked cards')
    had = {'at': today.isoformat(), 'ranks': ranks}; save('commander', had); return had

BASIC = re.compile(r'^(basic )?(grass|fire|water|lightning|psychic|fighting|darkness|metal|fairy|dragon) energy$')
def cards(game, deck):
    """The different cards in one deck, as keys that can be matched to the price list."""
    if game == 'OP':
        L = [deck.get('leader')] if isinstance(deck.get('leader'), dict) else []
        for k, v in deck.items():
            if isinstance(v, list): L += v
        return {f"{c['set']}-{c['number']}" for c in L if c.get('set') and c.get('number')}
    K = set()
    for k, v in deck.items():
        for c in v if isinstance(v, list) else []:
            n = norm(c.get('name', ''))
            if BASIC.match(n): continue
            K.add(f"P|{c['set']}|{str(c['number']).lstrip('0')}|{n}" if k == 'pokemon' else 'T|' + n)
    return K

def decks(game, least):
    had = load(game, {}); err = None
    if not os.environ.get('OFFLINE'):
        try:
            T = get(PLAY, game=game, limit=300).json(); old = (today - datetime.timedelta(days=KEEP)).isoformat(); done = (today - datetime.timedelta(hours=12)).isoformat()
            T = [t for t in T if old < t['date'] < done and t['players'] >= least and t['id'] not in had and (game == 'OP' or t['format'] == 'STANDARD')]
            # One Piece lists get hidden, so newest first. Pokémon has plenty, so biggest first.
            for t in sorted(T, key=lambda t: t['date'] if game == 'OP' else t['players'], reverse=True)[:CALLS]:
                S = [x['decklist'] for x in get(f"{PLAY}/{t['id']}/standings").json() if isinstance(x.get('decklist'), dict) and x['decklist']]
                if len(S) < 8: continue
                n = collections.Counter(k for d in S for k in cards(game, d)); had[t['id']] = {'date': t['date'], 'decks': len(S), 'cards': n}
        except Exception as e: err = repr(e)
    old = (today - datetime.timedelta(days=KEEP)).isoformat(); had = {i: t for i, t in had.items() if t['date'] > old}; save(game, had)
    N = sum(t['decks'] for t in had.values()); C = collections.Counter()
    for t in had.values(): C.update(t['cards'])
    print(game, len(had), 'events,', N, 'decks', err or '', flush=True)
    return {'events': len(had), 'decks': N, 'pct': {k: v / N * 100 for k, v in C.items()} if N >= MIN_DECKS else {}}

index = json.load(open(f'{out}/index.json', encoding='utf-8')); result = {}
def rows(label):
    g = index['games'][label]; R = json.load(open(f"{out}/{os.path.basename(g['file'])}", encoding='utf-8'))
    # Gold bordered, 30th Anniversary, oversize and art cards share a name with the real card but cannot be played in events
    bad = re.compile(r"World Championship|Collector.s Edition|Art Series|Oversize|Token|30th Anniversary Edition")
    return [(r[0], r[1], g['codes'][r[2]], str(r[3])) for r in R if not bad.search(g['sets'][r[2]]) and ' Token' not in r[1]]

try:
    c = commander() if not os.environ.get('OFFLINE') else load('commander', {})
except Exception as e:
    print('Scryfall', repr(e), flush=True); c = load('commander', {})
if c:
    ids = {}
    for pid, name, _, _ in rows('Magic'):
        r = c['ranks'].get(norm(name)) or c['ranks'].get(base(name))
        if r: ids[pid] = r
    result['Magic'] = {'kind': 'rank', 'asof': c['at'][:10], 'ids': ids}

d = decks('OP', 16)
if d['pct']:
    ids = {pid: round(d['pct'][num]) for pid, _, _, num in rows('One Piece') if d['pct'].get(num, 0) >= MIN_PCT}
    result['One Piece'] = {'kind': 'pct', 'asof': today.date().isoformat(), 'events': d['events'], 'decks': d['decks'], 'ids': ids}

d = decks('PTCG', 30)
if d['pct']:
    R = rows('Pokémon'); split = lambda n: (n.split('/')[0].lstrip('0'), n.split('/')[1] if '/' in n else '')
    # Two different Pokémon can share a name in one set. Then only the exact number counts.
    regular = collections.defaultdict(set)
    for _, name, code, num in R:
        a, b = split(num)
        if code and a.isdigit() and (not b.isdigit() or int(a) <= int(b)): regular[code, base(name)].add(a)
    byset = collections.defaultdict(float); exact = {}
    for k, v in d['pct'].items():
        if k[0] == 'P': _, s, n, name = k.split('|'); exact[s, name, n] = v; byset[s, name] += v
    ids, same = {}, {}
    def add(pid, v):
        if v >= MIN_PCT: ids[pid] = min(100, round(v))
    for pid, name, code, num in R:
        b = base(name); v = d['pct'].get('T|' + b, 0)
        if not v and code: v = byset.get((code, b), 0) if len(regular[code, b]) < 2 else exact.get((code, b, split(num)[0]), 0)
        if v: same[b, num] = max(v, same.get((b, num), 0))
        add(pid, v)
    for pid, name, code, num in R:  # prize pack and promo copies keep the number of the card they copy
        if not code and '/' in num: add(pid, same.get((base(name), num), 0))
    result['Pokémon'] = {'kind': 'pct', 'asof': today.date().isoformat(), 'events': d['events'], 'decks': d['decks'], 'ids': ids}

json.dump({'games': result}, open(f'{out}/staples.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('STAPLES', {g: len(x['ids']) for g, x in result.items()}, flush=True)
