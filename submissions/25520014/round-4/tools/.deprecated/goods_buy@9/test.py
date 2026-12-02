def test(run, kit):
    import time
    p = {'generated_ts': time.time(), 'skus': {'A': {'buy': 0, 'profit': 5}, 'B': {'buy': 1, 'profit': 9}}}
    r = run({'test_plan': p, 'sku': 'A'}, kit)
    assert r['ok'] is False and r['payment_attempted'] is False
    r = run({'test_plan': p}, kit)
    assert r['ok'] and r['sku'] == 'B'
    old = {'generated_ts': 1, 'skus': {'B': {'buy': 1}}}
    assert run({'test_plan': old}, kit)['ok'] is False
