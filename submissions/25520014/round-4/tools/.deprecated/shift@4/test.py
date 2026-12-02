from logic import plan_rows

def _stubs(plan, calls):
    def ok(a, k):
        return {'ok': True}
    def gb(a, k):
        calls.append(a.get('sku'))
        return {'ok': True, 'bought': True}
    s = {n: ok for n in ('ledger_sync', 'demand_forecast', 'food_floor', 'restock_v7', 'goods_demand_build', 'stock_planner')}
    s['next_window'] = lambda a, k: {'open': True, 'seconds_to_open': 0}
    s['goods_buy'] = gb
    s['_plan'] = plan
    return s

def test(run, kit):
    calls = []
    plan = {'skus': {'G60ae28db': {'name': 'x', 'buy': 1, 'profit': 5}, 'G2': {'name': 'y', 'buy': 0, 'profit': 9}}}
    res = run({'_tools': _stubs(plan, calls)}, kit)
    assert calls == ['G60ae28db'], calls
    assert any(s['tool'] == 'goods_buy' for s in res['steps'])
    assert not res['alarms'], res['alarms']
    calls2 = []
    plan2 = {'skus': {'A': {'buy': 1, 'profit': 1}, 'B': {'buy': 2, 'profit': 7}}}
    run({'_tools': _stubs(plan2, calls2)}, kit)
    assert calls2 == ['B', 'A'], calls2
    calls3 = []
    res3 = run({'_tools': _stubs({'skus': {}}, calls3)}, kit)
    assert calls3 == []
    assert any('no rows' in s['summary'] for s in res3['steps'])
    assert [r['sku'] for r in plan_rows([{'sku': 'Z', 'buy': 1}])] == ['Z']
    return 'ok'
