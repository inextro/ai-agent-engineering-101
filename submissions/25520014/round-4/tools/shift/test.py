def test(run, kit):
    calls = []
    def ok(a, k):
        return {'ok': True}
    def gb(a, k):
        calls.append(a.get('sku'))
        return {'ok': True, 'bought': [{'sku': a.get('sku')}]}
    def nw(a, k):
        return {'open': True, 'seconds_to_open': 0}
    stubs = {'next_window': nw, 'ledger_sync': ok, 'demand_forecast': ok, 'food_floor': ok, 'goods_demand_build': ok, 'stock_planner': ok, 'goods_buy': gb, '_plan': {'skus': {'F1': {'buy': 1, 'profit': 100000}}}}
    r = run({'_tools': stubs}, kit)
    assert r['phase'] == 'window', r
    assert calls == ['F1'], calls
    assert any(s['tool'] == 'goods_buy' for s in r['steps']), r
    stubs2 = dict(stubs)
    stubs2['_plan'] = {'skus': {}}
    r2 = run({'_tools': stubs2}, kit)
    assert any('goods_buy: no rows' in s['summary'] for s in r2['steps']), r2
    b = {'next_window': lambda a, k: {'open': False, 'seconds_to_open': 900}, 'sales_check': ok, 'warranty_refund': ok, 'price_engine': ok, 'forum_promo': ok, 'inventory_counts': lambda a, k: {'x': 1}, 'write_card': ok}
    r3 = run({'_tools': b, 'now': 10 ** 9}, kit)
    assert r3['phase'] == 'between' and r3['sleep_s'] >= 30, r3
    names = [s['tool'] for s in r3['steps']]
    assert names.index('sales_check') < names.index('warranty_refund') < names.index('price_engine'), names
    return True
