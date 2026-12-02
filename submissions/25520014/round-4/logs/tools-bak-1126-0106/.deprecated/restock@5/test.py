def test(run, kit):
    base = {'sku': 'Gab7c8b3d', 'qty': 2, 'sold_since_last': 2, 'median_6h': 9320, 'settles_6h': 10, 'test_now': 1795600000}
    r = run(dict(base, test_log=[{'t': 1795597100, 'total': 244437, 'tx_hash': '0xabc'}]), kit)
    assert r['status'] == 'dry_run', r
    assert r['remaining_today'] == 100000, r
    r2 = run(dict(base, test_log=[{'t': 1795597100, 'total': 244437, 'tx_hash': '0xabc'}, {'t': 1795597300, 'total': 30000, 'tx_hash': '0x1'}]), kit)
    assert r2['remaining_today'] == 70000, r2
    r3 = run(dict(base, qty=3, sold_since_last=1), kit)
    assert r3['status'] == 'rejected' and r3['reason'] == 'qty_exceeds_units_sold', r3
    r4 = run(dict(base, sku='Ga6acb15a'), kit)
    assert r4['reason'] == 'sku_not_allowed', r4
    r5 = run(dict(base, qty=4, sold_since_last=4), kit)
    assert r5['reason'] == 'qty_must_be_1_to_3', r5
    r6 = run(dict(base, settles_6h=2), kit)
    assert r6['reason'] == 'settles_6h_below_3', r6
