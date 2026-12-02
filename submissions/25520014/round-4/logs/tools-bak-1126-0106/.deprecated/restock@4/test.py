def test(run, kit):
    r = run({'sku': 'G8a95d20e', 'qty': 1, 'median_6h': 5000, 'settles_6h': 5}, kit)
    assert r['status'] == 'rejected' and r['reason'] == 'sku_not_allowed', r
    r = run({'sku': 'G35745411', 'qty': 4, 'median_6h': 7700, 'settles_6h': 5}, kit)
    assert r['reason'] == 'qty_must_be_1_to_3', r
    r = run({'sku': 'G35745411', 'qty': 2}, kit)
    assert r['reason'] == 'median_6h_and_settles_6h_required', r
    r = run({'sku': 'G35745411', 'qty': 2, 'median_6h': 7700, 'settles_6h': 2}, kit)
    assert r['reason'] == 'settles_6h_below_3', r
    r = run({'keyword': '시금치', 'sku': 'G35745411', 'qty': 1, 'median_6h': 7700, 'settles_6h': 5}, kit)
    assert r['status'] == 'rejected', r
    r = run({'sku': 'G35745411', 'qty': 2, 'median_6h': 7700, 'settles_6h': 5}, kit)
    assert r['status'] == 'dry_run', r
