import time

def test(run, kit):
    now = time.time()
    led = [
        {'seq': 1, 'kind': 'settle', 'ts': now, 'data': {'sku': 'G1', 'amount': 1000, 'shop': 'inextro'}},
        {'seq': 2, 'kind': 'settle', 'ts': now, 'data': {'order': 'o1', 'shop': 'inextro', 'sealed': True}},
        {'seq': 3, 'kind': 'settle', 'ts': now, 'data': {'order': 'o2', 'shop': 'other', 'sealed': True}},
        {'seq': 4, 'kind': 'settle', 'ts': now, 'data': {'sku': 'G2', 'amount': 500, 'shop': 'other'}},
    ]
    stub = {2: {'sku': 'G3', 'amount': 2500, 'shop': 'inextro'}, 3: {'sku': 'G9', 'amount': 99999, 'shop': 'other'}}
    r = run({'test_ledger': led, 'sealed_stub': stub, 'since': 0}, kit)
    assert r['revenue_today'] == 3500, r
    assert r['sales'].get('G3', {}).get('n') == 1 and r['sales'].get('G1', {}).get('n') == 1, r
    r2 = run({'test_ledger': led, 'sealed_stub': {}, 'since': 0}, kit)
    assert r2['revenue_today'] == 1000, r2
    r3 = run({'items': [{'sku': 'G1', 'q': 2, 'cost': 1000, 'rank': 12}], 'test_kinds': {'G1': 'food'}}, kit)
    assert r3['buys'] == [('G1', 2)], r3
    return True
