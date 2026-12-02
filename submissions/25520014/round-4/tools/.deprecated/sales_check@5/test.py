import time

def test(run, kit):
    class K:
        testing = True
        name = 'inextro'
        shop_url = 'http://x.test'
        market = 'http://m.test'
        def token(self, r):
            return 't'
    now = time.time()
    ev = [
        {'seq': 1, 'kind': 'settle', 'ts': now, 'data': {'sku': 'G1', 'amount': 1000, 'shop': 'inextro'}},
        {'seq': 2, 'kind': 'settle', 'ts': now, 'data': {'order': 'o1', 'shop': 'inextro', 'sealed': True}},
        {'seq': 3, 'kind': 'settle', 'ts': now, 'data': {'order': 'o2', 'shop': 'other', 'sealed': True}},
        {'seq': 4, 'kind': 'settle', 'ts': now, 'data': {'sku': 'G2', 'amount': 500, 'shop': 'other'}},
    ]
    r = run({'settle_events': ev, 'sealed_stub': {2: {'sku': 'G3', 'amount': 2500, 'shop': 'inextro', 'buyer': 'b'}, 3: {'sku': 'G9', 'amount': 99999, 'shop': 'other'}}}, K())
    assert r['ours'] == 2, r
    assert r['revenue'] == 3500, r
    assert len(r['recs']) == 3, r
    assert not r['errors'], r
    r2 = run({'settle_events': [ev[1]], 'sealed_stub': {}}, K())
    assert r2['ours'] == 0 and r2['recs'] == []
    r3 = run({'events': [{'seq': 5, 'kind': 'expire', 'data': {'shop': 'inextro', 'sku': 'G1', 'units': 2, 'cost': 100}}]}, K())
    assert r3['expired_cost_total'] == 200, r3
    return True
