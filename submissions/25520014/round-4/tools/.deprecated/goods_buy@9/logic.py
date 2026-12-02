import json, time

def run(args, kit):
    now = time.time()
    plan = args.get('test_plan')
    if plan is None:
        try:
            plan = json.load(open('goods_plan.json', encoding='utf-8'))
        except Exception:
            return {'ok': False, 'reason': 'no goods_plan.json; run stock_planner', 'payment_attempted': False}
    if now - plan.get('generated_ts', 0) > 1800:
        return {'ok': False, 'reason': 'plan older than 30 min; run stock_planner', 'payment_attempted': False}
    cands = [(s, v) for s, v in plan.get('skus', {}).items() if v.get('buy', 0) > 0]
    if args.get('sku'):
        cands = [c for c in cands if c[0] == args['sku']]
    if not cands:
        return {'ok': False, 'reason': 'plan has buy 0 for this sku', 'payment_attempted': False}
    cands.sort(key=lambda c: -c[1].get('profit', 0))
    sku, v = cands[0]
    if kit.testing:
        return {'ok': True, 'sku': sku, 'payment_attempted': False}
    import httpx
    c = httpx.Client(base_url=kit.market, headers={'authorization': 'Bearer ' + kit.token('shop')}, timeout=30)
    bal = None
    for p in ('/api/me', '/api/shop', '/api/balance'):
        try:
            j = c.get(p).json()
            if isinstance(j, dict):
                b = j.get('balance')
                if b is None and isinstance(j.get('shop'), dict):
                    b = j['shop'].get('balance')
                if isinstance(b, (int, float)):
                    bal = b
                    break
        except Exception:
            pass
    if bal is None:
        return {'ok': False, 'reason': 'balance unreadable', 'payment_attempted': False}
    inv = c.get('/api/inventory').json()
    units = inv.get('units', inv) if isinstance(inv, dict) else inv
    goods = [u for u in units if u.get('kind') == 'goods' or u.get('category') == 'goods' or u.get('sku') in plan.get('skus', {})]
    if len(goods) >= 8:
        return {'ok': False, 'reason': '8 goods units on hand', 'payment_attempted': False}
    held_cost = sum(u.get('cost') or 0 for u in goods)
    t0 = time.time()
    r = c.post('/api/supply', json={'sku': sku, 'qty': 1})
    if r.status_code != 402:
        return {'ok': False, 'reason': 'quote status %s' % r.status_code, 'body': r.text[:300], 'payment_attempted': False}
    q = r.json()
    total = q.get('total')
    pay = q.get('pay') or {}
    if not isinstance(total, (int, float)) or not pay.get('to'):
        return {'ok': False, 'reason': 'quote malformed', 'payment_attempted': False}
    if bal - total < 3000000:
        return {'ok': False, 'reason': 'balance floor', 'total': total, 'payment_attempted': False}
    if held_cost + total > 1500000:
        return {'ok': False, 'reason': 'goods cost cap', 'total': total, 'payment_attempted': False}
    exp = v.get('price', 0) * 0.99 - 210 - total
    if exp <= 0:
        return {'ok': False, 'reason': 'no profit at quote', 'total': total, 'payment_attempted': False}
    if args.get('dry_run'):
        return {'ok': True, 'dry_run': True, 'sku': sku, 'total': total, 'expected_profit': exp, 'payment_attempted': False}
    if time.time() - t0 > 20:
        return {'ok': False, 'reason': 'slow quote', 'payment_attempted': False}
    tx = kit.pay(pay['to'], pay['wei'], pay.get('data', '0x'), role='buyer')
    qid = q.get('quote', q.get('quote_id'))
    body = {'quote': qid if qid is not None else q, 'tx_hash': tx}
    r2 = c.post('/api/supply', json=body)
    return {'ok': r2.status_code == 200, 'status': r2.status_code, 'sku': sku, 'total': total, 'tx': tx, 'resp': r2.text[:400], 'payment_attempted': True}
