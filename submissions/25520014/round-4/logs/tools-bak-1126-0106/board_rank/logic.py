import httpx

def find_shops(b):
    if isinstance(b, list):
        return b
    if isinstance(b, dict):
        for k in ('shops', 'board', 'rows', 'entries', 'ranking', 'items'):
            v = b.get(k)
            if isinstance(v, list):
                return v
            if isinstance(v, dict):
                s = find_shops(v)
                if s:
                    return s
    return []

def parse(b, name):
    shops = [s for s in find_shops(b) if isinstance(s, dict)]
    total = len(shops)
    for i, s in enumerate(shops):
        n = str(s.get('name') or s.get('shop') or '').strip()
        if n == name:
            r = s.get('rank')
            try:
                return {'found': True, 'rank': int(r), 'total': total, 'rank_source': 'rank'}
            except Exception:
                return {'found': True, 'rank': i + 1, 'total': total, 'rank_source': 'list_order'}
    out = {'found': False, 'rank': None, 'total': total}
    if total == 0:
        out['keys'] = list(b.keys())[:20] if isinstance(b, dict) else str(type(b))
    return out

def run(args, kit):
    name = 'inextro'
    if 'sample' in args:
        return parse(args['sample'], args.get('name', name))
    url = kit.market.rstrip('/') + '/api/board'
    H = {}
    try:
        H['authorization'] = 'Bearer ' + kit.token('shop')
    except Exception:
        pass
    try:
        r = httpx.get(url, headers=H, timeout=30)
        b = r.json()
    except Exception as ex:
        return {'found': False, 'error': str(ex)[:200]}
    out = parse(b, name)
    out['status'] = r.status_code
    return out
