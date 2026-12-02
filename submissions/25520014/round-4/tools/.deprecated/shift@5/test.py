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
    rcalls = []
    def rs(a, k):
        rcalls.append([i['sku'] for i in a['items']])
        if len(rcalls) == 1:
            return {'status': 'done', 'results': [{'sku': 'a', 'status': 'ok'}, {'sku': 'b', 'status': 'rejected', 'reason': 'rate_limited'}]}
        return {'status': 'done', 'results': [{'sku': 'b', 'status': 'ok'}]}
    st = _stubs({'skus': {}}, [])
    st['restock_v7'] = rs
    st['food_floor'] = lambda a, k: {'restock_items': [{'sku': 'a', 'qty': 1, 'price': 100}, {'sku': 'b', 'qty': 1, 'price': 100}]}
    run({'_tools': st}, kit)
    assert rcalls == [['a', 'b'], ['b']], rcalls
    g = []
    def gb2(a, k):
        g.append(a['sku'])
        return {'ok': False, 'refused': [{'sku': a['sku'], 'reason': 'rate_limited'}]}
    st2 = _stubs({'skus': {'A': {'buy': 1, 'profit': 1}}}, [])
    st2['goods_buy'] = gb2
    run({'_tools': st2}, kit)
    assert g == ['A', 'A', 'A', 'A'], g
    g2 = []
    def gb3(a, k):
        g2.append(1)
        return {'ok': False, 'refused': [{'sku': 'A', 'reason': 'rate_limited'}]}
    st3 = _stubs({'skus': {'A': {'buy': 1, 'profit': 1}}}, [])
    seq = [0]
    def nwf(a, k):
        seq[0] += 1
        return {'open': seq[0] == 1, 'seconds_to_open': 0 if seq[0] == 1 else 900}
    st3['next_window'] = nwf
    st3['goods_buy'] = gb3
    run({'_tools': st3}, kit)
    assert len(g2) == 1, g2
    return 'ok'
