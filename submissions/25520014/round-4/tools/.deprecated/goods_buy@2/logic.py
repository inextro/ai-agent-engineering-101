import httpx

BAL_FLOOR = 3000000
MAX_UNITS = 3
MAX_BUDGET = 1000000
MAX_UNIT_COST = 460000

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
        if len(goods) >= MAX_UNITS:
            return {'ok': False, 'error': 'goods on hand >= 3'}
        held = sum(u.get('cost', 0) for u in goods)
        r = c.post(base + '/api/supply', headers=h, json={'sku': sku, 'qty': 1})
        if r.status_code != 402:
            return {'ok': False, 'status': r.status_code, 'body': r.text[:500]}
        q = r.json()
        units = q.get('units') or []
        total = q.get('total', 0)
        cost = units[0].get('cost', total) if units else total
        margin = (med * 0.99 - 210) - cost - cost * 0.06
        info = {'cost': cost, 'total': total, 'margin': margin, 'balance': bal, 'held_cost': held, 'unit': (units[0].get('unit') if units else None)}
        if cost > MAX_UNIT_COST or margin <= 0 or bal - total < BAL_FLOOR or held + cost > MAX_BUDGET:
            return {'ok': False, 'reason': 'rule 3 check failed', **info}
        if dry or kit.testing:
            return {'ok': True, 'dry_run': True, **info}
        p = q['pay']
        tx = kit.pay(p['to'], p['wei'], p.get('data', '0x'), role='shop')
        r2 = c.post(base + '/api/supply', headers=h, json={'quote': q.get('quote'), 'tx_hash': tx})
        return {'ok': r2.status_code == 200, 'status': r2.status_code, 'body': r2.text[:600], **info}
