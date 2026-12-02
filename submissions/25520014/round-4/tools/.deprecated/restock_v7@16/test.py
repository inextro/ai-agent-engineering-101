def test(run, kit):
    r = run({'test_parse': [{'seq': 5, 'data': {'sku': 'X', 'amount': 10}}], 'seq': 5}, kit)
    assert r['parsed']['sku'] == 'X'
    r = run({'test_parse': [{'seq': 1, 'data': {'sku': 'A'}}, {'seq': 2, 'data': {'sku': 'B'}}], 'seq': 2}, kit)
    assert r['parsed']['sku'] == 'B'
    r = run({'test_parse': {'data': {'sku': 'Y'}}, 'seq': 1}, kit)
    assert r['parsed']['sku'] == 'Y'
    r = run({'items': [{'sku': 'G1', 'q': 1, 'cost': 1000, 'rank': 10, 'shelf_hours': 48}], 'test_kinds': {'G1': 'food'}, 'test_balance': 4000000}, kit)
    assert r['buys'] == [('G1', 1)] or r['buys'] == [['G1', 1]]
