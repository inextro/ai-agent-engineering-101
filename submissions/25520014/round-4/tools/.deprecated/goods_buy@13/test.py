def _plan(rows):
    return {'skus':{k:{'buy':1,'profit':p,'price':600000} for k,p in rows}}
def test(run, kit):
    a = run({'test_plan': _plan([('a',3),('b',2),('c',1)])}, kit)
    assert a['ok'] and len(a['bought']) == 3, a
    assert [b['sku'] for b in a['bought']] == ['a','b','c'], a
    u = [{'kind':'goods','sku':'z','cost':700000}]
    b = run({'test_plan': _plan([('a',3),('b',2),('c',1)]), 'test_units': u}, kit)
    assert len(b['bought']) == 2 and any(r['reason']=='goods_cost_limit' for r in b['refused']), b
    q = {'a': False}
    c = run({'test_plan': _plan([('a',3),('b',2),('c',1)]), 'test_quotes': q}, kit)
    assert [x['sku'] for x in c['bought']] == ['b','c'], c
    d = run({'test_plan': _plan([('a',3)]), 'test_over': {'a': {'max': 0}}}, kit)
    assert d['ok'] is False and d['refused'][0]['reason'] == 'override_max', d
    e = run({'test_plan': _plan([('a',3)]), 'test_bal': 3200000}, kit)
    assert e['ok'] is False and e['refused'][0]['reason'] == 'balance_floor', e
    f = run({'test_plan': {'skus': {'a': {'buy': 3, 'profit': 5, 'price': 600000}}}}, kit)
    assert len(f['bought']) == 3, f
