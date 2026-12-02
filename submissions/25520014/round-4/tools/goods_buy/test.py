def test(run, kit):
    plan = {'skus': {'F': {'buy': 1, 'profit': 100000, 'price': 600000}}}
    held = [{'kind': 'goods', 'sku': 'X', 'cost': 1230000}]
    q = {'total': 401000, 'pay': {'to': '0x' + '0' * 40, 'wei': 1, 'data': '0x'}, 'quote': 'q'}
    lim = {'goods_cost_max': 2000000, 'goods_units_max': 8}
    a = run({'test_plan': plan, 'test_units': held, 'test_quote': q, 'test_limits': lim, 'test_bal': 5000000}, kit)
    assert a.get('status') == 'ok' and a['bought'][0]['sku'] == 'F', a
    b = run({'test_plan': plan, 'test_units': held, 'test_quote': q, 'test_bal': 5000000}, kit)
    assert not b.get('bought') and b['refused'][0]['reason'] == 'goods_cost_limit', b
    c = run({'test_plan': plan, 'test_units': held, 'test_quote': q, 'test_limits': lim, 'test_bal': 3300000}, kit)
    assert not c.get('bought') and c['refused'][0]['reason'] == 'balance_floor', c
    d = run({'test_rl': {'responses': [[429, {'wait': 2}], [402, {}]], 'closes_in': 100}}, kit)
    assert d['retries'] == 1 and d['http'] == 402, d
    e = run({'test_rl': {'responses': [[429, {'wait': 2}]] * 6, 'closes_in': 100}}, kit)
    assert e['reason'] == 'rate_limited' and e['retries'] == 3, e
    f = run({'test_rl': {'responses': [[429, {'wait': 2}], [402, {}]], 'closes_in': 5}}, kit)
    assert f['retries'] == 0 and f['reason'] == 'rate_limited', f
    g = run({'test_plan': plan, 'test_units': [], 'test_quote': q, 'dry_run': True}, kit)
    assert g['dry_run'] and g['rows'][0]['sku'] == 'F', g
    return True
