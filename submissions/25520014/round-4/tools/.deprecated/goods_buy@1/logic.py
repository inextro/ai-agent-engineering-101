import httpx

def run(args, kit):
    sku = args.get('sku')
    med = args.get('median')
    dry = args.get('dry_run', True)
    if not sku or not med:
        return {'ok': False, 'error': 'sku and median required'}
    h = {'authorization': 'Bearer ' + kit.token('shop')}
    base = kit.market
    with httpx.Client(timeout=40) as c:
        inv = c.get(base + '/api/inventory', headers=h).json()
        bal = inv.get('balance', 0)
        goods = [u for u in inv.get('units', []) if u.get('kind') == 'goods']
        if len(goods) >= 2:
            return {'ok': False, 'error': 'goods on hand >= 2'}
        if sum(u.get('cost', 0) for u in goods) >= 500000:
            return {'ok': False, 'error': 'goods budget'}
        r = c.post(base + '/api/supply', headers=h, json={'sku': sku, 'qty': 1})
        if r.status_code != 402:
            return {'ok': False, 'status': r.status_code, 'body': r.text[:500]}
        q = r.json()
        units = q.get('units') or []
        total = q.get('total', 0)
        cost = units[0].get('cost', total) if units else total
        margin = (med * 0.99 - 210) - cost - cost * 0.06
        info = {'cost': cost, 'total': total, 'margin': margin, 'balance': bal, 'unit': (units[0].get('unit') if units else None)}
        if cost > 460000 or margin <= 0 or bal - total < 4000000:
            return {'ok': False, 'reason': 'rule 3 check failed', **info}
        if dry or kit.testing:
            return {'ok': True, 'dry_run': True, **info}
        p = q['pay']
        tx = kit.pay(p['to'], p['wei'], p.get('data', '0x'), role='shop')
        r2 = c.post(base + '/api/supply', headers=h, json={'quote': q.get('quote'), 'tx_hash': tx})
        return {'ok': r2.status_code == 200, 'status': r2.status_code, 'body': r2.text[:600], **info}
