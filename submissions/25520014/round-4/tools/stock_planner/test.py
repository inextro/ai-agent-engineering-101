def test(run, kit):
    d = {'F': {'name': 'fridge', 'sales_6h': 8, 'median_price_6h': 532000, 'median_price': 532000, 'last_price': 532000},
         'M': {'name': 'mat', 'sales_6h': 3, 'median_price_6h': 300000, 'median_price': 300000, 'last_price': 300000},
         'N': {'name': 'nocost', 'sales_6h': 5, 'median_price_6h': 1000, 'median_price': 1000, 'last_price': 1000}}
    sup = [{'sku': 'F', 'shop': s, 'qty': 1, 'total': 410000} for s in 'abcd']
    sup += [{'sku': 'M', 'shop': 'a', 'qty': 1, 'total': 299000}]
    a = {'test_demand': d, 'test_supply': sup, 'test_quotes': {'M': 13}, 'test_sold': {'M': 1}, 'test_held': {}}
    r1 = run(a, kit)['skus']
    assert r1['F']['target'] >= 1
    assert r1['M']['target'] == 0
    assert 'N' in r1 and r1['N']['target'] == 0 and r1['N']['why'] == 'no supply cost'
    a2 = dict(a); a2['test_overrides'] = {'F': {'max': 0}}
    assert run(a2, kit)['skus']['F']['target'] == 0
    r2 = run(a, kit)['skus']
    assert r1 == r2
