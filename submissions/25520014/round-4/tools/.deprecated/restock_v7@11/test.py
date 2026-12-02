def test(run, kit):
    kinds = {'GA': 'food', 'GB': 'food', 'GC': 'food', 'GD': 'food'}
    shelf = {'GA': 48, 'GB': 48, 'GC': 49, 'GD': 48}
    items = [
        {'sku': 'GA', 'q': 3, 'cost': 1000, 'rank': 15},
        {'sku': 'GB', 'q': 3, 'cost': 1000, 'rank': 2, 'stock': 0},
        {'sku': 'GC', 'q': 2, 'cost': 1000, 'rank': 15},
        {'sku': 'GD', 'q': 1, 'cost': 1000, 'trial': True},
    ]
    r = run({'items': items, 'test_kinds': kinds, 'test_shelf': shelf}, kit)
    buys = dict(r['buys'])
    rej = {x['sku']: x['reason'] for x in r['rejected']}
    assert 'GA' not in buys and rej.get('GA') == 'short_shelf', r
    assert buys.get('GB') == 1, r
    assert buys.get('GC') == 2, r
    assert 'GD' not in buys and rej.get('GD') == 'short_shelf', r
    return True
