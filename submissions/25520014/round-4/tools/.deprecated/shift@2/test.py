import re

def _ok(a, k):
    return {'ok': True}

def test(run, kit):
    base = {n: _ok for n in ['sales_check', 'warranty_refund', 'price_engine', 'forum_promo', 'inventory_counts', 'write_card']}
    base['next_window'] = lambda a, k: {'open': False, 'seconds_to_open': 600}
    r = run({'_tools': base, 'now': 1000000}, kit)
    assert r['phase'] == 'between', r
    assert r['alarms'] == [], r['alarms']
    assert r['sleep_s'] == 300, r

    called = []
    def boom(a, k):
        raise RuntimeError('write: restock_log.json is not in permission.write')
    def gb(a, k):
        called.append('goods_buy')
        return {'ok': True}
    w = {n: _ok for n in ['ledger_sync', 'goods_demand_build', 'stock_planner']}
    w['next_window'] = lambda a, k: {'open': True, 'seconds_to_open': 0}
    w['demand_forecast'] = lambda a, k: {'items': [{'sku': 'x', 'qty': 2, 'price': 100}]}
    w['food_floor'] = lambda a, k: {'restock_items': []}
    w['restock_v7'] = boom
    w['goods_buy'] = gb
    w['_plan'] = [{'sku': 'g1', 'buy': 1, 'profit': 5}]
    r = run({'_tools': w, 'now': 1000000}, kit)
    assert any('paid but not logged: restock_v7' in a for a in r['alarms']), r['alarms']
    assert called == [], called
    assert r['bought'] == [], r['bought']

    w['restock_v7'] = lambda a, k: {'ok': True, 'bought': 'x'}
    r = run({'_tools': w, 'now': 1000000}, kit)
    assert called == ['goods_buy'], called

    try:
        src = open('logic.py', encoding='utf8').read()
        perm = open('permission.yml', encoding='utf8').read()
    except Exception:
        return True
    for m in re.finditer(r"open\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"][wa]", src):
        assert m.group(1) in perm, m.group(1)
    return True
