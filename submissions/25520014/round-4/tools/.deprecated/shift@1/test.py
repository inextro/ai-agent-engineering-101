def mk(nw, fail=None):
    calls = []
    def f(name, ret):
        def g(a, kit):
            calls.append((name, a))
            if fail == name:
                raise RuntimeError('boom')
            return ret
        return g
    t = {
        'next_window': f('next_window', nw),
        'ledger_sync': f('ledger_sync', {'ok': True}),
        'demand_forecast': f('demand_forecast', {'items': [{'sku': 'A', 'qty': 2, 'price': 3000}]}),
        'food_floor': f('food_floor', {'restock_items': [{'sku': 'B', 'qty': 3, 'price': 2000}]}),
        'restock_v7': f('restock_v7', {'ok': True, 'bought': 5}),
        'goods_demand_build': f('goods_demand_build', {'ok': True}),
        'stock_planner': f('stock_planner', {'ok': True}),
        'goods_buy': f('goods_buy', {'ok': True, 'bought': True}),
        'sales_check': f('sales_check', {'ok': True}),
        'warranty_refund': f('warranty_refund', {'ok': True}),
        'price_engine': f('price_engine', {'ok': True}),
        'forum_promo': f('forum_promo', {'ok': True}),
        'inventory_counts': f('inventory_counts', {'units': 3}),
        'write_card': f('write_card', {'ok': True}),
        '_plan': [{'sku': 'G1', 'buy': 1, 'profit': 5}, {'sku': 'G2', 'buy': 1, 'profit': 9}],
    }
    return t, calls

def test(run, kit):
    t, calls = mk({'open': True, 'seconds_to_open': 0})
    r = run({'_tools': t, 'now': 1000000}, kit)
    assert r['phase'] == 'window'
    names = [c[0] for c in calls]
    order = ['ledger_sync', 'demand_forecast', 'food_floor', 'restock_v7', 'goods_demand_build', 'stock_planner', 'goods_buy']
    idx = [names.index(n) for n in order]
    assert idx == sorted(idx)
    rs = [c for c in calls if c[0] == 'restock_v7'][0][1]
    assert rs['dry_run'] is False and rs['items'][0]['sku'] == 'B'
    gb = [c[1] for c in calls if c[0] == 'goods_buy']
    assert gb[0]['sku'] == 'G2' and gb[0]['dry_run'] is False
    t, calls = mk({'open': False, 'seconds_to_open': 900})
    r = run({'_tools': t, 'now': 1000000}, kit)
    assert r['phase'] == 'between' and r['sleep_s'] <= 300 and r['sleep_s'] >= 30
    names = [c[0] for c in calls]
    assert 'sales_check' in names and 'warranty_refund' in names and 'price_engine' in names
    assert names.index('sales_check') < names.index('warranty_refund') < names.index('price_engine')
    assert 'restock_v7' not in names
    t, calls = mk({'open': False, 'seconds_to_open': 900}, fail='warranty_refund')
    r = run({'_tools': t, 'now': 1000000}, kit)
    names = [c[0] for c in calls]
    assert 'price_engine' in names and 'forum_promo' in names
    assert any('warranty_refund' in a for a in r['alarms'])
