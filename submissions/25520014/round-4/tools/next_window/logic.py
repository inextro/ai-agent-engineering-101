import httpx, datetime

def run(args, kit):
    body = args.get('body')
    if body is None:
        r = httpx.get(kit.market.rstrip('/') + '/api/restock', headers={'authorization': 'Bearer ' + kit.token('shop')}, timeout=20)
        body = r.json()
    now = int(body.get('now', 0))
    opn = bool(body.get('open'))
    o = int(body.get('opens_at', 0))
    c = int(body.get('closes_at', 0))
    sto = 0 if opn else max(0, o - now)
    ms = 0 if opn else max(30, sto + 15)
    kst = datetime.datetime.utcfromtimestamp(o + 9 * 3600).strftime('%Y-%m-%d %H:%M:%S') + ' KST'
    return {'open': opn, 'opens_at': o, 'closes_at': c, 'seconds_to_open': sto, 'max_sleep': ms, 'opens_at_kst': kst}
